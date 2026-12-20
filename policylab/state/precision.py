"""Paired, annual estimates. A replicate is a complete synthetic economy."""
from dataclasses import asdict, replace
from functools import lru_cache
import math
from statistics import fmean, stdev

import numpy as np

from .engine import simulate
from .policy import BASE
from .sampling import design

OPENING = dict(agent_model=1, behavior_model=1, training_years=5, habit_strength=75, balanced=1)
SIZES = (500, 2000, 5000, 10000)
LEVELS = (90, 95, 99)
REPEATS = 20


def snapshot(run):
    """Expand household flows once. Resident rates count all members of each home."""
    w, diagnostics = design(run.people.donor_cell.to_numpy(), run.cfg.balanced)
    n = len(w)
    home = run.residents.home.to_numpy()-1
    members = run.people["size"].to_numpy()
    workers = run.residents.focal.to_numpy()
    person_w = w[home]
    total = float(person_w.sum())

    def path(panel):
        h = panel.households
        if not np.array_equal(h.id, np.tile(run.people.id, 12)):
            raise ValueError("The monthly household order changed")
        short = h.missed.to_numpy().reshape(12,n).any(axis=0)
        margin = h.margin.to_numpy().reshape(12,n).sum(axis=0)
        stats = dict(short=float(np.sum(w*members*short))*100/total,
                     budget=float(np.sum(w*margin))/100/total)
        if panel.personal is not None:
            e = panel.personal
            if not np.array_equal(e.person, np.tile(run.residents.person, 12)):
                raise ValueError("The monthly resident order changed")
            learned = e.learned.to_numpy().reshape(12,-1).any(axis=0)
            promoted = e.promoted.to_numpy().reshape(12,-1).any(axis=0)
            stats["learning"] = float(person_w[learned].sum())*100/total
            if not workers.any():
                raise ValueError("A career estimate needs participating workers")
            stats["career"] = float(person_w[promoted & workers].sum())*100/float(person_w[workers].sum())
        return stats

    ref = path(run.base)
    proposal = path(run.law) if run.policy != BASE or run.program else None
    return dict(seed=run.cfg.seed, homes=n, residents=len(home), workers=int(workers.sum()),
                design=diagnostics, base=ref, proposal=proposal, error=max(
                    int(panel.ledger.residual.abs().max()) for panel in (run.base, run.law)))


def replicate(cfg, policy, program, homes, seed):
    return snapshot(simulate(replace(cfg, seed=seed, households=homes), policy,
                             baseline_only=policy == BASE and not program, program=program))


def t_probability(t, df):
    """Two-sided Student tail for integer df via integral of cos(theta) ** (df-1)."""
    if df < 1:
        raise ValueError("At least two independent worlds are required.")
    theta = math.atan2(abs(t), math.sqrt(df))
    s, c = math.sin(theta), math.cos(theta)
    n = df - 1
    area, full = (s, 1.) if n % 2 else (theta, math.pi / 2)
    for k in range(2 + n % 2, n+1, 2):
        area = ((k-1)*area + s*c**(k-1))/k
        full *= (k-1)/k
    return max(1e-15, min(1., 1-area/full))


@lru_cache(maxsize=256)
def critical(df, alpha):
    lo, hi = 0., 1.
    while t_probability(hi, df) > alpha:
        hi *= 2
    for _ in range(56):
        mid = (lo+hi)/2
        if t_probability(mid, df) > alpha:
            lo = mid
        else:
            hi = mid
    return (lo+hi)/2


def estimate(values, alpha, tests=0):
    """Ordinary mean interval. Suppress inference when the observed spread is zero."""
    n = len(values)
    if n < 2 or not (0 < alpha < 1) or not all(map(math.isfinite,values)):
        raise ValueError("Use finite observations from at least two worlds.")
    mean = fmean(values)
    sd = stdev(values)
    se = sd / math.sqrt(n)
    out = dict(mean=mean, sd=sd, se=se, low=None, high=None, half=None,
               p=None, adjusted=None, significant=None)
    if not se:
        return out
    half = critical(n-1,alpha)*se
    out.update(low=mean-half, high=mean+half, half=half)
    if tests:
        p = t_probability(mean/se, n-1)
        out.update(p=p, adjusted=min(1., p*tests), significant=p*tests <= alpha)
    return out


def evaluate(rows, reference, confidence):
    """The same seed pairs sizes as well as policy branches. Never pool residents."""
    if type(confidence) is not int or confidence not in LEVELS:
        raise ValueError("Select 90, 95 or 99 percent confidence")
    grouped = {}
    for r in rows:
        key = r["homes"], r["seed"]
        if key in grouped or r["error"]:
            raise ValueError("A replicate is duplicated or its accounts do not balance")
        grouped[key] = r
    sizes = sorted({n for n,_ in grouped})
    seeds = sorted({seed for _,seed in grouped})
    if not sizes or max(sizes) != reference or len(seeds)<2 or len(grouped) != len(sizes)*len(seeds):
        raise ValueError("Pair every population size on at least two matching seeds")
    first = grouped[reference,seeds[0]]
    keys = list(first["base"])
    paired = first["proposal"] is not None
    if any(set(r["base"]) != set(keys) or paired != (r["proposal"] is not None)
           or (paired and set(r["proposal"]) != set(keys)) for r in rows):
        raise ValueError("Every replicate must cover the same outcomes and policy")
    alpha = (100-confidence)/100
    tests = len(keys)*len(sizes)
    # Simultaneous size checks include both baseline levels and policy effects.
    gaps = max(1,len(keys)*(len(sizes)-1)*(1+int(paired)))

    def series(n,k):
        group = [grouped[n,s] for s in seeds]
        base = [r["base"][k] for r in group]
        out = dict(base=base)
        if paired:
            bill = [r["proposal"][k] for r in group]
            out.update(proposal=bill, effect=[b-a for a,b in zip(base,bill)])
        return out

    panels = []
    for n in sizes:
        sample = [grouped[n,s] for s in seeds]
        outcomes = {}
        for key in keys:
            streams = series(n,key)
            ref = series(reference,key)
            stats = {kind:estimate(v,alpha,tests if kind=="effect" else 0)
                     for kind,v in streams.items()}
            if n != reference:
                for kind in ("base","effect") if paired else ("base",):
                    d = [v-r for v,r in zip(streams[kind],ref[kind])]
                    stats[kind+"_gap"] = estimate(d,alpha/gaps)
            outcomes[key] = stats
        panels.append(dict(homes=n, residents=fmean(r["residents"] for r in sample),
                           effective=fmean(r["design"]["effective"] for r in sample),
                           covered=min(r["design"]["covered"] for r in sample),
                           smallest=min(r["design"]["smallest"] for r in sample),
                           outcomes=outcomes))
    return dict(reference=reference, paired=paired, draws=len(seeds), confidence=confidence,
                alpha=alpha, tests=tests if paired else 0, gaps=gaps, panels=panels)


def relevant(record,cfg,policy,program):
    """A saved baseline can also be reused from the shared side of a comparison."""
    if not record:
        return []
    expected = asdict(cfg)
    for key in ("households","seed"):
        expected.pop(key)
    baseline = policy == BASE and not program
    if baseline:
        expected.pop("start")
    if any(record["config"].get(k)!=v for k,v in expected.items()):
        return []
    if not baseline and (record["bill"]!=asdict(policy) or record["program"]!=program):
        return []
    return [dict(row, proposal=None) if baseline else row for row in record["rows"]]
class Study:
    """Keep only annual measurements. One step simulates at most one new world pair."""
    def __init__(self, run, saved=None):
        self.cfg, self.policy, self.program = run.cfg, run.policy, run.program
        rows = relevant(saved, self.cfg, self.policy, self.program)
        self.cache = {(r["homes"], r["seed"]):r for r in rows}
        self.cache[self.cfg.households, self.cfg.seed] = snapshot(run)

    def advance(self, sizes, repeats, step=True):
        n = self.cfg.households
        if (type(repeats) is not int or not 5 <= repeats <= 50 or type(step) is not bool
                or self.cfg.seed + repeats > 2**63 or not isinstance(sizes,list)
                or len(sizes) > 3 or any(type(s) is not int or not 100 <= s < n for s in sizes)
                or len(set(sizes)) != len(sizes)):
            raise ValueError("Choose 5–50 seeds and up to three distinct smaller panels of at least 100 homes.")
        sizes = sorted([*sizes,n])
        plan = [(s,self.cfg.seed+i) for i in range(repeats) for s in sizes]
        missing = [k for k in plan if k not in self.cache]
        if step and missing:
            key = missing.pop(0)
            if len(self.cache) >= 300:
                keep = set(plan)
                self.cache = {k:v for k,v in self.cache.items() if k in keep}
            self.cache[key] = replicate(self.cfg,self.policy,self.program,*key)
        out = dict(done=len(plan)-len(missing), total=len(plan))
        if not missing:
            rows = [self.cache[k] for k in plan]
            out.update(rows=rows, results={str(c):evaluate(rows,n,c) for c in LEVELS})
        return out

    def initial(self):
        scale = self.advance([s for s in SIZES if s < self.cfg.households][:3], REPEATS, False)
        return scale if "results" in scale else None
