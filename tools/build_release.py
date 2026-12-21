"""Bundle the offline Windows app and optionally verify a clean local installation."""
import argparse
import csv
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "PolicyLab-0.37-Windows.zip"
CO = Path("data/regions/US/CO")
SOURCES = {
    "policylab": {".py", ".csv", ".css"},
    "tools": {".py", ".cjs"},
    "tests": {".py", ".cjs"},
    "web": {".html", ".js", ".css", ".json", ".txt"},
    "docs": {".md", ".csv", ".json"},
    "bills": {".json", ".txt"},
}
RUN = """baseline_firms.parquet baseline_households.parquet baseline_landlords.parquet
baseline_ledger.csv baseline_outcomes.parquet beneficiaries.csv beneficiaries.json bill_firms.parquet
bill_households.parquet bill_landlords.parquet bill_ledger.csv bill_outcomes.parquet examples.json
groups.csv horizon.json manifest.json performance.json residents.csv seeds.csv summary.json
synthetic_households.parquet synthetic_residents.parquet uncertainty.json"""
REPORTS = """authority.html agents.html scale.html economy.html cycles.html society.html benefits.html overview.html report.html economic-outlook.csv
economic-outlook.html menu.csv menu.json policy-impact-group.csv policy-impact.csv policy-impact.html"""
DEMO = """annual.parquet balances.parquet before_cap.json before_cap.parquet before_repeal.json
before_repeal.parquet contracts.parquet events.parquet firms.parquet groups.parquet households.parquet
manifest.json manual.parquet manual_balances.parquet metrics.json outcomes.parquet performance.json
periods.parquet persons.parquet population_quality.json report.html traces.parquet"""


ECONOMIC = RUN + """ baseline_personal.parquet bill_personal.parquet
panels.json estimates.json panels.csv validation-panels.json validation-estimates.json validation-panels.csv
stress_months.csv stress_seeds.csv stress_effects.json"""


def contents():
    for name in ("README.md", "EXPERIMENTS.md", "LICENSE", "THIRD_PARTY.md",
                 "reproduce.py", "app.py", "Start-PolicyLab.cmd", "Start-Credit-Demo.cmd",
                 "requirements.txt", "requirements-win312.lock", ".gitignore", ".streamlit/config.toml"):
        yield ROOT / name
    for folder, suffixes in SOURCES.items():
        for path in (ROOT / folder).rglob("*"):
            if path.suffix in suffixes and "__pycache__" not in path.parts:
                yield path
    wheels = sorted((ROOT / ".wheels").glob("*.whl"))
    if not wheels:
        raise FileNotFoundError("Prepare the local Windows wheels before building.")
    yield from wheels
    for name in ("region.json", "laws/crs2026-htm.zip", "laws/statutes.json", "laws/session-2025.json",
                 "population/cells.csv", "population/acs.json", "population/person-model.json","population/income-sources.json",
                 "population/evidence.json", "population/gender.json", "population/csv_hco.zip",
                 "population/history/2022-housing.zip", "population/history/2023-housing.zip",
                 "population/history/rent-check.json", "population/history/acs-panel.json"):
        yield ROOT / CO / name
    for folder, names in (("demo", DEMO), ("diagnostics", "draws.csv monte_carlo.csv settings.json rent_burden_023.csv income_bridge_024.csv"),
                          ("colorado", RUN + " " + REPORTS), ("sharing", RUN),
                          ("economy", ECONOMIC), ("cycles", ECONOMIC),
                          ("society", "foundation.csv foundation.json recovery.csv recovery.json life.csv life.json wallets.csv wallets.json crisis.csv crisis.json work.json work.csv wages.csv property.json property.csv income.csv comparison.json seeds.csv conditions.csv behavior.csv stress.json stress.csv families.json families.csv concentration.csv repeats.json repeats.csv validation.json validation.csv"),
                          ("scale", "panels.json estimates.json panels.csv training.csv "
                                    "validation-panels.json validation-estimates.json validation-panels.csv"),
                          ("agents", RUN + " baseline_personal.parquet bill_personal.parquet personal_draws.csv")):
        for name in names.split():
            yield ROOT / "runs" / folder / name


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def verify_panels(folder):
    study = json.loads((folder / "panels.json").read_text(encoding="utf-8"))
    pairs = {(r["homes"],r["seed"]) for r in study["rows"]}
    if (pairs != {(n,s) for n in (500,2000,5000,10000) for s in range(42,62)}
            or len(study["rows"]) != len(pairs) or any(r["error"] for r in study["rows"])):
        raise ValueError("Rebuild the paired sample-size comparison")
    validation = json.loads((folder / "validation-panels.json").read_text(encoding="utf-8"))
    pairs = {(r["homes"],r["seed"]) for r in validation["rows"]}
    if (pairs != {(n,s) for n in (5000,10000,15000) for s in range(142,162)}
            or len(validation["rows"]) != len(pairs) or any(r["error"] for r in validation["rows"])):
        raise ValueError("Rebuild the independent sample-size check")


def verify_stress(economy, mode):
    results = json.loads((economy / "stress_effects.json").read_text(encoding="utf-8"))
    effects = results["effects"]
    with (economy / "stress_seeds.csv").open(encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    expected = {(name, s) for name in ("Current orders", *effects) for s in range(42, 62)}
    if (len(rows)!=(160 if mode==2 else 100) or results["config"]["economy_model"]!=mode
            or {(r["scenario"], int(r["seed"])) for r in rows}!=expected
            or any(int(r["max_error"]) for r in rows)):
        raise ValueError("Check the matched economic stress tests")


def verify_society():
    if str(ROOT) not in sys.path:
        sys.path.insert(0,str(ROOT))
    from policylab.society.settings import INITIAL, model_id
    from tools.society_study import LONG, VARIANTS
    from tools.society_stress import verify as verify_stress
    from tools.society_families import verify as verify_families
    from tools.society_history import verify as verify_history
    from tools.society_repeats import verify as verify_repeats
    from tools.society_rent import verify as verify_rent
    from tools.society_property import verify as verify_property
    from tools.society_income import verify as verify_income
    from tools.society_recovery import verify as verify_recovery
    from tools.society_foundation import verify as verify_foundation
    from tools.society_transition import verify as verify_transition
    from tools.transition_rent import verify as verify_rent_sources
    from tools.society_contracts import verify as verify_contracts
    from tools.contract_horizon import verify as verify_horizon
    from tools.care_access import verify as verify_access
    from tools.society_care import verify as verify_care
    from tools.society_outlook import verify as verify_outlook
    from tools.society_justice import verify as verify_justice
    from tools.society_debate import verify as verify_debate
    from tools.society_relief import verify as verify_relief
    from tools.society_applications import verify as verify_applications
    published = ROOT/"docs"/"review-0.37"
    verify_applications(published)
    verify_relief(published/"relief")
    verify_debate(published/"debate")
    verify_justice(published/"justice")
    verify_outlook(published/"outlook")
    verify_care(published/"care")
    for check in (verify_transition,verify_rent_sources,verify_contracts,verify_horizon,verify_access):
        check(published/"income")
    verify_foundation(ROOT/"runs"/"society")
    verify_recovery(ROOT/"runs"/"society")
    from tools.society_life import verify as verify_life
    verify_life(ROOT/"runs"/"society")
    from tools.society_wallets import verify as verify_wallets
    verify_wallets(ROOT/"runs"/"society")
    from tools.society_crisis import verify as verify_crisis
    verify_crisis(ROOT/"runs"/"society")
    from tools.society_work import verify as verify_work
    verify_work(ROOT/"runs"/"society")
    verify_property(ROOT/"runs"/"society")
    verify_income()
    verify_history(ROOT/"runs"/"society")
    verify_rent()
    verify_repeats(ROOT/"runs"/"society")
    verify_families(ROOT/"runs"/"society")
    verify_stress(ROOT/"runs"/"society")
    root = ROOT / "runs" / "society"
    study = json.loads((root / "comparison.json").read_text(encoding="utf-8"))
    rows = study["rows"]
    if (study["model"]!=model_id() or study["conditions"]!=asdict(INITIAL)
            or study["model"] not in (root.parent/"colorado"/"society.html").read_text(encoding="utf-8")
            or '"recoveryStudy":' not in (root.parent/"colorado"/"society.html").read_text(encoding="utf-8")
            or '"lifeStudy":' not in (root.parent/"colorado"/"society.html").read_text(encoding="utf-8")
            or '"walletStudy":' not in (root.parent/"colorado"/"society.html").read_text(encoding="utf-8")
            or '"crisisStudy":' not in (root.parent/"colorado"/"society.html").read_text(encoding="utf-8")
            or '"workStudy":' not in (root.parent/"colorado"/"society.html").read_text(encoding="utf-8")
            or '"propertyStudy":' not in (root.parent/"colorado"/"society.html").read_text(encoding="utf-8")
            or study["rules"]!={"cap":100} or study["years"]!=20 or study["config"]["households"]!=10000
            or study["count"]!=len(rows) or [r["seed"] for r in rows]!=list(range(42,62))
            or study["adopted"]!=sum(r["introduced"] for r in rows)
            or any(r["maxError"] or r["forced"]!=r["buyouts"]+r["coop"]+r["unsold"] for r in rows)):
        raise ValueError("Check society replications, dwelling transfers and accounts")
    with (root / "seeds.csv").open(encoding="utf-8") as file:
        csv_rows = list(csv.DictReader(file))
    if csv_rows != [{k:"" if v is None else str(v) for k,v in row.items()} for row in rows]:
        raise ValueError("Rebuild society export")
    with (root/"conditions.csv").open(encoding="utf-8") as file:
        variants = list(csv.DictReader(file))
    expected = {(seed,key) for seed in range(42,62) for key in VARIANTS}
    if (len(variants)!=len(expected) or {(int(r["seed"]),r["variant"]) for r in variants}!=expected
            or set(study["sensitivity"])!=set(VARIANTS)):
        raise ValueError("Missing or repeated scenario in conditions.csv")
    for row in variants:
        if (int(row["forced"])!=sum(int(row[k]) for k in ("coop","buyouts","unsold"))
                or not 0<=int(row["convicted"])<=int(row["investigated"])<=int(row["crimes"])):
            raise ValueError("Invalid property transfers or case totals")
        if not (0<=int(row["kickbackBack"])<=int(row["kickbackCash"])
                and 0<=int(row["payrollBack"])<=int(row["payrollTax"])<=int(row["undeclaredPay"])
                and int(row["kickbacks"])<=int(row["corruption"])
                and int(row["linkedProved"])<=int(row["convicted"])):
            raise ValueError("Invalid matched transaction")
    for key, params in VARIANTS.items():
        subset = [r for r in variants if r["variant"]==key]
        means = {k:sum(int(r[k]) for r in subset)/len(subset) for k in variants[0] if k not in ("seed","variant")}
        if study["sensitivity"][key]!=dict(settings=params,averages=means):
            raise ValueError("Rebuild society sensitivity estimates")
    with (root/"behavior.csv").open(encoding="utf-8") as file:
        paths = list(csv.DictReader(file))
    expected = {(seed,key) for seed in range(42,62) for key in LONG}
    if (len(paths)!=len(expected) or {(int(r["seed"]),r["variant"]) for r in paths}!=expected
            or set(study["longRuns"])!=set(LONG) or any(int(r["error"]) for r in paths)):
        raise ValueError("Check individual decisions and long-run settlements")
    for row in paths:
        if (int(row["enacted"])!=sum(int(v) for k,v in row.items() if k.startswith("enacted_"))
                or not 0<=int(row["sessionsWithLaw"])<=study["years"]
                or (row["variant"]!="legislature" and (int(row["sessionsWithLaw"]) or int(row["enacted"])))):
            raise ValueError("Check autonomous legislation and effective years")
        if (int(row["crimeError"]) or not 0<=float(row["favoredOrders"])<=float(row["orders"])
                or (row["variant"]=="noDeals" and any(float(row[k]) for k in
                    ("payrollCases","kickbacks","favoredOrders","newBans")))):
            raise ValueError("Invalid long-run procurement or payroll counterfactual")
    for key, params in LONG.items():
        subset = [r for r in paths if r["variant"]==key]
        means = {k:sum(float(r[k]) for r in subset)/len(subset) for k in paths[0] if k not in ("seed","variant")}
        if study["longRuns"][key]!=dict(settings=params,averages=means):
            raise ValueError("Rebuild behavior comparisons")
    for observation in study["history"]["observations"]:
        year = observation["year"]
        source = "csv_hco.zip" if year==2024 else f"history/{year}-housing.zip"
        if digest(ROOT/CO/"population"/source)!=observation["digest"]:
            raise ValueError("Housing history archive changed")


def verify_runs(files):
    verify_society()
    for mode,name in enumerate(("scale", "economy", "cycles")):
        verify_panels(ROOT / "runs" / name)
        if mode:
            verify_stress(ROOT / "runs" / name, mode)
    for folder in ("colorado", "sharing", "agents", "economy", "cycles"):
        run = ROOT / "runs" / folder
        meta = json.loads((run / "manifest.json").read_text(encoding="utf-8"))
        for name, sha in meta["hashes"].items():
            path = ROOT / name
            if path not in files or digest(path) != sha:
                raise ValueError(f"{folder} has missing or changed inputs at {name}")
        rows = json.loads((run / "horizon.json").read_text(encoding="utf-8"))
        if len(rows) != meta["years"] or any(p["error"] for row in rows for p in row["paths"]):
            raise ValueError(f"Check annual totals for {folder}")
        draws = json.loads((run / "uncertainty.json").read_text(encoding="utf-8"))
        if any(draws[key] != meta[key] for key in ("config", "program", "bill")):
            raise ValueError(f"Rebuild the repeated draws for {folder}")


def smoke(archive, target):
    """Use only the extracted app and wheels. Require Windows Python 3.12 and Node."""
    with ZipFile(archive) as package:
        package.extractall(target)
    root = target / "PolicyLab"
    python = root / ".venv/Scripts/python.exe"
    commands = [
        [sys.executable, "reproduce.py", "--state", "--quick"],
        [python, "-m", "policylab.state.library"],
        [python, "-m", "pytest", "-q"],
        *[["node", "tests/" + name + ".cjs"] for name in ("views", "geography", "decisions", "council", "series")],
    ]
    for command in commands:
        subprocess.run(command, cwd=root, check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--smoke", action="store_true", help="Install and test in a clean temporary folder")
    args = parser.parse_args()
    files = set(contents())
    for path in files:
        if not path.is_file() or not path.resolve().is_relative_to(ROOT) or path.is_symlink():
            raise ValueError(f"Missing file or unexpected source {path}")
    verify_runs(files)
    runs = ROOT / "runs"
    if runs.resolve() != runs:
        raise ValueError("Build in the local runs directory")
    with tempfile.TemporaryDirectory(dir=runs, prefix="release-") as directory:
        tmp = Path(directory).resolve()
        if tmp.parent != runs:
            raise ValueError("Unexpected temporary directory")
        archive = tmp / OUT.name
        with ZipFile(archive, "x", compression=ZIP_DEFLATED, compresslevel=6) as package:
            for path in sorted(files):
                mode = ZIP_STORED if path.suffix in {".whl", ".zip"} else ZIP_DEFLATED
                package.write(path, "PolicyLab/" + path.relative_to(ROOT).as_posix(), compress_type=mode)
        with ZipFile(archive) as package:
            bad = package.testzip()
            if bad or len(package.namelist()) != len(files):
                raise ValueError(f"Archive verification failed at {bad}")
        print(f"Verified {len(files)} files, {archive.stat().st_size:,} bytes.", flush=True)
        if args.smoke:
            smoke(archive, tmp / "clean")
        archive.replace(OUT)
    print(OUT, digest(OUT))


if __name__ == "__main__":
    main()
