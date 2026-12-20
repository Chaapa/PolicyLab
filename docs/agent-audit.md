# Who benefits in the Colorado experiment?

This saved profit-sharing experiment uses the 0.10 settings with personal checks off. For 0.11, see the [individual agent rules and validation](probabilistic-agents.md) and the [interactive agent example](../runs/colorado/agents.html).

Open the [saved comparison](../runs/colorado/benefits.html) to follow the same households under two sets of rules. The unit on this screen is a household. **Groups** uses residents, so its counts differ. The wider [Colorado model](state-model.md) explains the survey inputs, reference rules and market mechanisms.

## A worked example

Starting in April 2026, the [proposal](../bills/profit-sharing.json) allocates 20% of positive after-tax company profit to filled jobs. Both paths use adaptive decisions, ownership weighted by starting cash and a 50% target payout to owners. The common population contains 10,000 synthetic households with 23,608 residents. Both start with seed 42. A gain means a larger sum of monthly budget margins after essential costs, including the cost of missed purchases. A gaining household can still be in deficit.

| Initial role | Homes | More left | Less left | Unchanged | Mean change per home, April–December |
|---|---:|---:|---:|---:|---:|
| Worker only | 5,456 | 5,318 | 31 | 107 | +$718.92 |
| Worker and owner | 499 | 231 | 268 | 0 | −$2,190.26 |
| Owner only | 228 | 16 | 160 | 52 | −$2,885.73 |
| Neither role | 3,817 | 335 | 377 | 3,105 | +$0.10 |
| All | 10,000 | 5,900 | 836 | 3,264 | +$217.19 |

The [group records](../runs/sharing/beneficiaries.json) use a fixed membership in each dimension. A worker is a participant in the local labor market, including job seekers. An owner has a stake in a modeled firm or rental portfolio. Home ownership alone does not count. A family can have both roles. Never add the totals across different dimensions.

Select **Worker and owner**, open **Example household #26** and choose April. The household owns 70% of company #64. In both paths its gross pay was $6,888.00. The employee payment rose from zero to $165.92 and the owner payment fell from $2,680.77 to $2,144.62. Its margin fell by $370.23 that month. See the [underlying journal](../runs/sharing/examples.json). The example is the first household by ID in that role.

Across [ten matched runs](../runs/sharing/seeds.csv), the average change per home was +$223.40. Individual sample means ranged from +$208.44 to +$236.12. December employment changed by −35 to +2 jobs. Changing the seed measures sampling variability within this specification. Changing ownership, payouts or market behavior constitutes a different experiment.

## Comparing living standards

Use **Measure → Shares and living standards** to rank groups. Each selection has its own unit. The table for the selected group gives the two levels and their difference, even when the change is small. A dash means a missing price or a zero denominator. Percentage changes in these shares are expressed in percentage points.

| Measure | Reading the result |
|---|---|
| Income share | Group take-home resources divided by total take-home resources, including owner payments. |
| Share of positive net funds | End-of-period cash plus escrow less debts, clipped at zero for each household before summing. The household budget shows debt separately. Home values and business stakes are excluded. |
| Tax burden | Household income tax, modeled sales tax and employee premiums divided by gross cash receipts, including transfers, distributions and profit sharing. Corporate taxes are recorded separately. |
| Transfers per resident | Average direct public payments per resident per month. |
| Purchasing power | Each month's disposable resources per resident at January prices, averaged over the selected months. Both paths use the same price anchor and the [district-weighted retail index](../policylab/state/indicators.py). If any district lacks an observed price for a required month, the period result is unavailable. This basket cannot measure all living costs. |
| Moved up or down | Fraction of households in a higher or lower fifth of the net funds distribution at period end than at the start of January. Equal balances share their average rank. Debts can give a negative balance. This is short-term relative movement. It cannot measure lifetime mobility. |
| No shortfalls | Fraction with no arrears or unmet purchases in any selected month. A household may draw on savings to avoid a shortfall. |
| Political influence | Under **Work & ownership**, an active vote experiment shows that role's assumed share of political weight and contribution to the vote shift. The shift always uses the entire proposal period. |

For example, the worker-only group has $3,845.35 per person per month at January basket prices under current rules and $3,874.57 under the proposal. The worker-and-owner group moves from $6,458.26 to $6,376.21. The latter group still has greater purchasing power in both paths.

## Agent decisions

| Agent | State carried forward | Decision and limitation |
|---|---|---|
| Household | Cash, deposits, arrears, employer, leave, lease and recent job and budget history | One focal worker can compete for jobs. Other earnings are external. The household shares a budget. |
| Company | Capital, hiring feedback, price, wage bid and closure status | Ranks applicants and serves buyers up to capacity. Exhausted capital closes the firm. No bank or recovery model. |
| Rental operator | Units, occupancy, rent proceeds, deposit escrow and arrears | Screens applicants, then allocates scarce vacancies. No eviction, mortgage finance or property appreciation. |
| Public accounts | Taxes, transfers, firm credits and a separate leave fund | Record the modeled flows. Funding shortfalls do not automatically change taxes or spending. |
| Political institutions | Draft, procedure and vote assumptions | A vote can block the proposal. Changing the simulation does not alter any real institution. |

[Decision memory](../policylab/state/behavior.py) uses completed months only. With adaptive behavior, sum consecutive months of unemployment and consecutive months of missed bills or purchases, capped at six. Each step reduces the initial minimum acceptable wage by 3%. The preference for staying with an employer equals 55 cents per hour plus a stable draw of 0–100 cents and 12 cents per completed month in the job, up to six months. In the default shopping rule, each consecutive shortfall reduces the weight of travel by 25 percentage points, up to 75. These coefficients are assumptions. Fixed behavior keeps the initial wage threshold and a $1.45 hourly continuity bonus.

## Ownership and payments

1. The [register](../policylab/state/ownership.py) assigns each initial company to two different households in a 70/30 split. Each rental portfolio belongs to one household. Choose equal draws, draws weighted by whole dollars of initial cash plus one, or draws limited to the highest tenth by cash. Both paths keep the same owners. New firms are funded and held externally.
2. The [settlement engine](../policylab/state/engine.py) processes wages, transfers, taxes, housing, bills and purchases. The company pays corporate tax before splitting positive monthly profit equally across filled jobs at the proposed rate. No filled jobs means no employee payout. Remaining fractions of a cent stay with the firm.
3. The owner payout rate applies to positive remaining monthly earnings. Company capital must retain at least one cent after a payout. Rental payouts cannot exceed the available operating balance. Deposits are held separately. Losses reduce attributed results. A negative result creates no cash call on a household.
4. Employees and owners receive the cash at month end and can spend it from the next month. These payments have no additional personal tax in this scenario. Only cash distributed to a household enters its budget. Company results, rental results, retained profits and operating capital describe overlapping claims. Adding them to income would double count funds.
5. The ledger reconciles households, companies, rental operators, escrow, the treasury, the leave fund and external flows each month. Each household's change in cash plus escrow less debt must equal its margin plus the cost of unmet purchases. A failure stops the simulation. Balanced books demonstrate internal consistency only.

The reference model uses fixed preferences, equal ownership draws and zero owner payouts. See [the controls and accounting tests](../tests/test_benefits.py). The ownership assumptions do not establish the identity, wealth or political preferences of any real person.

## Political response

In **Power → Vote & odds**, preview a checked proposal first. The optional influence setting starts at zero. Households with a positive margin change count as supporters, those with a negative change as opponents, and ties as neutral. The simulator uses the whole implementation period, regardless of the interval displayed in the chart. Changing terms or settings disables the response until they match a completed preview.

Each role receives a weight from zero to five per household. Divide the weighted difference between supporters and opponents by the weighted household count, including neutral households. Multiply by a maximum of zero to ten percentage points. All weights at zero give zero influence. With the example above, equal weights and a ten-point maximum give a +5.064 point shift in modeled support. The effect on passage depends on procedure, vote thresholds and shocks. The [5,000 trials](../web/session.js) compare the same draws with and without this effect. Manual votes and the historical bill replay ignore it.

## Annual continuation

[Long run](../policylab/state/horizon.py) carries both agent populations forward through December of each year. Tax and leave counters restart in January. Existing contracts keep their renewal dates. The original entry shock happens once. Formula months repeat each year. New draws use the calendar year. Both paths must settle before the next year becomes visible. The 2026 journal stays unchanged.

Each annual row counts the change in each household's January–December margin. The cumulative count compares each household's summed margins once. In the [five-year example](../runs/sharing/horizon.json), 7,530 homes have more left through December 2030, 2,466 have less and 4 tie. The mean cumulative change is +$1,275.82. The app allows up to 50 years. Population, ages and ownership stay fixed. No births, migration, inheritance, trend inflation or scheduled changes to reference law enter the path. Long horizons serve as stress tests.

## Rental history

[The check](../policylab/state/history.py) uses independent annual Colorado housing files from the Census Bureau's [2022](https://www.census.gov/programs-surveys/acs/microdata/access.2022.html), [2023](https://www.census.gov/programs-surveys/acs/microdata/access.2023.html) and [2024](https://www.census.gov/programs-surveys/acs/microdata/access.2024.html) ACS public microdata. It selects occupied housing units paying positive cash rent and applies the housing adjustment factor and household weights. Each starting year supplies the rent and income inputs for ten draws of 3,500 renting households. The housing market runs for twelve months with fixed starting income. The simulated change is anchored to the starting survey mean. Households in temporary accommodation have no ending contract rent. Their share is reported separately.

| Starting survey → comparison survey | Simulated rent | Observed mean | Signed error | Error at unchanged rent |
|---|---:|---:|---:|---:|
| 2022 → 2023 | $1,577.45 | $1,679.32 | −$101.87 | −$115.10 |
| 2023 → 2024 | $1,695.26 | $1,746.03 | −$50.77 | −$66.71 |

The mean absolute error was $76.32 a month, against $90.90 for carrying forward the earlier mean. Both observed means exceeded the simulated range across seeds. The surveys sample different households over a year. Ending contracts, changes in composition and temporary housing can distort this comparison. Two observations cannot establish a causal effect, validate other markets or determine the accuracy of future scenarios. The [saved check](../data/regions/US/CO/population/history/rent-check.json) gives the underlying figures, source URLs and file hashes.

## Reproduction

Run `py -3.12 reproduce.py --state` from the extracted Windows folder. The [reference manifest](../runs/colorado/manifest.json) and [sharing manifest](../runs/sharing/manifest.json) identify the rules and inputs. Money in the engine, journals, group records and annual JSON is in US cents. Browser CSV money fields ending in `_USD` and the repeated-run `avg_usd` use dollars. Means and medians may contain fractional cents. See [the continuity tests](../tests/test_horizon.py) for the year boundary, unchanged controls, failed years and stale comparisons.
