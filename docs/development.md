# Development

Run backend checks:

```bash
pytest
ruff check .
mypy apps packages
agentlab-attacks
```

Run frontend checks:

```bash
cd apps/web
npm ci
npm run lint
npm run build
```

