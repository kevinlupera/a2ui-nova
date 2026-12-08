import json

from fastapi.testclient import TestClient

import app as server

CATALOG = "https://a2ui.org/specification/v1_0/catalogs/basic/catalog.json"
UI = [
    {"version": "1.0", "createSurface": {"surfaceId": "main", "catalogId": CATALOG}},
    {"version": "1.0", "updateComponents": {"surfaceId": "main", "components": [
        {"id": "root", "component": "Column", "children": ["title", "name", "book"]},
        {"id": "title", "component": "Text", "text": "Book a table"},
        {"id": "name", "component": "TextField", "label": "Name", "value": {"@path": "/name"}},
        {"id": "book", "component": "Button", "child": "book_label",
         "action": {"event": {"name": "book", "context": {"name": {"@path": "/name"}}}}},
        {"id": "book_label", "component": "Text", "text": "Book"},
    ]}},
]
GOOD = f"Here you go <a2ui-json>{json.dumps(UI)}</a2ui-json>"
BAD_UI = [UI[0], {"version": "1.0", "updateComponents": {"surfaceId": "main", "components": [
    {"id": "root", "component": "Text", "text": "Hi", "variant": "h2"}]}}]
BAD = f"<a2ui-json>{json.dumps(BAD_UI)}</a2ui-json>"


class FakeBedrock:
    """Replays canned model outputs, one per converse_stream call, in small chunks."""

    def __init__(self, *outputs):
        self.outputs = list(outputs)
        self.calls = []

    def converse_stream(self, **kwargs):
        self.calls.append(kwargs)
        text = self.outputs.pop(0)
        chunks = [text[i : i + 7] for i in range(0, len(text), 7)]
        return {"stream": [{"contentBlockDelta": {"delta": {"text": c}}} for c in chunks]}


def components(evs):
    """Final component map after applying every streamed createSurface/updateComponents."""
    comps = {}
    for e in evs:
        for m in e.get("messages", []):
            body = m.get("createSurface") or m.get("updateComponents") or {}
            comps.update({c["id"]: c for c in body.get("components", [])})
    return comps


def events(resp):
    return [json.loads(line[6:]) for line in resp.text.splitlines() if line.startswith("data: ")]


def post(fake, payload, monkeypatch):
    monkeypatch.setattr(server, "bedrock", fake)
    return TestClient(server.app).post("/api/agent", json=payload)


def test_streams_text_and_validated_a2ui(monkeypatch):
    fake = FakeBedrock(GOOD)
    resp = post(fake, {"message": "book a table"}, monkeypatch)

    assert resp.status_code == 200
    evs = events(resp)
    assert "".join(e["text"] for e in evs if e["type"] == "text").strip() == "Here you go"
    comps = components(e for e in evs if e["type"] == "a2ui")
    assert comps["root"]["component"] == "Column"
    assert comps["name"]["component"] == "TextField"
    assert evs[-1] == {"type": "done", "raw": GOOD}
    assert fake.calls[0]["messages"][-1]["content"][0]["text"] == "book a table"
    assert fake.calls[0]["system"][-1] == {"cachePoint": {"type": "default"}}


def test_invalid_ui_is_repaired(monkeypatch):
    fake = FakeBedrock(BAD, GOOD)
    resp = post(fake, {"message": "hi"}, monkeypatch)

    evs = events(resp)
    types = [e["type"] for e in evs]
    assert types.count("repair") == 1
    assert "a2ui" in types[types.index("repair") :]
    assert len(fake.calls) == 2
    assert "variant" in fake.calls[1]["messages"][-1]["content"][0]["text"]
    assert evs[-1]["raw"] == GOOD


def test_gives_up_after_max_repairs(monkeypatch):
    fake = FakeBedrock(*[BAD] * (server.MAX_REPAIRS + 1))
    evs = events(post(fake, {"message": "hi"}, monkeypatch))

    assert evs[-1]["type"] == "error"
    assert [e["type"] for e in evs].count("repair") == server.MAX_REPAIRS
    assert len(fake.calls) == server.MAX_REPAIRS + 1


def test_history_is_forwarded_starting_with_user(monkeypatch):
    fake = FakeBedrock(GOOD)
    history = [{"role": "assistant" if i % 2 == 0 else "user", "text": f"m{i}"} for i in range(server.MAX_HISTORY)]
    post(fake, {"message": "next", "history": history}, monkeypatch)

    msgs = fake.calls[0]["messages"]
    assert len(msgs) == server.MAX_HISTORY  # leading assistant turn dropped, new message added
    assert msgs[0]["role"] == "user"


def test_rejects_oversized_message(monkeypatch):
    resp = post(FakeBedrock(), {"message": "x" * (server.MAX_MESSAGE_CHARS + 1)}, monkeypatch)

    assert resp.status_code == 422


def test_serves_web_client(monkeypatch, tmp_path):
    (tmp_path / "index.html").write_text("<h1>demo</h1>")
    monkeypatch.setattr(server, "STATIC_DIR", tmp_path)

    assert TestClient(server.app).get("/").text == "<h1>demo</h1>"


def test_static_route_never_escapes_root(monkeypatch, tmp_path):
    (tmp_path / "static").mkdir()
    (tmp_path / "static" / "index.html").write_text("INDEX")
    (tmp_path / "secret.txt").write_text("SECRET")
    monkeypatch.setattr(server, "STATIC_DIR", tmp_path / "static")
    client = TestClient(server.app)

    for path in ["/%2e%2e/secret.txt", "/..%2fsecret.txt", "/%252e%252e/secret.txt", f"/{tmp_path}/secret.txt"]:
        assert "SECRET" not in client.get(path).text
    assert client.get("/a%00b").status_code == 404


def test_rejects_oversized_history(monkeypatch):
    history = [{"role": "user", "text": "a"}] * (server.MAX_HISTORY + 1)
    resp = post(FakeBedrock(), {"message": "hi", "history": history}, monkeypatch)

    assert resp.status_code == 422


def test_api_docs_are_disabled():
    resp = TestClient(server.app).get("/openapi.json")
    assert '"openapi"' not in resp.text
