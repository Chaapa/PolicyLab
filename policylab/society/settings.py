"""Initial conditions, not observations. One frozen set per paired experiment."""
from dataclasses import asdict, dataclass
from hashlib import sha256
from pathlib import Path

from ..state.library import ROOT
from ..state.regions import ACTIVE


@dataclass(frozen=True)
class Conditions:
    # Amounts per *opening household*. Capital is supplied once, not every year.
    cooperative: int = 100000
    mortgages: int = 25000
    offer: int = 90
    takeup: int = 67
    phase: int = 1
    oversight: int = 55
    audit: int = 10
    fine: int = 100
    citizen: int = 100
    official: int = 100
    ban: int = 4
    learning: int = 55
    peers: int = 35
    land: int = 150
    exports: int = 100
    imports: int = 100
    orders: int = 55
    loanRate: int = 8
    creditSupply: int = 100
    payrollRisk: int = 100
    contractRisk: int = 100
    crosscheck: int = 20
    debar: int = 2
    discipline: int = 65
    agenda: int = 0
    affiliate: int = 0
    filing: int = 25000
    companies: int = 8
    concentration: int = 100
    divorce: int = 15
    maintenance: int = 300
    arrivals: int = 3
    exits: int = 3
    auction: int = 0
    investorFund: int = 5000
    leverage: int = 50
    opaque: int = 0
    hiringCycle: int = 0  # annual reset, retained contracts, monthly matching
    funding: int = 0
    publicLimit: int = 15000
    shockYear: int = 2030
    shockYears: int = 2
    shockDepth: int = 0
    rollover: int = 100
    resolution: int = 0  # legacy, run-off, limited external recapitalization
    safetyFund: int = 100
    planning: int = 0  # annual, reserve, competing goals
    accountLimit: int = 0  # zero preserves the original aggregate deposit model
    panic: int = 0
    insuredLimit: int = 1000
    insurancePool: int = 300
    depositYears: int = 1
    timeHours: int = 0  # zero preserves the original schedule
    studyHours: int = 40
    careHours: int = 30
    reopenYears: int = 0  # full idle years before an attempt to restore a closed bank
    nurseryHours: int = 0  # monthly child-hours per 100 opening families in a district
    nannyHours: int = 0
    nurseryRate: int = 6
    nannyRate: int = 14
    courseScale: int = 0  # 1 scales skill increments with scheduled study hours
    purchaseMode: int = 0  # legacy goal bonus, flat benchmark, payment comparison
    spendingPriority: int = 0  # residual, proportional, protected investigations
    caseYears: int = 0  # additional years in which a reported case may be heard
    incomeLink: int = 0  # weight (%) of the ACS income-source handoff
    incomeCycle: int = 3  # cumulative with incomeLink: renewals, working weeks, care around shifts
    careMode: int = 0  # fixed slots, staffing, extra places, shared fee, uncovered hours
    careWage: int = 20  # dollars per staff hour, before the statutory floor
    careOverhead: int = 2  # operating inputs per child-hour
    careBudget: int = 100  # annual appropriation per opening household
    outlook: int = 0  # 1 prices the time lost to training, 2 also reserves expected shifts during care
    recentWeight: int = 50  # percent of last year's observation in the next forecast
    courtMode: int = 0  # immediate findings, trial, trial with a stay pending appeal
    courtShare: int = 55  # maximum share of available enforcement funds used for hearings
    courtYears: int = 2  # annual opportunities for each judicial stage
    appealRate: int = 40  # share of first judgments challenged by the losing side
    wrongSuspect: int = 10  # mistaken identification in single-actor civilian cases

    def __post_init__(self):
        for key, value in asdict(self).items():
            low, high = LIMITS[key]
            if type(value) is not int or not low <= value <= high:
                raise ValueError(f"{key} — допустимы целые значения от {low} до {high}.")

    @classmethod
    def parse(cls, values):
        if not isinstance(values, dict) or set(values) - LIMITS.keys():
            raise ValueError("Проверьте параметры начального состояния.")
        return cls(**values)


LIMITS = dict(cooperative=(0, 1000000), mortgages=(0, 1000000), offer=(0, 100),
              takeup=(0, 100), phase=(1, 25), oversight=(0, 100), audit=(0, 500),
              fine=(0, 500), citizen=(0, 500), official=(0, 500), ban=(0, 50),
              learning=(0, 100), peers=(0, 100), land=(0, 2000), exports=(25, 160),
              imports=(50, 250), orders=(0, 250), loanRate=(0, 36), creditSupply=(0, 200),
              payrollRisk=(0,500), contractRisk=(0,500), crosscheck=(0,100), debar=(0,50),
              discipline=(0,100), agenda=(0,1), affiliate=(0,1), filing=(0,10000000),
              companies=(1,64),concentration=(0,100),divorce=(0,200),maintenance=(0,3000),arrivals=(0,50),exits=(0,50),
              auction=(0,1),investorFund=(0,1000000),leverage=(0,80),opaque=(0,100),
              hiringCycle=(0,2),funding=(0,1),publicLimit=(0,1000000),
              shockYear=(2027,2076),shockYears=(1,50),shockDepth=(0,100),
              rollover=(0,100),resolution=(0,2),safetyFund=(0,1000000),planning=(0,2),
              accountLimit=(0,1000000),panic=(0,100),insuredLimit=(0,1000000),insurancePool=(0,1000000),
              depositYears=(1,5),timeHours=(0,240),studyHours=(1,120),careHours=(0,120),
              reopenYears=(0,5),nurseryHours=(0,30000),nannyHours=(0,30000),
              nurseryRate=(1,100),nannyRate=(1,100),courseScale=(0,1),
              purchaseMode=(0,2),spendingPriority=(0,2),caseYears=(0,5),incomeLink=(0,100),incomeCycle=(0,3),
              careMode=(0,4),careWage=(1,100),careOverhead=(1,50),careBudget=(0,10000),
              outlook=(0,2),recentWeight=(1,100),courtMode=(0,2),courtShare=(0,100),
              courtYears=(1,5),appealRate=(0,100),wrongSuspect=(0,100))
INITIAL = Conditions()

# One combined experiment. No shock, bailout, ownership cap or amendment is imposed.
FOUNDATION = Conditions(hiringCycle=2, auction=1, agenda=1, funding=1, resolution=1,
                        reopenYears=1, planning=2, accountLimit=2000, depositYears=3,
                        insurancePool=60, timeHours=180, careHours=60, nurseryHours=750,
                        nannyHours=300, courseScale=1, purchaseMode=2,
                        spendingPriority=2, caseYears=3)


def model_id():
    """Identify both code and opening data, including the program and ballot rules."""
    files = [*Path(__file__).parent.glob("*.py"), *(ROOT/"policylab/state").glob("*.py"),
             ROOT/"policylab/population.py", ROOT/"tools/society_study.py", ROOT/"tools/society_stress.py",
             ACTIVE.laws.parent/"region.json", ACTIVE.people/"cells.csv", ACTIVE.people/"person-model.json",
             ACTIVE.people/"evidence.json", ACTIVE.people/"income-sources.json", ACTIVE.laws/"statutes.json"]
    signature = sha256()
    for path in sorted(files):
        signature.update(path.relative_to(ROOT).as_posix().encode())
        signature.update(path.read_bytes().replace(b"\r\n", b"\n"))
    return signature.hexdigest()
