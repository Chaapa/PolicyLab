"""Regional catalog and immutable district layouts. Only registered adapters run."""
from dataclasses import dataclass
from pathlib import Path
import json
import re

ROOT = Path(__file__).resolve().parents[2]
REGIONS = ROOT / "data" / "regions"
DEFAULT_REGION = "US-CO"
ENGINE_REGIONS = frozenset({DEFAULT_REGION})


@dataclass(frozen=True)
class District:
    code: str
    name: str
    local: str
    jobs: int
    house: int
    first: int
    second: int

    def __post_init__(self):
        if (not all(isinstance(s,str) and s.strip() for s in (self.code,self.name,self.local))
                or type(self.jobs) is not int
                or any(type(n) is not int or n<0 for n in (self.house,self.first,self.second))):
            raise ValueError("Invalid district or seat allocation")


@dataclass(frozen=True)
class Layout:
    districts: tuple[District, ...]
    committee: int

    def __post_init__(self):
        if (not isinstance(self.districts,tuple) or not self.districts
                or any(not isinstance(d,District) for d in self.districts)
                or len({d.code for d in self.districts})!=self.size
                or len({d.name for d in self.districts})!=self.size
                or type(self.committee) is not int or not 1<=self.committee<=self.house
                or not self.senate):
            raise ValueError("Invalid legislative layout")

    @property
    def size(self):
        return len(self.districts)

    @property
    def house(self):
        return sum(d.house for d in self.districts)

    @property
    def senate(self):
        return sum(d.first+d.second for d in self.districts)

    def seats(self,key):
        return tuple(getattr(d,key) for d in self.districts)

    @classmethod
    def parse(cls, raw):
        try:
            return cls(tuple(District(**d) for d in raw["districts"]),raw["committee"])
        except (KeyError,TypeError) as exc:
            raise ValueError("Incomplete district layout") from exc


@dataclass(frozen=True)
class Region:
    code: str
    name: str
    year: int
    enabled: bool
    laws: Path
    people: Path
    layout: Layout | None = None

    @property
    def parent(self):
        return self.code.rpartition("-")[0] or None


def catalog(root=REGIONS):
    """Use directory segments as unique IDs at country, state and city levels."""
    items = {}
    root = Path(root)
    for manifest in sorted(root.rglob("region.json")):
        folder = manifest.parent
        parts = folder.relative_to(root).parts
        code = "-".join(parts)
        record = json.loads(manifest.read_text(encoding="utf-8"))
        if (not parts or code!=record["code"] or code=="WORLD" or code in items
                or any(not re.fullmatch(r"[A-Za-z0-9_]+",s) for s in parts)
                or not manifest.resolve().is_relative_to(root.resolve())):
            raise ValueError(f"Region mismatch at {manifest}")
        if (record["laws"]!="laws" or record["population"]!="population"
                or type(record["simulation"]) is not bool or type(record["year"]) is not int):
            raise ValueError("Invalid regional directory or metadata")
        layout = Layout.parse(record["layout"]) if "layout" in record else None
        items[code] = Region(code, record["name"], record["year"], record["simulation"],
                             folder / "laws", folder / "population",layout)
    return items


def law_folders(scope, root=REGIONS):
    """Look up a scope and its descendants without matching partial IDs."""
    records = catalog(root)
    matched = [r.laws for key,r in records.items()
               if scope=="WORLD" or key==scope or key.startswith(scope+"-")]
    if not matched:
        raise ValueError("No matching regional corpus")
    return matched


def available_models(root=REGIONS):
    """Catalog entries alone never enable an unsupported simulation."""
    return [dict(id=r.code, name=r.name, year=r.year) for r in catalog(root).values()
            if r.enabled and r.code in ENGINE_REGIONS]


def select(scope=DEFAULT_REGION):
    region = catalog().get(scope)
    if not region or not region.enabled or scope not in ENGINE_REGIONS or not region.layout:
        raise ValueError("This territory has no configured simulation.")
    return region


ACTIVE = select()
