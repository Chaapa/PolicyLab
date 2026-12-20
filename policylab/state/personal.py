"""Aggregate independent skill checks separately from available promotions."""
import numpy as np

from .talents import MAX_LEVEL, RAISE_BP


def check(events, eligible, won, probability):
    trials = events[eligible].to_numpy()
    count = int(trials.sum())
    successes = int(events[won].sum())
    return dict(trials=count, successes=successes,
                expected=float(events[probability].to_numpy()[trials].mean()/100) if count else None,
                observed=100*successes/count if count else None)


def statistics(panel, residents):
    e = panel.personal
    # Match the opening cohort, never the closing level earned during the run.
    if not np.array_equal(e.person, np.tile(residents.person, 12)):
        raise ArithmeticError("Individual journal lost its resident ordering")
    workers = residents.focal.to_numpy()
    initial = residents.initial_craft.to_numpy()
    bands = []
    for lo, hi in ((0, 29), (30, 49), (50, 69), (70, 100)):
        cohort = workers & (initial >= lo) & (initial <= hi)
        events = e.loc[np.tile(cohort, 12)]
        bands.append(dict(low=lo, high=hi, workers=int(cohort.sum()),
                          task=check(events, "active", "completed", "task_bp"),
                          promotion=check(events, "review", "passed", "promotion_bp"),
                          awards=int(events.promoted.sum()),
                          advanced=int(events.loc[events.promoted, "person"].nunique())))
    stages = {"contact": ("has_peer", "connected", "contact_bp"),
              "practice": ("practice", "learned", "learning_bp"),
              "task": ("active", "completed", "task_bp"),
              "promotion": ("review", "passed", "promotion_bp")}
    return dict(bands=bands, checks={k:check(e, *args) for k,args in stages.items()},
                available=int(e.available.sum()), explored=int(e.practice.sum()),
                progress=float(e.gain.sum()/len(residents)),
                awards=int(e.promoted.sum()), advanced=int(e.loc[e.promoted, "person"].nunique()),
                referrals=int(e.referral_used.sum()), eligible=int(e.eligible.sum()),
                premium=int((panel.households.career_premium *
                             (panel.households.hours+panel.households.leave)).sum()))


def sample_events(panel, residents):
    e = panel.personal
    active_worker = np.tile(residents.focal.to_numpy(),12)
    high = e.craft.ge(70)
    samples = {}

    def add(label, condition):
        hits = np.flatnonzero(condition)
        if len(hits):
            i = hits[0]
            samples[label] = dict(home=int(e.home.iat[i]), person=int(e.person.iat[i]),
                                  month=int(e.month.iat[i]))

    paid_next = e.premium.shift(-len(residents), fill_value=0).gt(0)
    add("Promotion and raise", e.promoted & paid_next)
    add("Lost a promotion slot", e.passed & ~e.promoted)
    add("Skilled but unsuccessful", high & e.review & ~e.passed)
    add("Early breakthrough", e.promoted & e.craft.lt(40))
    add("Hired through a contact", e.referral_used)
    add("Learning with a peer", ~active_worker & e.mentor & e.learned)
    if "available" in e:
        add("Familiar routine", e.available & ~e.practice)
    add("Monthly practice", e.practice)
    add("Working adult", active_worker)
    add("Resident", e.month.eq(1))
    return samples


def agent_summary(run):
    if run.base.personal is None:
        return None
    base = statistics(run.base, run.residents)
    bill = base if run.law is run.base else statistics(run.law, run.residents)
    examples = sample_events(run.base,run.residents)
    if "startup_id" in run.base.households:
        started = run.base.households.loc[run.base.households.startup_id>0]
        if len(started):
            home = int(started.id.iat[0])
            person = run.residents.loc[run.residents.focal & run.residents.home.eq(home),"person"].iat[0]
            examples["Started a business"] = dict(home=home,person=int(person),month=int(started.month.iat[0]))
    if run.base is not run.law:
        e = run.base.personal
        different = np.flatnonzero(e.promoted != run.law.personal.promoted)
        if len(different):
            i = different[0]
            examples["Different paths"] = dict(home=int(e.home.iat[i]), person=int(e.person.iat[i]),
                                               month=int(e.month.iat[i]))
    p = run.residents
    prep = dict(years=run.cfg.training_years,
                before=float((p.prior_craft+p.prior_team).mean()/2),
                opening=float((p.initial_craft+p.initial_team).mean()/2),
                steps=float(((p.initial_craft-p.prior_craft)+(p.initial_team-p.prior_team)).mean()),
                both=int(((p.initial_craft>p.prior_craft)&(p.initial_team>p.prior_team)).sum()))
    return dict(paths=[base,bill], preparation=prep, examples=examples,
                raise_bp=RAISE_BP, max_level=MAX_LEVEL)


def personal_journal(run, hid):
    if run.base.personal is None:
        return None
    def path(panel):
        rows = panel.personal
        return {str(int(person)): sub.to_dict("records") for person,sub in
                rows[rows.home == hid].groupby("person", sort=False)}
    base = path(run.base)
    return [base, base if run.law is run.base else path(run.law)]
