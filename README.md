# Credit Card Risk Analytics

[![Tests](https://github.com/ReshmaAnila/credit-card-risk-analytics/actions/workflows/tests.yml/badge.svg)](https://github.com/ReshmaAnila/credit-card-risk-analytics/actions/workflows/tests.yml)

An analysis of 30,000 credit card clients, looking at who defaults and how early you can see it coming. It uses SQL (DuckDB) for the main figures and scikit-learn for a simple risk model.

A bank can't call everyone, so it helps to know who to contact first. The model is a plain logistic regression because a bank would need to explain its decisions, and it leaves out sex, age, education and marital status.

## What the data shows

1. The second missed month is the tipping point. 33.9% of clients one month late defaulted the next month, rising to 69.1% at two months.
2. Nearly half of defaults come from clients who aren't late. They look safe (13.8% default), but they are 77% of the portfolio and account for 48.3% of all defaults.
3. Past behaviour exposes some of them. Among clients who weren't late in September, those late at least twice since April defaulted at 34.1%, against 11.7% for those never late.
4. Reviewing the riskiest 20% would catch about half of defaults. The model's top two risk groups contained 49.4% of defaults among clients it had not seen.

![Bar chart: next-month default rate is 13.8% for clients not late, 33.9% at one month, 69.1% at two months and 71.9% at three or more](charts/lateness.png)

![Bar chart: predicted and actual default rates are close in all ten risk groups, falling from about 70% to about 6%](charts/risk_groups.png)

## What a bank could do with this

- Contact clients at one month late, before the jump in risk at two months.
- Add a history flag for clients who are up to date now but have been late twice or more in the last five months.
- Use the risk groups to decide who to contact first, not to decline people automatically.

## The model

| Measure | Result |
|---|---:|
| AUC on unseen clients | 0.770 |
| Gini | 0.539 |
| KS | 0.410 |
| AUC using only "late in September" | 0.693 |

- Logistic regression, because a bank must be able to explain its decisions.
- Sex, age, education and marital status are left out on purpose. I then checked the results by sex: women were predicted 21.6% and defaulted at 21.0%, and men were predicted 22.5% and defaulted at 23.9%. The model slightly underestimates risk for men.

## Choosing who to contact

A risk score only helps if someone decides where to draw the line. The [Excel workbook](excel/credit_risk_workbook.xlsx) does that. You enter what a contact costs, how often it prevents a default and how much would be lost, and it works out the risk level above which contacting someone pays for itself.

With the example costs, that level is 26.5%. It means contacting about a quarter of clients and reaching 57% of the defaults. The costs are made up, so the method matters more than the number.

![Contact planner sheet: with the example costs, net saving is highest when the riskiest 25% of clients are contacted](charts/contact_planner.png)

The workbook also has a summary, a client lookup and a sheet that checks 17 Excel figures against the SQL results.

## Problems in the data

- Lateness is coded differently in September. "One month late" appears 34 times from April to August, then 3,688 times in September ([query](sql/00_status_codes.sql)). I left September out of the month-to-month movement rates, because the change would look like a sudden rise in lateness.
- A second public copy of this data is corrupted. Every "-1" had been removed as text, so a balance of -109 became 9, and the labels for sex were swapped. Two copies were compared field by field before choosing one.
- 590 clients have a negative balance in September because the bank owes them money. I count these as zero exposure.
- Repayment codes 0 and -2 are not explained by the source. I treat them only as "not late".

## Run it yourself

```bash
pip install -r requirements.txt
python src/run.py     # run the queries and the model
python src/charts.py  # draw the charts
python src/export_excel.py  # build the Excel workbook
```

To run the tests: `pip install pytest`, then `pytest`.

## Limitations

- The data is from Taiwan in 2005, so the rates do not apply to UK banks today. The method does.
- The September coding problem also affects the "one month late" group in finding 1.
- The outcome is default in the next month only. Banks usually look 12 months ahead.
- There is no data on losses after default, so I don't estimate expected loss.
- The model is tested on different clients from the same period, not on a later period.

## Data source

Yeh, I. (2009). *Default of Credit Card Clients* [Dataset]. UCI Machine Learning Repository. https://doi.org/10.24432/C55S3H. Licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Column names and category labels follow the version in the [BAdatasets](https://github.com/jmsallan/BAdatasets) R package.
