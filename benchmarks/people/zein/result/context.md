# Context: the story behind each role

What the work was, who relied on it and what changed for them, in the person's own words. Asked once per role
(references/context.md), then reused. cv.yaml cites this file as `ctx`. A question they skipped is written as [skipped].

## Larkmoor Logistics Ltd
### Nightly delivery job
- What it was: a nightly SQL job that loads the day's deliveries from 5 depots into the data warehouse for the morning dashboards
- Who relied on it: transport planners and depot managers, who plan the day's routes from 6 am
- What changed: it went from 3 hours to 40 minutes, so it is ready before the shift starts and they no longer plan on yesterday's numbers

### Weekly KPI pack
- What it was: a weekly report on late and failed deliveries
- Who relied on it: the operations directors
- What changed: it took a day by hand in Excel; automated with Python and Power BI, it now takes about 1 hour to check

### Dashboards
- What it was: 12 Power BI dashboards built with DAX and Power Query
- Who relied on it: about 60 people, such as depot managers who each see only their own depot
- What changed: [skipped]

### Data checks
- What it was: 8 automatic data quality checks that flag missing or duplicate deliveries
- Who relied on it: everyone who reads the reports
- What changed: problems are caught before the reports go out

## Fennimore Home Stores
### Sales reports
- What it was: weekly sales reports by store in Excel, with pivot tables, lookups and VBA macros
- Who relied on it: 24 store managers
- What changed: [skipped]

### Move to Power BI
- What it was: 6 of the Excel reports rebuilt in Power BI
- Who relied on it: the store managers, who Zein showed how to use them
- What changed: [skipped]

### Customer data
- What it was: cleaning the customer mailing list, about 18,000 duplicate records removed
- Who relied on it: [skipped]
- What changed: saved on postage, amount not known
