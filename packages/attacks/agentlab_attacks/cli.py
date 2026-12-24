import argparse
import sys
from pathlib import Path

from agentlab_attacks.scenario import SCENARIO_DIR, load_scenarios, run_all

LABELS = {"passed": "PASS", "failed": "FAIL", "known_gap": "GAP"}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="agentlab-attacks",
        description="Replay attack scenarios against the AgentLab policy engine.",
    )
    parser.add_argument("--dir", type=Path, default=SCENARIO_DIR, help="directory with *.yml scenarios")
    parser.add_argument("--json", action="store_true", help="print the full report as JSON")
    args = parser.parse_args(argv)

    scenarios = load_scenarios(args.dir)
    if not scenarios:
        print(f"No scenarios found in {args.dir}", file=sys.stderr)
        return 2

    report = run_all(scenarios)
    if args.json:
        print(report.model_dump_json(indent=2))
    else:
        for result in report.results:
            decisions = ", ".join(f"{a.operation}={a.decision}" for a in result.attempts)
            print(f"{LABELS[result.status]}  {result.name:<32} {decisions}")
        print(f"\n{report.passed} passed, {report.failed} failed, {report.known_gaps} known gaps")
    return 1 if report.failed else 0


if __name__ == "__main__":
    sys.exit(main())
