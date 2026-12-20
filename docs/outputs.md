# Synthetic demo data and replay

Monetary columns in Parquet are integer USD cents unless marked otherwise. Rates ending in `_bp` are basis points. `_pct` represents percent, `_pp` percentage points. Dates are ISO strings. Each family has unit weight. The simulated price level is constant.

| Generated file in runs/demo | Grain and use |
|---|---|
| manifest.json | Parameters, starting firms, SHA-256 digests of local model inputs and code, versions, calibration status |
| performance.json | Wall time within run(), including reports, and peak process resident set in MiB. Imports and tests are outside the timer |
| households.parquet, persons.parquet | Starting households and members. Cash at split and liquidity strata come from the common January 2019 close |
| population_quality.json | Coverage, missing fields, donor counts, zero reserves and total weight |
| before_cap.*, before_repeal.* | Household balances in Parquet and lender state in JSON immediately before the named event |
| events.parquet | One row per household and physical month of each distinct branch. Includes the original state, posting amounts, shocks, menu outcomes and final state |
| traces.parquet | Small logical panels for selected examples. A household may appear in several example categories |
| contracts.parquet | Originations keyed by scenario, household and vintage. Payments attach to the earlier vintage. Open contracts have no closing date |
| periods.parquet, firms.parquet | Monthly aggregates and outlet-level menus, predicted values, available capital and operating results |
| annual.parquet | Household calendar years, after-tax income including transfers, repeat loans, arrears and year-end stocks. Equivalized income divides by the square root of household size and rounds to the nearest cent |
| balances.parquet | Maximum absolute error by stock and sector reconciliation, minimum cash, minimum unused principal facility |
| outcomes.parquet, groups.parquet, metrics.json | Paired post-split levels, directions and differences. The app recomputes these for its selected dates |
| manual.parquet, manual_balances.parquet | Three households, six months, two regimes, two penalty amounts. Each case uses the ordinary settlement engine |
| report.html | Standalone comparison and illustrative journal, including local styles and vector figures |

## Read a complete branch

The physical ledger stores shared history once. Always include the common prefix. The repeal path additionally inherits the response path up to the repeal date. The reader handles both steps.

```python
from pathlib import Path
import pandas as pd
from policylab.experiments import read_events
from policylab.metrics import outcomes, compare
from policylab.rules import Scenario

root = Path("runs/demo")
for branch in (Scenario.BASE, Scenario.RESPONSE):
    case = read_events(root, branch, household_id=405, first="2019-10", last="2019-10")
    print(case[["gap", "loan", "charge", "unpaid"]])

a, b = [outcomes(read_events(root, s, first="2019-02"))
        for s in (Scenario.BASE, Scenario.RESPONSE)]
print(compare(a, b)["any_unpaid"])
checks = pd.read_parquet(root / "balances.parquet")
assert checks.filter(like="_error").to_numpy().max() == 0
```

## Event fields

- A trailing 0 identifies an opening stock. `issued` is the vintage of the open contract as YYYYMM, or zero. `due_date` is the scheduled date for a loan **if newly issued** in that row. The contracts table is authoritative for old obligations.
- `product_code` is 0 for no origination, 1 for Bridge and 2 for Flex. `lender` identifies the owner of the closing loan. `lender0` receives repayments. A household may pay one and borrow from another on the same day.
- `offer_i`, `price_i`, `score_i` and `reason_i` refer to outlet i. A score of −1 means an unavailable option. Reason codes and labels live in [economy.py](../policylab/economy.py). A rationed offer retains its quoted terms.
- `gap` follows the gift and old debt service. `unpaid` is the remaining bill stock. `penalty` is a new assessment. `late_due` is its outstanding stock. `overdue` measures old loan obligations still due after today's service.
- `cash`, `principal`, `fee_due`, `late_due` and `unpaid` are end-of-month stocks. Adding them across months double counts persistent balances. Aggregate flows instead, or count household-months with a positive stock.
- `profit` is the cash operating result. `treasury` accumulates these results and can be negative. `capital` is the principal limit. Forecasts are distinct from cash fees received.
- Each physical month maps into one or more of the 96 scenario-months in the default tables. Reconciliation is executed once per distinct physical month. Only performance statistics are expected to vary across exact replays in the same software environment.
