# a2ui-nova-demo

Objective: blog post + deployed, interactive demo of A2UI generative UI driven by Amazon Nova. Branch: main (new repo). Delivery: ask-on-risk. Test runner: pytest (uv).

## Specs

- S1: "quiero crear un post con esto ... con una ui interactiva desplegada para poder probarla https://a2ui.org/ con modelos nova"
- S2: No Strands: "se puede usar algo que no sea strands pues la idea es mostrar el potencial mas no la integracion". Agent layer minimal: A2UI agent SDK + Bedrock Converse stream (Nova).
- S3: Deploy: "si usa eso aws lambda con function url" (container image + Lambda Web Adapter, Function URL RESPONSE_STREAM, CDK).
- S4: Post drafted with blog-draft skill: `../drafts/{slug}.en.md` + `.es.md`, no invented numbers/output.
- S5 (assumption): public Function URL (auth NONE) so readers can test; cost guards in app (input size cap, maxTokens, cheap model default) since account concurrency limit (10) forbids reserved concurrency.

## Tasks

- T1 S2 server (FastAPI SSE + Nova + A2UI SDK) + test — inline — pending
- T2 S1 web client (Vite + A2UI renderer) — inline — pending
- T3 S3 Dockerfile + CDK + deploy — inline — pending
- T4 S4 post drafts — inline — pending

## Log

- L1 (2026-12-07): "quiero crear un post con esto usando strands con una ui interactiva desplegada para poder probarla https://a2ui.org/ con modelos nova"
- L2 (2026-12-07): "se puede usar algo que no sea strands pues la idea es mostrar el potencial mas no la integracion"
- L3 (2026-12-07): "si usa eso aws lambda con function url"
- L4: Account us-east-1 Lambda ConcurrentExecutions=10; Nova profiles available: us.amazon.nova-2-lite-v1:0, nova-micro, nova-lite, nova-pro, premier.
