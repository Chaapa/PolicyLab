"""One-command local bootstrap, simulation and test run. Standard library only."""
import argparse
import json
from pathlib import Path
import os
import socket
import subprocess
import sys
import tempfile
from urllib.request import urlopen
import venv

ROOT = Path(__file__).resolve().parent


def pinned_archive(target, url, expected, online):
    """Fetch missing inputs and preserve local evidence on a mismatch."""
    from policylab.state.library import digest
    if target.exists():
        if digest(target) != expected:
            raise ValueError(f"Unexpected edition at {target}. Review the file before proceeding.")
        return
    if not online:
        raise FileNotFoundError(f"Missing {target}. Use --online once to fetch the pinned edition.")
    print(f"Downloading {url}", flush=True)
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as folder:
        staged = Path(folder) / target.name
        with urlopen(url, timeout=90) as response, staged.open("wb") as stream:
            while block := response.read(1024 * 1024):
                if stream.tell() + len(block) > 64 * 1024 * 1024:
                    raise ValueError("Unexpected archive size")
                stream.write(block)
        if digest(staged) != expected:
            raise ValueError(f"{target.name} failed its SHA-256 check. No file was installed.")
        staged.rename(target)


def prepare_state(online, quick):
    from policylab.state.library import ARCHIVE, DATA, EDITION_SHA, ORIGIN
    pinned_archive(DATA/ARCHIVE, ORIGIN+ARCHIVE, EDITION_SHA, online)
    if not quick:
        from tools.society_history import PANEL, SOURCE, archive
        panel = {r["year"]:r for r in json.loads(PANEL.read_text(encoding="utf-8"))}
        for year in (2022,2023,2024):
            pinned_archive(archive(year,"h"), SOURCE.format(year,"h"),
                           panel[year]["sources"]["h"]["sha256"], online)


def main():
    parser = argparse.ArgumentParser(description="Reproduce the PolicyLab state or credit experiment")
    parser.add_argument("--env", type=Path, default=ROOT / ".venv")
    parser.add_argument("--online", action="store_true", help="Allow PyPI and pinned Colorado inputs")
    parser.add_argument("--app", action="store_true", help="Serve the verified local run")
    parser.add_argument("--port", type=int)
    parser.add_argument("--state", action="store_true", help="Run the Colorado economy")
    parser.add_argument("--quick", action="store_true", help="Start the viewer without rebuilding reports")
    options = parser.parse_args()
    os.chdir(ROOT)
    windows = os.name == "nt"
    py = options.env / ("Scripts/python.exe" if windows else "bin/python")
    if not py.is_file():
        print(f"Creating a local Python environment at {options.env}", flush=True)
        venv.create(options.env, with_pip=True)

    def invoke(*args):
        subprocess.run([str(py), *args], check=True)

    check = ("from importlib.metadata import version; import pathlib,sys; "
             "specs=pathlib.Path(sys.argv[1]).read_text().splitlines(); "
             "sys.exit(0 if all(version(k)==v for k,v in (s.split('==') for s in specs)) else 1)")
    locked = windows and sys.version_info[:2] == (3, 12)
    requirements = "requirements-win312.lock" if locked else "requirements.txt"
    installed = subprocess.run([str(py), "-c", check, requirements], stderr=subprocess.DEVNULL)
    if installed.returncode:
        if not (options.online or (ROOT / ".wheels").is_dir()):
            parser.error("Provide the local .wheels directory or use --online for the first install")
        if subprocess.run([str(py), "-c", "import pip"], stderr=subprocess.DEVNULL).returncode:
            invoke("-m", "ensurepip")
        source = [] if options.online else ["--no-index", "--find-links", ".wheels"]
        invoke("-m", "pip", "install", "--disable-pip-version-check", "--only-binary=:all:",
               *source, "-r", requirements)

    if options.state:
        invoke("-c", f"from reproduce import prepare_state; prepare_state({options.online}, {options.quick})")
    if not options.quick:
        if options.state:
            invoke("-m", "policylab.state.history")
            invoke("-m", "policylab", "state", "--menu", "--seeds", "30", "--years", "5")
            invoke("-m", "policylab", "state", "--bill", "bills/profit-sharing.json",
                   "--ownership-model", "1", "--behavior-model", "1", "--payout", "50",
                   "--years", "5", "--seeds", "10", "--out", "runs/sharing")
            invoke("-m", "policylab", "state", "--agent-model", "1", "--behavior-model", "1",
                   "--years", "5", "--seeds", "10", "--out", "runs/agents")
            invoke("-m", "tools.repeat_agents")
            invoke("-m", "tools.scale_study")
            invoke("-m", "tools.scale_study","--validation")
            invoke("-m", "policylab", "state", "--agent-model", "1", "--behavior-model", "1",
                   "--training-years", "5", "--habit-strength", "75", "--balanced", "1",
                   "--economy-model", "1", "--years", "5", "--seeds", "10", "--out", "runs/economy")
            invoke("-m", "tools.scale_study", "--economy")
            invoke("-m", "tools.scale_study", "--economy", "--validation")
            invoke("-m", "tools.economy_study")
            invoke("-m", "policylab", "state", "--agent-model", "1", "--behavior-model", "1",
                   "--training-years", "5", "--habit-strength", "75", "--balanced", "1",
                   "--economy-model", "2", "--years", "5", "--seeds", "10", "--out", "runs/cycles")
            invoke("-m", "tools.scale_study", "--cycles")
            invoke("-m", "tools.scale_study", "--cycles", "--validation")
            invoke("-m", "tools.economy_study", "--cycles")
            invoke("-m", "tools.society_study")
            invoke("-m", "tools.society_stress")
            invoke("-m", "tools.society_families")
            invoke("-m", "tools.society_history")
            invoke("-m", "tools.society_rent")
            invoke("-m", "tools.society_repeats")
            invoke("-m", "tools.society_property")
            invoke("-m", "tools.society_income")
            invoke("-m", "tools.society_work")
            invoke("-m", "tools.society_crisis")
            invoke("-m", "tools.society_wallets")
            invoke("-m", "tools.society_life")
            invoke("-m", "tools.society_recovery")
            invoke("-m", "tools.society_foundation")
            invoke("-m", "tools.society_transition")
            invoke("-m", "tools.transition_rent")
            invoke("-m", "tools.society_contracts")
            invoke("-m", "tools.contract_horizon")
            invoke("-m", "tools.care_access")
            invoke("-m", "tools.society_care")
            invoke("-m", "tools.society_outlook")
            invoke("-m", "tools.society_justice")
            invoke("-m", "tools.society_debate")
            invoke("-m", "tools.society_relief")
            invoke("-m", "tools.society_applications")
            invoke("-m", "policylab.state.server", "--report")
        else:
            invoke("-m", "policylab", "demo", "--households", "10000", "--seed", "42", "--out", "runs/demo")
        invoke("-m", "pytest", "-q")
    if options.app:
        port = options.port or (8518 if options.state else 8517)
        with socket.socket() as test:
            try:
                test.bind(("127.0.0.1", port))
            except OSError:
                test.bind(("127.0.0.1", 0))
                port = test.getsockname()[1]
        if options.state:
            invoke("-m", "policylab.state.server", "--port", str(port), "--open")
        else:
            invoke("-m", "streamlit", "run", "app.py", "--server.address", "127.0.0.1",
                   "--server.port", str(port), "--server.headless", "false")


if __name__ == "__main__":
    main()
