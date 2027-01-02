# Fixed regression cases

Run `python -m evaluation.evaluator` offline. The script prints expected and observed tuples. It fails if any expected tuple is missing, an unexpected aggregate appears or the evaluator withholds approval.

| Input | Question | Expected result |
|---|---|---|
| sales_data.csv | Which product brings maximum revenue and what is the leading region? | Laptop Pro 3,330,000 and West 2,817,500 |
| sales_data.csv | Find revenue outliers | 3 rows |
| employee_data.csv | Which department leads total salary? | Engineering 610,000 |

The sales first and third quartiles are 139,125 and 336,000. The upper fence is 336,000 + 1.5 × (336,000 − 139,125) = 631,312.50. The outliers are 675,000, 810,000 and 990,000.

These fixtures exercise the bundled examples. They cannot estimate accuracy on arbitrary datasets or linguistic intent. In each run, calculation accuracy is verified claims divided by checked claims. Coverage is checked claims divided by all proposed claims. A zero denominator yields null. Approval requires at least one claim and all claims verified.
