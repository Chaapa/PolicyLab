"""Whole synthetic households and keyed common shocks. All money is in cents."""
from datetime import date
from hashlib import blake2b
from pathlib import Path

import numpy as np
import pandas as pd

from .rules import Config

DONORS = Path(__file__).with_name("donors.csv")


def draw(seed: int, ids, period: str, event: str, draw_id: int = 0):
    """Vectorized SplitMix64, with a stable stream for each named draw."""
    key = f"{seed}|{period}|{event}|{draw_id}".encode()
    stream = int.from_bytes(blake2b(key, digest_size=8).digest(), "little")
    z = np.asarray(ids, dtype=np.uint64) * np.uint64(0x9E3779B97F4A7C15) + np.uint64(stream)
    z = (z ^ (z >> 30)) * np.uint64(0xBF58476D1CE4E5B9)
    z = (z ^ (z >> 27)) * np.uint64(0x94D049BB133111EB)
    return ((z ^ (z >> 31)) >> 11).astype(np.int64)


def build(cfg: Config) -> tuple[pd.DataFrame, pd.DataFrame]:
    donors = pd.read_csv(DONORS)
    ids = np.arange(1, cfg.households + 1)

    def sample(event, size):
        return draw(cfg.seed, ids, "initial", event) % size

    people = donors.iloc[sample("donor", len(donors))].reset_index(drop=True)
    hh = people[["profile", "housing", "sector", "adults", "children", "shift_pct"]].copy()
    hh.insert(0, "household_id", ids)
    hh["weight"] = 1
    hh["size"] = hh.adults + hh.children
    hh["region"] = np.array(["R1", "R2", "R3"])[sample("region", 3)]
    hh["bank"] = sample("account", 100) < 73
    hh["kin"] = sample("kin", 100) < 25
    hh["reach_1"] = (hh.region != "R3") | (sample("route", 100) < 55)
    hh["reach_2"] = (hh.region != "R1") | hh.bank
    hh["flex_score"] = sample("alternative", 100)
    scale = np.array([91, 100, 110])[sample("income", 3)]
    hh["wage_1"] = people.wage_1 * scale
    hh["wage_2"] = people.wage_2 * scale
    hh["transfer"] = people.transfer * scale
    hh["net"] = (hh.wage_1 + hh.wage_2) * (10_000 - cfg.tax_bp) // 10_000 + hh.transfer
    hh["essentials"] = (people.housing_cost + 930 + (hh.adults - 1) * 550
                        + hh.children * 360 + sample("cost", 121) - 60) * scale
    hh["initial_cash"] = np.array([0, 50, 100, 180, 400, 900, 2000])[sample("savings", 7)] * 100
    hh["income_group"] = pd.cut(hh.net, [0, 200_000, 300_000, np.inf],
                                 labels=["Under $2k", "$2–3k", "Over $3k"], right=False).astype(str)
    members = []
    for i, col in enumerate(["age_1", "age_2", "child_1", "child_2"]):
        age = people[col]
        frame = pd.DataFrame({
            "person_id": ids * 10 + i + 1, "household_id": ids, "age": age,
            "role": "Adult" if i < 2 else "Child",
            "sector": hh.sector if i < 2 else "School",
            "wage": hh[f"wage_{i+1}"] if i < 2 else 0,
            "transfer": hh.transfer if i == 0 else 0,
        })
        members.append(frame[age > 0])
    persons = pd.concat(members, ignore_index=True).sort_values("person_id", ignore_index=True)
    return hh, persons


def shocks(hh: pd.DataFrame, day: date, cfg: Config) -> dict:
    ids = hh.household_id.to_numpy()
    period = day.isoformat()

    def sample(kind, n, index=0):
        return draw(cfg.seed, ids, period, kind, index) % n

    wages = np.zeros(len(ids), dtype=np.int64)
    lost = np.zeros_like(wages)
    for i in (1, 2):
        gross = hh[f"wage_{i}"].to_numpy()
        hit = sample("lost_hours", 100, i) < hh.shift_pct.to_numpy()
        cut = hit * (gross * (12 + sample("hours_cut", 17, i)) // 100)
        wages += gross - cut
        lost += cut
    shock = (sample("bill", 100) < 14) * (150 + sample("amount", 551)) * 100
    help_available = hh.kin.to_numpy() & (sample("gift", 100) < 55)
    return dict(income=wages, lost_wages=lost, transfers=hh.transfer.to_numpy(),
                tax=wages * cfg.tax_bp // 10_000, shock=shock,
                gift_limit=help_available * cfg.gift_limit, essentials=hh.essentials.to_numpy())
