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


def resolution(previous,r):
    banks = r["lenders"]
    prior = r["noteOpening"]
    need = max(0,r["stateDefault"]-r["budget"])
    expected = max(0,min(prior,need)-r["issueLimit"]) if r["rollRestricted"] else 0
    if not (0<=r["rolloverRate"]<=100 and (r["rolloverRate"]<100)==r["rollRestricted"]
            and r["stateDefault"]==expected==r["localWriteoff"]+r["externalWriteoff"]
            and 0<=r["externalWriteoff"]<=prior-previous.get("localDebt",0)
            and r["localWriteoff"]*100==sum(b["noteLoss"] for b in banks)
            and r["sectors"].get("localNotes",0)==-100*r["localWriteoff"]
            and r["sectors"].get("externalNotes",0)==-100*r["externalWriteoff"]
            and r["publicDraw"]==max(0,need-prior) and r["publicRepaid"]==max(0,prior-need)
            and r["safetyOpening"]==previous.get("safetyLeft",r["safetyOpening"])
            and r["safetyLeft"]>=0 and r["safetyOpening"]-r["safetyLeft"]==
                sum(b["injection"] for b in banks)==round(r["bankAid"]*100)==
                r["sectors"].get("bankCapital",0)==-r["sectors"].get("outsideCapital",0)
            and r["bankFailures"]==sum(b["failed"] for b in banks)
            and r["banksClosed"]==sum(b["closed"] for b in banks)
            and r["recapitalized"]==sum(b["failed"] and b["injection"]>0 for b in banks)
            and r["banksReopened"]==sum(b["reopened"] for b in banks)
            and r["reopenDenied"]==sum(b["reopenReady"] and not b["reopened"] for b in banks)
            and round(100*r["reopenSpent"])==sum(b["injection"] for b in banks if b["reopened"])):
        return False
    queue = []
    for k,b in enumerate(banks):
        closed = bool(previous.get("lenders") and previous["lenders"][k]["closed"])
        after = b["capital"]-b.get("writeDown",0)+b.get("saverYield",0)
        failed = not closed and r["resolutionMode"]>0 and after-b["injection"]<=0
        previous_bank = previous["lenders"][k] if previous.get("lenders") else None
        elapsed = previous_bank["idleYears"]+1 if closed else 0
        ready = bool(closed and r["resolutionMode"] and 0<r["reopenYears"]<=elapsed)
        expense = max(0,b["targetCapital"]-after+b["injection"])
        if (b["failed"]!=failed or b["closed"]!=((closed and not b["reopened"]) or (failed and not b["injection"]))
                or b["idleYears"]!=elapsed or b["reopenReady"]!=ready
                or b["targetCapital"]<1 or (r["reopenYears"] and previous_bank and
                    previous_bank["targetCapital"]!=b["targetCapital"])
                or (closed and b["advances"]) or ((b["closed"] or b["reopened"]) and b["notes"])
                or b["injection"]<0 or not 0<=b["noteLoss"]<=b["priorNotes"]
                or b["cash"]+b["notes"]!=b["reserves"]):
            return False
        if ready or (failed and r["resolutionMode"]==2):
            queue.append((ready,expense,k))
        elif b["reopened"] or b["injection"]:
            return False
    remaining = r["safetyOpening"]
    for ready,cost,k in sorted(queue):
        paid = cost if remaining>=cost else 0
        if (banks[k]["injection"]!=paid or banks[k]["reopened"]!=(ready and remaining>=cost)):
            return False
        remaining -= paid
    return remaining==r["safetyLeft"]


def reserves(r):
    if not 0<=r["plansMissed"]<=r["plansDue"]<=r["plans"]<=r["homes"]:
        return False
    if not 0<=r["plansMet"]<=r["plans"]-r["plansMissed"] or not 0<=r["plansRevised"]<=r["plans"]:
        return False
    if "fundOpening" not in r:
        return r["plans"]==r["planExtra"]==r["planChoices"]==0
    return (0<=r["planExtra"]<=r["fundSaved"] and r["fundDrawn"]>=0
            and r["investment"]==r["fundOpening"]+r["returns"]-r["fundDrawn"]+r["fundSaved"])


def goal_budget(r):
    if "priorities" not in r:
        return r["lifeBudget"]==r["goalSpent"]==r["goalShort"]==r["goalSwitches"]==0
    return (0<=r["goalSpent"]<=r["reserved"]<=r["lifeBudget"]
            and r["goalSpent"]==r["schoolSpent"]+r["homeSpent"]+r["bufferSpent"]
            and r["schoolSpent"]==r["tuition"]==1200*r["schoolGoals"]
            and 0<=r["homeSpent"]<=r["down"] and r["bufferSpent"]==r["planExtra"]
            and 0<=r["goalShort"]<=sum(r["priorities"])<=r["plans"]
            and 0<=r["goalSwitches"]<=sum(r["priorities"]))


def personal_accounts(previous,r):
    books = r["lenders"]
    last = previous.get("returnYear",0)
    if not (0<=r["returnSavers"]<=r["returnPresent"]<=r["returnBase"]
            and previous.get("returnEver",0)<=r["returnEver"]<=r["returnBase"]
            and r["returnSavers"]<=min(r["depositors"],r["returnEver"])
            and r["returnEver"]<=previous.get("returnEver",0)+r["returnSavers"]):
        return False
    if last:
        if (last!=r["returnYear"] or r["returnBase"]!=previous["returnBase"]
                or r["returnPresent"]>previous["returnPresent"]):
            return False
    elif "coverStart" in r and r["banksClosed"]==len(books):
        if (r["returnYear"]!=r["year"] or r["returnBase"]!=r["returnPresent"]
                or r["returnBase"]>r["depositors"] or r["returnEver"]):
            return False
    elif r["returnYear"] or r["returnBase"]:
        return False
    if "coverStart" not in r:
        return not any(b.get("saverStart") for b in books) and not any(
            r[k] for k in ("placed","rushClaims","depositLoss","coverPaid","uninsuredLoss","depositYield"))
    if sum(b["priorNotes"] for b in books)>100*previous.get("regularDebt",0):
        return False
    for j,b in enumerate(books):
        original = previous.get("lenders")
        if original:
            prior = original[j]
            if (prior["deposits"]!=b["openMoney"] or prior["reserves"]!=b["openReserves"]
                    or prior["closed"] and b["saverStart"]):
                return False
        if b["saverOpening"]!=(prior["saverCarry"] if original else 0):
            return False
        held = b["saverCarry"]
        change = held-b["saverOpening"]
        if not (0<=b["estateExit"]<=b["saverOpening"] and b["saverNew"]>=0
                and b["saverStart"]==b["saverOpening"]-b["estateExit"]+b["saverNew"]
                and 0<=held<=min(b["cash"],b["deposits"],b["saverStart"]-b["firstClaims"]-b["laterClaims"])
                and not (held and (b["closed"] or b["capital"]<=0 or r["depositYears"]==1))):
            return False
        claims = b["firstClaims"]+b["laterClaims"]
        if not (0<=b["firstPaid"]==min(b["firstClaims"],b["queueCash"])
                and b["firstPaid"]<=b["withdrawn"]==min(b["queueCash"],claims)
                and 0<=b["withdrawn"]<=claims<=b["saverStart"]
                and b["queueCash"]==(b["openReserves"]+b["saverStart"]-b["saverOpening"]-b["priorNotes"])//100*100
                and 0<=b["purchasedNotes"]<=b["saverStart"]*(20,40,60)[j]//100
                and b["priorNotes"]==b["originalNotes"]+b["purchasedNotes"]
                and b["saverStart"]==b["withdrawn"]+b["depositRecovery"]+b["writeDown"]+held
                and 0<=b["insurance"]<=b["policyClaims"]<=b["writeDown"]<=b["saverStart"]-b["withdrawn"]
                and b["policyClaims"]<=b["clients"]*r["insuredLimit"]*100
                and 0<=b["saverYield"]<=min(b["coupon"],(b["depositRecovery"]+held)//100)
                and 0<=b["saverHarm"]<=b["clients"] and 0<=b["pendingCount"]<=b["rushCount"]<=b["clients"]
                and b["deposits"]==b["openMoney"]+b["advances"]-b["repayments"]+change
                and b["reserves"]==b["openReserves"]+b["receipts"]+b["coupon"]+b["recovery"]
                    -b["noteLoss"]+b["injection"]+b["writeDown"]-b["saverYield"]+change):
            return False
    sums = {"depositOpening":"saverOpening","releasedEarly":"estateExit","newDeposits":"saverNew",
            "locked":"saverCarry","placed":"saverStart","rushPaid":"withdrawn","matured":"depositRecovery",
            "depositLoss":"writeDown","claimedCover":"policyClaims","coverPaid":"insurance",
            "depositYield":"saverYield"}
    counts = {"depositors":"clients","rushPeople":"rushCount","waiting":"pendingCount","saversHit":"saverHarm"}
    return (all(100*r[key]==sum(b[field] for b in books) for key,field in sums.items())
            and all(r[key]==sum(b[field] for b in books) for key,field in counts.items())
            and 100*r["rushClaims"]==sum(b["firstClaims"]+b["laterClaims"] for b in books)
            and 0<=r["rushQueued"]==r["rushClaims"]-r["rushPaid"]
            and r["coverStart"]==previous.get("coverLeft",r["coverStart"])
            and r["coverPaid"]==min(r["claimedCover"],r["coverStart"])==r["coverStart"]-r["coverLeft"]
            and r["uninsuredLoss"]==r["depositLoss"]-r["coverPaid"]
            and r["depositOpening"]==previous.get("locked",0)
            and r["placed"]==r["rushPaid"]+r["matured"]+r["uninsuredLoss"]+r["coverPaid"]+r["locked"]
            and r["sectors"].get("accountAdjustment",0)==100*(r["depositLoss"]-r["depositYield"])
            and r["sectors"].get("insuranceFund",0)==-100*r["coverPaid"])


def staffed(r):
    mode,unit = r["careMode"],r["careOverhead"]
    cap,limit = r["careBudget"],r["issueLimit"]
    authorized = cap if limit is None else min(cap,max(0,r["careOpening"]+limit))
    if not (mode in (1,2,3,4) and 0<unit and 0<r["careWage"] and 0<=cap
            and (mode!=1 or cap==0) and (mode==2 or r["careAdded"]==0)
            and (mode in (3,4) or r["careDiscount"]==0)
            and r["fundingCash"]==r["careOpening"]-r["carePublic"]+r["industrialNet"]+r["tax"]
            and 0<=r["careUnused"]==authorized-r["carePublic"]<=r["careAuthorized"]==authorized
            and r["carePublic"]==r["careDiscount"]+r["careExpansion"]
            and r["careExpansion"]==unit*r["careAdded"]
            and 0<=r["careNoRequest"]<=r["careShortHomes"]<=r["homes"]
            and bool(r["careShortHomes"])==bool(r["timeShort"])
            and 0<=r["careHelped"]<=r["careBuyers"] and bool(r["careHelped"])==bool(r["careDiscount"])
            and 0<=12*r["careStaff"]<=r["careStaffHours"]<=1800*r["careStaff"]
            and r["careStaff"]<=r["employees"] and r["careStaffHours"]<=r["workHours"]
            and 0<=r["carePayroll"]==r["careStaffHours"]*r["careWage"]<=r["payroll"]
            and r["careInputs"]==unit*(r["nurseryUsed"]+r["nannyUsed"]+r["careAdded"])
            and r["sectors"].get("careSupplies")==100*r["careInputs"]
            and 0<=r["careSurplus"]==r["careReceipts"]-r["carePayroll"]-r["careInputs"]):
        return False
    fields = ("base","available","capacity","used","demand","shifts","added",
              "payroll","inputs","paid","discount","receipts")
    remaining = None
    hours = added = aid = 0
    for key,b in sorted(r["providers"].items(),key=lambda x:(x[1]["rate"],x[0]!="nursery")):
        ratio = 5 if key=="nursery" else 1
        if (b["ratio"]!=ratio or b["rate"]<unit+(r["careWage"]+ratio-1)//ratio
                or len({len(b[k]) for k in fields})!=1 or sum(b["paid"])!=r[key+"Paid"]
                or 12*sum(b["used"])!=r[key+"Used"]
                or (remaining is not None and b["available"]!=remaining)):
            return False
        remaining = []
        for values in zip(*(b[k] for k in fields)):
            base,available,capacity,used,wanted,shifts,more,pay,cost,paid,discount,total = values
            if (min(values)<0 or capacity!=min(base+more,available*ratio)
                    or more!=max(0,used-base) or shifts!=min(capacity,wanted)//ratio or used!=shifts*ratio
                    or pay!=12*shifts*r["careWage"] or cost!=12*(used+more)*unit
                    or paid+discount!=12*b["rate"]*used or total!=paid+discount+12*more*unit
                    or (mode==3 and discount>paid) or total<pay+cost):
                return False
            remaining.append(available-shifts)
            hours += 12*shifts
            added += 12*more
            aid += discount
    return (set(r["providers"])=={"nursery","nanny"} and hours==r["careStaffHours"]
            and added==r["careAdded"] and aid==r["careDiscount"])


def services(r):
    if (r["nurseryPaid"]+r["nannyPaid"]+r.get("carePublic",0)!=r["careReceipts"]
            or r["sectors"].get("childcare",0)!=100*r.get("careSurplus",r["careReceipts"])
            or not 0<=r["skilled"]<=r["trainees"] or not r["skilled"]<=r["skillGain"]<=12*r["skilled"]
            or r["skillGain"]>6*r["skilled"] and not r["courseScale"]
            or not 0<=r["careWaiting"]<=r["homes"] or not 0<=r["careBuyers"]<=r["homes"]):
        return False
    if "providers" not in r:
        return not any(r[k] for k in ("careBuyers","careWaiting","nurseryUsed","nannyUsed","nurseryPaid","nannyPaid"))
    if (r["careBuyers"]>0)!=(r["careReceipts"]>0):
        return False
    if r.get("careMode"):
        return staffed(r)
    for name in ("nursery","nanny"):
        book = r["providers"][name]
        if (book["rate"]<1 or len({len(book[k]) for k in ("used","capacity","demand","receipts")})!=1
                or r[name+"Used"]!=12*sum(book["used"]) or r[name+"Paid"]!=sum(book["receipts"])):
            return False
        for used,limit,requested,earned in zip(book["used"],book["capacity"],book["demand"],book["receipts"]):
            if not (0<=used==min(limit,requested) and earned==12*used*book["rate"]):
                return False
    return True


def income_balances(r):
    if (r["income"]!=r["payroll"]+r["pensions"]+r["continuedOther"]
            or not 0<=r["outsidePay"]<=r["payroll"]
            or min(r["pensions"],r["continuedOther"])<0
            or r["sectors"].get("outsideIncome",0)!=-100*r["continuedOther"]):
        return False
    if r["year"]!=2027:
        return True
    report = r["incomeBridge"]
    if not (0<=r["incomeJumps"]==report["largeChanges"]<=report["comparable"]==r["incomeComparable"]):
        return False
    for key in ("accounts","focus","tenants","stable","fixedJobs"):
        row = report[key]
        if row is None:
            continue
        if (row["prior"]!=row["focal"]+row["other"] or row["gross"]!=row["prior"]+row["growth"]
                or row["gross"]!=row["local"]+row["external"]+row["site"]+row["pension"]+row.get("continuedOther",0)):
            return False
        if "openPay" in row and row["other"]!=sum(row[k] for k in ("openPay","openPension","openOther","unassigned")):
            return False
    return True


def outlook(r):
    if not r.get("outlook"):
        return True
    people = r["forecastPeople"]
    expected,actual = r["forecastHours"],r["observedHours"]
    if (r["outlook"] not in (1,2) or not r["timeBudget"]
            or not 0<=r["choseWork"]<=r["reconsidered"]<=r["courseAtRisk"]<=people<=sum(r["strategies"])
            or not 0<=expected<=r["timeBudget"] or not 0<=actual<=r["workHours"]-r.get("careStaffHours",0)
            or not abs(expected-actual)<=r["forecastError"]<=expected+actual
            or not 0<=r["careMoved"]<=r["careUsed"] or r["careMoved"]%12
            or not 0<=r["careAdjusted"]<=min(sum(r["strategies"]),2*r["careMoved"]//12)
            or bool(r["careMoved"])!=bool(r["careAdjusted"])
            or (r["outlook"]==1 and r["careMoved"])
            or (not people and (actual or expected or r["careMoved"]))
            or (r["year"]==2027 and people)):
        return False
    case = r["outlookCase"]
    if bool(case)!=bool(r["courseAtRisk"] or r["careMoved"]):
        return False
    decision = (r.get("profile") or {}).get("decision")
    if decision and (not decision.get("outlook") or decision["outlook"]["chosen"]!=decision["plan"]):
        return False
    for x in (case,decision and decision["outlook"]):
        if not x:
            continue
        if (not 0<=x["observations"]<=r["year"]-2027
                or not 0<=x["lost"]<=min(x["available"],x["forecast"])
                or not 0<=x["cost"]<=x["pay"]
                or x["cost"]!=(x["lost"]*x["pay"]+x["forecast"]//2)//max(1,x["forecast"])
                or (not x["eligible"] and x["lost"])
                or (not x["observations"] and (x["forecast"] or x["pay"] or x["eligible"]))
                or x["penalty"]!=round(12*x["cost"]/(1200+x["cost"]),2)
                or abs(x["careChange"])>r["careMoved"]
                or (x["without"]!=x["chosen"] and (x["without"]!=1 or not x["cost"]))):
            return False
    return True


def life(previous,r):
    if not services(r) or not income_balances(r) or not outlook(r):
        return False
    if r["timeBudget"]:
        fields = ("workHours","siteHours","awayHours","freeHours","studyUsed","careUsed")
        if (any(r[k]<0 for k in fields) or sum(r[k] for k in fields)!=r["timeBudget"]
                or r["careUsed"]+r["timeShort"]+r["nannyUsed"]+r["nurseryUsed"]!=r["careNeeded"] or r["timeShort"]<0
                or r["workHours"]!=sum(m["hours"] for m in r["months"])+r["externalHours"]+r.get("careStaffHours",0)
                or (r.get("careMode") and r["careOpening"]!=previous["budget"]+r["inheritTax"]+r["unclaimed"])
                or not 0<=r["workStudents"]<=r["timeStudents"]==r["trainees"]):
            return False
    elif any(r[k] for k in ("workStudents","timeRefused","careUsed","timeShort","studyUsed","workHours","freeHours")):
        return False
    if not (r["startWealth"]==previous.get("endWealth",r["startWealth"])
            and r["startWealth"]+r["wealthChange"]==r["endWealth"] and r["wealthError"]==0
            and 0<=r["newNegative"]<=r["negative"]<=r["homes"]
            and r["gained"]+r["fell"]+r["unchanged"]==r["matchedHomes"]<=min(previous["homes"],r["homes"])):
        return False
    profile = r["profile"]
    if profile and profile["balance"]["closing"]!=profile["wealth"]:
        return False
    for b in (r["riseCase"],r["dropCase"],r.get("inspected"),profile and profile["balance"]):
        if b and (b["opening"]!=sum(b["start"].values()) or b["closing"]!=sum(b["end"].values())
                  or b["closing"]-b["opening"]!=b["change"] or b["change"]!=sum(b["flows"].values())):
            return False
    return True


def appropriations(r):
    """Reconstruct the maximum award from observed resources and voted priorities."""
    cap = min(r["tax"],r["auditRequested"])
    aid = r["aidRequested"]
    priority = r["spendingPriority"]
    if r["issueLimit"] is None:
        reserve = cap if priority else 0
    else:
        total = max(0,r["fundingCash"]+r["issueLimit"])
        reserve = min(total,cap) if priority else 0
        if priority == 1 and total < cap + aid:
            reserve = total*cap//(cap+aid)
        aid = min(aid,total-reserve)
    return (r["aid"] == aid and r["auditReserve"] == reserve
            and r["auditAvailable"] <= min(cap,r["tax"]-r["evasionLoss"])
            and (not priority or r["auditAvailable"] == min(reserve,r["tax"]-r["evasionLoss"])))


def court_balances(previous,r):
    """Reconstruct both queues, finality, appeals and payments from the annual record."""
    if not r.get("courtMode"):
        return r["lateConvicted"]<=r["lateInvestigated"] and not r.get("courtCost")
    from .court import FIELDS
    heard,reviewed = r["trialHeard"],r["appealHeard"]
    first,final = r["firstConvicted"],r["finalConvicted"]
    if (r["courtMode"] not in (1,2) or any(r[k]<0 for k in FIELDS)
            or r["convicted"] or r["fines"] or r["restored"]
            or not r["courtCost"]==r["trialCost"]+r["appealCost"]<=r["courtLimit"]<=r["auditAvailable"]
            or r["trialCost"]!=1000*heard or r["appealCost"]!=1500*reviewed
            or not r["mistakenFiled"]<=r["courtFiled"]==r["investigated"]+r["lateInvestigated"]
            or previous.get("trialPending",0)!=heard+r["trialExpired"]+r["trialUnavailable"]+r["trialPending"]-r["courtFiled"]
            or r["trialPending"]<r["courtFiled"]
            or previous.get("appealPending",0)!=reviewed+r["appealExpired"]+r["appealUnavailable"]+r["appealPending"]-r["appealFiled"]
            or r["appealPending"]<r["appealFiled"] or r["appealFiled"]>heard
            or (r["courtMode"]==1 and (r["appealPending"] or reviewed))
            or not r["wrongFirst"]<=first<=heard or not r["wrongFirst"]<=r["firstErrors"]<=heard
            or not r["defenceAppeals"]<=min(first,r["appealFiled"])
            or r["appealFiled"]-r["defenceAppeals"]>heard-first
            or not r["reversed"]==r["corrected"]+r["introduced"]<=reviewed
            or not r["wrongCleared"]<=r["corrected"]<=r["appealErrorsBefore"]<=reviewed
            or not r["appealErrorsAfter"]==r["appealErrorsBefore"]-r["corrected"]+r["introduced"]<=reviewed
            or r["introduced"]>reviewed-r["appealErrorsBefore"]
            or r["finalCases"]!=heard-r["appealFiled"]+reviewed
            or not r["wrongFinal"]<=final==r["lateConvicted"]<=r["finalCases"]
            or not first-r["defenceAppeals"]<=final<=first-r["defenceAppeals"]+reviewed
            or r["falseAcquittals"]>r["finalCases"]-final
            or r["delayYears"]<r["finalCases"]+reviewed
            or r["lateRestored"]>r["restitutionDue"] or not r["wrongFines"]<=r["lateFines"]<=r["fineDue"]
            or r["restitutionDue"]+r["fineDue"]!=r["uncollected"]+r["lateRestored"]+r["lateFines"]
            or (not final and (r["fineDue"] or r["restitutionDue"]))
            or (not r["wrongFinal"] and r["wrongFines"])
            or r["removed"]!=r["lateRemoved"] or r["removed"]>final-r["wrongFinal"]
            or r["courtBans"]!=r["newBans"] or r["courtBans"]>final-r["wrongFinal"]):
        return False
    for x in r["courtCases"]:
        if (not x["year"]<=x["filed"]<x["trial"]<=r["year"]
                or x["mistaken"]!=(x["actor"]!=x["person"])
                or x["appeal"]!=(r["year"] if x["trial"]<r["year"] else None)
                or x["status"]!=("appealed" if x["proved"] is None else "convicted" if x["proved"] else "acquitted")
                or (not x["proved"] and (x["returned"] or x["fine"]))
                or (x["mistaken"] and x["returned"]) or not 0<=x["returned"]<=x["amount"]):
            return False
    return True


def docket_balances(previous,r):
    opening = previous.get("pendingCases",0)
    checked = r["investigated"]+r["lateInvestigated"]
    return (court_balances(previous,r) and 0<=r["lateInvestigated"]<=opening and r["lateConvicted"]>=0
            and 0<=r["latePublicRestored"]<=r["lateRestored"] and r["lateFines"]>=0
            and min(r["pendingCases"],r["expiredCases"],r["unavailableCases"])>=0
            and (r["oldestCase"] is None)==(r["pendingCases"]==0)
            and opening+r["casesReported"]==checked+r["pendingCases"]+r["expiredCases"]+r["unavailableCases"]
            and r["auditCost"]==1500*checked+r.get("courtCost",0)
            and r["justiceNet"]==r["publicRestored"]+r["fines"]+r["latePublicRestored"]+r["lateFines"]
                -r["publicLoss"]-r["auditCost"])


def credit(previous,r):
    limit = r["publicLimit"]
    banks = r["lenders"]
    if limit is not None:
        regular = previous.get("regularDebt",min(r["noteOpening"],limit))
        due = 4*regular+8*(r["noteOpening"]-regular)
        available = min(limit,r["noteOpening"]*r["rolloverRate"]//100) if r["rollRestricted"] else limit
        if (round(100*r["governmentInterest"])!=due or r["issueLimit"]!=available or
                r["regularDebt"]!=min(r["publicDebt"],r["issueLimit"])):
            return False
    if "lenders" in previous and any(
            old["notes"]!=new.get("originalNotes",new["priorNotes"]) or old["loans"]!=new["prior"] or old["capital"]!=new["equity"]
            for old,new in zip(previous["lenders"],banks,strict=True)):
        return False
    return (appropriations(r) and life(previous,r) and resolution(previous,r) and reserves(r) and goal_budget(r) and personal_accounts(previous,r)
            and r["noteOpening"]==max(0,-previous["budget"])
            and r["publicDebt"]==r["noteOpening"]+r["publicDraw"]-r["publicRepaid"]-r["stateDefault"]==max(0,-r["budget"])
            and r["regularDebt"]+r["emergencyDebt"]==r["localDebt"]+r["outsideDebt"]==r["publicDebt"]
            and r["aid"]+r["aidDenied"]==r["aidRequested"] and r["aidDenied"]>=0
            and r["credit"]+r["debt"]==previous["credit"]+previous["debt"]+r["mortgageRetained"]-r["bankLoss"]
            and r["mortgageRecovered"]+r["bankLoss"]==r["written"]
            and sum(b["notes"] for b in banks)==r["localDebt"]*100
            and sum(b["coupon"] for b in banks)==round(r["localInterest"]*100)==sum(m["localInterest"] for m in r["months"])
            and sum(b["loans"] for b in banks)==r["months"][-1]["loans"]
            and all(b["cash"]>=0 and b["cash"]+b["notes"]+b["loans"]==b["capital"]+b["deposits"]
                    and b["prior"]+b["advances"]-b["repayments"]-b["losses"]==b["loans"]
                    and b["equity"]+b["receipts"]+b["coupon"]+b["recovery"]-b["losses"]-b["noteLoss"]+b["injection"]
                    +b.get("writeDown",0)-b.get("saverYield",0)==b["capital"]
                    and b["coupon"]*100==b["priorNotes"]*4 and 0<=b["recovery"]<=b["losses"] for b in banks))


def application_balances(previous,r):
    opening = previous.get("rentWaiting",0)
    office = r.get("rentOffice")
    if not office:
        return (r.get("rentCancelled",0)==opening
                and r.get("rentQualified",0)==r.get("rentEligible",0)
                and r.get("rentPotential",0)==r.get("rentClaim",0)
                and not any(r.get(k,0) for k in ("rentWaiting","rentReviewed","rentApplicants",
                    "rentRefused","rentUnfiled","rentDeparted","rentIncomplete","rentLate",
                    "rentIncomeChanged","rentUnitChanged")))
    late = r["rentLate"]
    reviewed = r["rentReviewed"]
    waiting = r["rentWaiting"]
    return (0<=r["rentDeparted"]<=opening==office["opening"] and r["rentCancelled"]==0
            and opening+r["rentApplicants"]==reviewed+waiting+r["rentDeparted"]
            and 0<=r["rentApplicants"]<=r["rentQualified"]<=r["rentAssessment"]["burdened"]
            and 0<=reviewed==min(office["capacity"],office["ready"])<=office["ready"]<=reviewed+waiting
            and reviewed==r["rentEligible"]+r["rentRefused"]
            and r["rentRefused"]==office["contract"]+office["burden"]+office["target"]+r["rentIncomplete"]
            and min(office["contract"],office["burden"],office["target"],r["rentIncomplete"],
                    office["waitingAmount"],office["unfiledAmount"],office["incompleteAmount"])>=0
            and max(r["rentIncomeChanged"],r["rentUnitChanged"],office["revised"])<=late<=reviewed
            and min(r["rentIncomeChanged"],r["rentUnitChanged"],office["revised"],late)>=0
            and office["revised"]<=r["rentEligible"] and late<=office["waitYears"]
            and 0<=r["rentUnfiled"]<=office["unfiledAmount"] and r["rentIncomplete"]<=office["incompleteAmount"]
            and 0<=r["rentQualified"]-r["rentEligible"]-r["rentUnfiled"]-r["rentIncomplete"]<=waiting
            and r["rentPotential"]==r["rentClaim"]+office["waitingAmount"]+office["unfiledAmount"]
                +office["incompleteAmount"]<=r["rentAssessment"]["gap"])


def rent_aid_balances(r):
    b = r["benefits"].get("rent_aid")
    a = r.get("rentAssessment")
    if b is None:
        return a is None and not any(r.get(k,0) for k in (
            "rentClaim","rentAid","rentDenied","rentEligible","rentFunded","rentCovered"))
    if not a:
        return False
    records = [a["example"],*(item.get("rentAid") for item in (r.get("profile"),r.get("inspected")) if item)]
    for item in records:
        if item is None:
            continue
        due = max(0,item["annual"]-(item["gross"]*a["share"]+99)//100)
        p = item.get("application")
        potential = min(due,item["ceiling"])
        if bool(p)!=bool(r.get("rentOffice")):
            return False
        if p and (p["potential"]!=potential or (p["status"]=="approved")!=(item["claim"]>0)):
            return False
        if not (item["share"]==a["share"] and (item["tenant"] or not item["annual"])
                and 0<=item["ceiling"]<=a["maximum"] and item["gap"]==due
                and 0<=item["paid"]<=item["claim"]==(potential if not p or p["status"]=="approved" else 0)):
            return False
    return (0<=a["share"]<=100 and 0<a["maximum"]<=36000
            and bool(a["example"])==bool(r["rentEligible"])
            and 0<=r["rentCovered"]<=r["rentFunded"]==b["fundedHomes"]<=r["rentEligible"]==b["homes"]
            <=a["burdened"]<=a["tenants"]<=r["homes"] and b["homes"]<=b["people"]<=r["population"]
            and r["rentFunded"]<=r["rentAid"]==b["amount"]<=r["aid"]
            and 0<=r["rentDenied"]<=r["aidDenied"]
            and r["rentClaim"]==b["requested"]==r["rentAid"]+r["rentDenied"]<=a["gap"]
            and r["rentEligible"]<=r["rentClaim"]<=a["maximum"]*r["rentEligible"])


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
        justice=(docket_balances(previous,r) and r["crimes"]==r["civilianCases"]+r["corruption"]
                 and 0<=r["purchases"]==r["purchaseApplicants"]-r["creditDenied"]<=r["purchaseEligible"]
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
                   and rent_aid_balances(r) and application_balances(previous,r)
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


def warnings(previous, r):
    """Observable stress signals, independent of hard accounting failures."""
    signals = []
    if r["casesReported"]+previous.get("pendingCases",0)>r["unavailableCases"] and not (r["investigated"]+r["lateInvestigated"]):
        signals.append("noInvestigations")
    if r.get("trialExpired") or r.get("appealExpired"):
        signals.append("courtExpired")
    if r["expiredCases"]:
        signals.append("casesExpired")
    if r["aidDenied"]:
        signals.append("unfundedAid")
    if r["emergencyDebt"]:
        signals.append("emergencyDebt")
    if r["stateDefault"]:
        signals.append("stateDefault")
    if r["banksClosed"] == len(r["lenders"]):
        signals.append("noBanks")
    if 2*r["stressed"] >= r["homes"] and r["homes"]:
        signals.append("massArrears")
    if previous.get("income") and abs(r["income"]-previous["income"])*4 >= previous["income"]:
        signals.append("incomeShift")
    return signals


def review(rows,layout):
    checks = [check_year(a,b,layout) for a,b in zip(rows,rows[1:])]
    return dict(checks=checks,total=sum(checks),months=12*len(checks),
                gaps=sum(r["hiddenBySplit"]>0 and not r["consolidated"] for r in rows[1:]),
                shortages=sum(r["unsold"]>0 for r in rows[1:]),
                deficits=sum(r["publicDebt"]>0 for r in rows[1:]))
