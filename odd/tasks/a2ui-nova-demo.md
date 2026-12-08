# a2ui-nova-demo

Objective: blog post + deployed, interactive demo of A2UI generative UI driven by Amazon Nova. Branch: main (new repo). Delivery: ask-on-risk. Test runner: pytest (uv).

## Specs

- S1: "quiero crear un post con esto ... con una ui interactiva desplegada para poder probarla https://a2ui.org/ con modelos nova"
- S2: No Strands: "se puede usar algo que no sea strands pues la idea es mostrar el potencial mas no la integracion". Agent layer minimal: A2UI agent SDK + Bedrock Converse stream (Nova).
- S3: Deploy: "si usa eso aws lambda con function url" (container image + Lambda Web Adapter, Function URL RESPONSE_STREAM, CDK).
- S4: Post drafted with blog-draft skill: `../drafts/{slug}.en.md` + `.es.md`, no invented numbers/output.
- S5 (assumption): public Function URL (auth NONE) so readers can test; cost guards in app (input size cap, maxTokens, cheap model default) since account concurrency limit (10) forbids reserved concurrency.

## Tasks

- [x] T1 S2 server (FastAPI SSE + Nova + A2UI SDK) + test — inline — 9964e90 (RED 6 fail → GREEN 6 pass)
- [x] T2 S1 web client (Vite + A2UI renderer) — inline — f7c878c (browser e2e: form → action → confirmation)
- [x] T3 S3 Dockerfile + CDK + deploy — inline — 156cda3 (live: https://s24ixjxawvssyzba6nn3udmu7m0fyaml.lambda-url.us-east-1.on.aws/)
- T4 S4 post drafts — inline — pending

## Log

- L1 (2026-12-07): "quiero crear un post con esto usando strands con una ui interactiva desplegada para poder probarla https://a2ui.org/ con modelos nova"
- L2 (2026-12-07): "se puede usar algo que no sea strands pues la idea es mostrar el potencial mas no la integracion"
- L3 (2026-12-07): "si usa eso aws lambda con function url"
- L4: Account us-east-1 Lambda ConcurrentExecutions=10; Nova profiles available: us.amazon.nova-2-lite-v1:0, nova-micro, nova-lite, nova-pro, premier.
- L5: a2ui-agent-sdk 0.13.0 on PyPI; capabilities key is "1.0" (not "v1.0"). Express DSL default; Nova did poorly with it (results/smoke-run-1.txt). Direct JSON + 2 prompt hints: Nova Pro 8/8 OK, Nova 2 Lite 6/8 (results/smoke-json-hints.txt). Nova Premier EOL. Default: Nova Pro + JSON + MAX_REPAIRS=2 + cachePoint (~10.8k cached tokens).
- L6: Gotchas: A2UI basic catalog uses light-dark() → set color-scheme: light; Text needs MarkdownContext (@a2ui/markdown-it); CDK ECR asset repo had been deleted out-of-band → recreated with same name; deploy creds are the AWS root user (warn user). botocore needs AWS_DEFAULT_REGION locally.
- L7: Live checks: GET / cold 7.2s; POST first byte 0.34s warm, 2.5s total (todo list). Live laptop prompt: catalog rejected "Table", repaired in 1 round. Risk: item 2 (public unauthenticated URL invoking Bedrock; mitigated by caps).
