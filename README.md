# PolicyLab

## PolicyLab 0.3 • Colorado simulation atlas

Double-click **Start-PolicyLab.cmd** on Windows with 64-bit Python 3.12. The launcher creates a local environment from bundled wheels when needed and opens [PolicyLab](http://127.0.0.1:8518/). It uses another available loopback port if this port is busy. The first launch builds a search index from the bundled Colorado archive. Keep the terminal open while using the app. Stop it with Ctrl+C.

[Read the offline report](runs/colorado/report.html) · [Compare packages](runs/colorado/menu.csv) · [See the model, assumptions and sources](docs/state-model.md)

1. Select the highlighted **Colorado** area on the map. The world view leads to the US map. Only Colorado is available. The [regional catalog](data/regions/US/CO/region.json) separates [laws](data/regions/US/CO/laws) from [population data](data/regions/US/CO/population).
2. **Economy** shows simulated production, compensation, business and property income, government funds and inequality. Open **People** for demographic comparisons and direct cash transfers. **Survey evidence** shows observed differences and uncertainty. **Households** retains the earlier detailed budget analysis.
3. Use **Ask & draft** to ask about the last completed run, or enter a bill such as “Every resident $100, corporate tax 6%”. Review the changes, then run them as a new bill, merge them with a draft or send them through the voting scenario. English and Russian are supported for defined terms. [The guide](docs/atlas.md) lists limits.
4. In **Power**, change the committee decision, chamber votes and governor's action. Test the veto override or the ballot route. **Run the decision outcome** enforces the simulated outcome. **Run simulation** always assumes the draft takes effect. **Policy contest** compares nine packages plus the status quo under hypothetical priority weights. Custom bills join the menu when the population, timing and supply settings match.
5. In **Law library**, search for `38-12-904`, open the section and choose **Edit this parameter**. Change the income screen to 150. Use **Reset** before editing to isolate one change. **Save bill** and **Load bill** use [small JSON files](bills/worker-tenant.json) containing changes only.
6. **Markets** replays competition month by month. **Agent journal** traces a home, its residents, payments and the recipients of preferred offers. Select a recipient ID to follow the other side.

The offline report opens on the economy and includes example journals and interactive comparisons. The local server supports new simulations, all journals and full-text search. Each server keeps its latest result in memory. Reloading clears questions and unsaved edits. Restarting the server opens the reference results.

### Rebuild or extend an experiment

Run the first command in the extracted folder for the reference run, nine bills, a no-change control, 30 paired draws of the default bill, HTML report and Python tests. The remaining commands show independent experiments with an installed environment. Optional institutional checks use `node tests/decisions.cjs` with Node.js.

```powershell
py -3.12 reproduce.py --state
.\.venv\Scripts\python.exe -m policylab state --bill bills/worker-tenant.json --start 7 --seed 123 --out runs/july
.\.venv\Scripts\python.exe -m policylab state --package "Tenant protection" --seeds 5 --out runs/tenants
.\.venv\Scripts\python.exe -m policylab.state.server --port 8518 --open
```

The bundled source covers the [2026 Colorado Revised Statutes and Constitution](https://content.leg.colorado.gov/agencies/office-legislative-legal-services/2026-crs-titles-download). Ten instruments encode selected legal effects and six additional instruments model proposals. Other sections are searchable references. Synthetic households draw on [2024 Census ACS public use microdata](https://www.census.gov/programs-surveys/acs/microdata/access.2024.html). Simulated behavior has no historical validation. Treat the results as conditional scenarios.

---

## Earlier credit experiment

**Synthetic demo** · United States policy experiment · January 2018 to December 2019

What happens to household bills when credit becomes cheaper and lenders can change products? This local experiment follows the same households under four rules. All profiles, contract terms, shocks and decisions are synthetic. There are no bank records, API calls or historical estimates of policy impact.

## Start here

Open [the standalone report](runs/demo/report.html) in a browser. It works offline and lets you switch scenarios and expand household amounts. For the credit viewer on Windows, double-click **Start-Credit-Demo.cmd**. The launcher rebuilds the credit run, runs the tests and starts a loopback-only server. Stop it with Ctrl+C in the launcher window.

To reproduce the run and tests in one command from this folder, use 64-bit Python 3.12 on Windows.

```powershell
py -3.12 reproduce.py
```

The local delivery includes a wheel cache in `.wheels` for this platform. The bootstrap creates `.venv` if needed and installs from the local cache with `--no-index`. A source-only copy without wheels requires an initial `python reproduce.py --online` on a supported platform. For a separate clean environment, pass `--env runs/clean-env`. A new run in the same output directory replaces generated files. Use a distinct output directory to keep multiple experiments.

## Individual commands

In an activated environment or with the Python executable from `.venv/Scripts`, run

```bash
python -m policylab demo --households 10000 --seed 42 --out runs/demo
python -m pytest -q
python -m streamlit run app.py --server.port 8517
```

The app reads `runs/demo` by default. Set `POLICYLAB_RUN` to an alternative results folder before launching. The server binds to [127.0.0.1](http://127.0.0.1:8517) and disables usage reporting. Open **Change assumptions** to adjust the cap, alternative eligibility, late fee and repeal month. Submitting the form creates a separate local run under `runs/scenarios`. The app uses the original run on reset.

For parameter sensitivity and a paired Monte Carlo diagnostic, run

```bash
python -m policylab demo --access 35 --late-fee 25 --cap-bp 3600 --repeal 2019-10 --out runs/stress
python -m policylab diagnostics --seeds 30 --households 10000 --seed 42 --out runs/diagnostics
```

## How to read the default run

The first 13 months establish a common household and lender history. The comparison window is February through December 2019. Changes use the entire 10,000-household panel.

| Scenario | Lower charges | Paid less in fees | Ever had unpaid bills | New shortfalls | Avoided shortfalls |
|---|---:|---:|---:|---:|---:|
| Original rules | 0 | 0 | 3,955 | 0 | 0 |
| Cap with fixed supply | 3,181 | 3,126 | 4,038 | 95 | 12 |
| Cap with lender response | 2,040 | 2,030 | 3,987 | 50 | 18 |
| Repeal in August | 1,823 | 1,824 | 3,971 | 29 | 13 |

In the response branch 39 households both paid less in fees and encountered a shortfall absent in the baseline. Total originations rose from 14,973 to 22,294, while distinct borrowers fell from 3,641 to 2,634. Smaller credit limits and repeated borrowing can make counts of loans and borrowers move in opposite directions.

Inspect **H405 in October 2019**. Opening cash of $6.83 plus wages of $1,732.50, less tax of $173.25, plus family help of $120 gives $1,686.08 against bills of $2,011.90. Under the original rules Bridge funds $325.82 for a $32.58 fee. In the response branch both outlets offer only Flex. A $180 loan costs $14.40 and leaves $145.82 unpaid. New fees fall by $18.18 on that contract. The unpaid balance is settled the next month.

## Project map

| Path | Purpose |
|---|---|
| [population.py](policylab/population.py) and [donors.csv](policylab/donors.csv) | Whole-household generation, members, keyed shocks |
| [rules.py](policylab/rules.py) and [lenders.py](policylab/lenders.py) | Scenario timing, charges, expected margin, capacity and lottery |
| [economy.py](policylab/economy.py) and [fixtures.py](policylab/fixtures.py) | Budget, offers, double-sided cash flows and manual cases |
| [experiments.py](policylab/experiments.py), [accounts.py](policylab/accounts.py), [metrics.py](policylab/metrics.py) | Forks, contract closure, paired measures and diagnostic runs |
| [app.py](app.py), [report.py](policylab/report.py), [story.py](policylab/story.py), [charts.py](policylab/charts.py) | Interactive controls, report, explanations and figures |
| [Model card](docs/model-card.md) and [evidence register](docs/evidence.csv) | Assumptions, source status and research boundaries |
| [Outputs and replay](docs/outputs.md) and [tests](tests) | Audit instructions, fields and executable checks |

Historical calibration of the credit experiment and intergenerational projections remain separate work. Its historical legal adapter is inactive. The 2026 Colorado simulation runs independently.
