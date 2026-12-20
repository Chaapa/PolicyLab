# PolicyLab

## PolicyLab 0.29 • Society & law in Colorado

[Открыть симуляцию](http://127.0.0.1:8518/#society) · [Интерактивный пример](runs/colorado/society.html) · [Руководство на русском](docs/society-ru.md) · [Серии А/Б и контрольные годы](docs/series-ru.md) · [20 парных экспериментов](runs/society/seeds.csv) · [160 проверок первого года](runs/society/conditions.csv) · [200 траекторий на 20 лет](runs/society/behavior.csv) · [24 траектории на 50 лет](runs/society/families.csv) · [Распределение жилья](runs/society/concentration.csv) · [Как подключать территории](docs/regions-ru.md)

Run **Start-PolicyLab.cmd** on Windows with 64-bit Python 3.12. Select Colorado and open **Society & law**. Use **Рассчитать** to compare the same starting economy without the proposal, with debate alone, with scheduled implementation, and with a vote. The saved example works offline. Colorado remains the only runnable jurisdiction. The catalog supports country, state and city entries. The district layout and legislative seats are defined in [the regional configuration](data/regions/US/CO/region.json).

* Open **Сады, курсы и банки → Пример с садом и няней** to trace a family's childcare bill, the effect of study hours on skills and the reopening of three banks after a crisis. These rules are optional. The six scenarios track the same 7,863 adults over ten years and include five replayable A/B plans. [Guide](docs/recovery-ru.md) · [300 annual records](runs/society/recovery.csv) · [Scenarios and A/B plans](runs/society/recovery.json)
* Open **Время и капитал → Пример с работой и учёбой** to see a working student's monthly schedule, a three-year deposit and an itemized change in household net worth. Follow a resident or enter a household budget number. The five scenarios include four replayable A/B plans. [Guide](docs/life-ru.md) · [250 annual records](runs/society/life.csv) · [Settings and comparisons](runs/society/life.json)
* Open **Вклады и цели → Пример паники с выплатой $500** to follow two withdrawal waves, one resident's final loss and the remaining insurance fund. **Цели семьи** shows how households split limited cash between savings, training and a home. **Шесть сценариев** includes four A/B plans for replay. Personal accounts and competing goals are opt-in. [Guide](docs/wallets-ru.md) · [300 annual observations](runs/society/wallets.csv) · [Settings and comparisons](runs/society/wallets.json)
* Open **Кризис и планы** and choose **Пример с выплатой $500** to follow a temporary downturn from maturing state debt to the balance of each bank and the reserve target of one family. **Пять сценариев** shows five matched experiments and offers two replayable A/B plans. The new rules are optional. [Crisis guide](docs/crisis-ru.md) · [Annual results](runs/society/crisis.csv) · [Settings and comparisons](runs/society/crisis.json)
* Open **Работа и кредит** and choose **Запустить повторный найм и лимит долга** to retain eligible December contracts, reopen vacancies during the year and finance state notes with bank liquidity. The 0.24 assumptions remain the control. **Сравнение режимов** reports the same 36,471 tenant households across three hiring rules. [Work and credit guide](docs/work-ru.md) · [Matched payroll](runs/society/wages.csv) · [Funding and layoffs](runs/society/work.csv)
* Open **История жилья** to reconstruct a company's portfolio, trace any dwelling back to its first recorded owner and export settlements, closing prices and secured balances. **Запустить торги с залогом** switches to priced offers and optional secured borrowing. The original cash-only market remains the reference. [Property guide](docs/property-ru.md) · [120 scenarios](runs/society/property.csv)
* Open **Доходы семей** to compare the 2026 payroll and remaining income with 2027 earnings and pensions. [Matched income groups](runs/society/income.csv) · [Rent burden accounting](runs/diagnostics/income_bridge_024.csv)
* Open **Серия прогонов** to run a custom proposal on 1–100 populations, compare two versions or change assumptions for a fixed bill. Pause and resume locally, export a reusable plan and inspect one household's payments. [Example comparison](runs/society/repeats.csv) · [Report and method](docs/series-ru.md)
* Open **Проверка по истории** for [six indicators](runs/society/validation.csv) from 11 Colorado ACS samples. On three held-out transitions at least one simple baseline outperformed the raw model on each measure. These are retrospective checks of one-year changes.
* Open **Последствия** to separate the effects of debate, implementation and legislative timing. Compare four paths from one economy. The no-proposal path keeps elections and the parliamentary agenda running. Export the differences by year and metric.
* Open **Семьи** to follow a household through separation, child support, guardianship, inheritance and migration. Annual totals cover every household. A separate event CSV contains up to 20 examples of each kind per year and path. Use **Условия** to change the starting number of housing companies, the concentration of their portfolios, divorce and migration rates and child support.
* Open **Проверки** for [40 matched stress scenarios](runs/society/stress.csv) and annual account and roll-call checks. Compare separate companies with the [common control rule](bills/society-control.json). Enable subsidiary registration in **Условия** for a funded reorganisation scenario.
* Open **Конструктор** to compose an annual law from 18 instruments. Set inclusive periods, prior-year conditions and targeted or gradually reduced benefits. Load the [sample document](bills/society-schedule.json), inspect **Исполнение** and export the law or the annual record of individual measures.
* In **Парламент**, select a seat to follow the same resident across terms. The roster distinguishes public positions from votes on stages that were reached. Each year legislators nominate a measure from five templates. Choose **Включить и пересчитать** to implement successful measures across all four paths for two years starting the following January. The default experiment previews these votes. A dedicated CSV includes the individual roll calls.
* In **Теневая экономика**, inspect both sides of an undeclared wage agreement or a contractor kickback. In 2027, compare firms 44 and 251, then check their 2028 eligibility under **Заказы и санкции по поставщикам**. The case CSV contains every kickback and a sample of payroll agreements. The annual CSV includes totals for every event.

* In **Решения агентов**, choose 2028 or later to see how prior results and a local contact influence an adult's choice of work, training, saving, rental investment, entrepreneurship or politics. Check how the person's plan compares with the outcome.
* In **Предприятия и банки**, follow production, jobs, payments, loans and defaults through the 12 monthly settlements inside each year. The standard experiment carries firms, stocks, equipment and three banks forward from December 2026. A separate CSV covers all months in the four paths.
* **Преступность и власть** follows theft, underpaid taxes, diversion of public money and corporate bribes. The accounts record losses, investigations, restitution, fines and removal from office. Party reputations and voting respond to events.
* **Рынок жилья** tracks titles, mortgages, defaults, vacancies and construction. A mandated sale needs a funded buyer. New construction consumes land, stocked materials and local work time. There is no fixed ceiling on household portfolios.
* **Условия** sets 40 parameters for the four paths. The proposal editor accepts 18 kinds of rules, explicit packages, dates and income tests on benefits. Unsupported clauses block the full proposal. Run 1–50 years after 2026.
* **20 прогонов** shows paired estimates, eight sets of first-year assumptions and ten long-term comparisons. Choices and household settlement are annual. Some earnings, financing and trade come from outside the state. Behavioural parameters are experimental. On two historical changes in Colorado owner occupancy, the model and carrying forward the previous share both gave a mean absolute error of 0.72 percentage points. These checks do not establish predictive accuracy.

## PolicyLab 0.14 • Colorado policy simulation

**Economy** · [Launch the local model](http://127.0.0.1:8518/#cycles) · [Explore seven scenarios offline](runs/colorado/cycles.html) · [Банки, предпринимательство и инфляция](docs/cycles-ru.md) · [Matched runs](runs/cycles/stress_seeds.csv) · [0.13 example](runs/colorado/economy.html)

The live model connects materials, manufacturing and services. Three banks compete for business loans. Households can start firms and a simulated monetary authority responds to changes in prices and employment. Hiring and skill outcomes affect production. Firms compete for sales, buy inputs, borrow, repay, invest and sometimes close. Public orders support demand and reduce available state funds.

1. Open **Economy → Public orders**. The chart follows a single synthetic population through an export slump with additional public demand. The table below compares this intervention with both a normal year and the slump alone across 20 matched populations.
2. Select a month to inspect deliveries, unsold stock, individual company accounts, household budgets and the nine accounts. Use **Custom shock** to change the dates, outside demand, import costs, credit limits, rates, investment, public purchases, direct issue, startup probability or the rate response.
3. Use **Apply to model** before testing a law in a changed economy. The live comparison shares those conditions across both paths. **Restore normal conditions** clears the shock. The command line keeps the older model by default for reproducibility.
4. Choose **Money issue** to inspect prices and deposits. In **Founders**, click a firm to reconcile the capital contribution. **Agents → Started a business** follows a founder. In **Long run** compare **No new equity** with **Private recapitalization** and export the monthly history. Previews only affect the long run after you apply the settings.

Double-click **Start-PolicyLab.cmd** on Windows with 64-bit Python 3.12. The launcher creates a local environment from bundled wheels when needed and opens [PolicyLab](http://127.0.0.1:8518/). It uses another available loopback port if this port is busy. The first launch builds a search index from the bundled Colorado archive. Keep the terminal open while using the app. Stop it with Ctrl+C.

**Scale & precision** · [Open the live comparison](http://127.0.0.1:8518/#scale) · [Study in the 0.14 economy](runs/colorado/cycles.html) · [0.12 example](runs/colorado/scale.html) · [Руководство и формулы на русском](docs/scale-ru.md) · [Study data](runs/cycles/panels.csv) · [Independent check](runs/cycles/validation-panels.csv)

The app starts with five years of simulated learning and work experience. Each resident has a preference for familiar techniques. Select **Agents → Familiar routine** to see a decision, then **Chance settings** to adjust the preparation period or influence of routine. Preparatory years have no economic accounts.

1. In **Scale & precision**, select a metric, confidence level and acceptable gap. **Baseline** compares levels. **Compare** checks both the level and the effect of the law. Each estimate uses independent economies. **Test a policy effect** runs the worker and tenant proposal from a fresh start.
2. The standard study spans 500 to 10,000 homes and 20 seeds. The independent check uses 20 new seeds and a 15,000-home reference. Review the 95% simultaneous intervals in [the study](docs/cycles-ru.md). Each outcome needs its own size check. The tests apply to the selected Colorado scenario and tolerances.
3. Use **Population settings** to target an approximate population or choose an exact household count. **Run another comparison** tests up to three smaller sizes against the current one. **Illustrative projection** scales an outcome to a target count while holding Colorado rates fixed. Intervals describe simulation noise. Other regions require their own population and market models.

**Agents** · [Open the live model](http://127.0.0.1:8518/#agents) · [Explore the original 0.11 example](runs/colorado/agents.html) · [Read the probability rules](docs/probabilistic-agents.md) · [Compare ten draws with the same people](runs/agents/personal_draws.csv)

1. In the 0.11 example select **Promotion and raise**. Open **Promotion check** in March for resident #18000. Move to April to see how the new level affects pay.
2. Select March again and open **Test different skills**. Lower **Craft** to see how the same roll can miss. This preview leaves the journal unchanged.
3. In the live app, choose **Draw again** to replay the same population. Compare the worker’s annual pay, then use **Chance settings** to adjust the six probabilities or return to draw 0.

The app opens with personal skills and adaptive household behavior enabled. All residents can learn and reach a peer. One adult per participating household competes for local work. The probabilities, learning rules and raises are assumptions for experiments. The command line keeps the reference settings by default. Use `--agent-model 1 --behavior-model 1` to activate both features.

**Who benefits?** · [Run the example in the app](http://127.0.0.1:8518/#benefits) · [Explore the saved profit-sharing experiment](runs/colorado/benefits.html) · [Read the agent and accounting audit](docs/agent-audit.md)

Start with **Run profit-sharing example** on a fresh **Who benefits?** screen. Select **Worker and owner**, then **Example household #26**. In April, the household gets a new employee payment and a smaller owner distribution. Return to **Who benefits?** to try **Test group influence** or **Long run**. **History check** shows how well the rental market tracked two subsequent surveys.

Use **Measure → Shares and living standards** to compare group shares, household tax burdens, monthly purchasing power, relative movement in net funds and the share of households with no shortfalls. The [definitions](docs/agent-audit.md#comparing-living-standards) describe the denominators and missing values.

**Power** · [Open the interactive authority map offline](runs/colorado/authority.html) · [Open in the running app](http://127.0.0.1:8518/#authority) · [Reading the map](docs/atlas.md#authority-vetoes-and-competing-interests)

**Economic reports** · [Current rules for 2026](runs/colorado/economic-outlook.html) · [Worker and tenant proposal](runs/colorado/policy-impact.html) · [Monthly indicators](runs/colorado/policy-impact.csv) · [Young renters with children](runs/colorado/policy-impact-group.csv) · [Definitions and limits](docs/atlas.md#economic-reports)

[Open the baseline offline](runs/colorado/overview.html) · [Open a worked comparison](runs/colorado/report.html) · [Compare packages](runs/colorado/menu.csv) · [See the model, assumptions and sources](docs/state-model.md)

1. Select **Colorado** directly on the map, then choose **Open Colorado** in the bottom bar. Click more states or countries to add them to your selection. Click again to remove them. Use **Scales** for a world view, the contiguous United States, a model location or the full selection. Search in English or Russian. Only Colorado currently has a runnable simulation. **Open Colorado only** preserves other markers while running just that model. The [regional catalog](data/regions/US/CO/region.json) separates [laws](data/regions/US/CO/laws) from [population data](data/regions/US/CO/population).
2. Start with **Overview** under **Current rules**. Open **Colorado** in the top bar for population and model details. Use the left sidebar on a wide screen or the menu button on a phone. The first run has no proposed bill. The model covers January through December 2026. Click the calendar date to choose one month or **Pick range** and two endpoints. The four quarter buttons are always available. **Start test** runs the baseline when the draft is empty. Switch between totals and monthly averages. See how many residents cover their expenses, compare income bands and inspect earnings, market activity, living standards, government accounts and the cash ledger. **See baseline rules** links the ten modeled channels to their sources.
3. In **Reports**, select a topic and then a measure. Click a month in the chart or switch to **Data**. Change the weights in **Stability** or **Economic choice** to see how the score depends on the assumptions. The report explains who gained, which payments changed, how much the state kept and how concentrated the assets are. Use **Save report** to keep a standalone HTML copy, **Print / PDF** for printing or **CSV** for monthly values.
4. **Groups** ranks residents across twelve dimensions. Pick a measure and rank by mean, median or total. Select a group for the components of its shared budget. **Create group** combines filters. Try residents aged 25–34 in renting households with children and compare them with everyone else. Use **Save filters** for reuse or **View in report** for a dated analysis. **Survey evidence** presents the observed population separately. **Ownership** shows concentration and the largest simulated holders. **Trends** lets you open a month from the chart or inspect monthly counts.
5. Open **Change law**. Type “Pay $180 per child if household income is below 4500” under **Write or code**. Click **Check proposal**, choose July 1, 2026 and read **View amendment**. **Start test · Compare** applies the law assuming approval. **Open bill** also accepts [this example](bills/income-tested-child.json), and [plain instrument JSON](bills/worker-tenant.json). Use **Adjust a rule** for 17 controls or **Examples** for 15 starting points. **Add monthly formulas** lets you combine the controls with your own schedule.
6. The comparison highlights gains and losses for the same people and calendar months. Inspect **Why did some gain and others lose?** with and without the $100 filter. Open an example under each column to see that household’s **Journal**. Use **Ask** to read results in English or Russian without editing the economy.
7. In **Power**, follow a participant’s **Connections** or open the **Full map** of 20 participants and 27 relationships. Choose a step in the manual vote to see what happened there. Try **Vote & odds**, **Court & cases** or **News**. Compare your support assumptions with a [2025 topic replay](docs/atlas.md#authority-vetoes-and-competing-interests). Run a single outcome to determine whether the economic rule applies. **Rank options** scores proposals under your own priorities.
8. In **Laws**, search for 38-12-904 to inspect a statutory provision. In **Models**, choose a ranking rule for each of the three markets and click **Run new baseline** or **Run with draft**. Select a built-in drafter, reviewer or analyst mode without installing anything. Installed Ollama models can be selected individually. **Settings** opens **Population & supply** to change household count, job supply, rental supply, owner portfolio size, rental costs or random seed. Rebuilding the current economy replaces the comparison and keeps the draft.

The nine interactive offline files, `society.html`, `cycles.html`, `economy.html`, `scale.html`, `agents.html`, `authority.html`, `overview.html`, `benefits.html` and `report.html`, include saved month, quarter, half-year and year-to-date views. The authority map opens the same baseline as the overview. The printable economic reports use the same presentation as the app and require no server. Launch the local app for custom groups, custom periods, all journals, full-text search and new simulations. The server keeps an isolated opening baseline and the latest active experiment in memory. Reloading clears questions and unsaved edits. Another tab running an experiment can replace the active comparison.


The app and exported reports use a locally bundled copy of [Inter via Fontsource](https://fontsource.org/fonts/inter) under the [SIL Open Font License](web/fonts/Inter-LICENSE.txt). The landscape, icons and charts are inline SVG.

The authority map bundles [Source Serif 4](https://fontsource.org/fonts/source-serif-4/about) (SIL OFL 1.1) and a subset of [Phosphor Duotone](https://github.com/phosphor-icons/core) (MIT). Both notices travel with the HTML. The [Colorado State Capitol](https://www.loc.gov/resource/highsm.48747/) and [Denver skyline](https://loc.gov/pictures/resource/highsm.33514/) photographs are by Carol M. Highsmith, Gates Frontiers Fund Colorado Collection within the Carol M. Highsmith Archive, Library of Congress, Prints and Photographs Division. The app loads all artwork locally. Maintainers can refresh the embedded assets with `python tools/build_authority_assets.py`.

### Rebuild or extend an experiment

Run the first command in the extracted folder for the reference run, nine bills, a no-change control, 30 paired draws of the default bill, 10 paired draws each of the profit-sharing and individual agent experiments, 10 personal draws with fixed residents, 10 paired draws for each of the two industrial models, 140 paired economies per size study including independent checks, 260 stress runs across the two models, five five-year comparisons, the historical rent check, 20 matched society runs, 160 first-year scenarios and 180 long-term paths, interactive reports and Python tests. The remaining commands show independent experiments with an installed environment. Optional Node.js checks include `node tests/geography.cjs` for multi-selection, `node tests/views.cjs` for the offline views and `node tests/decisions.cjs` for voting rules. Run `node tests/council.cjs` for the simulations of passage, review and historical outcomes. After building the reference run and its interactive snapshots, use `node tools/export_reports.cjs` with the local Python environment to regenerate the two printable examples and CSV files.

```powershell
py -3.12 reproduce.py --state
.\.venv\Scripts\python.exe -m policylab state --economy-model 2 --agent-model 1 --behavior-model 1 --training-years 5 --habit-strength 75 --balanced 1 --money-issue 200 --shock-start 4 --shock-end 8 --years 5 --out runs/issue
.\.venv\Scripts\python.exe -m tools.economy_study --cycles
.\.venv\Scripts\python.exe -m tools.scale_study --cycles
.\.venv\Scripts\python.exe -m tools.scale_study --cycles --validation
.\.venv\Scripts\python.exe -m policylab state --economy-model 1 --agent-model 1 --behavior-model 1 --training-years 5 --habit-strength 75 --balanced 1 --export-demand 75 --public-orders 165 --shock-start 4 --shock-end 8 --years 5 --out runs/public-orders
.\.venv\Scripts\python.exe -m tools.economy_study
.\.venv\Scripts\python.exe -m tools.scale_study --economy
.\.venv\Scripts\python.exe -m tools.scale_study --economy --validation
.\.venv\Scripts\python.exe -m policylab state --households 5000 --agent-model 1 --behavior-model 1 --training-years 5 --habit-strength 75 --balanced 1 --out runs/prepared
.\.venv\Scripts\python.exe -m tools.scale_study
.\.venv\Scripts\python.exe -m tools.scale_study --validation
.\.venv\Scripts\python.exe -m policylab state --agent-model 1 --behavior-model 1 --agent-draw 0 --years 5 --seeds 10 --out runs/agents
.\.venv\Scripts\python.exe -m tools.repeat_agents
.\.venv\Scripts\python.exe -m policylab state --bill bills/profit-sharing.json --behavior-model 1 --ownership-model 1 --payout 50 --years 5 --seeds 10 --out runs/sharing
.\.venv\Scripts\python.exe -m policylab.state.history
.\.venv\Scripts\python.exe -m policylab state --bill bills/worker-tenant.json --start 7 --seed 123 --out runs/july
.\.venv\Scripts\python.exe -m policylab state --package "Tenant protection" --seeds 5 --out runs/tenants
.\.venv\Scripts\python.exe -m policylab state --bill bills/income-tested-child.json --out runs/child
.\.venv\Scripts\python.exe -m policylab state --program bills/worker-firm.txt --hiring-model 2 --shop-model 1 --lease-model 2 --out runs/custom
.\.venv\Scripts\python.exe -m policylab.state.server --port 8518 --open
```

The bundled source covers the [2026 Colorado Revised Statutes and Constitution](https://content.leg.colorado.gov/agencies/office-legislative-legal-services/2026-crs-titles-download). Ten instruments encode selected legal effects and seven additional instruments model proposals. Other sections are searchable references. Synthetic households draw on [2024 Census ACS public use microdata](https://www.census.gov/programs-surveys/acs/microdata/access.2024.html). The [historical check](docs/agent-audit.md#rental-history) measures errors for contract rents in two years. The society report tests changes in owner occupancy separately. Other outcomes remain unvalidated. Treat the results as conditional scenarios.

On Windows, maintainers can run `py -3.12 tools/build_release.py --smoke` with Node.js available after rebuilding the reference reports. This assembles the offline ZIP, verifies the inputs against five simulation manifests and the annual study, then builds an isolated environment and search index and runs the Python and browser-view tests from that copy.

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
