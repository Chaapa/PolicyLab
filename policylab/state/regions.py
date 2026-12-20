"""Jurisdiction routing. Reading a catalog never opens a law archive."""
from dataclasses import dataclass
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[2]
REGIONS = ROOT / "data" / "regions"
DEFAULT_REGION = "US-CO"
# Catalog metadata can describe more territories than this engine can simulate.
ENGINE_REGIONS = frozenset({DEFAULT_REGION})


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


def available_models(root=REGIONS):
    """Expose only configured adapters with a matching enabled regional manifest."""
    return [dict(id=r.code, name=r.name, year=r.year) for r in catalog(root).values()
            if r.enabled and r.code in ENGINE_REGIONS]


def select(scope=DEFAULT_REGION):
    region = catalog().get(scope)
    if not region or not region.enabled or scope not in ENGINE_REGIONS:
        raise ValueError("Only Colorado has a complete simulation configuration.")
    return region


ACTIVE = select()
