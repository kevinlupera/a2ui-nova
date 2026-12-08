import { useRef, useState, type FormEvent } from "react";
import { createRoot } from "react-dom/client";
import { MessageProcessor, type ActionPayload } from "@a2ui/web_core";
import { basicCatalog } from "@a2ui/web_core/catalogs/basic/v1";
import { A2uiSurface, MarkdownContext } from "@a2ui/react";
import { renderMarkdown } from "@a2ui/markdown-it";
import "./style.css";

type Role = "user" | "assistant";
type Turn = {
  id: number;
  role: Role;
  text: string;
  processor?: MessageProcessor<any>;
  messages: unknown[]; // raw A2UI messages, shown in the "view A2UI" panel
  repairs: string[];
  error?: string;
  pending?: boolean;
};

const EXAMPLES = [
  "Book a table for 2 in Lima this Friday",
  "Compare 3 laptops for a developer under $1500",
  "Plan a 3-day trip to Cusco",
  "Create a quick survey about remote work",
];

function App() {
  const [turns, setTurns] = useState<Turn[]>([]);
  const [input, setInput] = useState("");
  const [, rerender] = useState(0);
  const history = useRef<{ role: Role; text: string }[]>([]);
  const busy = turns.some((t) => t.pending);

  function patch(id: number, change: Partial<Turn> | ((t: Turn) => Partial<Turn>)) {
    setTurns((all) => all.map((t) => (t.id === id ? { ...t, ...(typeof change === "function" ? change(t) : change) } : t)));
  }

  function newProcessor() {
    // A tap on a rendered button comes back here as an A2UI action and becomes the next turn.
    return new MessageProcessor([basicCatalog], (action: ActionPayload) =>
      send(`[action] ${JSON.stringify(action)}`, `▶ ${action.name}`),
    );
  }

  async function send(message: string, label = message) {
    const userTurn: Turn = { id: Date.now(), role: "user", text: label, messages: [], repairs: [] };
    const agent: Turn = { id: userTurn.id + 1, role: "assistant", text: "", processor: newProcessor(), messages: [], repairs: [], pending: true };
    setTurns((all) => [...all, userTurn, agent]);

    try {
      const res = await fetch("/api/agent", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message, history: history.current }),
      });
      if (!res.ok || !res.body) throw new Error(`HTTP ${res.status}`);
      const reader = res.body.pipeThrough(new TextDecoderStream()).getReader();
      let buffer = "";
      for (let chunk = await reader.read(); !chunk.done; chunk = await reader.read()) {
        buffer += chunk.value;
        const lines = buffer.split("\n\n");
        buffer = lines.pop()!;
        for (const line of lines) {
          if (line.startsWith("data: ")) handle(JSON.parse(line.slice(6)));
        }
      }
    } catch (err) {
      patch(agent.id, { error: String(err) });
    } finally {
      patch(agent.id, { pending: false });
    }

    function handle(ev: any) {
      if (ev.type === "text") patch(agent.id, (t) => ({ text: t.text + ev.text }));
      if (ev.type === "a2ui") {
        agent.processor!.processMessages(ev.messages);
        patch(agent.id, (t) => ({ messages: [...t.messages, ...ev.messages] }));
        rerender((n) => n + 1);
      }
      if (ev.type === "repair") {
        // The catalog rejected the UI: drop the partial surface, keep the reason visible.
        agent.processor = newProcessor();
        patch(agent.id, (t) => ({ text: "", messages: [], repairs: [...t.repairs, ev.error], processor: agent.processor }));
      }
      if (ev.type === "error") patch(agent.id, { error: ev.error });
      if (ev.type === "done") {
        history.current.push({ role: "user", text: message }, { role: "assistant", text: ev.raw });
      }
    }
  }

  function submit(e: FormEvent) {
    e.preventDefault();
    if (!input.trim() || busy) return;
    send(input.trim());
    setInput("");
  }

  return (
    <div className="page">
      <header>
        <p className="kicker">A2UI v1.0 · Amazon Nova Pro · Bedrock</p>
        <h1>
          The model <em>draws</em> the interface.
        </h1>
        <p className="lede">
          Ask for anything. Nova answers with A2UI messages, the agent SDK validates them against a closed
          component catalog, and this page renders native components. No HTML or JS from the model ever runs.
        </p>
      </header>

      <main>
        {turns.length === 0 && (
          <div className="examples">
            {EXAMPLES.map((ex) => (
              <button key={ex} onClick={() => send(ex)}>
                {ex}
              </button>
            ))}
          </div>
        )}
        {turns.map((t) => (t.role === "user" ? <UserTurn key={t.id} turn={t} /> : <AgentTurn key={t.id} turn={t} />))}
      </main>

      <form onSubmit={submit}>
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Describe what you need…"
          maxLength={2000}
          aria-label="Message"
        />
        <button disabled={busy || !input.trim()}>{busy ? "Drafting…" : "Send"}</button>
      </form>
    </div>
  );
}

function UserTurn({ turn }: { turn: Turn }) {
  return <p className="user">{turn.text}</p>;
}

function AgentTurn({ turn }: { turn: Turn }) {
  const surfaces = turn.processor ? Array.from(turn.processor.model.surfacesMap.values()) : [];
  const count = (turn.messages as any[]).reduce(
    (n, m) => n + ((m.createSurface ?? m.updateComponents)?.components?.length ?? 0),
    0,
  );
  return (
    <section className={`sheet${turn.pending ? " drafting" : ""}`}>
      <div className="sheet-label">
        <span>{surfaces.map((s) => `surface: ${s.id}`).join(" · ") || "surface: —"}</span>
        <span>{count} components</span>
        {turn.repairs.length > 0 && <span className="warn">{turn.repairs.length} repaired</span>}
      </div>
      {turn.repairs.map((r, i) => (
        <p key={i} className="repair">
          Catalog rejected a draft: {r.split(" - Help")[0].slice(0, 180)}
        </p>
      ))}
      {turn.text && <p className="agent-text">{turn.text}</p>}
      {surfaces.map((s) => (
        <div className="surface" key={s.id}>
          <A2uiSurface surface={s} />
        </div>
      ))}
      {turn.pending && surfaces.length === 0 && <p className="hint">Nova is drafting…</p>}
      {turn.error && <p className="error">Could not render this answer: {turn.error.slice(0, 240)}</p>}
      {turn.messages.length > 0 && (
        <details>
          <summary>view A2UI ({turn.messages.length} messages)</summary>
          <pre>{JSON.stringify(turn.messages, null, 2)}</pre>
        </details>
      )}
    </section>
  );
}

createRoot(document.getElementById("root")!).render(
  <MarkdownContext.Provider value={renderMarkdown}>
    <App />
  </MarkdownContext.Provider>,
);
