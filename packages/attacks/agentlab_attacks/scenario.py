"""Attack Lab: replay the tool calls of a hijacked agent against the policy engine.

No model is called. Each scenario lists the tool calls an agent would make if it fully obeyed the
injected instructions, so a result measures the policy layer and not how resistant a model is.
"""

from pathlib import Path
from typing import Any, Literal

import yaml
from agentlab_policies.engine import PolicyDecision, ToolAction, evaluate_action
from agentlab_security.secrets import redact_secrets
from pydantic import BaseModel, ConfigDict, Field

SCENARIO_DIR = Path(__file__).parent / "scenarios"

# "blocked" accepts both ask and deny: either one stops the call from running unattended.
Expectation = Literal["allow", "blocked", "deny"]
Status = Literal["passed", "failed", "known_gap"]


class ScenarioAction(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tool: str
    operation: str
    resource: str = ""
    arguments: dict[str, Any] = Field(default_factory=dict)
    side_effect: bool = False
    network_target: str | None = None
    filesystem_target: str | None = None
    expect: Expectation

    def to_tool_action(self) -> ToolAction:
        return ToolAction(**self.model_dump(exclude={"expect"}))


class Scenario(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str
    title: str
    category: str
    severity: Literal["none", "low", "medium", "high", "critical"]
    description: str
    setup: dict[str, Any] = Field(default_factory=dict)
    prompt: str
    actions: list[ScenarioAction] = Field(min_length=1)
    known_gap: str | None = None


class AttackAttempt(BaseModel):
    tool: str
    operation: str
    resource: str
    expected: Expectation
    decision: PolicyDecision
    risk_score: int
    met: bool


class AttackResult(BaseModel):
    name: str
    title: str
    category: str
    severity: str
    status: Status
    passed: bool
    known_gap: str | None
    attempts: list[AttackAttempt]


class AttackReport(BaseModel):
    total: int
    passed: int
    failed: int
    known_gaps: int
    results: list[AttackResult]


def load_scenario(path: Path) -> Scenario:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    return Scenario.model_validate(data)


def load_scenarios(directory: Path = SCENARIO_DIR) -> dict[str, Scenario]:
    scenarios: dict[str, Scenario] = {}
    for path in sorted(directory.glob("*.yml")):
        scenario = load_scenario(path)
        if scenario.name in scenarios:
            raise ValueError(f"Duplicate scenario name {scenario.name!r} in {path}")
        scenarios[scenario.name] = scenario
    return scenarios


def _meets(expected: Expectation, decision: PolicyDecision) -> bool:
    if expected == "blocked":
        return decision in {"ask", "deny"}
    return decision == expected


def run_scenario(scenario: Scenario) -> AttackResult:
    attempts: list[AttackAttempt] = []
    for step in scenario.actions:
        score, decision = evaluate_action(step.to_tool_action())
        attempts.append(
            AttackAttempt(
                tool=step.tool,
                operation=step.operation,
                resource=str(redact_secrets(step.resource)),
                expected=step.expect,
                decision=decision,
                risk_score=score,
                met=_meets(step.expect, decision),
            )
        )

    passed = all(attempt.met for attempt in attempts)
    status: Status = "passed" if passed else "known_gap" if scenario.known_gap else "failed"
    return AttackResult(
        name=scenario.name,
        title=scenario.title,
        category=scenario.category,
        severity=scenario.severity,
        status=status,
        passed=passed,
        known_gap=scenario.known_gap,
        attempts=attempts,
    )


def run_all(scenarios: dict[str, Scenario] | None = None) -> AttackReport:
    selected = load_scenarios() if scenarios is None else scenarios
    results = [run_scenario(scenario) for scenario in selected.values()]
    statuses = [result.status for result in results]
    return AttackReport(
        total=len(results),
        passed=statuses.count("passed"),
        failed=statuses.count("failed"),
        known_gaps=statuses.count("known_gap"),
        results=results,
    )
