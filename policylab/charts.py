"""Accessible inline SVG figures. No browser scripts or network fonts."""
import math
from datetime import datetime
from html import escape

from .rules import Scenario

TEAL = "#00796C"
NAVY = "#36546E"
ORANGE = "#C65B35"
LIGHT = "#DAE1DF"
LABELS = {Scenario.BASE: "No reform", Scenario.FIXED: "Fixed supply",
          Scenario.RESPONSE: "Lenders respond", Scenario.REPEAL: "Later repeal"}


def month(period, short=False):
    return datetime.strptime(period, "%Y-%m").strftime("%b %y" if short else "%B %Y")


def dollars(cents, digits=2):
    return f"{'-' if cents < 0 else ''}${abs(cents) / 100:,.{digits}f}"


def legend(entries):
    return '<div class="pl-key">' + "".join(
        f'<span><i style="background:{color}"></i>{text}</span>' for color, text in entries) + "</div>"


def axis_ceiling(peak):
    if peak <= 4:
        return 4
    power = 10 ** math.floor(math.log10(peak / 4))
    return math.ceil(peak / 4 / power) * power * 4


def timeline(base, policy, kind="credit"):
    """Origination mix with a baseline total, or matched rates of unpaid bills."""
    lending = kind == "credit"
    rows = list(policy.itertuples())
    ref = list(base.itertuples())
    n = len(rows)
    wide = 560
    lo, hi, left, right = 18, 188, 54, 548
    width = (right - left) / n
    xs = [left + width * (i + 0.5) for i in range(n)]
    values = [r.loans if lending else r.unpaid_pct for r in rows + ref]
    bottom = 0
    top = axis_ceiling(max(values))
    if not lending:
        step = max(1, math.ceil((max(values) - min(values) + 1) / 4))
        bottom = max(0, math.floor((max(values) + min(values)) / 2) - 2 * step)
        top = bottom + step * 4
        if top < max(values):
            top += 4

    def y(value):
        return hi - (hi - lo) * (value - bottom) / (top - bottom)

    def label(value):
        return f"{value:,.0f}" if lending else f"{value:.0f}%"

    def path(seq, attr, color, dash=""):
        points = " ".join(f"{x:.2f},{y(getattr(r, attr)):.2f}" for x, r in zip(xs, seq))
        return (f'<polyline points="{points}" stroke="{color}" stroke-width="2.6" '
                f'fill="none" stroke-linecap="round" stroke-linejoin="round" {dash}/>')

    title = "Monthly originations by product" if lending else "Share of households with unpaid bills"
    svg = [f'<svg viewBox="0 0 {wide} 221" role="img" aria-label="{title}" xmlns="http://www.w3.org/2000/svg">']
    for i in range(5):
        val = bottom + (top - bottom) * i / 4
        svg.append(f'<path d="M{left} {y(val)}H{right}" stroke="#DFE6E3"/>'
                   f'<text x="{left-9}" y="{y(val)+4}" text-anchor="end">{label(val)}</text>')
    for i, (x, r) in enumerate(zip(xs, rows)):
        if r.period == "2019-02" and i > 0:
            split = x - width / 2
            svg.append(f'<path d="M{split} {lo}V{hi}" stroke="{ORANGE}" stroke-dasharray="4,4"/>'
                       f'<text x="{split+5}" y="12" style="fill:{ORANGE}">Cap</text>')
        if lending:
            w = min(36, width * .73)
            for lower, upper, color in [(0, r.bridge, TEAL), (r.bridge, r.loans, "#E4AE57")]:
                svg.append(f'<rect x="{x-w/2:.2f}" y="{y(upper):.2f}" width="{w:.2f}" '
                           f'height="{y(lower)-y(upper):.2f}" rx="1.5" fill="{color}"/>')
        if i % max(1, math.ceil(n / 6)) == 0:
            svg.append(f'<text x="{x}" y="211" text-anchor="middle">{month(r.period, True)}</text>')
    if lending:
        svg.append(path(ref, "loans", NAVY))
    else:
        svg.append(path(rows, "unpaid_pct", TEAL))
        svg.append(path(ref, "unpaid_pct", NAVY, 'stroke-dasharray="5,5"'))
    for i, (x, r, a) in enumerate(zip(xs, rows, ref)):
        if lending:
            tip = f"Bridge {r.bridge:,} · Flex {r.flex:,} · Baseline {a.loans:,}"
        else:
            tip = f"Policy {r.unpaid_pct:.2f}% ({r.unpaid_hh:,}) · Baseline {a.unpaid_pct:.2f}% ({a.unpaid_hh:,})"
        if n == 1 or i == n - 1:
            for val, color in ([(a.loans, NAVY)] if lending else [(a.unpaid_pct, NAVY), (r.unpaid_pct, TEAL)]):
                svg.append(f'<circle cx="{x}" cy="{y(val)}" fill="{color}" r="3.6"/>')
        svg.append(f'<rect x="{x-width/2:.2f}" y="14" width="{width:.2f}" height="{hi-lo+6}" '
                   f'fill="transparent"><title>{month(r.period)} · {tip}</title></rect>')
    svg.append("</svg>")
    keys = ([(TEAL, "Bridge"), ("#E4AE57", "Flex"), (NAVY, "Baseline total")] if lending
            else [(TEAL, "Policy"), (NAVY, "No reform")])
    return f'<div class="pl-panel"><h3>{title}</h3>{legend(keys)}{"".join(svg)}</div>'


def distribution(frame, metric, group_label):
    text = {"cost": "Charges incurred", "paid": "Fees paid", "missed": "Months with unpaid bills",
            "unpaid": "Ending unpaid balance", "any_unpaid": "Any unpaid bills"}[metric]
    rows = []
    ordering = ["Under $2k", "$2–3k", "Over $3k", "No cash", "$0.01–400", "Over $400"]
    frame = frame.sort_values("group", key=lambda c: c.map(dict(zip(ordering, range(len(ordering))))),
                              kind="stable")
    for r in frame.itertuples():
        bars = []
        for v, color in ((r.lower, TEAL), (r.same, LIGHT), (r.higher, ORANGE)):
            bars.append(f'<i style="width:{100*v/r.n:.4f}%;background:{color}" '
                        f'title="{v:,} of {r.n:,} households"></i>')
        name = {"True": "Has account", "False": "No account"}.get(r.group, r.group)
        rows.append(f'<div class="pl-band"><span>{escape(name)} <small>({r.n:,})</small></span>'
                    f'<b style="color:{TEAL}">{r.lower/r.n:.1%}</b><div>{"".join(bars)}</div>'
                    f'<b style="color:{ORANGE}">{r.higher/r.n:.1%}</b></div>')
    return (f'<div class="pl-panel"><h3>{text} by {group_label.lower()}</h3>'
            + legend([(TEAL, "Lower"), (LIGHT, "Same"), (ORANGE, "Higher")])
            + "".join(rows) + '</div>')
