"""Two synthetic lenders. Closed outlets keep collecting outstanding accounts."""
from dataclasses import dataclass
from datetime import date

import numpy as np

from .rules import FORK, Config, Product, Scenario, capped, fee


@dataclass
class Firm:
    id: int
    product: Product
    capital: int
    fixed: int
    switching: int
    entry: int
    bridge_cost: int
    flex_cost: int
    volume: int
    principal: int = 0
    receivable: int = 0
    treasury: int = 0

    def cost(self, product: Product) -> int:
        return {Product.BRIDGE: self.bridge_cost, Product.FLEX: self.flex_cost,
                Product.EXIT: 0}[product]

    def change_cost(self, product: Product) -> int:
        if product in (self.product, Product.EXIT):
            return 0
        return self.entry if self.product == Product.EXIT else self.switching

    def forecast(self, product: Product, day: date, cap: bool, cfg: Config) -> int:
        """Quarterly contribution of a representative offer, in cents."""
        if product == Product.EXIT:
            return 0
        limit = cfg.bridge_limit if product == Product.BRIDGE else cfg.flex_limit
        amount = limit * 9 // 10
        receipts = amount + int(fee(amount, product, day, cap, cfg))
        pv = receipts * (10_000 - cfg.loss_bp) // (10_000 + cfg.funding_bp)
        margin = pv - amount - self.cost(product)
        expected = min(self.volume, self.capital // max(amount, 1))
        if self.product != product and product == Product.FLEX:
            expected = expected * cfg.flex_access_pct // 100
        return 3 * (expected * margin - self.fixed) - self.change_cost(product)

    def publish(self, scenario: Scenario, day: date, cfg: Config):
        cap = capped(scenario, day, cfg)
        old = self.product
        menu = [Product.BRIDGE, Product.FLEX, Product.EXIT]
        values = {p: self.forecast(p, day, cap, cfg) for p in menu}
        # Only the responsive branches revise supply. Pre-fork menus are common.
        quarter = (day.month - FORK.month) % 3 == 0
        review = (scenario in (Scenario.RESPONSE, Scenario.REPEAL) and day >= FORK
                  and (quarter or (scenario == Scenario.REPEAL and day == cfg.repeal)))
        choice = max(menu, key=lambda p: (values[p], p == old)) if review else old
        change = self.change_cost(choice)
        self.product = choice
        return dict(previous=old.value, product=choice.value, review=review, change=change,
                    bridge_value=values[Product.BRIDGE], flex_value=values[Product.FLEX],
                    exit_value=0, cap=cap, volume_forecast=self.volume)


def initial_firms(cfg: Config) -> list[Firm]:
    n = cfg.households
    return [
        Firm(1, Product.BRIDGE, max(50_000, n * 3500), n * 5, n * 12, n * 40,
             1150, 575, max(1, n // 20)),
        Firm(2, Product.FLEX, max(18_000, n * 850), n * 4, n * 8, n * 30,
             3900, 475, max(1, n // 30)),
    ]


def allocate(requested, amount, available: int, priority, ids):
    """Fund whole applications by lottery. Skip any request that no longer fits."""
    accepted = np.zeros(len(ids), dtype=bool)
    pending = np.flatnonzero(requested)
    if not len(pending) or available <= 0:
        return accepted
    order = pending[np.lexsort((ids[pending], priority[pending]))]
    prefix = amount[order].cumsum()
    count = int(prefix.searchsorted(available, side="right"))
    accepted[order[:count]] = True
    if count:
        available -= int(prefix[count - 1])
    if count < len(order) and available >= amount[order[count:]].min():
        for i in order[count:]:
            if amount[i] <= available:
                accepted[i] = True
                available -= int(amount[i])
                if not available:
                    break
    return accepted
