# PolicyLab model card

**Synthetic demo** · Partial equilibrium · No historical calibration · Version 0.1.0

## Question and interpretation

How do household liquidity and fees change under a hypothetical price ceiling, with or without a lender response? This is a mechanism test. No observation from a real household enters the calculation. All numerical inputs are scenario assumptions, all simulated paths and derived numbers are model estimates. Historical documents provide context only. The unit is a pooled household with fixed membership and unit weight. Individual wages enter its budget exactly once.

The [Colorado 2018 Blue Book, Proposition 111, printed pp. 79–81](https://content.leg.colorado.gov/sites/default/files/2018_english_final_for_internet_1.pdf#page=85) supplies the motivating date and rate. The [report to the Colorado Attorney General, §§1.2 and 2.1](https://coag.gov/app/uploads/2023/01/Consumer-lending-study-Jan.-2023.pdf) motivates allowing a different product. Bridge and Flex are invented single-payment contracts. Their product codes identify the two modeling categories. The synthetic calculation cannot verify real-world APR compliance. The [historical rule candidate](historical-rule.json) is inactive and is never read by the simulation.

## Timing

- Every branch starts in January 2018 under identical original menus. The model closes January 2019 once, saves balances, contract vintage and firm history, then clones that state. No anticipation is allowed.
- `no_reform` keeps the original prices, menus and capacity. `cap_fixed_supply` changes the price constraint for new Bridge offers only. Quantities can still change with demand and rationing. The two paths apply the same costs.
- `cap_response` also allows each outlet to reconsider its menu at the intervention and every three months after it. `repeal_later` inherits that history up to a second snapshot. On repeal the former prices return for new offers and the outlets review entry and switching. Existing debt is serviced at its recorded terms, even after closure.
- The demo treats each first of the month as a settlement date. Income and shocks arrive. Old principal, old fees and prior bill penalties have priority. Then households use cash, family support and at most one new loan to pay old and current bills. Unpaid bills carry forward. A configured penalty applies once per month with a positive closing bill balance. Taxes are withheld immediately, so no tax arrears arise.
- Principal and charges mature at the next first of the month. Partial service carries forward without extra loan interest. Refinancing an outstanding balance, forgiveness, early payment, statutory renewals and remote origination are outside scope. A subsequent loan after settlement is a separate contract.

## Scenario inputs

All figures below apply to this fictional 2018–19 calendar. The [configuration](../policylab/rules.py), [donor rows](../policylab/donors.csv) and initial firm attributes in the manifest define the run.

| Setting | Default and construction | Interpretation |
|---|---|---|
| Donors and income | Six equally probable whole profiles. Monthly wages, pension or support and housing cost in donor USD are scaled by 0.91, 1 or 1.10 with equal probability | Attributes are synthetic. Age, profile and sector have no direct approval role |
| Initial liquidity | Uniform draw from $0, $50, $100, $180, $400, $900, $2,000 | Zero opening debt before the common 13-month history |
| Essentials | Housing plus $930, $550 per extra adult, $360 per child and a stable adjustment from −$60 to $60, all scaled by the income variant | Shared bills per household |
| Income shock | Each earner has a profile-specific 0–24% chance of losing 12–28% of monthly wages. Wages incur 10% tax | No labor-market feedback |
| Bill shock | 14% monthly chance of a $150–700 bill in whole dollars | Independent of the chosen policy |
| Access | Uniform R1–R3, bank probability 73%, kin probability 25%. Outlet 1 reaches R1 and R2 plus 55% of R3. Outlet 2 reaches R2 and R3 plus banked R1 | Service areas are arbitrary |
| Help and Flex eligibility | Kin can give up to $120 in a month with 55% probability. A stable percentile below 65 enables Flex, subject to outlet access | Vary eligibility over 0–100% in both worlds. Gifts come from the external sector |
| Products | Bridge $500 limit and 10% charge. Flex $180 limit and 8% charge. Minimum $30. Principal cannot exceed the gap or 25% of current net income | Single disbursement and single scheduled payment |
| Charges | Ordinary fees round half up to cents. Capped Bridge fee is at most principal times 36% times actual days divided by 365, rounded down | A synthetic simple-rate proxy. No statutory computation |
| Preferences | $9 borrowing friction, 35 cents of modeled disutility per dollar left unpaid, default late fee $0 | Decision scores alone include the first two terms. Vary them independently |
| Firm capacity | Revolving principal limits of $35 and $8.50 per simulated household, with floors of $500 and $180 | Old principal consumes capacity until recovered. Operating deficits are funded separately |
| Firm costs | Bridge $11.50 and $39 per origination, Flex $5.75 and $4.75. Fixed costs $0.05 and $0.04 per household per month | First and second outlet respectively |
| Response | Switch $0.12 and $0.08 per household. Re-entry $0.40 and $0.30. Funding 0.5% per period. Assumed expected loss 1% | Forecast assumptions. The settlement engine adds no random write-offs |

### Decision rule and supply

Family help is free and taken first when available. Rank carrying the bill and each feasible product by fee plus the borrowing friction plus the unpaid amount times the disutility weight plus any applicable penalty. Ties favor no borrowing, then the lower outlet ID. Record the complete menu and rejection codes. Each outlet processes first choices in a keyed lottery, accepts full amounts that fit remaining capital, then allocates remaining capacity to second choices after rationing.

For each product the outlet evaluates a representative principal at 90% of the limit. Divide expected receipts after the assumed loss by one plus funding cost, then subtract principal and origination cost. Expected volume uses a smoothed count of past originations, capped by the principal facility. Switching to Flex also scales expected volume by eligibility. Three months of expected margin less fixed and one-time costs compete with a zero exit value. Estimates use only past settlements and known offers. Forecast losses enter once. Cash operating results use actual fee receipts and actual costs. Forecasts are heuristic. No equilibrium or causal identification is claimed.

### Accounting and randomness

Household cash changes by wages plus transfers and gifts, less taxes, plus new principal, less bills paid, principal repaid, fees paid and penalties paid. Separate stock identities govern principal, accrued fees, unpaid bills and assessed penalties. Each outlet reconciles principal and fee receivables against its own customers, including old accounts after exit. External accounts take the opposite side of income, tax, bills, family help and firm expenses. The cash changes across households, firms and the external sector must sum to zero. A failed check interrupts execution.

A stable BLAKE2b stream key uses seed, period, event and draw number. A vectorized SplitMix64 transform incorporates the permanent household ID. Applicant row order and policy name do not enter common draws. When a policy changes an action, subsequent endogenous cash and borrowing may differ.

### Metrics and uncertainty

Always compare matched IDs in fixed pre-policy groups. The mean paired difference is the sum of individual differences divided by the original household count. For a binary event, a unit difference corresponds to 100 percentage points. "New shortfall" means at least one unpaid month in the selected window only under the policy branch. "Avoided" counts the reverse. Households with bills unpaid in both worlds may have different numbers of affected months. The report separates cash paid from charges incurred and uses the closing balance for unpaid dollars.

For seeds 42–71, 10,000 households each, the mean change in any shortfall with lender response was +0.378 percentage points, with Monte Carlo standard error 0.0112 percentage points. Mean charges incurred changed by −$14.94 per household, with Monte Carlo standard error $0.11. See [the paired runs](../runs/diagnostics/draws.csv). These errors cover simulation noise alone. They exclude parameter, sampling and imputation uncertainty.

Changing access changes the warm-up market too. The paired baseline must be regenerated at each level. At seed 42 the net shortfall changes were +0.55, +0.49, +0.37, +0.38, +0.32, +0.19 and +0.10 percentage points at 0, 20, 35, 50, 65, 80 and 100% eligibility. This sensitivity range is conditional and is not a confidence interval.

## Before historical use

Verify the applicable statutes and amendments by effective date, reconstruct both schedules, handle exceptions, archive page-level evidence and obtain human review. Rebuild the population from permitted microdata with documented weights, uncertainty and validation. Estimate parameters with pre-reform moments and evaluate a frozen version retrospectively on comparable windows. Censor or follow unfinished cohorts. A causal estimate would require its own identification strategy. No claims are made about the actual Colorado effect, individual creditworthiness, political influence or lifetime income.
