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
- A list with more than 4 choices (typical tasks, tools) goes in chat, not in the question box: "tell me which of these you did".
- After each group, log the answers in `sources/answers.md` (dated) and save progress (`CVB onboard … --note`; after
  setup is finished the note goes to `notes.md` and the profile stays finished).
- Log a skipped question as `- [skipped] <question>` and a no as `- [no] <question>`. These lines are never read as
  evidence, and they show what was already asked.
- An open "give an example" question counts as two. Fold a one-question follow-up into the next message instead of sending it alone.

## The budget
A first CV takes about five messages and at most 20 answers (`onboarding.md` has the order). A change takes none or one. Before you send a question, ask yourself:
would the answer change a line on the CV, and is it in their papers already? Put several small ones in one message.
- Conflicts and missing must-haves first, then the story, then the top questions of the gap review.
- **Conflicts:** name both versions and where each comes from ("your CV says Mar 2021, LinkedIn says Apr 2021"). Recommend the more official or more recent
  one and say why; with nothing to go on, recommend neither.
- **Confidential things** they mention without a name ("the vendor can't be named"): ask for the name together with the other questions, and explain that it stays in their
  private profile so the build can block it. If they'd rather not say, record that in `decisions` and never name it.

## Discovery bank (pick the ones that fit the role; never all)
Turn a duty into a result by asking what changed and by how much. Offer **ranges** to choose from, because people
rarely know exact figures, and always include "Not measured / skip".
- **Scale:** "Roughly how many (clients / customers / patients / students / reports / campaigns) per month?" · under 10 · 10–50 · 50+ · Skip
- **Time saved:** "Did any change you made save time? About how much?" · under a quarter · about half · more · not measured
- **Money:** budgets handled, revenue influenced, costs cut (as a range, and only if they may share it)
- **People:** team size led, people trained or mentored, stakeholders served
- **Trust:** what they were left in charge of, keys, cash, a shift, a ward, new starters. The best question for jobs without figures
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
5. Skills: list the typical skills for their field in chat. They name only the ones they'd be happy to be tested on.
6. Certifications and languages.
Then run discovery questions for the 2–3 most recent roles.

## Career switchers
Ask which past tasks resemble the new role ("Did you analyse data, run budgets, train people, manage projects?").
Present them with the new field's wording **only where it's true**. Make the summary say the switch plainly
("Teacher moving into learning design…").

## Skills they don't have
When the person says they lack something an ad asks for ("no IFRS", "I don't use Oracle"), log it: `CVB answer <p> <id> no` for a question of the gap
review, otherwise add it to `excluded_keywords:`. It is then never suggested or printed again, for any ad. Only an explicit no counts: an
item they didn't tick in a multi-select isn't a no. Confirm those in one line ("So none of Excel, Jira? No · Some,
I'll say which") before excluding. Use the requirement's own name, exactly as in the research file. A link or section
they chose to leave off (e.g. LinkedIn) also goes in `excluded_keywords:`, so the gap review stops suggesting it.

## Never
- Never ask what the materials already answer.
- Never ask leading questions that invite inflation ("You probably led the team, right?").
- Never turn "Skip" into a guess.
- Never stop while a must-have is missing (`standards.md`), and never drag on once they're all there and the person wants to finish.
