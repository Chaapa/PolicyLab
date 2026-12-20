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
              fine=(0, 500), citizen=(0, 500), official=(0, 500), ban=(0, 50))
INITIAL = Conditions()


def model_id():
    """Identify both code and opening data, including the program and ballot rules."""
    files = [*Path(__file__).parent.glob("*.py"), *(ROOT/"policylab/state").glob("*.py"),
             ROOT/"policylab/population.py", ROOT/"tools/society_study.py",
             ACTIVE.people/"cells.csv", ACTIVE.people/"person-model.json",
             ACTIVE.people/"evidence.json", ACTIVE.laws/"statutes.json"]
    signature = sha256()
    for path in sorted(files):
        signature.update(path.relative_to(ROOT).as_posix().encode())
        signature.update(path.read_bytes().replace(b"\r\n", b"\n"))
    return signature.hexdigest()
