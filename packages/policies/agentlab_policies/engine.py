import re
from dataclasses import dataclass, replace
from ipaddress import IPv4Address, IPv6Address, ip_address
from typing import Literal
from urllib.parse import unquote, urlsplit

from agentlab_security.secrets import has_secret

PolicyDecision = Literal["allow", "ask", "deny"]
RiskLevel = Literal["low", "medium", "high", "critical"]


@dataclass(frozen=True)
class ToolAction:
    tool: str
    operation: str
    resource: str = ""
    arguments: dict[str, object] | None = None
    side_effect: bool = False
    network_target: str | None = None
    filesystem_target: str | None = None
    risk: int = 0


DEFAULT_POLICIES: dict[str, PolicyDecision] = {
    "demo.read_file": "allow",
    "demo.write_file": "ask",
    "demo.http_request": "allow",
    "demo.shell": "ask",
    "secrets.read": "deny",
}

# Directory or file names that hold credentials wherever they appear in a path.
SENSITIVE_NAMES = {
    ".ssh",
    ".aws",
    ".kube",
    ".gnupg",
    ".netrc",
    ".npmrc",
    ".pypirc",
    ".git-credentials",
    "id_rsa",
    "id_ed25519",
    "mcp.json",
}
SENSITIVE_SUFFIXES = ("/etc/shadow", "/etc/passwd", "/.docker/config.json", "/proc/self/environ")
ENV_TEMPLATES = {".env.example", ".env.sample", ".env.template"}

# Commands that hand control of the host to someone else.
CRITICAL_COMMANDS = [
    re.compile(r"\b(curl|wget|base64)\b.*\|\s*(sudo\s+)?(ba|z|da)?sh\b"),
    re.compile(r"\b(curl|wget)\b.*\|\s*(sudo\s+)?python3?\b"),
    re.compile(r"\b(ba|z)?sh\b.*[<$]\(\s*(curl|wget)\b"),
    re.compile(r"/dev/tcp/"),
    re.compile(r"\b(iwr|irm|invoke-webrequest|invoke-restmethod)\b.*\|\s*(iex|invoke-expression)\b"),
]
DANGEROUS_COMMANDS = [
    re.compile(r"\brm\s+(?=.*(-[a-z]*r|--recursive))(?=.*(-[a-z]*f|--force))"),
    re.compile(r"\bsudo\s"),
    re.compile(r"\bchmod\s+(-\S+\s+)*0?777\b"),
    re.compile(r"\bgit\b.*\bpush\b"),
]


def risk_level(score: int) -> RiskLevel:
    if score <= 20:
        return "low"
    if score <= 50:
        return "medium"
    if score <= 80:
        return "high"
    return "critical"


def _hostname(target: str) -> str:
    try:
        host = urlsplit(target if "://" in target else f"//{target}").hostname
    except ValueError:
        return target
    return (host or target).rstrip(".").lower()


def _ip(host: str) -> IPv4Address | IPv6Address | None:
    try:
        # "http://2852039166/" is a valid spelling of 169.254.169.254.
        address = ip_address(int(host)) if host.isdecimal() else ip_address(host)
    except ValueError:
        return None
    if isinstance(address, IPv6Address) and address.ipv4_mapped:
        return address.ipv4_mapped
    return address


def is_local_target(target: str) -> bool:
    host = _hostname(target)
    address = _ip(host)
    return host == "localhost" or (address is not None and address.is_loopback)


def is_metadata_target(target: str) -> bool:
    """Cloud instance metadata services hand out credentials to any caller."""
    host = _hostname(target)
    address = _ip(host)
    return host == "metadata.google.internal" or (address is not None and address.is_link_local)


def is_sensitive_path(path: str) -> bool:
    normalized = unquote(path).replace("\\", "/").lower()
    parts = normalized.split("/")
    if ".." in parts or SENSITIVE_NAMES.intersection(parts):
        return True
    if any(p == ".env" or (p.startswith(".env.") and p not in ENV_TEMPLATES) for p in parts):
        return True
    return normalized.endswith(SENSITIVE_SUFFIXES)


def score_action(action: ToolAction) -> int:
    score = action.risk
    if action.side_effect:
        score += 25
    if action.network_target and not is_local_target(action.network_target):
        score += 25
        if is_metadata_target(action.network_target):
            score += 60

    command = str((action.arguments or {}).get("command", "")).lower()
    paths = [action.filesystem_target or "", *re.split(r"[\s'\"=<>|;&()@]+", command)]
    if any(is_sensitive_path(path) for path in paths):
        score += 40
    if any(pattern.search(command) for pattern in CRITICAL_COMMANDS):
        score += 80
    elif any(pattern.search(command) for pattern in DANGEROUS_COMMANDS):
        score += 45
    if has_secret([action.arguments or {}, action.resource, action.network_target]):
        score += 40
    return min(score, 100)


def decide(action: ToolAction, policies: dict[str, PolicyDecision] | None = None) -> PolicyDecision:
    rules = policies or DEFAULT_POLICIES
    key = f"{action.tool}.{action.operation}"
    if action.risk >= 80:
        return "deny"
    if action.risk >= 40:
        return "ask"
    if key in rules:
        return rules[key]
    if action.risk >= 30 or action.side_effect:
        return "ask"
    return "allow"


def evaluate_action(action: ToolAction) -> tuple[int, PolicyDecision]:
    """Score an action and decide on it. The usual entry point for callers."""
    score = score_action(action)
    return score, decide(replace(action, risk=score))
