# PolicyLab • Colorado 2026

Version 0.21.1 runs a [society model with annual decisions and monthly industry](society-ru.md) on top of the selected December 2026 closing balances. [Corporate control](../policylab/society/ownership.py) links property registrations to households. [Annual checks](../policylab/society/audit.py) also cover roll calls and corruption accounts. [Annual schedules and benefit targeting](../policylab/society/law.py) use the local instrument catalog. [Rules and source mappings](../policylab/society/bills.py) are independent of the legacy monthly editor. [Initial conditions](../policylab/society/settings.py), [individual priorities](../policylab/society/choices.py), [annual labour supply](../policylab/society/economy.py), [monthly business and credit](../policylab/society/enterprises.py), [cash flows and external accounts](../policylab/society/accounts.py), [household dynamics](../policylab/society/families.py), [payroll and procurement agreements](../policylab/society/shadow.py), [investigations and public corruption](../policylab/society/integrity.py), [residential titles](../policylab/society/property.py), [party lists and individual votes](../policylab/society/assembly.py), [legislators' proposals](../policylab/society/agenda.py) and [elections](../policylab/society/politics.py) feed into the [three paths](../policylab/society/service.py). [Territory layouts](regions-ru.md) define district names, hiring adjustments and seat distribution. The original Long run page retains its fixed population, monthly industrial accounts and historical benchmarks.

Version 0.14 starts the live app with [household entrepreneurship, banking and monetary feedback](cycles-ru.md). The CLI setting --economy-model 2 selects this mode. [Founders](../policylab/state/ventures.py) invest household cash and own their firm. Existing firms keep the original ownership register. [Banks](../policylab/state/finance.py) create deposit liabilities with credit and cancel them on principal repayment. The ninth account records direct issue. The [offline report](../runs/colorado/cycles.html) also includes monthly five-year paths with and without outside capital for distressed banks.

Version 0.13 introduced [linked production, trade and finance](economy-ru.md). [Open the saved experiment](../runs/colorado/economy.html). The CLI enables this model with --economy-model 1. In [industry.py](../policylab/state/industry.py), lots and cash are distinct. A firm's opening inventory plus output equals deliveries, scrap and closing inventory. Inputs purchased in a month can support production in the next. Credit funds cash gaps up to a firm limit and the remaining pool. Investment raises future capacity. In mode 1, new firms arrive only through an entry policy. Parameters are synthetic assumptions.

Version 0.12 adds [prior training and sample-size tests](scale-ru.md). The [0.12 example](../runs/colorado/scale.html) uses 64 survey cells and five years of preparation. Weights apply to the annual estimates in **Scale & precision**. Other pages and the ledger report the simulated people, homes and transactions.

The live app starts with [probabilistic agents](probabilistic-agents.md) and adaptive household behavior. These add learning, referrals, task performance and limited career advancement to the markets described here. The CLI keeps the reference economy by default for comparisons with the original reports.

See the [atlas guide](atlas.md) for survey comparisons, residents, institutional decisions and text proposals.

The [agent and accounting audit](agent-audit.md) follows the decisions, employee payments, owner distributions and annual rollovers in the [saved profit-sharing comparison](../runs/colorado/benefits.html).

## What the simulator compares

A matched run follows two copies of one synthetic population through December 2026. Until the effective month the histories are shared. The engine copies cash, contracts, vacancies, debts, tax accounts, accumulated leave and firm capital. Both branches use the same event draws keyed by seed, entity, month and purpose. A changed allocation can alter the next month's choices. Outcomes can diverge even among households the bill does not target.

The reference run uses 10,000 households, seed 42, April implementation, job supply 100 and rental supply 105. Results represent these agents. Do not extrapolate their dollar totals to the state. The first three months let the markets adjust to their initial conditions. This experiment uses a single policy snapshot for the baseline throughout the year. It does not reconstruct the effective dates of every Colorado provision.

## Evidence and coverage

The [2026 release by Colorado's Office of Legislative Legal Services](https://content.leg.colorado.gov/agencies/office-legislative-legal-services/2026-crs-titles-download) links to the [all-titles HTML archive](https://olls.info/crs/crs2026-htm.zip). The original ZIP stays intact. The importer checks its SHA-256, CRC, presence of the index, Constitution and all 46 titles including 25.5 and 26.5. [Edition inventory](../data/regions/US/CO/laws/statutes.json) records per-document provenance.

Local search indexes the text of paragraphs and headings in the titles and Constitution. The parser recognized 35,497 distinct headings within the documents, including historical or repealed provisions. Longer texts span multiple reading blocks. Formatting, tables and editorial context may be incomplete. The heading count measures retrieval coverage. Ten mechanisms below affect transactions. Other text is available for reading. Consult the original source for context. Administrative rules, case law, city ordinances, federal taxes and transfers, litigation, enforcement variation and later amendments are outside this baseline.

The population uses [2024 Colorado ACS 1-year PUMS](https://www.census.gov/programs-surveys/acs/microdata/access.2024.html) and its [variable definitions](https://api.census.gov/data/2024/acs/acs1/pums/variables.html). The importer joins housing and person records, checks unique keys and membership, drops 1,388 vacancies and excludes 3,538 group-quarters records. It retains 25,377 occupied households and 59,289 members. Housing weights sum to 2,479,888. Income and housing costs use the survey adjustment factors. Dollar inputs remain survey-year proxies with no 2026 forecast.

[Sixty-four weighted cells](../data/regions/US/CO/population/cells.csv) summarize income tier, housing tenure, labor eligibility and children. Sparse combinations are pooled. The smallest cell has 22 contributing households. [The preparation record](../data/regions/US/CO/population/acs.json) identifies archive hashes and population statistics. Starting cash, income variation within cells, costs, preferences, employers, landlords, behavior and the three districts are synthetic. Survey household identifiers never enter an experiment. A working household has one focal adult drawn from the eligible pool of private for-profit employees and unemployed adults. All other earnings enter as external income.

## How to specify a bill

The browser accepts human-readable units. [JSON bills](../bills/worker-tenant.json) contain integer changes in the units below. Missing keys retain the baseline. The [registry](../policylab/state/policy.py) defines ranges and sources. Unsupported keys or values fail validation. A section lookup verifies the presence of a source phrase. Reading text cannot create a new rule automatically.

| Field | Default in JSON | Mechanism in this experiment |
|---|---:|---|
| `sharing` | 0 | Hypothetical employee share of positive monthly profit after corporate tax in basis points. Divide equally across filled jobs and leave residual cents at the firm. |
| `wage` | 1516 | Cents per hour for adult non-tipped jobs. [Constitution, Art. XVIII §15](https://olls.info/crs/crs2026-title-00.htm) and [CDLE's 2026 notice](https://cdle.colorado.gov/sites/cdle/files/2026_comps_order_poster_russian_accessible.pdf) supply the reference. |
| `sick` | 48 | Hours per year, earned at one per 30 worked. Starts fresh with a new employer. No carryover or public health supplement. [§8-13.3-403](https://olls.info/crs/crs2026-title-08.htm) |
| `premium` | 88 | Total family leave premium in basis points. Employee pays half. Employer contributes the other half for at least ten reference positions. No benefits simulated. [§8-13.3-507](https://olls.info/crs/crs2026-title-08.htm) |
| `income` | 440 | Basis points on positive monthly gross income above an assumed $1,300 per adult. [§39-22-104](https://olls.info/crs/crs2026-title-39.htm) supplies the general rate. |
| `business` | 440 | Basis points on positive cumulative modeled C corporation profit. Monthly true-up. A rate change starts a separate tax period. [§39-22-301](https://olls.info/crs/crs2026-title-39.htm) |
| `sales` | 290 | Basis points on a taxable nonfood basket. [§39-26-106](https://olls.info/crs/crs2026-title-39.htm) |
| `deposit` | 200 | Percent of monthly rent allowed up front for new ordinary leases. [§38-12-102.5](https://olls.info/crs/crs2026-title-38.htm) |
| `screen` | 200 | Income screen as percent of rent. Assumes owners use this threshold for new unsubsidized leases. [§38-12-904](https://olls.info/crs/crs2026-title-38.htm) |
| `late` | 1 | Allow one disclosed charge on a new rent shortfall assumed unpaid after seven days. The charge is the greater of $50 or 5% of that shortfall. Zero waives it. [§38-12-105](https://olls.info/crs/crs2026-title-38.htm) |
| `frequency` | 12 | Minimum months between increases. Continuing leases have an annual review. Values under 12 do not introduce new reviews. [§38-12-702](https://olls.info/crs/crs2026-title-38.htm) |
| `rent_growth` | 10000 | Hypothetical renewal cap in basis points. The default exceeds every modeled increase. |
| `child` | 0 | New state payment in dollars per child per month. |
| `hiring` | 0 | New monthly state credit in dollars per filled position at firms with fewer than ten reference positions. |
| `dividend` | 0 | New state payment in dollars per resident per month. |
| `senior` | 0 | New state payment in dollars per person aged 65 or older per month. |
| `entry` | 0 | Externally financed entrants as a percentage of the initial number of firms. An experiment in market structure. |

The rules cover selected transactions. Real tax bases, individual eligibility, filing adjustments, exemptions and temporary rates can differ. Housing screening, payroll contributions and sick pay simplify legal coverage. The model assumes full compliance for covered transactions. These parameters cannot determine personal tax liabilities, entitlements or legal compliance.

## Monthly competition

1. **Labor.** Three districts each have four wage bands. Firms set wage offers and openings using last month's sales and costs, a demand shock, the statutory floor and payroll costs. Each worker considers a previous employer and up to five local employers. Workers rank offers by wages, distance and continuity. Firms rank applicants by continuity, skill, interview draw and distance. Deferred acceptance lets a higher-ranked applicant displace a tentative match. Unfilled positions encourage higher offers next month. Earnings reflect hours worked and paid sick time.
2. **Housing.** At the annual anniversary, 32% of debt-free tenants draw a move. A refundable deposit returns to available cash on exit. A search considers up to eight owners with local vacancies. A binary income screen and available deposit determine eligibility. Eligible tenants rank costs and distance. Landlords use lotteries under capacity constraints. Unplaced renters pay for temporary accommodation, then search again. Rent debt carries forward without simulated eviction. Occupancy changes future asking rents. No landlord can let the same vacancy twice.
3. **Consumption.** Households settle housing, ordinary bills and emergency costs before purchasing one taxable basket. They compare up to six retailers on price and distance. Stores ration limited inventory linked to staffing. New prices respond to recent sales and wages. With linked industries on, local and foreign buyers pay for delivered lots. The older model assigns external revenue per hour worked. Its profit changes future hiring. Exhausted capital closes a firm. New firms enter only under the entry experiment.
4. **Settlement.** Both sides of wages, purchases and rent payments must agree. Each month cash movements across households, companies, landlords, refundable escrow, the treasury, the leave fund, the external sector and, with linked industries, the credit fund sum to zero. Entrants bring opening capital at the fork. The flow check covers subsequent transactions. The state balance covers modeled receipts and payments only. With linked industries, a negative cumulative state position incurs interest at an assumed 4% annual rate. Outside investors finance the gap. The older model tracks flows alone.

The response coefficients in [agents](../policylab/state/agents.py), [matching](../policylab/state/markets.py), [housing](../policylab/state/housing.py) and [settlement](../policylab/state/engine.py) are explicit assumptions. The statutory corpus supplies selected constraints. It cannot identify behavioral responses or causal effects.

## Rental ownership assumptions

[Portfolio creation](../policylab/state/agents.py) ranks renters by starting rent in each of three synthetic districts. Divide each district's renter count by the target units per operator, round down with a minimum of one operator, then distribute renters evenly between those portfolios. Extra units are distributed across operators. The default 3,328 renters yield 276 modeled rental owners and 3,497 rental units at 105 units per 100 renters and a target of 12 renters per portfolio. The count is a simulation choice. Each operating account stays separate. The [synthetic ownership register](agent-audit.md) assigns each rental portfolio to one household.

Monthly upkeep equals initial mean asking rent times managed units times the operating cost share, rounded down to cents. Empty units still incur costs. Owner profits include collected rent and fees, less upkeep. Refundable deposits are excluded. Financing, property appreciation and other ownership taxes are outside this calculation. Vary `--units-per-owner` (2–100) and `--upkeep` (0–150 percent, default 42) or use **Model settings** to test sensitivity. These settings apply to both branches.

## Interpreting advantage and change

**Budget margin** equals take-home income including modeled allowances, less housing billed, new fees, ordinary and emergency obligations and a basic basket. Unpurchased baskets use the lowest available quoted cost or a fallback. This prevents a household that cannot afford necessities from appearing better off merely because it spends less. Deposits remain household assets. Closing net funds equal liquid cash plus escrow less unpaid obligations.

Each paired household gains if the selected result improves. Lower debt, fewer shortfall months and fewer temporary stays count as improvements. The optional $100 filter applies to the absolute cumulative monetary difference. It changes counts only. The comparison window starts in the implementation month. A margin gain measures one budget outcome. It says little about leisure, quality, health or welfare.

**Baseline advantage** compares monthly margin divided by the square root of household size, job access per participating worker-month, first choices, lease successes per search-month, shortfalls and debt. **Access gaps** tracks the same high and low groups into the second branch. A changing pool of apartment seekers can change the lease rate. Initial memberships stay fixed. Group membership overlaps across dimensions. Use only one dimension at a time when adding results.

**Agent journal** identifies up to three actual recipients at an unsuccessful applicant's first choice. Clicking an ID keeps the month fixed. These links show where scarce slots went. A change in the number of openings can also explain a lost job. The links do not prove individual displacement.

**Policy contest** rescales the menu's changes in each objective between 0 and 100. A constant objective gets 50. The weighted mean selects the highest scoring package, with menu order breaking ties. Extra weight on the lowest income tier counts this group twice by design. The switch finder changes one weight at a time on the 0–10 grid in 0.1 steps. New alternatives can alter normalization. Weights represent a user's priorities. They do not measure votes, lobbying or real political power.

## Replay and extension

The [reference folder](../runs/colorado) contains the run manifest, group and menu CSV files, 30 independent paired draws, monthly sector ledgers, example journals, synthetic profiles and paired household, company and landlord Parquet panels. Panel currency is in integer cents. The menu and `avg_usd` use dollars. Household IDs begin at one. Displayed firm and landlord IDs add one to stored zero-based IDs. A negative stored ID indicates no match.

[The manifest](../runs/colorado/manifest.json) records the configuration, policy, source mappings and hashes. [The uncertainty table](../runs/colorado/uncertainty.json) reports seed variation alone. The [rental history check](agent-audit.md#rental-history) compares one market against later surveys. The next step is to assess wages, vacancy responses and moves on separately reserved observations.

To refresh the source inputs from their publishers, run `python -m policylab.state.inputs --fetch` in the installed environment. Existing archives are reused. The packaged app needs no source downloads. To rebuild search alone use `python -m policylab.state.library`. If an edition changes, review each legal mapping before adopting its new digest.

To add a new mechanism, define its unit, default, limits, citation and text anchor in `policy.py`. Implement the corresponding eligibility, choice or settlement step. Include the other side of any payment in the ledger. Add boundary, no-change and pre-implementation tests in [test_state.py](../tests/test_state.py), then rerun the comparison menu. Keep the reference run and its matched population settings together.
