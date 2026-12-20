# How a resident advances in PolicyLab 0.11

This example uses 0.11 settings. In 0.12 the live app adds [prior training and balanced sampling](scale-ru.md). To reproduce the earlier population, use **Settings**, set **Years of prior training** and **Balance population groups** to zero, retain seed 42 and 10,000 households, and simulate current rules. The [new saved comparison](../runs/colorado/scale.html) opens the 0.12 model with both features on.

[Live Agents](http://127.0.0.1:8518/#agents) · [Saved comparison](../runs/colorado/agents.html) · [Ten draws with fixed profiles](../runs/agents/personal_draws.csv)

## Try one worker

Select **Promotion and raise** in **Agents** and inspect March. With population seed 42 and personal draw 0, resident #18000 has craft 72. A promotion check at 40.04% passes on a roll of 26.43%. This worker also wins a slot. In April, the offered $61.88 per hour carries an extra $2.48, for $64.36 per hour.

Open **Test different skills** and lower **Craft** to zero. The same 26.43% roll misses at 9.80%. This local preview holds the recorded circumstances, practice topic, assignment, opportunities and rolls fixed. Each row answers its own conditional question. It leaves the career, payroll and other residents untouched.

For a new simulation use **Draw again** in the live app. In the opening economy, draw 1 gives this worker a missed March task, zero promotions in 2026 and $118,809.60 in wages, compared with $122,380.80 on draw 0. Change **Personal draw** back to 0 in **Chance settings** to reproduce the first result. Each rerun replaces the active simulation. Use **CSV** to keep a resident's monthly history.

## People, opportunities and consequences

At seed 42 the model starts with 23,608 residents in 10,000 households. Each has a persistent ID, two trainable skills (craft and teamwork, initially 10–90), learning ability and initiative (0–100), and one goal. Mastery and cooperation influence practice focus. Advancement favors stretch tasks. Stability favors continuing at the same employer.

All residents can practice. A participating household has one designated adult in the local labor market, giving 5,955 potential workers with 0–24 months of initial experience. The household shares a budget. A shuffled circle gives each worker a stable peer in the same labor market. Other adults and young learners have separate circles by district. A single-person circle has no peer. These are synthetic profiles. The skills and coefficients have no empirical calibration to Colorado careers.

Each month proceeds in this order.

1. **Contact and practice.** A successful contact can provide a stronger study partner. Adult contact gives the household up to two extra stores to consider. A worker can learn of a vacancy at a peer's previous employer. The referral adds a new candidate firm only if it has capacity. Normal matching still applies. Practice targets the weaker skill, with a 12-point priority for craft under Mastery or teamwork under Cooperation. Success adds three points next month, capped at 100.
2. **Work.** Prior skill and experience influence hiring under the standard and skill-first hiring rules. The interview lottery ignores this ranking. Each worker with hours tries a standard or stretch task. The stretch threshold is 65 on initiative plus 25 for Advancement, minus 20 for Stability and minus eight per recent month of strain, capped at three months. Success or failure changes productivity for external sales by +4% or −1% on standard tasks and +8% or −4% on stretch tasks. This affects firm income and the resources available for future hiring.
3. **Review and competition.** A worker needs a completed task, two previous consecutive months with this employer, a surviving firm and a level below four. A single monthly review draw applies to the whole firm. Each eligible worker then takes an individual promotion check. Successful candidates compete for `max(1, floor(filled jobs / 10))` slots per reviewing firm. A random order with resident ID as the final tie-break allocates those slots. Select **Lost a promotion slot** for an example.
4. **Next month.** Each new career level adds 4% of the employer's offered hourly rate, up to 16% in total. Levels follow the worker between jobs. The rate enters paid hours, payroll, taxes, household balances and employer costs. Experience grows by one month with active work. A missed or absent task resets the success streak. Learning, experience and levels carry into later simulated years.

## Chance settings

| Monthly event | Initial setting | Who can attempt it |
| --- | ---: | --- |
| Peer contact | 40% | A resident with a contact |
| Time for practice | 60% | A resident with room to improve |
| Learning success | 50% | A resident who has time to practice |
| Task success | 55% | A worker with hours |
| Employer review | 30% | A surviving firm |
| Promotion check | 20% | A qualified worker at a reviewing firm |

Time for practice and employer review are opportunity rates from 0 to 100%. The remaining four settings are base rates from 0 to 95%. A zero disables the event. For a positive base, add the following adjustments in percentage points, then limit the result to 1–95%. Each roll is an integer from 0 to 9,999 in hundredths of a percentage point. A check passes if the roll is strictly below the threshold.

In these formulas C, T, A and I are craft, teamwork, learning ability and initiative **minus 50**. E is experience capped at 36 months. S is the previous task success streak capped at four. P is consecutive months with household shortfalls capped at three. L is the opening career level. Named conditions have value one when true and zero otherwise.

| Check | Adjustment in percentage points |
| --- | --- |
| Contact | 0.40 T + 0.20 I + 8 Cooperation − 2 P |
| Learning | 0.45 A + 0.25 (50 − current skill being practiced) + 6 Mastery + 10 stronger peer helping − 3 P |
| Task | 0.60 C + 0.20 T + 0.20 E + 5 positive firm feedback − 3 P − 10 stretch |
| Promotion | 0.42 C + 0.18 T + 0.20 E + 1.50 S + 4.50 stretch − 4.50 L |

A promotion check is conditional on reaching the review. The annual share promoted also depends on employment, performance, review opportunities and the number of competing workers. The **Expected chances and observed results** table counts attempts only. With draw 0 and current rules, 3,498 of 10,669 promotion checks passed. Firms awarded 1,581 promotions to 1,372 distinct workers.

## What changes between draws

The random input for an event depends on the population seed, calendar year and month, resident or employer ID, event type and personal draw. The same ID and event use the same roll under both policy paths. Different employers, eligibility and competitors can still lead to different outcomes. **Draw again** changes individual events, review windows and slot lotteries while preserving the opening profiles, peer links and external market shocks. Changing the population seed also resamples the economy.

The [fixed population experiment](../tools/repeat_agents.py) runs current rules ten times with seed 42, draws 0–9 and adaptive household behavior. Each row below averages the share of workers promoted at least once in 2026, counting everyone in the initial group, including workers with no job or review.

| Opening craft | Workers per draw | Mean share promoted |
| --- | ---: | ---: |
| 0–29 | 1,416 | 10.3% |
| 30–49 | 1,495 | 18.0% |
| 50–69 | 1,531 | 25.1% |
| 70–100 | 1,513 | 33.3% |

Resident #18000 earned a promotion in two of these ten runs. All ten balanced to the cent. These are simulated outcomes under chosen assumptions. The group rates combine several influences and do not estimate individual real-world probabilities.

## Reproduce and inspect

The live app starts with personal checks and adaptive household behavior on. For compatibility the CLI, reference comparisons and saved profit-sharing example retain their original settings. Run these commands from the project directory after installing the local environment.

```powershell
.\.venv\Scripts\python.exe -m policylab state --agent-model 1 --behavior-model 1 --agent-draw 0 --years 5 --seeds 10 --out runs/agents
.\.venv\Scripts\python.exe -m tools.repeat_agents
.\.venv\Scripts\python.exe -m pytest -q tests/test_personal.py
node tests/views.cjs
```

The first command compares the worker and tenant proposal with current rules, writes a five-year path and varies population seeds. The second runs the fixed population experiment. The personal journals in `runs/agents/baseline_personal.parquet` and `bill_personal.parquet` cover 2026. Join to `synthetic_residents.parquet` by `person`. Later years have aggregate results in `horizon.json`. Monetary fields in the raw journals use cents. A missing employer or lead uses −1, and firm indices in the raw journal start at zero. Check event eligibility before counting results.

See [event rules](../policylab/state/talents.py), [matching](../policylab/state/markets.py), [settlement](../policylab/state/engine.py), [annual counts](../policylab/state/personal.py) and [tests](../tests/test_personal.py).
