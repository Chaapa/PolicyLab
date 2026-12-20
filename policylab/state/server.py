"""Loopback-only PolicyLab interface. No cloud services or interpreter for user input."""
import argparse
from dataclasses import asdict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import threading
import time
from urllib.parse import parse_qs, urlsplit
import webbrowser

from .agents import Experiment
from ..society.service import SAVED, experiment as civic_experiment, snapshot as civic_snapshot
from ..society.replications import Series
from ..society.settings import model_id
from .analysis import summarize, trace
from .engine import simulate
from .library import INDEX, LANDING, ROOT, search, read_block
from .regions import ACTIVE, available_models, select
from .policy import BASE, PACKAGES, RULES, WAGE_SOURCE, check_edition
from .runner import DEFAULT, flat_tables, resident_tables
from .drafts import parse_bill, local_model, OLLAMA
from .periods import summary_window, custom_cohort
from .desk import model_names, prepare, consult
from .news import headlines
from .programs import compile_rules
from .history import FILE as HISTORY
from .horizon import Horizon
from .talents import SETTINGS
from .precision import OPENING, LEVELS, Study, evaluate, relevant
from .production import ECONOMY, EXPERIMENTS, MONETARY, SCENARIOS, compare_economy, settings

WEB = ROOT / "web"
STUDIES = ("scale","economy","cycles")


def saved_panels(economy=0):
    path = DEFAULT.parent / STUDIES[economy] / "panels.json"
    return load(path) if path.is_file() else None


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def series_examples():
    current=model_id()
    data={}
    for key in ("repeats","validation"):
        path=SAVED/(key+".json")
        if path.is_file():
            value=load(path)
            if value.get("model")==current:
                data[key]=value
    return data


def schema():
    return dict(rules={k: dict(**asdict(item), url=item.url) for k, item in RULES.items()},
                agentSettings={k:dict(min=a, max=b, initial=getattr(Experiment(),k))
                               for k,(a,b) in SETTINGS.items()},
                history=load(ACTIVE.laws/"session-2025.json"), rentHistory=load(HISTORY),
                base=asdict(BASE), presets=PACKAGES, wage_source=WAGE_SOURCE,
                statutes=load(ACTIVE.laws / "statutes.json"), acs=load(ACTIVE.people / "acs.json"),
                evidence=load(ACTIVE.people / "evidence.json"), region=ACTIVE.code,
                statute_source=LANDING, local_model=bool(OLLAMA))


def extras(summary):
    out = {"validation": None, "stress": None}
    mode = summary["config"]["economy_model"]
    root = DEFAULT.parent / STUDIES[mode]
    stress = root / "stress_effects.json"
    if summary["config"]["economy_model"] and stress.is_file():
        study = load(stress)
        # A bill's start month is immaterial to a current-law preview.
        if (study.get("config")==dict(summary["config"],start=1)
                and study.get("scenarios")== (SCENARIOS if mode==2 else EXPERIMENTS)):
            out["stress"] = study
    path = root / "validation-panels.json"
    if path.exists() and summary["config"]["seed"] == 42 and summary["config"]["households"]==10000:
        rows = relevant(load(path),Experiment(**summary["config"]),BASE.amend(summary["policy"]),summary.get("program",""))
        if rows:
            out["validation"] = {str(c):evaluate(rows,15000,c) for c in LEVELS}
    if (DEFAULT / "menu.json").exists():
        out["menu"] = load(DEFAULT / "menu.json")
    for folder in (DEFAULT, DEFAULT.parent / "sharing", DEFAULT.parent / "agents", DEFAULT.parent / "economy",
                   DEFAULT.parent / "cycles"):
        path = folder / "uncertainty.json"
        if path.exists():
            data = load(path)
            if (data.get("program","")==summary.get("program","") and
                    data["config"] == summary["config"] and data["bill"] == summary["policy"]):
                out["uncertainty"] = data
                break
    return out


def html(boot=None):
    template = (WEB / "index.html").read_text(encoding="utf-8")
    payload = json.dumps(boot, ensure_ascii=False, allow_nan=False).replace("<", "\\u003c")
    models = available_models()
    if boot is not None:
        models = [m for m in models if m["id"] == boot["region"]]

    def combine(*files):
        return "\n".join((WEB/f).read_text(encoding="utf-8") for f in files)
    return (template.replace("/*THEME*/", combine("style.css","atlas.css","explore.css","workbench.css","reports.css","fonts/inter.css","interface.css","benefits.css","agents.css","scale.css","industry.css","society.css"))
            .replace("/*GEO*/null", combine("map.json").replace("<", "\\u003c"))
            .replace("/*DATA*/null", payload)
            .replace("/*MODELS*/null", json.dumps(models).replace("<", "\\u003c"))
            .replace("/*APP*/", combine("lab.js","institutions.js","economy.js","surveys.js","assistant.js",
                                       "explore.js","designer.js","geography.js","workbench.js","council.js","session.js",
                                       "reports.js","cohorts.js","models.js","interface.js","benefits.js","audit.js","horizon.js","agents.js","scale.js","industry.js","cycles.js","society.js","titles.js","work.js","crisis.js","wallets.js","life.js","recovery.js","foundation.js","series.js","atlas.js")))


def make_report(paired, destination, *, authority_copy=None, start_view=None):
    summary = summarize(paired)
    intervals = [(1,12),(1,6),(7,12),(paired.cfg.start,12)]
    intervals += [(m,m+2) for m in (1,4,7,10)]+[(m,m) for m in range(1,13)]
    intervals += [(1,m) for m in range(1,13)]
    views = {f"{a}-{b}":summary_window(paired,a,b) for a,b in dict.fromkeys(intervals)}
    boot = dict(**schema(), **extras(summary), result=summary, windows=views, serial=0,
                sampling=Study(paired, saved_panels(paired.cfg.economy_model)).initial(),
                horizon=Horizon(paired).through(5),
                window=views[f"{paired.cfg.start}-12"],
                examples={k:trace(paired,v) for k,v in summary["examples"].items()})
    if start_view in ("economy","cycles"):
        boot["shocks"] = {name:compare_economy(paired,{**settings(paired.cfg),**overrides})
                          for name,overrides in summary["industry"]["presets"].items()}
    if start_view=="society":
        boot["society"] = civic_snapshot(paired)
        boot["research"] = series_examples()
    if start_view=="cycles":
        boot["recapitalized"] = Horizon(paired,True).through(5)
    destination.write_text(html(dict(boot, startView=start_view)),encoding="utf-8")
    if authority_copy is not None:
        authority_copy.write_text(html(dict(boot, startView="authority")), encoding="utf-8")


def report():
    summary = load(DEFAULT/"summary.json")
    make_report(simulate(Experiment(**summary["config"]),BASE.amend(summary["policy"]),program=summary.get("program","")),DEFAULT/"report.html")
    make_report(simulate(Experiment(start=1),baseline_only=True), DEFAULT/"overview.html",
                authority_copy=DEFAULT/"authority.html")
    make_report(simulate(Experiment(behavior_model=1, ownership_model=1, payout=50),
                         BASE.amend(dict(sharing=2000))), DEFAULT/"benefits.html", start_view="benefits")
    make_report(simulate(Experiment(behavior_model=1, agent_model=1),
                         BASE.amend(PACKAGES["Workers and tenants"])), DEFAULT/"agents.html", start_view="agents")
    make_report(simulate(Experiment(**OPENING), BASE.amend(PACKAGES["Workers and tenants"])),
                DEFAULT/"scale.html", start_view="scale")
    make_report(simulate(Experiment(**ECONOMY), BASE.amend(PACKAGES["Workers and tenants"])),
                DEFAULT/"economy.html", start_view="economy")
    make_report(simulate(Experiment(**MONETARY), BASE.amend(PACKAGES["Workers and tenants"])),
                DEFAULT/"cycles.html", start_view="cycles")
    make_report(simulate(Experiment(start=1, **MONETARY), baseline_only=True),
                DEFAULT/"society.html", start_view="society")


class Service:
    def __init__(self):
        self.lock = threading.RLock()
        self.series = Series()
        self.schema = schema()
        self.current = None
        self.serial = 0
        self.result = None
        self.baseline = None
        self.initial = None
        self.windows = {}
        self.horizons = {}
        self.studies = {}
        self.saved = [saved_panels(k) for k in range(len(STUDIES))]
        self.progress = dict(phase="Ready", step=0)
        path = DEFAULT / "performance.json"
        self.rate = max(0.1,load(path)["seconds"] if path.exists() else 4.0)

    def execute(self, payload):
        if not isinstance(payload, dict) or set(payload) - {"config", "changes","region","program"}:
            raise ValueError("Expected configuration and bill changes")
        select(payload.get("region",ACTIVE.code))
        options = payload.get("config", {})
        if not isinstance(options, dict) or not all(type(v) is int for v in options.values()):
            raise ValueError("Use integer settings")
        cfg = Experiment(**options)
        if cfg.households > 15_000:
            raise ValueError("Use the command line for panels over 15,000 households")
        policy = BASE.amend(payload.get("changes", {}))
        program = payload.get("program","")
        rules = compile_rules(program)
        with self.lock:
            start = time.perf_counter()
            baseline_only = policy == BASE and not rules
            step, steps = 0, 12 if baseline_only else 25-cfg.start
            factor = (.12+.88*cfg.households/10000)*(steps/21)*(1+policy.entry/500)
            self.progress = dict(phase="Generating residents",step=0,steps=steps)
            def tick(phase, month, ledger):
                nonlocal step
                step+=1
                self.progress = dict(phase=phase,month=month,step=step,steps=steps,**ledger)
            try:
                paired = simulate(cfg, policy, progress=tick, baseline_only=baseline_only,program=program)
                self.progress = dict(self.progress,phase="Balancing accounts")
                result = summarize(paired)
                window = summary_window(paired,cfg.start,12)
                self.serial += 1
                self.current, self.result = paired, result
                self.horizons = {k:v for k,v in self.horizons.items() if k[0]==0}
                self.studies = {k:v for k,v in self.studies.items() if k==0}
                self.studies[self.serial] = Study(paired,self.saved[cfg.economy_model])
                self.windows = {(self.serial,cfg.start,12):window}
                seconds = time.perf_counter()-start
                self.rate = .35*self.rate + .65*seconds/factor
                return dict(result=self.result, window=window, serial=self.serial, elapsed=round(seconds,2),
                            rate=self.rate, sampling=self.studies[self.serial].initial(), **extras(self.result))
            finally:
                self.progress = dict(phase="Ready",step=0)

    def shock(self,payload):
        if (not isinstance(payload,dict) or set(payload)!={"run","controls"}
                or type(payload["run"]) is not int):
            raise ValueError("Choose an economy and a full set of controls.")
        with self.lock:
            serial = payload["run"]
            active = self.baseline if serial==0 else self.current
            if active is None or serial not in (0,self.serial):
                raise ValueError("That economy is no longer active.")
            return compare_economy(active,payload["controls"])

    def repetitions(self,payload):
        if isinstance(payload,dict) and payload.get("action")=="start":
            serial=payload.get("run")
            with self.lock:
                origin=self.baseline if serial==0 else self.current
                if type(serial) is not int or origin is None or serial not in (0,self.serial):
                    raise ValueError("Исходная экономика изменилась. Обновите страницу.")
            return self.series.request(payload,origin)
        return self.series.request(payload)

    def society(self, payload):
        if not isinstance(payload, dict) or type(payload.get("run")) is not int:
            raise ValueError("Выберите расчёт 2026 года.")
        with self.lock:
            serial = payload["run"]
            active = self.baseline if serial == 0 else self.current
            if active is None or serial not in (0, self.serial):
                raise ValueError("Исходная экономика изменилась. Обновите страницу.")
            return civic_experiment(active, payload)

    def precision(self,payload):
        if (not isinstance(payload,dict) or set(payload)!={"run","sizes","repeats","step"}
                or type(payload["run"]) is not int):
            raise ValueError("Select a completed run and a panel design.")
        with self.lock:
            study = self.studies.get(payload["run"])
            if study is None:
                raise ValueError("That simulation is no longer active. Run it again.")
            return study.advance(payload["sizes"], payload["repeats"], payload["step"])

    def extend(self,payload):
        if (not isinstance(payload,dict) or set(payload)-{"recapitalize"}!={"run","years"}
                or type(payload["run"]) is not int or type(payload.get("recapitalize",False)) is not bool):
            raise ValueError("Choose a completed simulation and specify the horizon.")
        with self.lock:
            serial=payload["run"]
            active=self.baseline if serial==0 else self.current
            if active is None or serial not in (0,self.serial):
                raise ValueError("That run is no longer active. Rebuild the comparison.")
            recap = payload.get("recapitalize",False)
            if recap and active.cfg.economy_model!=2:
                raise ValueError("Enable competing banks to test new bank capital.")
            key = (serial,recap)
            if key not in self.horizons:
                self.horizons[key]=Horizon(active,recap)
            return self.horizons[key].step(payload["years"])

    def cohort(self,payload):
        if not isinstance(payload,dict) or set(payload)!={"run","lo","hi","filters"}:
            raise ValueError("Check population and period.")
        with self.lock:
            serial=payload["run"]
            active=self.baseline if serial==0 else self.current
            if type(serial) is not int or active is None or serial not in (0,self.serial):
                raise ValueError("The simulation has changed. Run again to refresh the population.")
            return custom_cohort(active,payload["lo"],payload["hi"],payload["filters"])

    def get(self, route, query):
        def arg(k, default=""):
            return query.get(k, [default])[0]

        select(arg("region",ACTIVE.code))
        if route == "/api/research":
            return series_examples()
        if route == "/api/progress":
            return self.progress
        if route == "/api/models":
            return dict(models=model_names())
        if route == "/api/news":
            return headlines(arg("refresh")=="1")
        if route == "/api/start":
            with self.lock:
                if self.initial is None:
                    self.baseline = simulate(Experiment(start=1, **MONETARY), baseline_only=True)
                    result = summarize(self.baseline)
                    self.studies[0] = Study(self.baseline,self.saved[2])
                    self.initial = dict(result=result, serial=0, window=summary_window(self.baseline,1,12),
                                        sampling=self.studies[0].initial())
                return dict(**self.schema, **self.initial,rate=self.rate,**extras(self.initial["result"]))
        if route == "/api/search":
            return search(arg("q")[:160], arg("book"), 45)
        if route == "/api/law":
            return read_block(int(arg("id")))
        with self.lock:
            serial = int(arg("run","-1"))
            active = self.baseline if serial==0 else self.current
            result = self.initial["result"] if serial==0 and self.initial else self.result
            if active is None or serial not in (0,self.serial):
                raise ValueError("Run this scenario again before inspecting its records.")
            if route == "/api/window":
                lo,hi=int(arg("from","1")),int(arg("to","12"))
                key=(serial,lo,hi)
                if key not in self.windows:
                    if len(self.windows)>=12:
                        self.windows.pop(next(iter(self.windows)))
                    self.windows[key]=summary_window(active,lo,hi)
                return self.windows[key]
            if route == "/api/household":
                return trace(active, int(arg("id")))
            if route == "/api/ledger":
                return flat_tables(result).to_csv(index=False)
            if route == "/api/residents":
                return resident_tables(result).to_csv(index=False)
        raise ValueError("Unknown request")


class Handler(BaseHTTPRequestHandler):
    def send_data(self, content, mime="application/json", status=200):
        if mime == "application/json":
            content = json.dumps(content, ensure_ascii=False, allow_nan=False)
        binary = content.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(binary)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'self'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'")
        if mime == "text/csv":
            name = "resident-outcomes" if self.path.startswith("/api/residents") else "paired-groups"
            self.send_header("Content-Disposition", f"attachment; filename={name}.csv")
        self.end_headers()
        self.wfile.write(binary)

    def valid_host(self):
        return self.headers.get("Host") in (f"127.0.0.1:{self.server.server_port}",
                                            f"localhost:{self.server.server_port}")

    def do_GET(self):
        if not self.valid_host():
            return self.send_error(403)
        path = urlsplit(self.path)
        if path.path == "/":
            return self.send_data(html(), "text/html")
        if path.path == "/favicon.ico":
            return self.send_data("", "image/x-icon", 204)
        try:
            value = self.server.lab.get(path.path, parse_qs(path.query))
            self.send_data(value, "text/csv" if path.path in ("/api/ledger","/api/residents") else "application/json")
        except (ValueError, KeyError, TypeError) as exc:
            self.send_data(dict(error=str(exc)), status=400)

    def do_POST(self):
        if self.path not in ("/api/run","/api/draft","/api/prepare","/api/advice","/api/cohort","/api/horizon","/api/precision","/api/shock","/api/society","/api/series") or not self.valid_host():
            return self.send_error(403)
        if self.headers.get("Origin") not in (None, "http://" + self.headers["Host"]):
            return self.send_error(403)
        try:
            size = int(self.headers.get("Content-Length", "0"))
            limit = 192_000 if self.path=="/api/series" else 48_000
            if not 0 < size < limit or self.headers.get_content_type() != "application/json":
                raise ValueError("Use a small JSON bill.")
            payload=json.loads(self.rfile.read(size))
            if self.path == "/api/series":
                return self.send_data(self.server.lab.repetitions(payload))
            if self.path == "/api/society":
                return self.send_data(self.server.lab.society(payload))
            if self.path=="/api/shock":
                return self.send_data(self.server.lab.shock(payload))
            if self.path=="/api/precision":
                return self.send_data(self.server.lab.precision(payload))
            if self.path=="/api/horizon":
                return self.send_data(self.server.lab.extend(payload))
            if self.path == "/api/cohort":
                return self.send_data(self.server.lab.cohort(payload))
            if self.path == "/api/prepare":
                return self.send_data(prepare(payload))
            if self.path == "/api/advice":
                if not isinstance(payload,dict) or payload.get("job") not in ("court","analysis"):
                    raise ValueError("Select the reviewer or analyst.")
                return self.send_data(dict(answer=consult(payload.get("model"),payload["job"],payload.get("text"))))
            if self.path == "/api/draft":
                if not isinstance(payload,dict) or set(payload)-{"text","model"}:
                    raise ValueError("Expected a text proposal")
                parse=local_model if payload.get("model") is True else parse_bill
                return self.send_data(parse(payload.get("text")))
            self.send_data(self.server.lab.execute(payload))
        except (ValueError, TypeError, KeyError) as exc:
            self.send_data(dict(error=str(exc)), status=400)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8518)
    parser.add_argument("--open", action="store_true")
    parser.add_argument("--report", action="store_true")
    args = parser.parse_args()
    if args.report:
        report()
        return
    if not INDEX.exists():
        from .library import build_index
        build_index()
    check_edition()
    with ThreadingHTTPServer(("127.0.0.1", args.port), Handler) as server:
        server.lab = Service()
        url = f"http://127.0.0.1:{server.server_port}/"
        print(url, flush=True)
        if args.open:
            webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
