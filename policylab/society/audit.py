"""Cross-check published outcomes independently of settlement implementation."""
from collections import Counter


def payroll(r):
    employees = 0
    for m in r["months"]:
        if not (0<=m["displaced"]<=m["jobs"] and 0<=m["hours"]<=m["hours"]+m["paidLeave"]<=m["scheduled"]):
            return False
        if "starts" in m:
            if (m["jobs"]!=employees+m["starts"] or
                    not 0<=m["rehired"]<=m["matched"]<=m["vacancies"] or
                    not 0<=m["searching"]<=r["jobPool"]-m["jobs"]):
                return False
        employees = m["jobs"]-m["displaced"]
    return (r["displaced"]==sum(m["displaced"] for m in r["months"])
            and r["rehired"]==sum(m["rehired"] for m in r["months"])
            and 0<=r["peopleBack"]<=r["peopleLost"]<=r["displaced"]
            and 0<=r["rehired"]<=r["displaced"]
            and r["joblessMonths"]==12*r["jobPool"]-sum(m["jobs"] for m in r["months"])
            and ("starts" not in r["months"][0] or employees==r["domesticJobs"])
            and round(100*r["domesticPay"])==sum(m["payroll"]+m["shared"] for m in r["months"]))


def credit(previous,r):
    limit = r["publicLimit"]
    banks = r["lenders"]
    if limit is not None:
        due = 4*min(r["noteOpening"],limit)+8*max(0,r["noteOpening"]-limit)
        if (round(100*r["governmentInterest"])!=due or
                r["regularDebt"]!=min(r["publicDebt"],limit) or
                r["aid"]!=min(r["aidRequested"],max(0,r["fundingCash"]+limit))):
            return False
    if "lenders" in previous and any(
            old["notes"]!=new["priorNotes"] or old["loans"]!=new["prior"] or old["capital"]!=new["equity"]
            for old,new in zip(previous["lenders"],banks,strict=True)):
        return False
    return (r["noteOpening"]==max(0,-previous["budget"])
            and r["publicDebt"]==r["noteOpening"]+r["publicDraw"]-r["publicRepaid"]==max(0,-r["budget"])
            and r["regularDebt"]+r["emergencyDebt"]==r["localDebt"]+r["outsideDebt"]==r["publicDebt"]
            and r["aid"]+r["aidDenied"]==r["aidRequested"] and r["aidDenied"]>=0
            and r["credit"]+r["debt"]==previous["credit"]+previous["debt"]+r["mortgageRetained"]-r["bankLoss"]
            and r["mortgageRecovered"]+r["bankLoss"]==r["written"]
            and sum(b["notes"] for b in banks)==r["localDebt"]*100
            and sum(b["coupon"] for b in banks)==round(r["localInterest"]*100)==sum(m["localInterest"] for m in r["months"])
            and sum(b["loans"] for b in banks)==r["months"][-1]["loans"]
            and all(b["cash"]>=0 and b["cash"]+b["notes"]+b["loans"]==b["capital"]+b["deposits"]
                    and b["prior"]+b["advances"]-b["repayments"]-b["losses"]==b["loans"]
                    and b["equity"]+b["receipts"]+b["coupon"]+b["recovery"]-b["losses"]==b["capital"]
                    and b["coupon"]*100==b["priorNotes"]*4 and 0<=b["recovery"]<=b["losses"] for b in banks))


def check_year(previous,r,layout):
    firms = r["firms"]
    portfolios = Counter()
    known = Counter()
    actual_ids,registry_ids=[],[]
    for i,f in enumerate(firms):
        parent=f["parent"]-1
        if parent>=0:
            if (not parent<i or not 50<f["votes"]<=100 or not 0<f["share"]<=100
                    or f["controller"]!=firms[parent]["controller"]):
                raise ArithmeticError("Invalid controlling share")
            actual_ids.append(actual_ids[parent])
            registry_ids.append(registry_ids[parent] if f["disclosed"] else -i-1)
        else:
            actual_ids.append(f["controller"] or -i-1)
            registry_ids.append(f["controller"] or -i-1)
        portfolios[actual_ids[i]]+=f["units"]
        known[registry_ids[i]]+=f["units"]
    cap = r["capValue"]
    def excess(values):
        return sum(max(0,n-cap) for n in values) if cap is not None else 0
    direct = excess(f["units"] for f in firms)
    combined = excess(portfolios.values())
    visible=excess(known.values())
    recorded = r["politics"]
    roster = recorded["roster"]
    errors = ("error","mortgageError","firmError","lenderError","budgetError","buildingError",
              "crimeError","sectorError","industrialError")
    checks = dict(
        payroll=payroll(r),credit=credit(previous,r),
        demography=(r["population"]==previous["population"]+r["births"]-r["deaths"]+r["arrived"]-r["leftState"]
               and r["homes"]==previous["homes"]+r["departures"]-r["families"]-r["estates"]+r["enterHomes"]-r["exitHomes"]
               and r["migrationCash"]==r["entryCash"]-r["exitCash"]+r["exitEquity"]-r["exitBills"]),
        custody=(r["children"]==r["residentCare"]+r["publicCare"]+r["kinCare"]
               and r["careCost"]==6900*(r["publicCare"]+r["kinCare"])
               and r["supportPaid"]+r["supportArrears"]+r["supportClosed"]==
                   previous.get("supportArrears",0)+r["supportDue"]
               and r["divorces"]<=r["departures"] and r["sharedEstates"]*2<=r["heirs"]),
        accounts=all(r[k]==0 for k in errors) and len(r["months"])==12 and all(m["error"]==0 for m in r["months"]),
        stock=(r["units"]==previous["units"]+r["built"] and r["homes"]<=r["units"]
               and r["corporate"]==sum(portfolios.values()) and r["owners"]+r["corporate"]+r["holdings"]<=r["units"]
               and r["groupLargest"]==max(portfolios.values())),
        control=(r["directExcess"]==direct and r["groupExcess"]==combined
                 and r["hiddenBySplit"]==combined-direct>=0
                 and r["visibleExcess"]==visible and direct<=visible<=combined
                 and r["excess"]==(visible if r["consolidated"] else direct)
                 and r["linksHidden"]==sum(not f["disclosed"] for f in firms)
                 and sum(f["debt"] for f in firms)==r["investorDebt"]
                 and r["investorDebt"]==previous["investorDebt"]+r["investorIssued"]-r["investorPrincipal"]-r["saleDebt"]-r["seizedDebt"]
                 and r["facility"]+r["investorDebt"]==previous["facility"]+previous["investorDebt"]+r["investorInterest"]-r["investorLoss"]
                 and r["servicing"]==sum(f["service"] for f in firms)
                 and r["structureCost"]==r["registrationCost"]+r["managementCost"]
                 and len(firms)==len(previous["firms"])+r["newAffiliates"]
                 and r["complianceFines"]+r["unpaidCompliance"]==r["complianceDue"]),
        payments=(r["forced"]==r["buyouts"]+r["coop"]+r["unsold"]
                  and r["sellers"]==r["down"]+r["issued"]+r["cooperativeCost"]
                  and 0<=r["rents"]<=r["paid"] and 0<=r["pool"]==previous["pool"]-r["cooperativeCost"]
                  and r["debt"]==previous["debt"]+r["issued"]-r["retired"]-r["amortized"]),
        justice=(r["crimes"]==r["civilianCases"]+r["corruption"]
                 and 0<=r["convicted"]<=r["investigated"]<=r["casesReported"]<=r["crimes"]
                 and 0<=r["auditCost"]<=r["auditAvailable"]
                 and r["illegalNet"]+r["restored"]==r["civilianLoss"]+r["publicLoss"]+r["bribeCash"]+r["kickbackCash"]
                 and 0<=r["payrollBack"]<=r["payrollTax"]<=r["evasionLoss"]<=r["tax"]),
        contracts=(0<=r["favoredOrders"]<=r["orders"]
                   and all(not t["orders"] for t in r["tenderAwards"] if t["barred"])
                   and sum(c["kind"]=="contract" for c in r["jointCases"])==r["kickbacks"]),
        seats=(len(set(m["person"] for m in roster))==len(roster)==recorded["officeholders"]
               and len(set(m["seat"] for m in roster))==len(roster)
               and all(1<=m["seat"]<=layout.house+layout.senate+1 for m in roster)),
        execution=(r["active"]==any(e["state"]=="active" for e in recorded["execution"])
                   and sum(b["amount"] for b in r["benefits"].values())<=r["aid"]),
    )
    for v,key in ((recorded,"yes"),(recorded["initiative"],"initiative")):
        if key=="yes" and v["support"] is None:
            checks["absent"] = (not v["formal"] and v["passed"] is None and not recorded["execution"]
                                 and not v["checks"] and not any("yes" in m for m in roster))
            continue
        if v:
            checks[key] = (sum(m[key] for m in roster if m["committee"])==v["committee"]
                and sum(m[key] for m in roster if m["seat"]<=layout.house)==v["lower"]
                and sum(m[key] for m in roster if layout.house<m["seat"]<=layout.house+layout.senate)==v["upper"]
                and any(m[key] for m in roster if m["district"]<0)==v["signed"])
    if not all(checks.values()):
        failed = ", ".join(k for k,v in checks.items() if not v)
        raise ArithmeticError(f"Annual cross-check failed in {r['year']} ({failed})")
    return len(checks)


def review(rows,layout):
    checks = [check_year(a,b,layout) for a,b in zip(rows,rows[1:])]
    return dict(checks=checks,total=sum(checks),months=12*len(checks),
                gaps=sum(r["hiddenBySplit"]>0 and not r["consolidated"] for r in rows[1:]),
                shortages=sum(r["unsold"]>0 for r in rows[1:]),
                deficits=sum(r["publicDebt"]>0 for r in rows[1:]))
