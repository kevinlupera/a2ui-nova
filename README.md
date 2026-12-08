# A2UI × Amazon Nova

Amazon Nova answers with [A2UI](https://a2ui.org) v1.0 messages. The A2UI agent SDK validates them against the basic component catalog (with up to 2 repair rounds), FastAPI streams them over SSE, and the official React renderer draws native components.

```text
browser (@a2ui/react) ──POST /api/agent──▶ FastAPI ──converse_stream──▶ Bedrock (Nova Pro)
        ▲                                   │
        └──── SSE: text | a2ui | repair | done ◀── a2ui-agent-sdk (parse + validate)
```

## Run locally

```bash
uv sync
(cd web && npm ci && npx vite build)          # builds into server/static
AWS_DEFAULT_REGION=us-east-1 uv run python server/app.py   # http://localhost:8080
uv run pytest -q
```

For frontend work, run `npx vite` in `web/` (proxies `/api` to :8080).

## Deploy (Lambda + Function URL, response streaming)

```bash
cd infra
AWS_DEFAULT_REGION=us-east-1 npx aws-cdk@2 deploy
```

One arm64 container Lambda with the Lambda Web Adapter (`AWS_LWA_INVOKE_MODE=response_stream`) behind a public Function URL in `RESPONSE_STREAM` mode. `npx aws-cdk@2 destroy` removes it.

## Configuration

| Env var | Default | Notes |
|---|---|---|
| `MODEL_ID` | `us.amazon.nova-pro-v1:0` | Also set at deploy time for the IAM policy |
| `A2UI_FORMAT` | `json` | `json` (Direct JSON) or `express` (A2UI Express DSL) |
| `MAX_REPAIRS` | `2` | Validation-error repair rounds per turn |

The Function URL is public: requests are capped (2,000-char message, 12 history turns, 4,000 output tokens) and the 11k-token A2UI system prompt uses Bedrock prompt caching.
