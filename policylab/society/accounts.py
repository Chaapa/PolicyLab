"""Reconcile independently measured changes with external counterparties, in cents."""


def reconcile(family, e, household_change, prior_firms, prior_credit, prior_pool, prior_building):
    b = family.units
    # Receipts by outside suppliers and investors. Include domestic liquidations
    # only at the actual sale price and deduct principal paid to domestic lenders.
    untracked_sales = e["sellers"]-e["proceeds"]-e["privateSales"]
    untracked_investments = e["acquisitionCost"]+e["privateCost"]-e["privateProceeds"]
    services = e["paid"]-e["amortized"]-e["netRent"]-e["privateRent"]-e["retainedRent"]
    external = (-e["migrationCash"]-e["exitLoan"]+e["estateOutside"]-e["mergerSale"]-e["auction"]+untracked_sales+untracked_investments+
                services+e["privateVacancy"]+e["firmVacancy"]+e["coopVacancy"]+e["auditCost"]+
                e["tuition"]+e["structureCost"]+e["constructionCost"]-e["sitePay"]-e["outsidePay"]-e["pensions"]-e["returns"])
    foreign = 100*external+e["industryOutside"]-family.plants.materials
    flows = dict(households=100*household_change,production=e["operatingCash"],banks=e["bankFlow"],
                 treasury=100*(family.budget-family.history[-1]["budget"]),
                 housing=100*(int(b.balance.sum())-prior_firms),mortgages=100*(b.credit-prior_credit),
                 buyouts=100*(b.pool-prior_pool),development=100*(b.development-prior_building),
                 outside=foreign,fractions=family.plants.remainder)
    error = sum(flows.values())
    if error or min(untracked_sales,untracked_investments,services)<0:
        raise ArithmeticError(f"Unmatched annual counterparties ({error} cents) {flows}")
    return dict(sectors=flows,sectorError=error,publicDebt=max(0,-family.budget))
