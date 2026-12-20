"""Typed policy instruments, with explicit legal scope and counterfactual ranges."""
from dataclasses import dataclass, fields, replace
from functools import lru_cache

from .library import ARCHIVE, DATA, INDEX, ORIGIN, build_index, texts_for


@dataclass(frozen=True)
class Instrument:
    label: str
    domain: str
    citation: str
    unit: str
    low: int
    high: int
    scope: str
    anchor: str = ""

    @property
    def url(self):
        if not self.citation:
            return ""
        number = self.citation.split("-")[0] if "-" in self.citation else "00"
        return f"{ORIGIN}crs2026-title-{number.zfill(2)}.htm"


RULES = {
    "wage": Instrument("Minimum wage", "Work", "Art. XVIII §15", "cents/hour", 0, 5000,
        "2026 statewide adult non-tipped rate from CDLE. Municipal floors and special coverage excluded.",
        "cost of living increases"),
    "sharing": Instrument("Worker profit sharing", "Work", "", "bp", 0, 10000,
        "Share positive monthly profit after corporate tax equally among filled positions before owner distributions. Whole cents only. No extra personal tax in this scenario."),
    "sick": Instrument("Paid sick leave", "Work", "8-13.3-403", "hours/year", 0, 160,
        "One hour per 30 worked, current employer only. No emergency supplement.",
        "forty-eight hours"),
    "premium": Instrument("Family leave premium", "Work", "8-13.3-507", "bp", 0, 500,
        "2026 public-plan contributions. Employee pays half. Employer share applies at 10 staff. Benefits outside the model.",
        "eighty-eight hundredths"),
    "income": Instrument("Personal income tax", "Tax", "39-22-104", "bp", 0, 2000,
        "General rate on a proxy for modified taxable income. No federal filing, refundable credits or temporary adjustments.",
        "four and forty one-hundredths"),
    "business": Instrument("Corporate income tax", "Tax", "39-22-301", "bp", 0, 3000,
        "General rate on positive cumulative modeled income of C corporations. No apportionment or prior-year losses.",
        "four and forty one-hundredths"),
    "sales": Instrument("Retail sales tax", "Tax", "39-26-106", "bp", 0, 1500,
        "Taxable nonfood retail basket only. Local rates and exemptions excluded.",
        "two and ninety one-hundredths"),
    "deposit": Instrument("Maximum security deposit", "Housing", "38-12-102.5", "% of one rent", 0, 400,
        "New ordinary residential leases. Owners request up to two months. Existing deposits are protected assets.",
        "two monthly rent payments"),
    "screen": Instrument("Income screening ceiling", "Housing", "38-12-904", "% of rent", 0, 400,
        "New unsubsidized leases. Landlords apply the permitted income screen to annualized current income.",
        "two hundred percent"),
    "late": Instrument("Allow rent late charges", "Housing", "38-12-105", "switch", 0, 1,
        "One disclosed, noticed charge on each new personal rent shortfall after seven days. No interest or eviction.",
        "seven calendar days"),
    "frequency": Instrument("Rent increase interval", "Housing", "38-12-702", "months", 1, 36,
        "Minimum interval for continuing tenancies. Annual review schedule in the model.",
        "twelve-month period"),
    "rent_growth": Instrument("Renewal increase ceiling", "Housing", "", "bp", 0, 10000,
        "Proposed percentage ceiling at renewal. 100% is effectively unconstrained here."),
    "child": Instrument("Child allowance", "Budget", "", "USD/child/month", 0, 1500,
        "New state payment per dependent child. Financed by the change in the public balance."),
    "hiring": Instrument("Small employer payroll credit", "Budget", "", "USD/worker/month", 0, 1500,
        "New monthly payment for each filled position at employers with fewer than ten reference staff."),
    "dividend": Instrument("Resident dividend", "Budget", "", "USD/resident/month", 0, 3000,
        "State-funded monthly payment for every resident, including children."),
    "senior": Instrument("Senior allowance", "Budget", "", "USD/senior/month", 0, 3000,
        "State-funded monthly payment for each person aged 65 or older."),
    "entry": Instrument("Additional retail competitors", "Competition", "", "% of initial firms", 0, 100,
        "New employers and shops financed externally at the policy start date. A competition experiment."),
}
WAGE_SOURCE = "https://cdle.colorado.gov/sites/cdle/files/2026_comps_order_poster_russian_accessible.pdf"


@dataclass(frozen=True)
class Policy:
    wage: int = 1516
    sharing: int = 0
    sick: int = 48
    premium: int = 88
    income: int = 440
    business: int = 440
    sales: int = 290
    deposit: int = 200
    screen: int = 200
    late: int = 1
    frequency: int = 12
    rent_growth: int = 10_000
    child: int = 0
    hiring: int = 0
    dividend: int = 0
    senior: int = 0
    entry: int = 0

    def __post_init__(self):
        for f in fields(self):
            value = getattr(self, f.name)
            r = RULES[f.name]
            if type(value) is not int or not r.low <= value <= r.high:
                raise ValueError(f"{r.label} must be an integer in [{r.low}, {r.high}]")

    def amend(self, changes):
        if not isinstance(changes, dict) or set(changes) - RULES.keys():
            raise ValueError("Unsupported bill. Choose defined instruments and integer values.")
        return replace(self, **changes)


BASE = Policy()
PACKAGES = {
    "Workers and tenants": dict(wage=1900, deposit=100, rent_growth=300, late=0),
    "Higher wage floor": dict(wage=2000),
    "Tenant protection": dict(deposit=50, screen=150, rent_growth=200, late=0),
    "Tax shift": dict(income=350, business=720, sales=400),
    "Family budget": dict(child=250, premium=110, sick=80, income=550),
    "Small business support": dict(hiring=350, business=350),
    "Market entry": dict(entry=20),
    "Resident dividend": dict(dividend=75, income=580),
    "Senior support": dict(senior=250, business=550),
    "No change": {},
}


@lru_cache(maxsize=3)
def verify_sources(stamp):
    """Stop if the local edition lacks a referenced passage. Never parse code from a law."""
    texts = texts_for(spec.citation for spec in RULES.values() if spec.citation)
    missing = [spec.citation for spec in RULES.values()
               if spec.citation and spec.anchor not in texts[spec.citation].casefold()]
    if missing:
        raise ValueError("Review source mappings for " + ", ".join(missing))
    return True


def check_edition():
    if not INDEX.exists():
        if not (DATA / ARCHIVE).is_file():
            raise FileNotFoundError("Run python -m policylab.state.inputs --fetch to prepare the Colorado inputs")
        build_index()
    return verify_sources(INDEX.stat().st_mtime_ns)
