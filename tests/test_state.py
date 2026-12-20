"""Regression and invariance tests for the Colorado multi-market engine."""
from copy import deepcopy
from dataclasses import replace
import json

import numpy as np
import pandas as pd
import pytest

from policylab.state.agents import Experiment, create
from policylab.state.analysis import GROUPS, OUTCOMES, effect, measures, summarize, trace
from policylab.state.engine import simulate
from policylab.state.housing import settle_housing
from policylab.state.library import DATA, INDEX, TITLE_SET, connect, digest, read_block, search
from policylab.state.markets import Random, match, payment
from policylab.state.policy import BASE, PACKAGES, RULES, check_edition
from policylab.state.server import Service


@pytest.fixture(scope="module")
def cfg():
    return Experiment(households=800, seed=613, start=4)


@pytest.fixture(scope="module")
def paired(cfg):
    return simulate(cfg, BASE.amend(PACKAGES["Workers and tenants"]))


def test_source_scope():
    assert check_edition() and INDEX.exists()
    books = json.loads((DATA/"statutes.json").read_text(encoding="utf-8"))
    assert books["titles"] == 46 and books["constitution"]
    assert {d["book"] for d in books["documents"]} == TITLE_SET
    assert books["sha256"] == digest(DATA/"crs2026-htm.zip")
    for spec in RULES.values():
        if spec.citation:
            rows = search(spec.citation)
            assert rows and rows[0]["citation"] == spec.citation
            assert spec.anchor in read_block(rows[0]["rowid"])["body"].lower()
    assert search("paid sick leave", book="08")
    assert search("38-12-904", "39") == []
    assert search("38-12-904", "38")[0]["citation"] == "38-12-904"
    assert search("C.R.S. § 38-12-904(1)(d)")[0]["citation"] == "38-12-904"
    assert search('"""!!!! /') and search('38-12-904')
    db = connect()
    assert db.execute("SELECT COUNT(*) FROM books").fetchone()[0] == 47
    db.close()


def test_populations_are_aggregated_and_pinned():
    from policylab.state.inputs import DATA
    acs = json.loads((DATA/"acs.json").read_text())
    cells = pd.read_csv(DATA/"cells.csv")
    assert digest(DATA/"cells.csv") == acs["cells_sha256"]
    assert cells.records.sum() == acs["households"] == 25377
    assert cells.records.min() >= 20
    assert cells.weight.sum() == acs["weighted_households"]
    assert not set(["SERIALNO", "SPORDER", "PUMA", "RAC1P", "HISP"]) & set(cells.columns)
    h = create(Experiment()).h
    assert abs(100*(h.tenure == 3).mean() - acs["renter_pct"]) < 2
    assert abs(h.worker.mean()*100 - acs["worker_pct"]) < 2
    assert (h.size > h.kids).all() and (h.other >= 0).all()


def test_deferred_acceptance_replaces_a_tentative_match():
    ids = np.array([3, 5, 6])
    choices = np.array([[0, 1], [1, 0], [1, 0]])
    utility = np.array([[5, 3], [8, 2], [4, -2]])
    ranks = np.array([[1, 10], [4, 9], [6, 8]])
    def play(p):
        r = match(ids[p], choices[p], utility[p], ranks[p], np.array([1, 1]))
        assert (r.filled == 1).all()
        assert r.attempts.max() == 2
        return dict(zip(ids[p], r.partner))
    assert play([0, 1, 2]) == play([2, 0, 1]) == {3:1, 5:0, 6:-1}


def test_pre_fork_and_post_fork_shocks(paired):
    a, b = paired.base, paired.law
    for name in ("households", "firms", "landlords", "ledger"):
        x, y = getattr(a, name), getattr(b, name)
        pd.testing.assert_frame_equal(x[x.month < paired.cfg.start], y[y.month < paired.cfg.start])
    for key in ("id", "month", "ordinary", "shock", "other_income"):
        assert a.households[key].equals(b.households[key])
    assert not b.households.margin.equals(a.households.margin)
    assert (b.households.loc[(b.households.month>=4) & b.households.employed, "wage"] >= 1900).all()
    assert (b.households.loc[b.households.month>=4, "fee"] == 0).all()


def test_no_change_and_repeatability(cfg, paired):
    ident = simulate(cfg, BASE)
    for name in ("households", "firms", "landlords", "ledger"):
        pd.testing.assert_frame_equal(getattr(ident.base, name), getattr(ident.law, name))
        pd.testing.assert_frame_equal(getattr(ident.base, name), getattr(paired.base, name))
    same = summarize(ident)
    for k in OUTCOMES:
        assert same["groups"][0][k]["tied"] == cfg.households


def test_reconcile_counterparties_and_capacities(paired):
    for panel in [paired.base, paired.law]:
        h, f, l, led = panel.households, panel.firms, panel.landlords, panel.ledger
        assert h[["cash", "debt", "rent_due", "fee_due", "escrow"]].min().min() >= 0
        assert not h.duplicated(["id", "month"]).any()
        assert not f.duplicated(["id", "month"]).any()
        assert not l.duplicated(["id", "month"]).any()
        assert (f.filled <= f.vacancies).all()
        assert (f.transactions <= (28*f.filled+5)//10).all()
        assert (l.occupied <= l.units).all()
        assert (h.hours + h.leave <= 160).all()
        assert led[["residual", "household_error"]].abs().max().max() == 0
        for counterparty, col, key, field in [
                (f, "filled", "job", "employed"), (f, "payroll", "job", "wages"),
                (f, "revenue", "shop", "shopping"), (l, "escrow", "landlord", "escrow")]:
            observed = h[h[key] >= 0].groupby(["month", key])[field].sum()
            expected = counterparty.set_index(["month", "id"])[col]
            assert np.array_equal(expected, observed.reindex(expected.index, fill_value=0))
        assert np.array_equal(l.groupby("month").occupied.sum(),
                              (h.landlord >= 0).groupby(h.month).sum())
        assert (h.margin == h.disposable-h.rent-h.fee-h.ordinary-h.shock-h.outside_home
                -h.shopping-h.sales_tax-h.unmet).all()
        assert not f.loc[~f.open, "filled"].any()


def test_income_screen_deposit_and_order_of_payments(cfg):
    world = create(cfg)
    h, l = world.h, world.l
    row = np.flatnonzero(h.tenure == 3)[0]
    h.landlord[row] = -1
    h.deposit[row] = 0
    l.escrow[:] = np.bincount(h.landlord[h.landlord >= 0], weights=h.deposit[h.landlord >= 0], minlength=len(l.id))
    l.units += 80
    l.ask[:] = 100000
    l.desired_deposit[:] = 200
    h.renewal[:] = 12
    wages = np.full(cfg.households, 199999)
    funds = np.full(cfg.households, 150000)
    def assess(rule):
        # A previous clearing changes the landlord's asking price.
        return settle_housing(deepcopy(world), Random(cfg.seed, 4), rule, funds, wages)[0]
    assert assess(BASE)["lease_outcome"][row] == 3
    wages[row] += 1
    assert assess(BASE)["lease_outcome"][row] == 4
    x = assess(replace(BASE, deposit=100))
    assert x["lease_outcome"][row] == 1
    assert x["escrow"][row] == 100000 and x["rent_paid"][row] == 50000
    assert x["fee"][row] == 5000 and x["rent_due"][row] == 50000


def test_group_replay_and_strict_threshold(paired):
    summary = summarize(paired)
    a, b = [measures(p, paired.cfg.start) for p in (paired.base, paired.law)]
    assert summary["groups"][0]["margin"] == effect(a.margin, b.margin)
    for k in GROUPS:
        rows = [r for r in summary["groups"] if r["field"] == k]
        assert sum(r["n"] for r in rows) == len(a)
        for key in OUTCOMES:
            assert sum(r[key]["total"] for r in rows) == summary["groups"][0][key]["total"]
            assert all(r[key]["won"] + r[key]["tied"] + r[key]["lost"] == r["n"] for r in rows)
    d = effect(pd.Series([10000, 0, 0]), pd.Series([0, 9999, 10000]), -1)
    assert d["material"] == dict(won=1, lost=1, tied=1)
    example = trace(paired, 23)
    assert len(example["paths"][0]) == len(example["paths"][1]) == 12
    assert example["profile"]["id"] == 23
    json.dumps([summary, example], allow_nan=False)


def test_recipients_of_competing_offers(paired):
    seen = set()
    for kind, first, final in [("job", "first_employer", "job"),
                               ("lease", "first_landlord", "landlord")]:
        h = paired.law.households
        contested = h[h[first].ge(0) & h[first].ne(h[final])]
        assert not contested.empty
        row = contested.iloc[0]
        event = trace(paired, int(row.id))["paths"][1][int(row.month)-1]
        rivalry = next(item for item in event["rivals"] if item["kind"] == kind)
        matches = h[h.month.eq(row.month) & h[final].eq(row[first])]
        if kind == "lease":
            matches = matches[matches.lease_outcome.eq(1)]
        assert 0 < len(matches) == rivalry["count"]
        assert list(matches.id[:3]) == rivalry["ids"] and row.id not in rivalry["ids"]
        seen.add(kind)
    assert seen == {"job", "lease"}


@pytest.mark.parametrize("package", list(PACKAGES))
def test_supported_menu(package):
    r = simulate(Experiment(households=280, start=6), BASE.amend(PACKAGES[package]))
    assert r.law.ledger.residual.eq(0).all()
    assert r.law.firms.id.nunique() >= r.base.firms.id.nunique()
    if package == "Market entry":
        assert r.law.firms.entrant.any() and not r.base.firms.entrant.any()
        assert not r.law.firms.loc[r.law.firms.month < 6, "entrant"].any()
    if package == "Family budget":
        assert r.law.households.child_payment.sum() == r.people.children.sum()*25000*7


def test_amendment_boundaries_and_server_validation():
    service = Service()
    for payload in [{"changes":{"unknown":1}}, {"changes":{"sick":-1}}, {"changes":{"wage":0.5}},
                    {"changes":{"income":True}}, {"config":{"start":13}},
                    {"config":{"households":-8}}, {"path":"script"}]:
        with pytest.raises(ValueError):
            service.execute(payload)
    out = service.execute({"config":{"households":100}, "changes":{"income":0}})
    assert out["result"]["policy_totals"]["income_tax"] == 0
    assert "uncertainty" not in out
    assert payment(10000, 290) == 290
    with pytest.raises(ValueError):
        service.get("/api/household", {"id":["1"], "run":["999"]})
