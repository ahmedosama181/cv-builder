"""Profiles: create, list, status, onboarding progress, summary, variants, diff, migrate."""
from __future__ import annotations

import datetime as dt
import os
import re
import shutil
from pathlib import Path

import yaml

from . import context, data, evidence, paths

STAGES = ["materials", "reading", "research", "facts", "story", "questions", "confirm", "build", "done"]
OLD_STAGES = {"target": "research", "style": "questions"}                   # before 1.5


def show_decisions(prof: dict, indent: str = "") -> None:
    choices = [str(c) for c in prof.get("decisions") or []]
    if choices:
        print(f"{indent}Standing choices (follow them; they replace the skill's default questions and options):")
        for c in choices:
            print(f"{indent}  - {c}")


def people(_args) -> int:
    cfg = data.config()
    ppl = data.list_people()
    if not ppl:
        print("No profiles yet (STATUS: EMPTY). Start the guided setup.")
        return 0
    ghost = cfg.get("default_person")
    if ghost and ghost not in ppl:
        print(f"⚠ The default person '{ghost}' has no profile folder any more (deleted or moved). "
              "Ask who the CV is for; don't pick someone. `new <person> --name \"…\" --self` sets the owner again.")
    for p in ppl:
        ob = data.load_yaml(paths.person_dir(p) / "onboarding.yaml", {}) or {}
        stage = ob.get("stage", "done")
        mark = " (default)" if cfg.get("default_person") == p else ""
        prof = data.load_yaml(paths.person_dir(p) / "profile.yaml", {}) or {}
        if prof.get("sample"):
            mark += " (fictional sample, not a real person; safe to delete)"
        print(f"• {p}{mark}: {'setup in progress at ' + stage if stage != 'done' else 'ready'}")
        if cfg.get("default_person") == p:
            show_decisions(prof, "  ")
    real = [p for p in ppl if not (data.load_yaml(paths.person_dir(p) / "profile.yaml", {}) or {}).get("sample")]
    if not real:
        print("STATUS: ONLY_SAMPLE (no real profile yet: start the guided setup)")
    return 0


# Windows keeps these as device names: a folder called "con" can't be created there, and Con is a common Irish first name.
WINDOWS_RESERVED = {"con", "prn", "aux", "nul", *(f"com{i}" for i in range(1, 10)), *(f"lpt{i}" for i in range(1, 10))}


def new(person: str, name: str, is_self: bool, replace_default: bool = False) -> int:
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", person):
        print(f"✗ '{person}' is not a valid profile name: use lowercase letters, digits and hyphens "
              f"(e.g. {paths.slug(name) or 'sara-ali'})")
        return 2
    if person in WINDOWS_RESERVED:
        print(f"✗ '{person}' can't be a folder name on Windows (the system reserves it). "
              f"Add the surname or a number, for example '{person}-1'.")
        return 2
    if not name or not name.strip():
        print("✗ --name is empty. Ask for the full name, as it should appear on the CV, then run this again.")
        return 2
    name = " ".join(name.split())
    d = paths.person_dir(person)
    if d.exists():
        print(f"✗ A profile called '{person}' already exists ({d}). Ask whether it's the same person; "
              f"otherwise pick another name such as '{person}-2'.")
        return 3
    repo = paths.inside_git_repo(paths.data_root()) if paths.data_root().exists() else None
    if repo:
        print(f"✗ The data folder is inside a Git repository ({repo}); refusing to create personal data there")
        return 4
    owner = data.config().get("default_person")
    if is_self and owner and owner != person and paths.person_dir(owner).exists() and not replace_default:
        print(f"✗ '{owner}' is already the default person (the computer's owner), and --self would replace them. "
              "--self is only for the owner's own CV. For someone else, leave it out. "
              "If the owner really has changed, add --replace-default.")
        return 5
    shutil.copytree(paths.ASSETS / "profile-skeleton", d)
    prof = data.load_yaml(d / "profile.yaml")
    prof.update(person=person, full_name=name, owner=bool(is_self), schema=paths.SCHEMA)
    data.dump_yaml(prof, d / "profile.yaml")
    cv = data.load_yaml(d / "cv.yaml")
    cv["meta"]["name"] = name
    data.dump_yaml(cv, d / "cv.yaml")
    today = dt.date.today().isoformat()
    data.dump_yaml({"stage": "materials", "started": today, "updated": today, "log": []}, d / "onboarding.yaml")
    if is_self or not data.config().get("default_person"):
        if is_self:
            data.set_default(person)
    print(f"✓ Created {d}{' (set as the default person)' if is_self else ''}")
    return 0


def onboard(person: str, stage: str | None, note: str | None, done: bool) -> int:
    d = paths.person_dir(person)
    f = d / "onboarding.yaml"
    if done:
        f.unlink(missing_ok=True)
        print(f"✓ Setup finished for {person}")
        return 0
    if note and not stage and not f.exists():
        # setup is finished: keep the note in a separate log so the profile doesn't look "in progress" again
        log = d / "notes.md"
        stamp = dt.datetime.now().isoformat(timespec="minutes")
        with log.open("a", encoding="utf-8") as fh:
            fh.write(f"- {stamp} {note}\n")
        print(f"✓ {person}: note saved in notes.md (setup stays finished)")
        return 0
    if note is not None and not note.strip():
        print("✗ The note is empty. Say what was decided or what is left to ask.")
        return 2
    ob = data.load_yaml(f, {}) or {}
    if stage:
        stage = OLD_STAGES.get(stage, stage)
        if stage not in STAGES:
            print(f"✗ stage must be one of {STAGES}")
            return 2
        ob["stage"] = stage
    ob["updated"] = dt.datetime.now().isoformat(timespec="minutes")
    if note:
        ob.setdefault("log", []).append(f"{ob['updated']} [{ob.get('stage')}] {note}")
    data.dump_yaml(ob, f)
    print(f"✓ {person}: {'now at stage ' + stage if stage else 'note saved (stage ' + str(ob.get('stage') or 'not set') + ')'}")
    return 0


def missing_facts(P: data.Person) -> list[str]:
    cv, pr = P.cv, P.profile
    miss = []
    for k in ("full_name", "target_role", "target_region", "spelling"):
        if not pr.get(k) or str(pr.get(k)).startswith("<"):
            miss.append(f"profile.{k}")
    m = cv.get("meta") or {}
    for k in ("name", "headline", "location"):
        if not m.get(k) or str(m.get(k)).startswith("<"):
            miss.append(f"meta.{k}")
    if not (m.get("email") or m.get("phone")):
        miss.append("meta.email or meta.phone (at least one way to contact them)")
    if not cv.get("summary") or str(cv["summary"].get("text", "")).startswith("<"):
        miss.append("summary")
    if not cv.get("experience") and not cv.get("education"):
        miss.append("experience or education (at least one)")
    for e in cv.get("experience") or []:
        for r in data.roles(e):
            if not r.get("start") or not r.get("end"):
                miss.append(f"dates for {r.get('title')} at {e.get('company')}")
        if not e.get("bullets"):
            miss.append(f"achievements for {e.get('company')}")
    if not cv.get("skills"):
        miss.append("skills section (optional until the research and gap review say which skills to show)")
    return miss


def status(person: str) -> int:
    try:
        P = data.load(person, need_cv=False)
    except data.DataError as e:
        print(f"✗ {e}")
        return 1
    ob = data.load_yaml(P.dir / "onboarding.yaml", {}) or {}
    print(f"Profile: {person} ({P.profile.get('full_name')})")
    print(f"Setup: {'in progress, stage ' + ob.get('stage', '?') + ' (last saved ' + str(ob.get('updated')) + ')' if ob else 'finished'}")
    if ob.get("log"):
        print("Recent progress:")
        for line in ob["log"][-6:]:
            print(f"  - {line}")
    show_decisions(P.profile)
    need = evidence.needed(P)
    if need:
        print("Enough to build: NO (going by cv.yaml: add what they already told you first). Keep asking, up to 4 at a time:")
        evidence.print_needed(need)
    else:
        print("Enough to build: yes (more detail makes it stronger)")
    if P.cv.get("meta"):
        from . import style as style_mod
        order, why = style_mod.recommend(P)
        now = [s for s in P.style["section_order"] if P.cv.get(s)]
        if [s for s in order if P.cv.get(s)] != now:
            print(f"Section order: {why} Run style {person} --recommend")
    if context.places(P.cv or {}):
        print(f"Context: {context.line(P)}")
    miss = missing_facts(P) if P.cv.get("meta") else ["cv.yaml content"]
    print("Still empty: " + ("; ".join(miss) if miss else "nothing"))
    srcs = sorted(p.name for p in (P.dir / "sources").glob("*") if p.is_file())
    print(f"Sources: {', '.join(srcs) or 'none'}")
    vs = sorted(p.stem for p in (P.dir / "variants").glob("*.yaml"))
    print(f"Variants: {', '.join(vs) or 'none'}")
    builds = sorted((P.dir / "output").glob("*_v*.pdf"), key=lambda f: f.stat().st_mtime)
    o = P.profile.get("output") or {}
    one = Path(os.path.expanduser(str(o.get("path") or P.dir / "output"))) / str(o.get("file_name") or "-")
    if o.get("mode") == "single" and one.is_file():
        builds = [one]
    print("Last build: " + (f"{builds[-1].name} ({dt.datetime.fromtimestamp(builds[-1].stat().st_mtime):%Y-%m-%d %H:%M})" if builds else "none"))
    return 0


def summary(person: str, variant: str | None) -> int:
    try:
        P = data.load(person, variant)
    except data.DataError as e:
        print(f"✗ {e}")
        return 1
    cv, pr, st = P.cv, P.profile, P.style
    m = cv["meta"]
    print(f"# Profile summary: {m['name']}\n")
    print(f"- **Headline:** {m.get('headline')}")
    print(f"- **Contact:** {' | '.join(str(m[k]) for k in ('location', 'phone', 'email', 'linkedin', 'website') if m.get(k))}")
    print(f"- **Target:** {P.target_role} · {P.target_region} · spelling {pr.get('spelling')}")
    if pr.get("other_target_roles"):
        print(f"- **Other target roles:** {', '.join(pr['other_target_roles'])}")
    print(f"- **Layout:** {st['font']}, colour {next((n for n, h in data.COLOURS.items() if h == st['accent']), st['accent'])}, {st['paper']}, max {st['page_limit']} page(s), "
          f"photo {'on' if st.get('photo') else 'off'}, tone {pr.get('tone', 'balanced')}")
    hidden = st.get("hidden") or []
    print(f"- **Section order:** {', '.join(s for s in st['section_order'] if s not in hidden and (cv.get(s)))}")
    print(f"\n**Summary:** {cv.get('summary', {}).get('text', '—')}\n")
    for sec in ("experience", "volunteering"):
        if cv.get(sec):
            print(f"**{sec.title()}:**")
            for e in (x for job in cv[sec] for x in data.entries(job)):          # as printed: one entry per title
                print(f"- **{e.get('company')}**: {e['title']} ({e['start']} – {e['end']})")
                for b in e["bullets"]:
                    print(f"    - {str(b.get('text', '')).replace('*', '')}")
            if sec == "experience" and cv.get("experience_earlier"):
                print(f"- Earlier career: {cv['experience_earlier']['text']}")
    for ed in cv.get("education") or []:
        print(f"- Education: {ed['degree']}, {ed['school']} ({'–'.join(str(ed[k]) for k in ('start', 'end') if ed.get(k))})")
    for c in cv.get("certifications") or []:
        print(f"- Certification: {' | '.join(str(x) for x in (c['name'], c.get('issuer'), c.get('date')) if x)}"
              f"{' (link)' if c.get('url') else ''}")
    for s in cv.get("skills") or []:
        print(f"- Skills, {s['group']}: {s['items']}")
    if cv.get("languages"):
        print(f"- Languages: {cv['languages']['text']}")
    for p in cv.get("projects") or []:
        print(f"- Project: {p['name']}")
        for b in p.get("bullets") or []:
            print(f"    - {str(b.get('text', '')).replace('*', '')}")
    for sec, label in (("awards", "Award"), ("publications", "Publication"), ("additional", "Additional")):
        for a in cv.get(sec) or []:
            print(f"- {label}: {str(a.get('text', '')).replace('*', '')}")
    print(f"\n- **Numbers used:** {', '.join(str(k) for k in (cv.get('numbers') or {})) or 'none'}")
    print(f"- **Kept off the CV:** {len(pr.get('confidential') or []) + len(pr.get('never_on_cv') or [])} term(s)")
    miss = missing_facts(P)
    print(f"- **Still missing:** {'; '.join(miss) if miss else 'nothing required'}")
    return 0


def variant(person: str, action: str, slug: str | None, role: str | None, region: str | None, jd: str | None) -> int:
    d = paths.person_dir(person)
    vd = d / "variants"
    if action == "list":
        for f in sorted(vd.glob("*.yaml")):
            v = data.load_yaml(f, {}) or {}
            print(f"• {f.stem}: {v.get('target_role')} · {v.get('target_region', '(profile region)')}")
        return 0
    if not slug or not role:
        print("usage: cvb.py variant <person> new <slug> --role \"Target role\" [--region ...] [--jd sources/x.md]")
        return 2
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug):
        print("✗ variant names use lowercase letters, digits and hyphens")
        return 2
    vd.mkdir(exist_ok=True)
    f = vd / f"{slug}.yaml"
    if f.exists():
        print(f"✗ variant {slug} already exists")
        return 3
    body = {"target_role": role}
    if region:
        body["target_region"] = region
    if jd:
        body["job_description"] = jd
    body["style"] = {}
    body["override"] = {}
    f.write_text("# A role-specific version. `override` replaces whole top-level parts of cv.yaml\n"
                 "# (e.g. summary, skills, experience); `meta` is merged field by field (e.g. headline).\n"
                 "# `style` overrides style.yaml for this version only.\n"
                 + yaml.safe_dump(body, sort_keys=False, allow_unicode=True), encoding="utf-8")
    print(f"✓ Created {f}")
    return 0


def _flatten(x, prefix="") -> dict:
    out = {}
    if isinstance(x, dict):
        for k, v in x.items():
            out.update(_flatten(v, f"{prefix}.{k}" if prefix else str(k)))
    elif isinstance(x, list):
        for i, v in enumerate(x):
            out.update(_flatten(v, f"{prefix}[{i}]"))
    else:
        out[prefix] = x
    return out


def diff(person: str, variant: str | None) -> int:
    """YAML paths that changed: current content vs the last build; if they're the same (you just built),
    the last build vs the one before it. Proves an edit touched only the part asked for."""
    P = data.load(person, variant)
    out = P.dir / "output"
    role = paths.file_slug(P.target_role) + (f"_{paths.file_slug(variant)}" if variant else "")
    snaps = [f for f in out.glob(f"*_{role}_*_v*.cv.yaml")]
    if not variant:
        snaps = [f for f in snaps if not any(f.name.startswith(f"{paths.file_slug(P.cv['meta']['name'])}_{role}_{v.stem}")
                                             for v in (P.dir / "variants").glob("*.yaml"))]
    snaps.sort(key=lambda f: int(re.search(r"_v(\d+)\.cv\.yaml$", f.name).group(1)))
    single = out / f".last-build{('.' + variant) if variant else ''}.cv.yaml"
    prev_single = out / f".prev-build{('.' + variant) if variant else ''}.cv.yaml"
    if not snaps and single.exists():
        snaps = [s for s in (prev_single, single) if s.exists()]
    if not snaps:
        print("No earlier build to compare with.")
        return 0
    cur = _flatten(P.cv)
    last = _flatten(data.load_yaml(snaps[-1], {}) or {})
    if cur == last and len(snaps) > 1:
        old, new, label = _flatten(data.load_yaml(snaps[-2], {}) or {}), last, f"{snaps[-2].name} → {snaps[-1].name}"
    else:
        old, new, label = last, cur, f"{snaps[-1].name} → current cv.yaml"
    changed = sorted(k for k in set(old) | set(new) if old.get(k) != new.get(k))
    print(f"Compared {label}:")
    for k in changed:
        kind = "added" if k not in old else "removed" if k not in new else "changed"
        print(f"  {kind:8} {k}")
    if not changed:
        print("  no changes")
    return 0


def migrate(target: str) -> int:
    ppl = data.list_people() if target == "--all" else [target]
    rc = 0
    for p in ppl:
        d = paths.person_dir(p)
        if not (d / "profile.yaml").is_file():
            print(f"✗ No profile called '{p}'. Existing: {', '.join(data.list_people()) or 'none'}")
            rc = 1
            continue
        prof = data.load_yaml(d / "profile.yaml", {}) or {}
        schema = int(prof.get("schema", 1))
        if schema >= paths.SCHEMA:
            print(f"• {p}: already current (schema {schema})")
            continue
        stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
        bk = d / ".backup" / f"schema{schema}-{stamp}"
        bk.mkdir(parents=True)
        for f in ("profile.yaml", "cv.yaml", "style.yaml"):
            if (d / f).exists():
                shutil.copy2(d / f, bk / f)
        if schema == 1:                      # 1 → 2: style.yaml, variants/, schema field
            if not (d / "style.yaml").exists():
                st = {}
                if prof.get("page_limit"):
                    st["page_limit"] = prof["page_limit"]
                data.dump_yaml(st, d / "style.yaml")
            (d / "variants").mkdir(exist_ok=True)
            prof.setdefault("never_on_cv", [])
            prof["schema"] = 2
        data.dump_yaml(prof, d / "profile.yaml")
        print(f"✓ {p}: schema {schema} → {prof['schema']} (backup in {bk})")
    return rc


def try_sample() -> int:
    """Copy the fictional sample profile into the data folder and build it."""
    dest = paths.person_dir("jordan-avery")
    if not dest.exists():
        shutil.copytree(paths.SKILL / "examples" / "jordan-avery", dest, ignore=shutil.ignore_patterns("README.md"))
        print(f"✓ Copied the fictional sample to {dest}")
    from . import build
    return build.build("jordan-avery")
