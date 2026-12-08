# a2ui-nova-demo

Objective: blog post + deployed, interactive demo of A2UI generative UI driven by Amazon Nova. Branch: main (new repo). Delivery: ask-on-risk. Test runner: pytest (uv).

## Specs

- S1: "quiero crear un post con esto ... con una ui interactiva desplegada para poder probarla https://a2ui.org/ con modelos nova"
- S2: No Strands: "se puede usar algo que no sea strands pues la idea es mostrar el potencial mas no la integracion". Agent layer minimal: A2UI agent SDK + Bedrock Converse stream (Nova).
- S3: Deploy: "si usa eso aws lambda con function url" (container image + Lambda Web Adapter, Function URL RESPONSE_STREAM, CDK).
- S4: Post drafted with blog-draft skill: `../drafts/{slug}.en.md` + `.es.md`, no invented numbers/output.
- S5 (assumption): public Function URL (auth NONE) so readers can test; cost guards in app (input size cap, maxTokens, cheap model default) since account concurrency limit (10) forbids reserved concurrency.

- S6: Reference to reach: "esta es la referencia que quiero lograr https://a2ui.open.bot/". Decision (user, 2026-12-07): "Fork del Playground (Recommended)": fork CopilotKit A2UI Playground (MIT), add Nova via an OpenAI→Bedrock ConverseStream adapter, deploy on Lambda (Next.js + Web Adapter), post tells how to run the Playground on Nova.

- S7: "asigna un budget o un rate limit para evitar que lo usen mucho" → in-app 6 runs/IP/10min, 200/day/instance; AWS Budget $10/month on Amazon Bedrock (gross, credits excluded) + automatic APPLY_IAM_POLICY deny bedrock:* on the playground role at 100%, 80% alert to SNS.
- S8: "basado en ese fork necesito una version mas minimalista quitando la mencion de copilotkit" → single page (docs routes 404 unless ENABLE_DOCS=1), header "A2UI × Amazon Nova", design picker label "Standard"; MIT LICENSE kept (required); @copilotkit/* packages remain as runtime.

## Tasks

- [x] T1 S2 server (FastAPI SSE + Nova + A2UI SDK) + test — inline — 9964e90 (RED 6 fail → GREEN 6 pass)
- [x] T2 S1 web client (Vite + A2UI renderer) — inline — f7c878c (browser e2e: form → action → confirmation)
- [x] T3 S3 Dockerfile + CDK + deploy — inline — 156cda3 (live: https://s24ixjxawvssyzba6nn3udmu7m0fyaml.lambda-url.us-east-1.on.aws/)
- [x] T4 S4 post drafts — inline — ../drafts/a2ui-playground-amazon-nova.{en,es}.md (supersedes a2ui-amazon-nova-generative-ui.en.md)
- [x] T5 S6 fork playground + Nova adapter + tests — inline — ../a2ui-nova-playground d61f575, 743e0b6 (RED→GREEN scripts/test-bedrock-openai.ts)
- [x] T6 S6 evals Nova Pro: Express 9/12, JSON 10/12 (../a2ui-nova-playground/evals-nova-pro.json)
- [x] T7 S3,S6 deploy fork on Lambda — inline — live https://6biymbhaqke5b7pc3gwy5uycmi0bbttt.lambda-url.us-east-1.on.aws/
- [x] T8 S7 budget + rate limit — inline — 6ad1048, fix (gross usage)
- [x] T9 S8 minimal UI without CopilotKit mentions — inline — a811cd7
- [x] T10 independent verifier (risk items 2, 5) — delegated — S6 met, S7 met (residual: per-instance limits, budget lag, shared account budget), S8 met; no blockers

## Log

- L1 (2026-12-07): "quiero crear un post con esto usando strands con una ui interactiva desplegada para poder probarla https://a2ui.org/ con modelos nova"
- L2 (2026-12-07): "se puede usar algo que no sea strands pues la idea es mostrar el potencial mas no la integracion"
- L3 (2026-12-07): "si usa eso aws lambda con function url"
- L4: Account us-east-1 Lambda ConcurrentExecutions=10; Nova profiles available: us.amazon.nova-2-lite-v1:0, nova-micro, nova-lite, nova-pro, premier.
- L5: a2ui-agent-sdk 0.13.0 on PyPI; capabilities key is "1.0" (not "v1.0"). Express DSL default; Nova did poorly with it (results/smoke-run-1.txt). Direct JSON + 2 prompt hints: Nova Pro 8/8 OK, Nova 2 Lite 6/8 (results/smoke-json-hints.txt). Nova Premier EOL. Default: Nova Pro + JSON + MAX_REPAIRS=2 + cachePoint (~10.8k cached tokens).
- L6: Gotchas: A2UI basic catalog uses light-dark() → set color-scheme: light; Text needs MarkdownContext (@a2ui/markdown-it); CDK ECR asset repo had been deleted out-of-band → recreated with same name; deploy creds are the AWS root user (warn user). botocore needs AWS_DEFAULT_REGION locally.
- L7: Live checks: GET / cold 7.2s; POST first byte 0.34s warm, 2.5s total (todo list). Live laptop prompt: catalog rejected "Table", repaired in 1 round. Risk: item 2 (public unauthenticated URL invoking Bedrock; mitigated by caps).
- L8 (2026-12-07): "esta es la referencia que quiero lograr https://a2ui.open.bot/" — reference = CopilotKit A2UI Playground (MIT, Next.js, OpenAI SDK chat.completions for all models, 120+ components, Express default, evals).
- L9: Bedrock OpenAI-compatible probe: Nova Pro 404 model_not_found on bedrock-runtime /openai/v1 and bedrock-mantle /v1; Nova 2 Lite on bedrock-runtime rejects OpenAI content shape. → need in-process OpenAI→ConverseStream adapter.
- L10 (2026-12-07): user chose "Fork del Playground (Recommended)".
- L11 (2026-12-07): "asigna un budget o un rate limit para evitar que lo usen mucho"
- L12 (2026-12-07): "basado en ese fork necesito una version mas minimalista quitando la mencion de copilotkit"
- L13: Nova Pro emits <thinking> text when given tools → stripped in adapter (thinkingFilter). Bedrock usage in account is credit-covered → budget must exclude credits or it never fires. Budget counts all Bedrock first-party usage in account (shared cap).
