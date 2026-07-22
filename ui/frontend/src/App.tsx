import { useEffect, useRef, useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

type AgentEvent =
  | { type: "assistant_text"; text: string }
  | { type: "tool_use"; name: string; input: Record<string, unknown>; id?: string }
  | { type: "tool_result"; tool_use_id?: string; is_error?: boolean; text: string }
  | { type: "done" }
  | { type: "error"; error: string };

type Health = {
  anthropic_key_set: boolean;
  model: string;
  nx_mcp_transport: string;
  ugii_base_dir_set: boolean;
  nx_mcp_reachable: boolean;
  nx_mcp_error: string | null;
  rag_backend: string;
};

// Set at build time (Vercel env var) when the frontend and backend are on different origins;
// unset locally, where Vite's dev-server proxy (vite.config.ts) makes /api/* same-origin.
const API_KEY = import.meta.env.VITE_NX_AGENT_KEY as string | undefined;

function authHeaders(): Record<string, string> {
  return API_KEY ? { "X-NX-Agent-Key": API_KEY } : {};
}

const PRESETS: { tag: string; prompt: string }[] = [
  { tag: "Bracket", prompt: "Build a 100x60x8mm bracket with a 2x2 grid of 6.5mm holes." },
  { tag: "Assembly", prompt: "Assemble that bracket with a generic M6 bolt at each hole." },
  { tag: "Drawing", prompt: "Generate a manufacturing drawing of the current body." },
  { tag: "QA", prompt: "Re-verify the current model's bounding box and hole count against the last intent.json." },
];

function HealthRail({ health }: { health: Health | null }) {
  if (!health) return null;
  const tile = (label: string, value: string, ok: boolean) => (
    <div className="tile">
      <div className="h">{label}</div>
      <div className={`v ${ok ? "ok" : "warn"}`}>{value}</div>
    </div>
  );
  return (
    <>
      <h2>System</h2>
      {tile("API key", health.anthropic_key_set ? "set" : "missing", health.anthropic_key_set)}
      {tile("Model", health.model, true)}
      {tile("UGII_BASE_DIR", health.ugii_base_dir_set ? "set" : "missing", health.ugii_base_dir_set)}
      {tile("NX_MCP transport", health.nx_mcp_transport, true)}
      {tile(
        "NX_MCP reachable",
        health.nx_mcp_reachable ? "yes" : "no",
        health.nx_mcp_reachable,
      )}
      {tile("RAG backend", health.rag_backend, true)}
      {health.nx_mcp_error && (
        <div className="tile" style={{ borderColor: "var(--err)" }}>
          <div className="h">NX_MCP error</div>
          <div className="v warn" style={{ fontSize: 11, fontWeight: 400 }}>
            {health.nx_mcp_error}
          </div>
        </div>
      )}
    </>
  );
}

function EventView({ event }: { event: AgentEvent }) {
  if (event.type === "assistant_text") {
    return (
      <div className="event assistant_text">
        <div className="label">assistant</div>
        <div className="body markdown">
          <ReactMarkdown remarkPlugins={[remarkGfm]}>{event.text}</ReactMarkdown>
        </div>
      </div>
    );
  }
  if (event.type === "tool_use") {
    return (
      <div className="event tool_use">
        <div className="label">→ tool: {event.name}</div>
        <div className="body">{JSON.stringify(event.input, null, 2)}</div>
      </div>
    );
  }
  if (event.type === "tool_result") {
    return (
      <div className={`event tool_result ${event.is_error ? "error" : ""}`}>
        <div className="label">← result{event.is_error ? " (error)" : ""}</div>
        <div className="body">{event.text}</div>
      </div>
    );
  }
  if (event.type === "done") {
    return (
      <div className="event done">
        <div className="body">done</div>
      </div>
    );
  }
  return (
    <div className="event error">
      <div className="label">error</div>
      <div className="body">{event.error}</div>
    </div>
  );
}

export function App() {
  const [prompt, setPrompt] = useState("");
  const [events, setEvents] = useState<AgentEvent[]>([]);
  const [running, setRunning] = useState(false);
  const [health, setHealth] = useState<Health | null>(null);
  const [images, setImages] = useState<File[]>([]);
  const [jobId, setJobId] = useState<string | null>(null);
  const eventsRef = useRef<HTMLDivElement>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    fetch("/api/health")
      .then((r) => r.json())
      .then(setHealth)
      .catch(() => setHealth(null));
  }, []);

  useEffect(() => {
    if (eventsRef.current) {
      eventsRef.current.scrollTop = eventsRef.current.scrollHeight;
    }
  }, [events]);

  async function runIntake(): Promise<string | null> {
    const form = new FormData();
    form.append("text", prompt);
    for (const img of images) form.append("images", img);
    const resp = await fetch("/api/intake", { method: "POST", headers: authHeaders(), body: form });
    if (!resp.ok) throw new Error(`intake failed: ${resp.status}`);
    const data = await resp.json();
    setJobId(data.job_id);
    setEvents((e) => [
      ...e,
      {
        type: "assistant_text",
        text: `**intake:** job \`${data.job_id}\` — parsed intent:\n\n\`\`\`json\n${JSON.stringify(data.intent, null, 2)}\n\`\`\``,
      },
    ]);
    return data.job_id as string;
  }

  async function run(p?: string) {
    const text = (p ?? prompt).trim();
    if ((!text && images.length === 0) || running) return;
    setRunning(true);
    setEvents((e) => [...e, { type: "assistant_text", text: `**you:** ${text || "(image only)"}` }]);

    try {
      let currentJobId = jobId;
      if (images.length > 0) {
        currentJobId = await runIntake();
      }
      const chatPrompt = currentJobId
        ? `Build the part described in data/design_specs/${currentJobId}/intent.json. ${text}`
        : text;

      const resp = await fetch("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json", ...authHeaders() },
        body: JSON.stringify({ prompt: chatPrompt }),
      });
      if (!resp.body) throw new Error("no stream body");
      const reader = resp.body.getReader();
      const decoder = new TextDecoder();
      let buf = "";
      // eslint-disable-next-line no-constant-condition
      while (true) {
        const { value, done } = await reader.read();
        if (done) break;
        buf += decoder.decode(value, { stream: true });
        const lines = buf.split("\n\n");
        buf = lines.pop() ?? "";
        for (const chunk of lines) {
          const dataLine = chunk.split("\n").find((l) => l.startsWith("data:"));
          if (!dataLine) continue;
          try {
            const evt = JSON.parse(dataLine.slice(5).trim()) as AgentEvent;
            setEvents((e) => [...e, evt]);
          } catch {
            // ignore malformed
          }
        }
      }
    } catch (e) {
      setEvents((ev) => [...ev, { type: "error", error: String(e) }]);
    } finally {
      setRunning(false);
      setPrompt("");
      setImages([]);
      if (fileInputRef.current) fileInputRef.current.value = "";
    }
  }

  return (
    <div className="app">
      <div className="header">
        <div>
          <h1>nx-agent · NL / Sketch / Photo → NX CAD</h1>
          <div className="sub">knowledge · skills · execution (nx-modeler + nx-qa)</div>
        </div>
        <div className="health">
          <span>
            <span
              className={`dot ${
                health?.anthropic_key_set && health?.nx_mcp_reachable
                  ? "ok"
                  : health?.anthropic_key_set
                    ? "warn"
                    : "err"
              }`}
            />
            {health?.nx_mcp_reachable ? "NX_MCP ready" : "NX_MCP not reachable"}
          </span>
        </div>
      </div>

      <div className="sidebar">
        <h2>Preset prompts</h2>
        {PRESETS.map((p, i) => (
          <button key={i} className="preset" onClick={() => run(p.prompt)} disabled={running}>
            <span className="tag">{p.tag}</span>
            {p.prompt}
          </button>
        ))}
      </div>

      <div className="main">
        <div className="events" ref={eventsRef}>
          {events.length === 0 ? (
            <div style={{ color: "var(--muted)", fontSize: 13 }}>
              Pick a preset, type a prompt, or attach a sketch/photo/blueprint below. Images go
              through the intake parser first (produces a design-intent JSON), then the
              orchestrator builds via nx-modeler and verifies via nx-qa, looping repairs up to 3x.
            </div>
          ) : (
            events.map((e, i) => <EventView key={i} event={e} />)
          )}
        </div>
        <div className="prompt-bar">
          <input
            ref={fileInputRef}
            type="file"
            accept="image/*"
            multiple
            disabled={running}
            onChange={(e) => setImages(Array.from(e.target.files ?? []))}
            style={{ display: "none" }}
          />
          <button
            type="button"
            onClick={() => fileInputRef.current?.click()}
            disabled={running}
            title="Attach sketch / photo / blueprint"
          >
            {images.length > 0 ? `📎 ${images.length}` : "📎"}
          </button>
          <textarea
            placeholder="Ask the agent to model a part, assemble components, generate a drawing, or describe/attach a sketch..."
            value={prompt}
            disabled={running}
            onChange={(e) => setPrompt(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter" && (e.metaKey || e.ctrlKey)) {
                e.preventDefault();
                run();
              }
            }}
          />
          <button onClick={() => run()} disabled={running || (!prompt.trim() && images.length === 0)}>
            {running ? "…" : "Run"}
          </button>
        </div>
      </div>

      <div className="rail">
        <HealthRail health={health} />
      </div>
    </div>
  );
}
