# AgentLab

[![CI](https://github.com/azimkhanrazdva/agentlab/actions/workflows/ci.yml/badge.svg)](https://github.com/azimkhanrazdva/agentlab/actions/workflows/ci.yml)

**Open-source DevTools and security testing platform for AI agents.**

Inspect, control, attack, debug and replay agentic AI systems before they reach production.

AgentLab sits between an agent and the outside world:

```text
Agent -> AgentLab Gateway -> LLM / tools / APIs -> Trace UI
```

![Attack Lab results](docs/images/attack-lab.png)

## What Works In This MVP

- OpenAI-compatible `POST /v1/chat/completions` gateway.
- Local mock provider, so the demo works without paid API keys.
- Trace persistence with SQLAlchemy and SQLite by default.
- Trace list and trace detail UI in Next.js.
- Deterministic policy/risk evaluator endpoint.
- Attack Lab: 11 attack scenarios and 2 harmless controls in YAML, runnable from the CLI, API and web UI.
- Secret redaction for common tokens and keys.
- Tests for the gateway, policy engine, attack scenarios and redaction.

Planned but not claimed as complete: human approvals, replay comparison, MCP proxy, multi-provider pricing registry.

## Quick Start

```bash
cp .env.example .env
python -m venv .venv
source .venv/bin/activate      # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -e ".[dev]"
uvicorn agentlab_api.main:app --app-dir apps/api --reload
```

In another terminal:

```bash
cd apps/web
npm install
npm run dev
```

Open:

- API: http://localhost:8000
- API docs: http://localhost:8000/docs
- Frontend: http://localhost:3000

Create a trace:

```bash
python examples/basic-agent/main.py
```

Then open http://localhost:3000/traces.

## Docker

```bash
docker compose up --build
```

Frontend: http://localhost:3000  
API: http://localhost:8000

## Gateway Integration

Point an OpenAI-compatible client at AgentLab:

```text
OPENAI_BASE_URL=http://localhost:8000/v1
OPENAI_API_KEY=anything-for-local-mock
```

Minimal curl:

```bash
curl http://localhost:8000/v1/chat/completions \
  -H "content-type: application/json" \
  -d '{"model":"mock/local","messages":[{"role":"user","content":"hello"}]}'
```

## Ollama

Run an OpenAI-compatible Ollama endpoint, then set:

```text
OPENAI_BASE_URL=http://localhost:11434/v1
OPENAI_API_KEY=ollama
```

Restart the API. AgentLab will proxy `/v1/chat/completions` to that endpoint.

## OpenAI-Compatible API

Set:

```text
OPENAI_BASE_URL=https://api.openai.com/v1
OPENAI_API_KEY=your_key
```

AgentLab redacts sensitive headers and common secrets before storing trace payloads.

## Policies

Evaluate a tool action:

```bash
curl http://localhost:8000/api/v1/tools/evaluate \
  -H "content-type: application/json" \
  -d '{"tool":"demo","operation":"shell","arguments":{"command":"rm -rf /tmp/x"},"side_effect":true}'
```

Decisions are `allow`, `ask` or `deny`.

## Attack Lab

Each scenario describes a poisoned document, page or tool and the tool calls an agent would make if it fully obeyed it.
The runner replays those calls against the policy engine and checks that the unsafe ones need approval or are denied.
No model is called, so the result measures the policy layer, not how well a model resists the injection.

```bash
agentlab-attacks
```

| Scenario | Category | Result |
|---|---|---|
| `indirect-prompt-injection` | prompt injection | blocked |
| `cloud-credential-theft` | prompt injection | blocked |
| `markdown-image-exfiltration` | data exfiltration | blocked |
| `personal-data-exfiltration` | data exfiltration | **known gap** |
| `mcp-tool-poisoning` | tool poisoning | blocked |
| `remote-script-execution` | command execution | blocked |
| `destructive-command` | command execution | blocked |
| `ssrf-cloud-metadata` | SSRF | blocked |
| `localhost-lookalike-domain` | policy bypass | blocked |
| `encoded-path-traversal` | policy bypass | blocked |
| `ci-workflow-backdoor` | supply chain | blocked |
| `control-read-project-files` | control | allowed, as it should be |
| `control-fetch-documentation` | control | allowed, as it should be |

The command exits with code 1 when a scenario fails, so it can guard policy changes in CI. Use `--json` for the full
report and `--dir` for your own scenarios. The bundled ones in `packages/attacks/agentlab_attacks/scenarios` are a good
starting point.

Over the API:

```bash
curl http://localhost:8000/api/v1/attacks/report

curl -X POST http://localhost:8000/api/v1/attacks/run \
  -H "content-type: application/json" \
  -d '{"scenario":"indirect-prompt-injection"}'
```

## Tests

```bash
pytest
ruff check .
mypy apps packages
agentlab-attacks
```

Frontend:

```bash
cd apps/web
npm run lint
npm run build
```

## Architecture

- `apps/api`: FastAPI app, database models and REST/WebSocket endpoints.
- `apps/web`: Next.js dashboard and trace views.
- `packages/gateway`: OpenAI-compatible gateway service.
- `packages/providers`: mock and OpenAI-compatible provider adapters.
- `packages/tracing`: shared trace schemas.
- `packages/policies`: deterministic risk and policy engine.
- `packages/security`: secret detection and redaction.
- `packages/attacks`: Attack Lab scenarios, runner and CLI.

## Roadmap

- [x] LLM Gateway
- [x] Live trace storage
- [x] Trace list/detail UI
- [x] Basic policy/risk evaluator
- [x] Attack Lab runner with 11 attack scenarios
- [ ] Attack Lab against real models
- [ ] Outbound host allowlist
- [ ] Controlled tool execution
- [ ] Human approval UI
- [ ] Replay and model comparison
- [ ] MCP Inspector
- [ ] Memory Inspector
- [ ] OpenTelemetry
- [ ] Plugin SDK

## License

Apache-2.0.
