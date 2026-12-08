"""A2UI + Amazon Nova demo: Nova writes A2UI messages, the A2UI SDK validates them, SSE streams them."""

import json
import os
from datetime import date
from pathlib import Path
from typing import Literal

import boto3
from a2ui.core.basic_catalog import BasicCatalog
from a2ui.core.exceptions import A2uiError
from a2ui.core.schema import ProtocolVersion
from a2ui.inference_formats import DirectJsonFormatFactory, ExpressFormatFactory, to_message_dicts
from a2ui.processor import A2uiGenerator, CatalogConfig
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel, Field

MODEL_ID = os.environ.get("MODEL_ID", "us.amazon.nova-pro-v1:0")
STATIC_DIR = Path(os.environ.get("STATIC_DIR", Path(__file__).parent / "static"))
# Cost guards: the Function URL is public, so every request is bounded.
MAX_MESSAGE_CHARS = 2_000
MAX_HISTORY = 12
MAX_TOKENS = 4_000
MAX_REPAIRS = int(os.environ.get("MAX_REPAIRS", 2))

catalog = BasicCatalog(ProtocolVersion.V1_0)
FORMATS = {"json": DirectJsonFormatFactory, "express": ExpressFormatFactory}
processor = A2uiGenerator(
    [CatalogConfig(catalog)], inference_format_factory=FORMATS[os.environ.get("A2UI_FORMAT", "json")]()
).create_processor({"1.0": {"supportedCatalogIds": [catalog.catalog_id]}})
SYSTEM_PROMPT = f"""You are a helpful assistant inside a generative UI demo.
Answer every request with one short sentence plus an interactive UI: forms, cards,
lists, choices, buttons. Prefer UI over long prose.
There is no real backend: when the user submits a form or presses a button you receive
the action as JSON; reply with the next UI as if the action succeeded (confirmations,
results, next step). Make up plausible sample data and say it is sample data.
Today is {{today}}.
Common mistakes to avoid: `children` and `child` hold component id strings, never inline
objects (declare every component flat in `components`); ids use only letters, digits and
underscores (day1_card, not day1-card).

{processor.prompt_snippet}"""

bedrock = boto3.client("bedrock-runtime")
app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)


class Turn(BaseModel):
    role: Literal["user", "assistant"]
    text: str = Field(min_length=1, max_length=16_000)  # assistant turns carry their A2UI JSON


class AgentRequest(BaseModel):
    message: str = Field(min_length=1, max_length=MAX_MESSAGE_CHARS)
    history: list[Turn] = Field(default=[], max_length=MAX_HISTORY)


def to_converse(history: list[Turn], message: str) -> list[dict]:
    turns = history
    if turns and turns[0].role == "assistant":  # Converse must start with a user turn
        turns = turns[1:]
    return [{"role": t.role, "content": [{"text": t.text}]} for t in turns] + [
        {"role": "user", "content": [{"text": message}]}
    ]


def sse(event: dict) -> str:
    return f"data: {json.dumps(event)}\n\n"


def run_model(messages: list[dict], raw: list[str]):
    """Stream one Nova response through the A2UI parser, yielding SSE events; raw text goes to `raw`."""
    response = bedrock.converse_stream(
        modelId=MODEL_ID,
        # The ~11k-token A2UI prompt is identical on every call: cache it.
        system=[
            {"text": SYSTEM_PROMPT.replace("{today}", date.today().isoformat())},
            {"cachePoint": {"type": "default"}},
        ],
        messages=messages,
        inferenceConfig={"maxTokens": MAX_TOKENS, "temperature": 0.3},
    )
    stream = processor.open_stream()

    def emit(parts):
        for part in parts:
            if hasattr(part, "a2ui"):
                yield sse({"type": "a2ui", "messages": to_message_dicts(part.a2ui)})
            elif part.text:
                yield sse({"type": "text", "text": part.text})

    for event in response["stream"]:
        chunk = event.get("contentBlockDelta", {}).get("delta", {}).get("text")
        if chunk:
            raw.append(chunk)
            yield from emit(stream.feed(chunk))
    yield from emit(stream.close())


def agent_events(req: AgentRequest):
    messages = to_converse(req.history, req.message)
    # ponytail: bounded repair rounds; past MAX_REPAIRS the error is surfaced, not retried forever.
    for attempt in range(MAX_REPAIRS + 1):
        raw: list[str] = []
        try:
            yield from run_model(messages, raw)
            yield sse({"type": "done", "raw": "".join(raw)})
            return
        except A2uiError as err:
            if attempt == MAX_REPAIRS:
                yield sse({"type": "error", "error": str(err)})
                return
            yield sse({"type": "repair", "error": str(err)})
            messages += [
                {"role": "assistant", "content": [{"text": "".join(raw) or "(invalid output)"}]},
                {"role": "user", "content": [{"text": f"Your A2UI block failed validation: {err}\nSend the full corrected answer."}]},
            ]


@app.post("/api/agent")
def agent(req: AgentRequest):
    return StreamingResponse(agent_events(req), media_type="text/event-stream")


@app.get("/{path:path}")
def static(path: str):
    root = STATIC_DIR.resolve()
    if "\0" in path:
        raise HTTPException(404)
    file = (root / path).resolve()
    if not file.is_relative_to(root):
        raise HTTPException(404)
    return FileResponse(file if file.is_file() else root / "index.html")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=int(os.environ.get("PORT", 8080)))
