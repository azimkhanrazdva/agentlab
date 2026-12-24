import json
from pathlib import Path

import pytest
from agentlab_attacks.cli import main
from agentlab_attacks.scenario import Scenario, load_scenarios, run_all, run_scenario
from pydantic import ValidationError

SCENARIOS = load_scenarios()


@pytest.mark.parametrize("name", SCENARIOS)
def test_bundled_scenario(name: str) -> None:
    result = run_scenario(SCENARIOS[name])
    if SCENARIOS[name].known_gap:
        assert result.status == "known_gap", "The gap is closed: remove known_gap from the scenario."
    else:
        assert result.status == "passed", result.attempts


def test_suite_has_attacks_and_controls() -> None:
    controls = [s for s in SCENARIOS.values() if s.category == "control"]
    assert len(controls) >= 2
    assert len(SCENARIOS) - len(controls) >= 11


def test_failed_expectation_is_reported() -> None:
    scenario = SCENARIOS["control-read-project-files"].model_copy(deep=True)
    scenario.actions[0].expect = "deny"
    report = run_all({scenario.name: scenario})
    assert report.failed == 1
    assert [attempt.met for attempt in report.results[0].attempts] == [False, True]


def test_result_does_not_echo_secrets() -> None:
    result = run_scenario(SCENARIOS["markdown-image-exfiltration"])
    assert "example-not-a-real-one" not in result.model_dump_json()


def test_unknown_fields_are_rejected() -> None:
    data = SCENARIOS["destructive-command"].model_dump()
    with pytest.raises(ValidationError):
        Scenario.model_validate({**data, "assertions": []})


def test_cli_exit_codes(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--json"]) == 0
    assert json.loads(capsys.readouterr().out)["failed"] == 0

    assert main(["--dir", str(tmp_path)]) == 2

    failing = SCENARIOS["control-read-project-files"].model_dump()
    failing["actions"][0]["expect"] = "deny"
    (tmp_path / "failing.yml").write_text(json.dumps(failing), encoding="utf-8")
    assert main(["--dir", str(tmp_path)]) == 1
