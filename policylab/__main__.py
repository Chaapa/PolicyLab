import argparse
from datetime import date
from pathlib import Path

from .rules import Config, SYNTHETIC, Scenario


def main():
    import sys
    if sys.argv[1:2] == ["state"]:
        from .state.runner import main as state
        return state(sys.argv[2:])
    parser = argparse.ArgumentParser(prog="python -m policylab", description=SYNTHETIC)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("demo", "diagnostics"):
        cmd = commands.add_parser(name)
        cmd.add_argument("--households", type=int, default=10_000)
        cmd.add_argument("--seed", type=int, default=42)
        cmd.add_argument("--out", type=Path, default=Path("runs") / name)
        cmd.add_argument("--repeal", default="2019-08", help="YYYY-MM")
        cmd.add_argument("--access", type=int, default=65, help="Flex eligibility, percent")
        cmd.add_argument("--late-fee", type=int, default=0, help="Penalty in whole dollars")
        cmd.add_argument("--cap-bp", type=int, default=3600, help="Synthetic annual cap in basis points")
        if name == "diagnostics":
            cmd.add_argument("--seeds", type=int, default=30)
    args = parser.parse_args()
    try:
        cfg = Config(households=args.households, seed=args.seed,
                     repeal=date.fromisoformat(args.repeal + "-01"), cap_bp=args.cap_bp,
                     flex_access_pct=args.access, late_fee=args.late_fee * 100)
    except ValueError as exc:
        parser.error(str(exc))
    from .experiments import diagnostics, run
    print(f"{SYNTHETIC} | {cfg.households:,} households | seed {cfg.seed} | no historical calibration")
    if args.command == "diagnostics":
        print(diagnostics(cfg, args.seeds, args.out).to_string())
        return
    results, perf = run(cfg, args.out)
    print("Feb-Dec 2019 | compared with no_reform | USD cents in Parquet files")
    for s in Scenario:
        r = results[s]
        u = r["any_unpaid"]
        print(f"{s.value:18} lower charges {r['cost']['lower']:5}  paid less {r['paid']['lower']:5}  "
              f"ever short {u['policy']:5}  new {u['higher']:4}  avoided {u['lower']:4}  "
              f"net {u['delta_pp']:+.2f} pp")
    print(f"{perf['seconds']:.3f} s | peak RSS {perf['peak_rss_mib']} MiB | {args.out / 'report.html'}")


if __name__ == "__main__":
    main()
