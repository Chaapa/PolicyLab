"""PolicyLab local viewer. Run python -m streamlit run app.py."""
import base64
from datetime import date
from hashlib import sha256
import json
import os
import re
from pathlib import Path

import pandas as pd
import streamlit as st

from policylab.charts import LABELS, dollars, month
from policylab.experiments import read_events, run
from policylab.metrics import GROUPS, OUTCOME_FIELDS, compare, examples, group_effects, outcomes
from policylab.report import STYLE, header, overview, sources
from policylab.rules import SYNTHETIC, Config, Scenario
from policylab.story import NAMES, divergent_period, story

st.set_page_config(page_title="PolicyLab · Synthetic demo", layout="wide", initial_sidebar_state="expanded")
DEFAULT = Path(os.getenv("POLICYLAB_RUN", Path(__file__).parent / "runs" / "demo")).resolve()
if not (DEFAULT / "report.html").is_file():
    st.title("PolicyLab · Synthetic demo")
    st.info("Generate the local simulation first, then refresh this page.")
    st.code("python -m policylab demo")
    st.stop()


@st.cache_resource(show_spinner="Running matched scenarios and checking balances locally…")
def variant(original: str, version: int, config: dict):
    digest = sha256(json.dumps([original, version, config], sort_keys=True).encode()).hexdigest()[:16]
    target = Path(original).parent / "scenarios" / digest
    settings = Config(**{**config, "repeal": date.fromisoformat(config["repeal"])})
    run(settings, target)
    return target


def reset_controls():
    for key in ("pl_cap", "pl_access", "pl_penalty", "pl_repeal"):
        st.session_state.pop(key, None)


defaults = json.loads((DEFAULT / "manifest.json").read_text(encoding="utf-8"))["config"]
controls = st.sidebar.container()
with st.sidebar.expander("Change assumptions"):
    st.caption("Apply the same synthetic population and shocks to a new run. Flex eligibility applies in both worlds.")
    with st.form("scenario"):
        cap = st.number_input("Annual rate cap (%)", 0.0, 100.0, defaults["cap_bp"]/100, 1.0, key="pl_cap")
        access = st.slider("Flex eligibility (%)", 0, 100, defaults["flex_access_pct"], key="pl_access")
        penalty = st.number_input("Monthly late fee ($)", min_value=0, value=defaults["late_fee"]//100,
                                  max_value=max(500, defaults["late_fee"]//100), key="pl_penalty")
        repeal_months = [f"2019-{m:02}" for m in range(3, 13)]
        repeal = st.selectbox("Repeal month", repeal_months,
                              index=repeal_months.index(defaults["repeal"][:7]), format_func=month,
                              key="pl_repeal")
        st.form_submit_button("Run changes", width="stretch", type="primary")
    st.button("Restore defaults", on_click=reset_controls, width="stretch")
custom = dict(defaults, cap_bp=round(cap * 100), flex_access_pct=access,
              late_fee=penalty * 100, repeal=repeal + "-01")
ROOT = DEFAULT if custom == defaults else variant(str(DEFAULT), (DEFAULT / "manifest.json").stat().st_mtime_ns, custom)
VERSION = (str(ROOT), (ROOT / "report.html").stat().st_mtime_ns)


@st.cache_data(show_spinner=False)
def tables(version):
    config = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))["config"]
    return config, *(pd.read_parquet(ROOT / f"{name}.parquet") for name in
                     ("periods", "firms", "households", "persons", "traces", "balances"))


@st.cache_data(show_spinner=False, max_entries=18)
def window(version, scenario, start, end):
    return outcomes(read_events(ROOT, scenario, first=start, last=end, columns=OUTCOME_FIELDS))


@st.cache_data(show_spinner=False, max_entries=8)
def journal(version, scenario, hid):
    return read_events(ROOT, scenario, household_id=hid)


def panel(body):
    # Streamlit strips inline SVG from st.html. Keep the report's vector art as
    # local images and expose exact monthly amounts in the table below.
    def embed_svg(match):
        svg = match.group()
        icon = "aria-hidden" in svg
        if not icon:
            svg = svg.replace("<text ", '<text font-size="13" fill="#576b73" font-family="Arial" ')
        title = re.search('aria-label="([^"]+)"', svg)
        alt = title.group(1) if title else ""
        encoded = base64.b64encode(svg.encode()).decode()
        width = "32px" if icon else "100%"
        return f'<img alt="{alt}" style="width:{width};display:block" src="data:image/svg+xml;base64,{encoded}">'
    body = re.sub("<svg.*?</svg>", embed_svg, body, flags=re.DOTALL)
    st.html(f'<div class="pl">{body}</div>')


cfg, periods, firms, hh, people, traces, checks = tables(VERSION)
st.html(f"""<style>{STYLE}
[data-testid="stMainBlockContainer"]{{max-width:1600px;padding:3.6rem 3.2vw 4rem}}
[data-testid="stSidebar"]{{border-right:1px solid #dce4df}}
[data-testid="stSidebar"] [data-testid="stSidebarUserContent"]{{padding-top:2rem}}
[data-testid="stSidebar"] .stSelectbox div[data-baseweb="select"]>div{{background:#f2f5f2}}
@media(min-width:901px) and (max-width:1210px){{.pl .pl-grid{{grid-template-columns:1fr}}.pl .pl-kpis{{grid-template-columns:1fr 1fr}}}}
@media(max-width:640px){{[data-testid="stMainBlockContainer"]{{padding:4rem 1rem}}}}
</style>""")
dates = periods[periods.scenario == Scenario.BASE].period.tolist()
with controls:
    panel('<div class="pl-label">Experiment controls</div>')
    policy = st.selectbox("Policy", ["Rate cap", "Cap with later repeal"])
    responds = st.toggle("Allow lenders to respond", value=True, disabled=policy != "Rate cap",
                         key="response" if policy == "Rate cap" else "repeal_response",
                         help="Re-evaluate expected margin every quarter. Otherwise keep original outlets and limits.")
    scenario = (Scenario.REPEAL if policy != "Rate cap" else
                Scenario.RESPONSE if responds else Scenario.FIXED)
    if scenario == Scenario.REPEAL:
        st.caption("Lenders respond until and after repeal in " + month(cfg["repeal"][:7]) + ".")
    else:
        st.caption("Lenders can switch products or exit." if responds else
                   "Only Bridge pricing changes. Supply limits stay fixed.")
    start, end = st.select_slider("Comparison window", options=dates, value=("2019-02", "2019-12"),
                                  format_func=lambda d: month(d, True))
    field = st.selectbox("Group households by", list(GROUPS), format_func=GROUPS.get)
    metric_names = {"cost": "Charges incurred", "paid": "Fees paid", "missed": "Months with unpaid bills",
                    "unpaid": "Unpaid balance", "any_unpaid": "Any unpaid bills"}
    metric = st.selectbox("Distribution of", list(metric_names), format_func=metric_names.get)
    st.divider()
    side = st.toggle("Open journal on the right", value=False)
with st.sidebar:
    panel(f'<div class="pl-chiprow"><span class="pl-chip">{SYNTHETIC}</span></div>')
    st.caption(f"Scenario assumptions · {cfg['cap_bp']/100:g}% cap · {cfg['flex_access_pct']}% Flex eligibility"
               f" · {dollars(cfg['late_fee'])} late fee. All outcome figures are model estimates.")
    st.download_button("Download offline report", (ROOT / "report.html").read_bytes(),
                       file_name="PolicyLab.html", mime="text/html", width="stretch",
                       help="Full run from February through December 2019, all policy branches.")

panel(header(cfg))
a, b = [window(VERSION, s.value, start, end) for s in (Scenario.BASE, scenario)]
result = compare(a, b)
groups = group_effects(hh, a, b)
sample = examples(a, b)
base, policy_rows = [periods[(periods.scenario == s) & periods.period.between(start, end)]
                     for s in (Scenario.BASE, scenario)]
panel(f'<div class="pl-label">No reform vs. {LABELS[scenario]} · {month(start)} – {month(end)} · Model estimates</div>')

if side:
    st.html('<style>.pl .pl-grid{grid-template-columns:1fr}.pl .pl-kpis{grid-template-columns:1fr 1fr}</style>')
    main, inspector = st.columns([1.25, 1], gap="medium")
else:
    main = st.container()
    inspector = st.container()
with main:
    panel(overview(base, policy_rows, groups, result, field, metric))
    with st.expander("Lender decisions and supply limits"):
        st.caption("Values are expected three-month contributions at each outlet. Operating results use cash fees "
                   "collected less issuance, funding, overhead and switching costs. Money is in USD.")
        selection = firms[(firms.scenario == scenario) & firms.period.between(start, end)].copy()
        selection["product"] = selection["product"].map(NAMES)
        amounts = ["capital", "principal", "bridge_value", "flex_value", "profit"]
        selection[amounts] = selection[amounts] / 100
        st.dataframe(selection[["period", "firm_id", "review", "product", "contracts", "denied", *amounts]],
                     hide_index=True, width="stretch")
    with st.expander("Paired totals and balance checks"):
        st.caption("Unit weights across all original households. Lower and higher are household counts.")
        rows = []
        for name, label in {**metric_names, "borrower": "Borrowers", "repeat": "Repeat borrowers",
                            "loans": "Contracts", "cash": "Final cash"}.items():
            stats = result[name]
            money = name in ("cost", "paid", "unpaid", "cash")
            rows.append({"Outcome": label, **{k: dollars(stats[k]) if money and k in ("base", "policy")
                                             else f"{stats[k]:,}" for k in ("base", "policy", "lower", "same", "higher")}})
        st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
        err = checks.filter(like="_error").max().max()
        st.caption(f"Maximum residual across all scenarios and months · {dollars(err)}. "
                   f"{result['lower_paid_new_shortfall']:,} households paid less in fees and had a new shortfall.")
        st.download_button("Download selected groups · CSV", groups.to_csv(index=False),
                           file_name="paired-groups.csv", mime="text/csv")
        st.caption("Monthly model estimates. Unpaid amounts are in USD.")
        monthly = pd.concat([base, policy_rows]).copy()
        monthly["unpaid"] = monthly.unpaid / 100
        st.dataframe(monthly[["scenario", "period", "bridge", "flex", "unpaid_hh", "unpaid_pct", "unpaid"]],
                     hide_index=True, width="stretch")

with inspector:
    panel('<h2>Follow one household</h2><p>Choose an example or enter any household ID.</p>')
    left, right = st.columns([1.35, 1])
    selected = left.selectbox("Example", [*sample, "Enter household ID"],
                              format_func=lambda k: f"H{sample[k]} · {k}" if k in sample else k)
    if selected in sample:
        hid = sample[selected]
    else:
        hid = int(st.number_input("Household ID", min_value=1, max_value=cfg["households"], value=1))
    records = []
    for s in (Scenario.BASE, scenario):
        trace = traces[(traces.household_id == hid) & (traces.scenario == s)]
        if trace.empty:
            trace = journal(VERSION, s.value, hid)
        records.append(trace[trace.period.between(start, end)].set_index("period"))
    before, after = records
    options = before.index.tolist()
    focus = divergent_period(before, after)
    current = right.selectbox("Journal month", options, index=options.index(focus), format_func=month,
                              key=f"journal-{hid}-{scenario}-{start}-{end}")
    panel(story(before.loc[current], after.loc[current], hh[hh.household_id == hid].iloc[0],
                people[people.household_id == hid], firms, scenario, cfg))
panel(sources(cfg))
