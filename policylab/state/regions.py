"""Jurisdiction routing. Reading a catalog never opens a law archive."""
from dataclasses import dataclass
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[2]
REGIONS = ROOT / "data" / "regions"
DEFAULT_REGION = "US-CO"


@dataclass(frozen=True)
class Region:
    code: str
    name: str
    year: int
    enabled: bool
    laws: Path
    people: Path


def catalog(root=REGIONS):
    items = {}
    for manifest in sorted(Path(root).glob("*/*/region.json")):
        record = json.loads(manifest.read_text(encoding="utf-8"))
        folder = manifest.parent
        code = f"{folder.parent.name}-{folder.name}"
        if code != record["code"] or not all(v.isalpha() for v in code.split("-")):
            raise ValueError(f"Region mismatch at {manifest.name}")
        if record["laws"] != "laws" or record["population"] != "population":
            raise ValueError("Invalid regional directory")
        items[code] = Region(code, record["name"], record["year"], record["simulation"],
                             folder / "laws", folder / "population")
    return items


def law_folders(scope, root=REGIONS):
    """Plan a state, country or worldwide lookup. Partial country coverage is visible."""
    records = catalog(root)
    if scope in records:
        return [records[scope].laws]
    matched = [r.laws for key, r in records.items() if scope == "WORLD" or key.split("-")[0] == scope]
    if not matched:
        raise ValueError("No matching regional corpus")
    return matched


def select(scope=DEFAULT_REGION):
    region = catalog().get(scope)
    if not region or not region.enabled or scope != DEFAULT_REGION:
        raise ValueError("Only Colorado has a complete simulation configuration.")
    return region


ACTIVE = select()
