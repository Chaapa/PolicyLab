"""Loopback-only PolicyLab interface. No cloud services or interpreter for user input."""
import argparse
from dataclasses import asdict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import threading
from urllib.parse import parse_qs, urlsplit
import webbrowser

from .agents import Experiment
from .analysis import summarize, trace
from .engine import simulate
from .library import DATA, INDEX, LANDING, ROOT, search, read_block
from .policy import BASE, PACKAGES, RULES, WAGE_SOURCE, check_edition
from .runner import DEFAULT, flat_tables

WEB = ROOT / "web"


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def schema():
    return dict(rules={k: dict(**asdict(item), url=item.url) for k, item in RULES.items()},
                base=asdict(BASE), presets=PACKAGES, wage_source=WAGE_SOURCE,
                statutes=load(DATA / "statutes.json"), acs=load(DATA / "acs.json"),
                statute_source=LANDING)


def extras(summary):
    out = {}
    for key, name in (("menu", "menu"), ("uncertainty", "uncertainty")):
        path = DEFAULT / (name + ".json")
        if path.exists():
            data = load(path)
            if data["config"] == summary["config"] and (key == "menu" or data["bill"] == summary["policy"]):
                out[key] = data
    return out


def html(boot=None):
    template = (WEB / "index.html").read_text(encoding="utf-8")
    payload = json.dumps(boot, ensure_ascii=False, allow_nan=False).replace("<", "\\u003c")
    return (template.replace("/*THEME*/", (WEB/"style.css").read_text(encoding="utf-8"))
            .replace("/*DATA*/null", payload)
            .replace("/*APP*/", (WEB/"lab.js").read_text(encoding="utf-8")))


def report():
    summary = load(DEFAULT/"summary.json")
    boot = dict(**schema(), **extras(summary), result=summary, examples=load(DEFAULT/"examples.json"))
    (DEFAULT/"report.html").write_text(html(boot), encoding="utf-8")


class Service:
    def __init__(self):
        self.lock = threading.RLock()
        self.schema = schema()
        self.current = None
        self.serial = 0
        self.result = None

    def execute(self, payload):
        if not isinstance(payload, dict) or set(payload) - {"config", "changes"}:
            raise ValueError("Expected configuration and bill changes")
        options = payload.get("config", {})
        if not isinstance(options, dict) or not all(type(v) is int for v in options.values()):
            raise ValueError("Use integer settings")
        cfg = Experiment(**options)
        if cfg.households > 15_000:
            raise ValueError("Use the command line for panels over 15,000 households")
        policy = BASE.amend(payload.get("changes", {}))
        with self.lock:
            if self.current is None or self.current.cfg != cfg or self.current.policy != policy:
                paired = simulate(cfg, policy)
                result = summarize(paired)
                self.serial += 1
                self.current, self.result = paired, result
            return dict(result=self.result, serial=self.serial, **extras(self.result))

    def get(self, route, query):
        def arg(k, default=""):
            return query.get(k, [default])[0]

        if route == "/api/start":
            return {**self.schema, **self.execute(dict(changes=PACKAGES["Workers and tenants"]))}
        if route == "/api/search":
            return search(arg("q")[:160], arg("book"), 45)
        if route == "/api/law":
            return read_block(int(arg("id")))
        with self.lock:
            if self.current is None or int(arg("run", "-1")) != self.serial:
                raise ValueError("Run this scenario again before inspecting its records.")
            if route == "/api/household":
                return trace(self.current, int(arg("id")))
            if route == "/api/ledger":
                return flat_tables(self.result).to_csv(index=False)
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
            self.send_header("Content-Disposition", "attachment; filename=paired-groups.csv")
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
            self.send_data(value, "text/csv" if path.path == "/api/ledger" else "application/json")
        except (ValueError, KeyError, TypeError) as exc:
            self.send_data(dict(error=str(exc)), status=400)

    def do_POST(self):
        if self.path != "/api/run" or not self.valid_host():
            return self.send_error(403)
        if self.headers.get("Origin") not in (None, "http://" + self.headers["Host"]):
            return self.send_error(403)
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size < 12_000 or self.headers.get_content_type() != "application/json":
                raise ValueError("Use a small JSON bill.")
            self.send_data(self.server.lab.execute(json.loads(self.rfile.read(size))))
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
