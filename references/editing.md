# Changing a CV that exists: the short path

"Shorten the summary", "add this project", "I got promoted in March", "remove the second job", "make it less formal". Change **only** what they mean, and prove
it. No research, no story questions about old jobs, no gap review and no long report, unless the change calls for it.

1. **Find the lines.** "the summary" → `summary.text`; "my current job's second bullet" → `experience[0].bullets[1]`; "add a project" → a new item in `projects`.
   If it could be two things, ask one question with both as options.
2. **New facts first** in `sources/answers.md` (dated), then in `cv.yaml` with a `src`. A new job or project gets its story first, in one message (`context.md`).
3. **Leave every other word as it was.** "Shorten" keeps the facts and figures unless they say which to drop.
4. **Judge only what changed:** `CVB review <person>`, then **build** and look at the pages.
5. **Prove it:** `CVB diff <person>` lists what changed. Undo anything outside the request. Show the old and new text side by side, and say in one line what you did.
   The report for a small change is that message; save the file only for a new job, a new version or a new look.

- **Tone** ("less formal"): wording only; the same facts and figures.
- **"Never mention X again":** delete it and add X to `never_on_cv:`. For a skill they don't want, `excluded_keywords:`.
- **The look** ("make it green", "one page"): `customization.md`.
- **A tailored version:** edit `variants/<slug>.yaml` → `override`. Edit the main `cv.yaml` when the fact itself changed, and correct it in every version that has its own
  copy: the build refuses a version whose dates differ from the main CV.

## "I got promoted"
Ask in one message: the new title, since which month, what they do now that they didn't before, and what they're proud of from the old role.
Add the new title at the top of `experience[i].roles`, and end the old one. Give every existing bullet there `role: <the old title>` unless they say it belongs to the
new one; its judgment carries over. The two jobs themselves need a new judgment, because their dates changed.

## Going back to an earlier CV
Every build keeps its content next to the PDF (`output/<name>_v3.cv.yaml`; in single-file mode in `output/versions/`). `CVB diff` shows what changed since.
Ask which one (the date and what was different), save the current one as `.backup/cv-<today>.yaml`, copy the old file over `cv.yaml`, and build. Its lines still have
their judgments unless `review --tidy` removed them.
