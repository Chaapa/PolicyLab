"""Agents drawn from coarse ACS cells. No identifiable source row enters a run."""
from dataclasses import dataclass
from types import SimpleNamespace
import numpy as np
import pandas as pd

from .regions import ACTIVE
from .inputs import TENURE, TIERS
from .sampling import frame, balanced_cells, design
from .markets import Random, total_by
from .behavior import Memory
from .ownership import Register, register
from .talents import PersonalAgents, SETTINGS
from .industry import Industry, CONTROLS


@dataclass(frozen=True)
class Experiment:
    households: int = 10_000
    seed: int = 42
    start: int = 4
    job_supply: int = 100
    rental_supply: int = 105
    units_per_owner: int = 12
    upkeep: int = 42
    hiring_model: int = 0
    shop_model: int = 0
    lease_model: int = 0
    behavior_model: int = 0
    ownership_model: int = 0
    payout: int = 0
    agent_model: int = 0
    practice_access: int = 60
    learning_chance: int = 50
    contact_chance: int = 40
    task_chance: int = 55
    review_access: int = 30
    promotion_chance: int = 20
    agent_draw: int = 0
    training_years: int = 0
    habit_strength: int = 75
    balanced: int = 0
    economy_model: int = 0
    export_demand: int = 100
    import_cost: int = 100
    public_orders: int = 55
    credit_supply: int = 100
    loan_rate: int = 8
    reinvest: int = 20
    shock_start: int = 4
    shock_end: int = 8
    startup_drive: int = 100
    money_issue: int = 0
    rate_response: int = 100

    def __post_init__(self):
        for key, (low, high) in (SETTINGS | CONTROLS).items():
            value = getattr(self, key)
            if type(value) is not int or not low <= value <= high:
                raise ValueError(f"{key} must be an integer from {low} to {high}")
        if self.shock_start > self.shock_end:
            raise ValueError("The first economic shock month must precede or equal the last.")
        if not (100 <= self.households <= 50_000 and 0 <= self.seed < 2**63
                and 1 <= self.start <= 12 and 65 <= self.job_supply <= 145
                and 100 <= self.rental_supply <= 155 and 2 <= self.units_per_owner <= 100
                and 0 <= self.upkeep <= 150 and self.hiring_model in (0, 1, 2)
                and self.shop_model in (0,1,2) and self.lease_model in (0,1,2)
                and self.behavior_model in (0,1) and self.ownership_model in (0,1,2)
                and type(self.payout) is int and 0 <= self.payout <= 100):
            raise ValueError("Invalid population, start month, seed or supply settings")


@dataclass
class World:
    h: SimpleNamespace
    f: SimpleNamespace
    l: SimpleNamespace
    firms_at_start: int
    register: Register
    memory: Memory
    agents: PersonalAgents | None = None
    industry: Industry | None = None


def population(cfg,layout=ACTIVE.layout):
    cells = frame()
    ids = np.arange(1, cfg.households + 1, dtype=np.int64)
    rng = Random(cfg.seed, 0)
    if cfg.balanced:
        rows = cells.iloc[balanced_cells(cells.weight, ids, rng)]
    else:
        pick = rng.get(ids, "donor cell", int(cells.weight.sum()))
        rows = cells.iloc[np.searchsorted(cells.weight.cumsum(), pick, side="right")]

    def col(k):
        return rows[k].to_numpy()

    def round_draw(expected, event):
        return np.floor(expected + rng.get(ids, event, 10000) / 10000).astype(np.int64)

    def zeros():
        return np.zeros_like(ids)

    child = rng.get(ids, "with children", 1_000_000) < col("kids") * 1_000_000
    kids = np.maximum(1, round_draw(col("children"), "number children")) * child
    size = kids + np.maximum(1, round_draw(col("size") - col("kids")*col("children"), "adults"))
    worker = rng.get(ids, "employment pool", 1_000_000) < col("worker") * 1_000_000
    tenure = col("tenure")
    shock = rng.get(ids, "income variation", 3001) + 8500
    annual = np.rint(col("annual") * shock / 10000).astype(np.int64)
    monthly = annual * 100 // 12
    wage_part = np.minimum(monthly, np.rint(col("labor") * shock / 1200).astype(np.int64)) * worker
    hours = np.clip(np.rint(col("hours") * 4.25).astype(np.int64), 65, 160)
    skill = np.clip(wage_part // hours, 1275, 8000)
    track = np.searchsorted([2100, 3300, 4800], skill)
    region = rng.get(ids, "district", layout.size)
    place = rng.get(ids, "distance", 100)
    housing = np.rint(col("housing") * (8500 + rng.get(ids, "housing variation", 3001))/100).astype(np.int64)
    reserves = monthly * np.array([0, 15, 30, 55, 80, 130, 180, 280])[rng.get(ids, "reserves", 8)] // 100
    hh = SimpleNamespace(
        id=ids, cell=rows.index.to_numpy(), size=size, kids=kids, worker=worker, region=region, annual=annual,
        market=region * 4 + track, skill=skill, hours=hours, place=place,
        reserve_wage=np.minimum(skill * 72 // 100, np.array([1450, 1960, 2880, 3950])[track]),
        other=monthly-wage_part, tenure=tenure, home_cost=housing, cash=reserves,
        essentials=48_000 + 30_000*(size-kids-1) + 27_000*kids + rng.get(ids, "utilities", 19_000),
        job=zeros()-1, leave_credit=zeros(), leave_taken=zeros(),
        landlord=zeros()-1, rent=housing*(tenure == 3), rent_due=zeros(), fees=zeros(),
        deposit=housing*(tenure == 3), renewal=1+rng.get(ids, "anniversary", 12),
        bills=zeros(), income_ytd=zeros(), tax_ytd=zeros())
    return hh


def employers(h, rng, cfg, layout=ACTIVE.layout):
    markets, staff = [], []
    for m in range(layout.size*4):
        count = int((h.worker & (h.market == m)).sum())
        capacity = max(1, round(count * 1.035 * cfg.job_supply / 100))
        # Mix independent small businesses and larger employers in each market.
        chunks = [6, 8, 24, 45, 9, 15, 55]
        j = 0
        while capacity:
            jobs = min(capacity, chunks[j % len(chunks)])
            markets.append(m)
            staff.append(jobs)
            capacity -= jobs
            j += 1
    market = np.array(markets)
    staff = np.array(staff)
    ids = np.arange(len(staff))
    wage = np.array([1690, 2630, 3950, 6110])[market % 4]
    wage = wage * (8900 + rng.get(ids, "base wage", 2201)) // 10000
    return SimpleNamespace(
        id=ids, staff=staff, max_jobs=np.maximum(1, staff * 12 // 10),
        market=market, region=market//4, base_wage=wage, place=rng.get(ids, "outlet", 100),
        price=26000 + rng.get(ids, "pricing", 9500),
        raise_bid=ids*0, feedback=ids*0, closed=ids < 0, entrant=ids < 0,
        capital=staff * (50_000 + rng.get(ids, "buffer", 100_000)),
        profit_ytd=ids*0, tax_ytd=ids*0)


def enter(world, share, seed):
    if not share:
        return
    f = world.f
    n = len(f.id)
    rng = Random(seed, 0)
    original = world.firms_at_start
    extra = max(1, round(original * share / 100))
    idx = np.argsort(rng.get(f.id[:original], "entry market", 1_000_000), kind="stable")[:extra]
    for key, v in vars(f).items():
        setattr(f, key, np.r_[v, v[idx]])
    f.id = np.arange(n+extra)
    f.entrant[n:] = True
    f.price[n:] = 25500 + rng.get(f.id[n:], "entrant price", 5000)
    f.place[n:] = rng.get(f.id[n:], "entrant place", 100)
    f.closed[n:] = False
    f.capital[n:] = f.staff[n:] * 105_000
    for v in (f.raise_bid, f.feedback, f.profit_ytd, f.tax_ytd):
        v[n:] = 0
    if world.industry is not None:
        world.industry.initialize(f,n)


def landlords(h, rng, cfg, layout=ACTIVE.layout):
    regions, count, asks = [], [], []
    for r in range(layout.size):
        tenants = np.flatnonzero((h.tenure == 3) & (h.region == r))
        order = tenants[np.argsort(h.rent[tenants], kind="stable")]
        blocks = np.array_split(order, max(1, len(order)//cfg.units_per_owner))
        added = int(np.ceil(len(order)*(cfg.rental_supply-100)/100))
        for i, block in enumerate(blocks):
            h.landlord[block] = len(count)
            count.append(len(block) + added//len(blocks) + int(i < added % len(blocks)))
            regions.append(r)
            asks.append(int(h.rent[block].mean()) if len(block) else 150000)
    ids = np.arange(len(regions))
    return SimpleNamespace(id=ids, region=np.array(regions), units=np.array(count),
                           ask=np.array(asks), place=rng.get(ids, "location", 100),
                           desired_deposit=100+rng.get(ids, "asking deposit", 3)*50,
                           growth=250+rng.get(ids, "asking increase", 750),
                           expenses=np.array(asks)*np.array(count)*cfg.upkeep//100,
                           escrow=total_by(h.landlord, h.deposit, len(ids)))


def create(cfg,layout=ACTIVE.layout):
    rng = Random(cfg.seed, 0)
    h = population(cfg,layout)
    h.survey_weight, _ = design(h.cell, cfg.balanced)
    f = employers(h, rng, cfg, layout)
    l = landlords(h, rng, cfg, layout)
    book = register(h, f, l, rng, cfg.ownership_model)
    memory = Memory.initial(h.id, rng)
    h.caution = memory.caution
    return World(h, f, l, len(f.id), book, memory,
                 industry=Industry(h,f,cfg.economy_model) if cfg.economy_model else None)


def profiles(h,layout=ACTIVE.layout):
    return pd.DataFrame(dict(id=h.id, tenure=pd.Series(h.tenure).map(TENURE),
        income=np.array(TIERS)[np.searchsorted([35000, 70000, 120000, 200000], h.annual, side="right")],
        family=np.where(h.kids > 0, "With children", "Without children"),
        labor=np.where(~h.worker, "Outside modeled jobs", np.where(h.skill < 2100, "Lower wage", "Higher wage")),
        liquidity=np.where(h.cash == 0, "No savings", np.where(h.cash*12 < h.annual*100, "Under one month", "One month or more")),
        district=np.array([d.name for d in layout.districts])[h.region], children=h.kids, size=h.size,
        donor_cell=h.cell, survey_weight=h.survey_weight,
        annual_start_usd=h.annual, opening_cash=h.cash, opening_escrow=h.deposit,
        continuity_preference=h.caution, company_count=h.company_count, rental_count=h.rental_count,
        rental_units=h.rental_units))
