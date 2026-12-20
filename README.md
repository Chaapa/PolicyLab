# PolicyLab

**Synthetic demo** · United States policy experiment · January 2018 to December 2019

What happens to household bills when credit becomes cheaper and lenders can change products? This local experiment follows the same households under four rules. All profiles, contract terms, shocks and decisions are synthetic. There are no bank records, API calls or historical estimates of policy impact.

## Start here

Open [the standalone report](runs/demo/report.html) in a browser. It works offline and lets you switch scenarios and expand household amounts. For the interactive viewer on Windows, double-click **Start-PolicyLab.cmd**. The launcher rebuilds the default run, runs the tests and starts a loopback-only server. Stop it with Ctrl+C in the launcher window.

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

Colorado calibration, empirical evaluation, other markets and intergenerational projections require separate work. The legal adapter remains inactive.
