# How to ask

People answer quickly when each question is small, concrete and has a sensible default.

## Format
- Use **AskUserQuestion** when it's available: at most 4 questions per call, 2–4 options each.
  The tool adds "Other" itself.
- Put the recommended option **first**, labelled "(Recommended)". Base it on their materials ("Your LinkedIn says…").
- Always include a **Skip** option ("Skip — leave it out") for anything that isn't essential.
- Each question must stand on its own. Name the job, date or source it's about, because the person may see only the question box.
- Without AskUserQuestion, write the same thing in chat as a short numbered list with lettered options.
  Mark the recommended one, and tell them they can answer like "1a 2c 3 skip".
- After each group, log the answers in `sources/answers.md` (dated) and save progress (`CVB onboard … --note`; after
  setup is finished the note goes to `notes.md` and the profile stays finished).
- Log a skipped question as `- [skipped] <question>` and a no as `- [no] <question>`. These lines are never read as
  evidence, and they show what was already asked.
- Keep rounds light: a multi-select or an open "give an example" question counts as two. Aim for about 6 answers per
  round, and fold a one-question follow-up into the next round instead of sending it alone.

## Order of questions
1. **Conflicts** between sources (if nothing says which is more official, recommend the more recently edited
   document and say that's the reason; if that's unknown too, give no recommendation and say why), e.g. "Your CV says you joined Acme in **Mar 2021**, LinkedIn says **Apr 2021**.
   Which is right?" Options: **Mar 2021** · **Apr 2021** · Skip (leave the month out). Recommend the more official
   source (an offer letter, or LinkedIn edited recently), and say why.
2. **Missing essentials:** title, employer, start and end dates for each role; degree and years; city; email or phone.
3. **The story behind the work:** what it was, who relied on it, what changed. One message per role, open text: `references/context.md`.
4. **Achievements and numbers:** discovery questions (below). They turn duties into results.
5. **Preferences:** anything to keep off the CV (confidential clients, an employer, a gap reason), skills they don't
   want to be tested on, a summary they wrote themselves. If they mention something confidential without naming it
   ("the vendor can't be named"), ask for the name in the same round as other questions, not alone. Explain that
   it's stored only in their private profile so the build can block it, and that it's never printed. If they skip,
   record it in `decisions` and simply never name it.

## Discovery bank (pick the ones that fit the role; never all)
Turn a duty into a result by asking what changed and by how much. Offer **ranges** to choose from, because people
rarely know exact figures, and always include "Not measured / skip".
- **Scale:** "Roughly how many (clients / customers / patients / students / reports / campaigns) per month?" · 1–5 · 5–20 · 20–50 · 50+ · Skip
- **Time saved:** "Did any change you made save time? About how much?" · under 20% · 20–40% · 40%+ · not measured
- **Money:** budgets handled, revenue influenced, costs cut (as a range, and only if they may share it)
- **People:** team size led, people trained or mentored, stakeholders served
- **Quality:** errors reduced, satisfaction scores, audit results, awards, promotions and when
- **Firsts:** "Was anything you built or did the first of its kind there, or adopted by others?"

Record the chosen range exactly ("Team size: 2–3 people"). Write it in the CV as a floor with "+" or as a range,
and never round up.

## Interview without materials (no CV, no LinkedIn)
This is a normal way to start, not a fallback. Start with the target role, then let each answer lead to the next question. After each
round, `CVB status <p>` says what's still needed. Build the profile in groups of at most 4:
1. Contact: city and country · email · phone · LinkedIn (each skippable except one way to contact them).
2. Current or most recent role: title · employer · start month/year · end (or "still there"). Dates are a must: if they don't
   remember, help them estimate and confirm (`standards.md`).
3. Earlier roles, one group each, newest first. Stop when they say "that's all", or after about 15 years.
   Fresh graduates: internships, part-time jobs, volunteering, student projects.
4. Education: degree · university or college · years · grade (optional) · notable projects (fresh graduates). Don't ask about school results
   (`writing-rules.md` → School results).
5. Skills: offer the typical skills for their field as multiple-select. They pick only the ones they'd be happy to be
   tested on.
6. Certifications and languages.
Then run discovery questions for the 2–3 most recent roles.

## Career switchers
Ask which past tasks resemble the new role ("Did you analyse data, run budgets, train people, manage projects?").
Present them with the new field's wording **only where it's true**. Make the summary say the switch plainly
("Teacher moving into learning design…").

## Skills they don't have
When the person says they lack something an ad asks for ("no IFRS", "I don't use Oracle"), add it to
`excluded_keywords:`. `match` then shows it as excluded and never suggests it again. Only an explicit no counts: an
item they didn't tick in a multi-select isn't a no. Confirm those in one line ("So none of Excel, Jira? No · Some,
I'll say which") before excluding. Use the requirement's own name, exactly as in the research file. A link or section
they chose to leave off (e.g. LinkedIn) also goes in `excluded_keywords:`, so the gap review stops suggesting it.

## Never
- Never ask what the materials already answer.
- Never ask leading questions that invite inflation ("You probably led the team, right?").
- Never turn "Skip" into a guess.
- Never stop while a must-have is missing (`standards.md`), and never drag on once they're all there and the person wants to finish.
