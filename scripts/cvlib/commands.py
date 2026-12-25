"""Command dispatch for everything that runs inside the private environment."""
from __future__ import annotations

import argparse

from . import data


def dispatch(cmd: str, args: list[str]) -> int:
    ap = argparse.ArgumentParser(prog=f"cvb.py {cmd}")
    try:
        if cmd == "people":
            from . import profiles
            return profiles.people(args)
        if cmd == "try-sample":
            from . import profiles
            return profiles.try_sample()
        if cmd == "new":
            ap.add_argument("person")
            ap.add_argument("--name", required=True)
            ap.add_argument("--self", action="store_true", help="this profile is the computer's owner (default person)")
            ap.add_argument("--replace-default", action="store_true", help="with --self: make this person the default even though someone else is")
            a = ap.parse_args(args)
            from . import profiles
            return profiles.new(a.person, a.name, a.self, a.replace_default)
        if cmd in ("status", "summary", "audit", "diff", "build", "export", "style", "match", "onboard", "context", "review", "leftout"):
            ap.add_argument("person")
            if cmd == "match":
                ap.add_argument("keywords_file")
            ap.add_argument("--variant")
            if cmd == "export":
                ap.add_argument("--format", required=True, choices=["docx", "txt", "json"])
            if cmd == "review":
                ap.add_argument("--tidy", action="store_true", help="remove entries for sentences no longer on the CV")
            if cmd == "build":
                ap.add_argument("--dry-run", action="store_true", help="measure pages and list cuts; save nothing")
            if cmd == "style":
                g = ap.add_mutually_exclusive_group()
                g.add_argument("--options", action="store_true")
                g.add_argument("--check", action="store_true")
                g.add_argument("--recommend", action="store_true", help="the section order to use, and why")
                g.add_argument("--set", nargs="+", metavar="key=value")
            if cmd == "onboard":
                ap.add_argument("--stage")
                ap.add_argument("--note")
                ap.add_argument("--done", action="store_true")
            a = ap.parse_args(args)
            if cmd == "build":
                from . import build
                return build.build(a.person, a.variant, dry_run=a.dry_run)
            if cmd == "match":
                from . import match
                return match.match(a.person, a.keywords_file, a.variant)
            if cmd == "export":
                from . import export
                return export.export(a.person, a.format, a.variant)
            if cmd == "style":
                from . import style
                mode = "options" if a.options else "recommend" if a.recommend else "set" if a.set else "check"
                return style.show(a.person, a.variant, mode, a.set or [])
            if cmd == "context":
                from . import context
                return context.context(a.person, a.variant)
            if cmd == "review":
                from . import review
                return review.command(a.person, a.variant, a.tidy)
            if cmd == "leftout":
                from . import evidence
                return evidence.show_left_out(a.person, a.variant)
            if cmd == "audit":
                from . import evidence
                return evidence.audit(a.person, a.variant)
            from . import profiles
            if cmd == "status":
                return profiles.status(a.person)
            if cmd == "summary":
                return profiles.summary(a.person, a.variant)
            if cmd == "diff":
                return profiles.diff(a.person, a.variant)
            return profiles.onboard(a.person, a.stage, a.note, a.done)
        if cmd == "gaps":
            ap.add_argument("person")
            ap.add_argument("market_file", nargs="?", help="research cache or job ad (default: the variant's or profile's job ad)")
            ap.add_argument("--variant")
            a = ap.parse_args(args)
            from . import gaps
            return gaps.gaps(a.person, a.market_file, a.variant)
        if cmd == "answer":
            ap.add_argument("person")
            ap.add_argument("rest", nargs="+", help="<id> [<id> …] yes|no|skip [\"their words\"]")
            a = ap.parse_args(args)
            at = next((i for i, x in enumerate(a.rest) if x in ("yes", "no", "skip")), 0)
            if not at:
                ap.error("give the question id(s), then yes, no or skip")
            from . import gaps
            return gaps.answer(a.person, a.rest[:at], a.rest[at], " ".join(a.rest[at + 1:]))
        if cmd == "variant":
            ap.add_argument("person")
            ap.add_argument("action", choices=["new", "list"])
            ap.add_argument("slug", nargs="?")
            ap.add_argument("--role")
            ap.add_argument("--region")
            ap.add_argument("--jd")
            a = ap.parse_args(args)
            from . import profiles
            return profiles.variant(a.person, a.action, a.slug, a.role, a.region, a.jd)
        if cmd == "extract":
            ap.add_argument("person")
            ap.add_argument("files", nargs="+")
            a = ap.parse_args(args)
            from . import extract
            return extract.extract(a.person, a.files)
        if cmd == "migrate":
            ap.add_argument("target", nargs="?", help="<person>")
            ap.add_argument("--all", action="store_true", help="every profile")
            a = ap.parse_args(args)
            if not a.target and not a.all:
                ap.error("give a profile name or --all")
            from . import profiles
            return profiles.migrate("--all" if a.all else a.target)
    except data.DataError as e:
        print(f"✗ {e}")
        return 1
    except PermissionError as e:
        print(f"✗ {e.filename} can't be written: is it open in another program? Close it and try again. Nothing else was changed.")
        return 1
    except OSError as e:
        print(f"✗ {e.filename or 'A file'}: {e.strerror or e}. Fix that and try again")
        return 1
    print(f"✗ Unknown command '{cmd}'. Run: cvb.py help")
    return 2
