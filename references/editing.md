# Plain-language edits

People say things like "shorten the summary", "add this project", "I got promoted in March", "remove the
second job", "make it sound less formal". Change **only** the part they mean, and prove it.

1. **Map the request to YAML paths.**
   - "the summary" → `summary.text`
   - "my current job's second bullet" → `experience[0].bullets[1]`
   - "add a project" → a new item in `projects`
   - "promoted" → a new entry at the top of `experience[i].roles`, plus a `note` if they want one. Give every existing bullet there
     `role: <the old title>`, unless they say it belongs to the new one; ask what they do in the new role
   If it's ambiguous (which bullet? which job?), ask one question with the candidates as options.
2. **New facts first.** Anything new (the project, the promotion date, a number) goes in `sources/answers.md` with
   today's date. Then it goes in `cv.yaml` with a `src`. Numbers go in the `numbers:` registry.
   A new job or project gets its context first (`CVB context <person>`, `references/context.md`).
3. **Edit only those paths.** Keep the wording of everything else exactly as it was. "Shorten" keeps the same facts and
   numbers, unless the person says to drop some.
4. **Build**, then run `CVB diff <person>`. It lists the YAML paths that changed since the last build.
   - If anything outside the request changed, undo it.
   - Show the person the old and new text side by side for the changed part.
5. **Tone changes** ("less formal", "more energetic") rewrite wording only. The diff must show the same numbers, and the
   `numbers:` registry must be unchanged.
6. **Removals** ("never mention X again"): delete it, and add X to `never_on_cv:` so it can't come back.
   For a skill they don't want, use `excluded_keywords:` instead.
7. **The look** ("make it green", "one page"): see `customization.md`. That's a style change, not a content change.

For a version (variant), edit `variants/<slug>.yaml` → `override` instead of the master `cv.yaml`. Edit the master
only when the fact itself changed for everyone.
