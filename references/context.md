# The story behind the work

A recruiter reads "Cut nightly settlement job from 3 hours to 40 minutes" and thinks: good number, but what is that job, who needed it, and so what?
So before writing any bullet, find out for each role:

1. **What was the work?** The main piece of it, in plain words; for many jobs, what a normal day looked like and what they were trusted with.
2. **Who relied on it?** A team, clients, customers, patients, guests.
3. **What changed for them** because of this person's work?
4. **What was their own part,** and who else worked on it? Without this, a team's result gets printed as one person's.

## Ask once, the latest jobs in one message
1. Run `CVB context <person>`. It shows what is answered, which roles are new, and what was skipped. Ask only about the new ones.
2. Read their material first. If it already answers a part, write that in and ask only for the rest.
3. **One message for the latest three jobs together**, newest first, with a last line for all the older ones. Open text, because options would put words in
   their mouth. Fit the words to the job:

   > Short notes are fine, and "skip" is fine. Please leave out client names.
   >
   > **Larkmoor Logistics (2023 to now).** You wrote "Cut nightly delivery job from 3 hours to 40 minutes". What does that job do, who uses the result, and
   > what could they do once it ran faster? Was that you alone?
   >
   > **Fennimore, Junior Analyst (2020 to 2023).** What was your main work there, who used it, and what got better because of it?
   >
   > **Fennimore, shop assistant.** What did a normal day look like, and what were you trusted with?
   >
   > **Anything before that** you're proud of?

   For a cleaner, a carer or a driver, "the system, product or report" makes no sense: ask about the day, the people and the trust.
4. Ask about **every title** at an employer, not only the newest one. For a few months of work, or more than 10 years ago, one line is enough.
5. If they say "just build it", stop asking: mark the rest `[skipped]`. A role skipped whole is one line under its `##`: `- [skipped]`.

## Save the answers
In `~/cv-data/<person>/context.md`, in their words. It's a source like any other: list it in `cv.yaml` as `ctx: context.md` and cite `ctx` in `src`.
```
## Larkmoor Logistics Ltd
### Nightly delivery job
- What it was: a nightly job that loads the day's deliveries into the data warehouse
- Who relied on it: transport planners, who plan the routes from 6 am
- What changed: they no longer plan on yesterday's numbers
- Your part: rewrote the SQL alone; the warehouse team set up the server

### Dashboards
- What it was: 12 Power BI dashboards
- Who relied on it: about 60 people in the depots
- What changed: [skipped]
```
Use the employer's name from `cv.yaml` in the `##` line, so the tool can match it. Never write an answer they didn't give, not even a likely one.
Confidential names go in `confidential:` (`data-model.md`), and here in general words ("a national retailer").

## Write the bullet: context → action → result
Start with the verb, as always, and let the sentence say what the thing is and who it served.

| Before | After | What was added, from their answers |
|---|---|---|
| Cut nightly settlement job from 3 hours to 40 minutes. | Rebuilt the nightly job that settles card payments with partner banks, cutting its runtime from 3 hours to 40 minutes so finance had balances ready before the morning close. | what it does, who needed it, why speed mattered |
| Automated weekly KPI pack. | Automated the weekly report on late and failed deliveries for the operations directors, turning a day of manual work into about 1 hour of checking. | what's in it, who reads it, the saving |
| Responsible for Power BI dashboards (12+). | Run 12 Power BI dashboards that about 60 people in the depots use. | who uses them. What changed was skipped, so nothing is claimed. "Responsible for" doesn't say who built them: ask, or write "run", not "built" |

- **One to two lines.** If it doesn't fit, cut the method before the context, and leave out lists that the skills section already has.
- **Outsider test.** Would someone from another industry know what the thing is and why anyone cared? Swap internal names and jargon for plain words, but keep
  the tools and terms the job ads ask for.
- **Not every bullet needs all three parts.** One strong reason per bullet, and no "so that…" on every line.

## When an answer is missing
Keep the bullet factual and stop there. Don't add "improving efficiency", "enabling better decisions" or "driving growth": that is inventing the result.
List it in the report under "Context still missing", as a question they can answer later. `CVB context` prints the list.
