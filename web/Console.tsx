"use client";
import { useEffect, useState, useRef } from "react";
import {
  Activity,
  FlaskConical,
  ShieldCheck,
  Workflow,
  ChevronDown,
  Clock3,
  Zap,
  Layers,
  Target,
  Route,
  DollarSign,
  Timer,
  Shield,
  ArrowUpRight,
  ArrowDownRight,
  Radio,
  Database,
  Repeat2,
  Braces,
  LockKeyhole,
  Wallet,
  Download,
  Play,
  RefreshCw,
  Box,
  Server,
  FileCheck2,
  ScanFace,
  CircleHelp,
  X,
  Waypoints,
} from "lucide-react";
import Explorer from "../src/app/explorer";
const tabs = ["Pulse", "Prove", "Guard", "Canvas"],
  nav = [Activity, FlaskConical, ShieldCheck, Workflow];
const colors = [
  "#548cff",
  "#2dd4bf",
  "#a589ff",
  "#ffb260",
  "#50c4ff",
  "#41d99a",
];
const packNames = [
  "dpdp-pii-shield",
  "readonly-sql",
  "loop-breaker",
  "strict-json",
  "tool-scope",
  "spend-cap",
];
const icons = [ScanFace, Database, Repeat2, Braces, LockKeyhole, Wallet];
const initial = packNames.map((name) => ({ name, mode: "shadow", count: 0 }));
type Pack = (typeof initial)[number];
type Row = {
  trace_id: string;
  verdict: string;
  rule_id: string;
  seq: number;
  latency_ms: number;
  ts: number;
  us?: number;
  state?: number;
  to?: number;
};
type Summary = {
  packs: Pack[];
  live: [string, number, number, number][];
  transitions: { from: number; to: number; event: string }[];
  firings: [string, string, number][];
  breakers: Record<string, boolean>;
  shed: number;
  events: Row[];
  chain: { verified: boolean; first_bad_index: number };
  pii: Record<string, number>;
  bundles: string[];
  today?: number;
  drift: { sum?: number };
  traffic?: number[][];
};
type Point = [number, number];
type Metric = { p50: number; p95: number; lpe: number; cdf: Point[] };
type Run = Metric & {
  t: number;
  n: number;
  id: string;
  mode: string;
  done: boolean;
  errors: number;
  denials: number;
  failovers: number;
  coalesced: number;
  naive?: Metric;
  routes?: Record<string, number>;
  savings?: Record<string, number>;
  failed?: boolean;
  recovered: number;
};
const num = (n: number) => n.toLocaleString("en-US");
async function api(url: string, body?: unknown) {
  const res = await fetch(
    url,
    body === undefined
      ? { cache: "no-store" }
      : {
          method: "POST",
          body: JSON.stringify(body),
          headers: { "Content-Type": "application/json" },
        },
  );
  if (!res.ok)
    throw Error(
      res.status === 409
        ? "A replay is already active."
        : "Service unavailable. Please retry.",
    );
  return res.json();
}
function trend(i: number, j: number) {
  return (
    Math.sin(i * 0.39 + j) +
    Math.sin(i * 1.2 + j * 0.9) * 0.51 +
    Math.cos(i * 2.7 + j) * 0.5 +
    Math.sin(i * 5.31 + j) * 0.36
  );
}
function path(values: number[], w: number, h: number, max: number) {
  const step = w / (values.length - 1);
  return values
    .map((v, i) => {
      const x = i * step,
        y = h - (v / max) * h;
      return i
        ? `C${x - step * 0.6} ${h - (values[i - 1] / max) * h} ${x - step * 0.4} ${y} ${x} ${y}`
        : `M0 ${y}`;
    })
    .join(" ");
}
function Wave({
  a,
  id,
  c,
  max = 10,
}: {
  a: number[];
  id: string;
  c: string;
  max?: number;
}) {
  const line = path(a, 700, 200, max);
  return (
    <svg
      aria-hidden
      viewBox="0 0 700 200"
      preserveAspectRatio="none"
      className="wave"
    >
      <defs>
        <linearGradient id={id} x1="0" y1="0" x2="0" y2="1">
          <stop stopColor={c} stopOpacity=".32" />
          <stop offset="1" stopColor={c} stopOpacity=".01" />
        </linearGradient>
      </defs>
      <path d={`${line} L700 201 H0Z`} fill={`url(#${id})`} />
      <path
        d={line}
        stroke={c}
        strokeWidth={id.startsWith("big") ? 2.35 : 1.75}
        vectorEffect="non-scaling-stroke"
        fill="none"
      />
    </svg>
  );
}
function Traffic({
  a,
  b,
  minutes,
}: {
  a: number[];
  b: number[];
  minutes: number;
}) {
  const [hover, set] = useState(-1);
  const max = Math.max(4, Math.ceil(Math.max(...a) / 200) * 200);
  const label = (i: number) => {
    const d = new Date(Date.now() - (1 - i) * minutes * 60000);
    return d.toTimeString().slice(0, 5);
  };
  return (
    <div className="panel traffic">
      <div className="between">
        <strong>Request traffic</strong>
        <div className="keys">
          <span>
            <i />
            Total calls
          </span>
          <span>
            <i />
            Exact hits
          </span>
        </div>
      </div>
      <div
        className="plot"
        onMouseLeave={() => set(-1)}
        onMouseMove={(e) => {
          const r = e.currentTarget.getBoundingClientRect();
          set(
            Math.max(
              0,
              Math.min(
                a.length - 1,
                Math.round(((e.clientX - r.left) / r.width) * (a.length - 1)),
              ),
            ),
          );
        }}
      >
        {[0, 1, 2, 3, 4].map((i) => (
          <div key={i} style={{ top: `${i * 25}%` }} className="gridline">
            <span>{num(max * (1 - i / 4))}</span>
          </div>
        ))}
        <Wave id="bigcalls" a={a} max={max} c={colors[0]} />
        <Wave id="bighits" a={b} max={max} c={colors[1]} />
        {hover >= 0 && (
          <div
            className="hair"
            style={{ left: (hover * 100) / (a.length - 1) + "%" }}
          >
            <div style={{ right: hover > a.length * 0.56 ? 6 : "auto" }}>
              {label(hover / (a.length - 1))}
              <br />
              {a[hover]} calls · {b[hover]} hits
            </div>
          </div>
        )}
        <div className="ticks">
          {Array.from({ length: 7 }, (_, i) => (
            <span key={i} suppressHydrationWarning>
              {i === 6 ? "Now" : label(i / 6)}
            </span>
          ))}
        </div>
      </div>
    </div>
  );
}
function Donut({ parts, calls }: { parts: number[]; calls: number }) {
  let pos = 0;
  return (
    <div className="panel distribution">
      <strong>Route distribution</strong>
      <div className="donutrow">
        <div className="ring">
          <svg viewBox="0 0 120 120">
            {parts.map((v, i) => {
              let start = pos;
              pos += v;
              return (
                <circle
                  key={i}
                  cx="60"
                  cy="60"
                  r="50"
                  strokeWidth="13"
                  fill="none"
                  pathLength="100"
                  stroke={colors[[0, 2, 3, 1][i]]}
                  strokeDasharray={`${Math.max(0, v - 0.65)} 100`}
                  strokeDashoffset={-start}
                  transform="rotate(-90 60 60)"
                />
              );
            })}
          </svg>
          <div>
            <b>
              {calls >= 10000 ? (calls / 1000).toFixed(1) + "k" : num(calls)}
            </b>
            <small>Total calls</small>
          </div>
        </div>
        <div className="routes">
          {["Tier 1", "Tier 2", "Tier 3", "Exact hit"].map((s, i) => (
            <div key={s}>
              <i style={{ background: colors[[0, 2, 3, 1][i]] }} />
              {s}
              <b>{parts[i].toFixed(1)}%</b>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
function Packs({
  packs,
  change,
}: {
  packs: Pack[];
  change: (p: Pack) => void;
}) {
  return (
    <div className="panel">
      <div className="between">
        <strong>Policy packs</strong>
        <small>
          {packs.filter((p) => p.mode === "enforce").length} of {packs.length}{" "}
          enforcing
        </small>
      </div>
      <div className="packs">
        {[...packs]
          .sort((a, b) => packNames.indexOf(a.name) - packNames.indexOf(b.name))
          .map((p) => {
            const Icon = icons[packNames.indexOf(p.name)] || Shield;
            return (
              <button
                key={p.name}
                title={
                  "Switch " +
                  p.name +
                  " to " +
                  (p.mode === "shadow" ? "enforce" : "shadow")
                }
                onClick={() => change(p)}
              >
                <Icon />
                {p.name}
                <span className={p.mode}>{p.mode}</span>
              </button>
            );
          })}
      </div>
    </div>
  );
}
function Pulse({
  data,
  minutes,
  demo,
  change,
}: {
  data: Summary | null;
  minutes: number;
  demo: boolean;
  change: (p: Pack) => void;
}) {
  const live = data?.live || [],
    total = live.reduce((s, r) => s + Number(r[1]), 0),
    share = (tier: string) =>
      (100 * Number(live.find((r) => r[0] === tier)?.[1] || 0)) / (total || 1);
  const a = demo
    ? Array.from({ length: 80 }, (_, i) =>
        Math.round(
          310 +
            trend(i * 0.53, minutes) * 64 +
            trend(i, 1) * 33 +
            i * 2.6 +
            ((i > 31 && i < 39) || (i > 58 && i < 64) ? 116 : 0),
        ),
      )
    : data?.traffic?.map((x) => x[0]) || [0, 0];
  const b = demo
    ? a.map((v, i) => Math.round(v * (0.27 + 0.052 * trend(i * 0.77, 7))))
    : data?.traffic?.map((x) => x[1]) || [0, 0];
  const calls = demo ? a.reduce((s, v) => s + v, 0) : total,
    hits = demo ? (b.reduce((s, v) => s + v, 0) * 100) / calls : share("memo"),
    front = demo ? 8.4 : share("T3"),
    parts = demo
      ? [100 - hits - 18.6 - front, 18.6, front, hits]
      : ["T1", "T2", "T3", "memo"].map(share);
  const values = [
    num(calls),
    hits.toFixed(1) + "%",
    front.toFixed(1) + "%",
    "$" + (demo ? 33916 * 0.000223 : (data?.today || 0) / 1e6).toFixed(2),
    demo ? "842" : num(Math.max(0, ...live.map((r) => r[3]))),
    "L" + (data?.shed || 0),
  ];
  return (
    <>
      <div className="kpis">
        {[
          "Total calls",
          "Exact hit rate",
          "Frontier share",
          "LPE cost today",
          "P95 latency",
          "Shed level",
        ].map((title, i) => {
          const Icon = [Layers, Target, Route, DollarSign, Timer, Shield][i],
            Arrow = i < 2 ? ArrowUpRight : ArrowDownRight;
          return (
            <div key={title} className="panel kpi">
              <div className="klabel">
                <Icon color={colors[i]} />
                {title}
              </div>
              <div className="value">
                {values[i]}
                {i === 4 && <small>ms</small>}
                {i === 5 ? (
                  <span className="nominal">
                    {data?.shed ? "Shedding" : "Nominal"}
                  </span>
                ) : (
                  demo && (
                    <span className="delta">
                      <Arrow />
                      {["12.4", "3.2", "2.1", "8.6", "6.3"][i]}%
                    </span>
                  )
                )}
              </div>
              <div className="spark">
                <Wave
                  c={colors[i]}
                  id={"spark" + i}
                  a={Array.from({ length: 37 }, (_, j) =>
                    i === 5
                      ? 2
                      : !demo
                        ? (a[Math.floor((j * a.length) / 37)] /
                            Math.max(...a, 1)) *
                          9
                        : 4.2 +
                          trend(j, i + 3) * 1.24 +
                          Math.sin(j * 0.3 + i) * 0.6 +
                          (i < 2 ? j * 0.067 : 1 - j * 0.025),
                  )}
                />
              </div>
            </div>
          );
        })}
      </div>
      <div className="split">
        <Traffic a={a} b={b} minutes={minutes} />
        <Donut parts={parts} calls={calls} />
        <Packs packs={data?.packs || initial} change={change} />
        <div className="panel providers">
          <div className="between">
            <strong>Provider health</strong>
            <small>Circuit breakers</small>
          </div>
          {["Groq", "Google AI", "OpenRouter"].map((name, i) => {
            const open = data?.breakers[["GROQ", "GEMINI", "OPENROUTER"][i]];
            return (
              <div className="provider" key={name}>
                <span className={"providerIcon p" + i}>
                  {i === 2 ? <Waypoints /> : i ? "G" : "g"}
                </span>
                {name}
                <small>{["T1 · T2", "T3", "Fallback"][i]}</small>
                <span className={open ? "warn" : "good"}>
                  <i />
                  {open ? "Open" : "Closed"}
                </span>
              </div>
            );
          })}
        </div>
      </div>
      <div className="panel drift">
        <Activity size={18} />
        CUSUM drift
        <div className="spark">
          <Wave
            id="drift"
            c={colors[1]}
            a={a.map((v, i) => (demo ? 3 + trend(i, 1) : data?.drift.sum || 0))}
          />
        </div>
        <small>
          {(data?.drift.sum || 0) > 5 ? "Drift alert" : "Within threshold"}
        </small>
      </div>
    </>
  );
}
function Prove({
  run,
  start,
  save,
  busy,
}: {
  run: Run | null;
  start: (p: object) => void;
  save: () => void;
  busy: boolean;
}) {
  const [n, N] = useState(1000),
    [seed, S] = useState(42),
    [mu, M] = useState(5),
    [faults, F] = useState<Record<string, boolean>>({});
  const base = run?.naive,
    money = (v?: number) => (v === undefined ? "—" : "$" + v.toFixed(4));
  return (
    <>
      <div className="panel controls">
        <label>
          Requests
          <input
            type="number"
            min={1}
            max={100000}
            value={n}
            onChange={(e) => N(+e.target.value)}
          />
        </label>
        <label>
          Seed
          <input
            type="number"
            value={seed}
            onChange={(e) => S(+e.target.value)}
          />
        </label>
        {["sql", "limits", "duplicates"].map((f, i) => (
          <label key={f}>
            <input
              type="checkbox"
              checked={!!faults[f]}
              onChange={() => F({ ...faults, [f]: !faults[f] })}
            />
            {["SQL violations", "429 burst", "Duplicates"][i]}
          </label>
        ))}
        <button
          className="primary"
          disabled={busy || n < 1 || n > 100000}
          onClick={() => start({ n, seed, ...faults })}
        >
          <Play />
          {busy ? "Running…" : "Start replay"}
        </button>
      </div>
      <div className="panel replay">
        <div className="between">
          <strong>
            {run?.mode === "chaos3"
              ? "3-vector chaos replay"
              : "W1 · Modeled replay"}
          </strong>
          <small>
            {run
              ? `${run.failed ? "Failed" : run.done ? "Complete" : "Running"} · ${num(run.t)} / ${num(run.n)}`
              : "Ready to run"}
          </small>
        </div>
        <div className="progress">
          <div style={{ width: run ? (100 * run.t) / run.n + "%" : "0" }} />
        </div>
        <div className="compare">
          {["", "P50", "P95", "LPE cost today"].map((s, i) => (
            <small key={i}>{s}</small>
          ))}
          {[base, run].map((d, i) => (
            <div className="contents" key={i}>
              <b style={{ color: colors[i] }}>{i ? "Sluice" : "Naive"}</b>
              <span>{d ? d.p50 + " ms" : "—"}</span>
              <span>{d ? d.p95 + " ms" : "—"}</span>
              <b>{money(d?.lpe)}</b>
            </div>
          ))}
        </div>
      </div>
      <div className="split">
        <div className="panel">
          <div className="between">
            <strong>Latency CDF</strong>
            <small>0 – 6,000 ms</small>
          </div>
          <svg className="cdf" viewBox="0 0 620 180" preserveAspectRatio="none">
            {[0, 45, 90, 135, 180].map((y) => (
              <path key={y} d={`M0 ${y}H620`} stroke="#2a3444" />
            ))}
            {[base, run].map((d, i) => (
              <polyline
                key={i}
                fill="none"
                stroke={colors[i]}
                strokeWidth="3"
                points={
                  "0,180 " +
                  (d?.cdf || [])
                    .map(([x, y]) => `${x / 10},${180 - y * 180}`)
                    .join(" ")
                }
              />
            ))}
          </svg>
          {!base && (
            <small>Run a replay to compare latency distributions.</small>
          )}
        </div>
        <div className="panel theorem">
          <strong>Two-tier policy theorem</strong>
          <h2>τ = c₁ / (c₂ − μΔQ)</h2>
          <div className="between">
            Shadow price μ <b>{mu}</b>
          </div>
          <input
            aria-label="Shadow price"
            type="range"
            min="0"
            max="35"
            value={mu}
            onChange={(e) => M(+e.target.value)}
          />
          <small>c₁ = 1 · c₂ = 4 · ΔQ = 0.10</small>
          <p>Cascade when q̂₁ &gt; {(1 / (4 - 0.1 * mu)).toFixed(3)}</p>
        </div>
      </div>
      {base && run && (
        <div className="panel">
          <strong>Cost waterfall</strong>
          {["Naive", "Exact hits", "Tier 1", "Tier 2", "Sluice"].map((s, i) => {
            const value =
              i === 4
                ? run.lpe
                : base.lpe -
                  ["memo", "T1", "T2"]
                    .slice(0, i)
                    .reduce((sum, k) => sum + (run.savings?.[k] || 0), 0);
            return (
              <div className="costrow" key={s}>
                {s}
                <div className="progress">
                  <div
                    style={{
                      width: (100 * value) / base.lpe + "%",
                      background: colors[i],
                    }}
                  />
                </div>
                {money(value)}
              </div>
            );
          })}
        </div>
      )}
      <div className="panel controls">
        {run?.mode === "chaos3" && (
          <>
            Recovered <b className="good">{run.recovered}/100</b>
          </>
        )}
        Coalesced <b>{run?.coalesced || 0}</b> Failovers{" "}
        <b>{run?.failovers || 0}</b> Denials <b>{run?.denials || 0}</b> Saved{" "}
        <b className="good">
          {base && run
            ? ((1 - run.lpe / base.lpe) * 100).toFixed(1) + "%"
            : "—"}
        </b>
        <button
          className="outline"
          disabled={!run?.done || run.failed}
          onClick={save}
        >
          <Download />
          Export evidence bundle
        </button>
      </div>
    </>
  );
}
function Graph({ data }: { data: Summary | null }) {
  const links = data?.transitions || [],
    ids = [...new Set(links.flatMap((e) => [e.from, e.to]))];
  const point = (i: number) =>
    ids.length <= 5
      ? [
          [30, 90],
          [150, 90],
          [270, 90],
          [400, 40],
          [400, 140],
        ][i]
      : [45 + (i % 4) * 116, 45 + Math.floor(i / 4) * 100];
  return (
    <svg
      viewBox={`0 0 440 ${ids.length <= 5 ? 180 : Math.ceil(ids.length / 4) * 100}`}
      className="dfa"
    >
      {links.map(({ from, to, event }, i) => {
        const [x, y] = point(from),
          [X, Y] = point(to);
        return (
          <g key={i}>
            <path
              d={
                from === to
                  ? `M${x - 14} ${y - 8}q14 -52 28 0`
                  : `M${x} ${y}L${X} ${Y}`
              }
              fill="none"
              stroke="#527ed0"
            />
            <text x={(x + X) / 2} y={(y + Y) / 2 - (from === to ? 34 : 10)}>
              {event.slice(0, 16)}
            </text>
          </g>
        );
      })}
      {ids.map((i) => {
        const [x, y] = point(i);
        return (
          <g key={i}>
            <circle cx={x} cy={y} r="19" fill="#172e50" stroke={colors[0]} />
            <text x={x} y={y + 4}>
              S{i}
            </text>
          </g>
        );
      })}
    </svg>
  );
}
function Guard({
  data,
  change,
  verify,
  save,
}: {
  data: Summary | null;
  change: (p: Pack) => void;
  verify: (id: string) => void;
  save: () => void;
}) {
  return (
    <div className="split guardview">
      <div>
        <div className="panel">
          <strong>Contract state machine</strong>
          <Graph data={data} />
          {data?.firings.map(([name, verdict, n]) => (
            <div className="bundle" key={name + verdict}>
              <code>{name}</code>
              <small>×{n}</small>
              <span className={verdict === "stop" ? "warn" : "good"}>
                {verdict}
              </span>
            </div>
          ))}
        </div>
        <Packs packs={data?.packs || initial} change={change} />
        <div className="panel">
          <strong>PII class counts</strong>
          <div className="tags">
            {[
              "EMAIL",
              "PHONE_IN",
              "PAN_IND",
              "AADHAAR",
              "IFSC",
              "UPI_VPA",
              "CARD",
              "IPV4",
              "DOB",
              "API_KEY",
            ].map((k) => (
              <code key={k}>
                {k} · {data?.pii[k] || 0}
              </code>
            ))}
          </div>
        </div>
      </div>
      <div>
        <div className="panel">
          <div className="between">
            <strong>Verdict feed</strong>
            <small className="good">
              <Radio size={15} /> Live
            </small>
          </div>
          <div className="feed">
            {data?.events.length ? (
              data.events.slice(0, 9).map((r) => (
                <div key={r.trace_id}>
                  <code>
                    {r.trace_id.slice(0, 7)}:{r.seq}
                  </code>
                  <span>{r.rule_id || "request"}</span>
                  <small>
                    {r.us !== undefined
                      ? `${r.state}→${r.to} · ${r.us}µs`
                      : r.latency_ms + "ms"}
                  </small>
                  <b className={r.verdict === "stop" ? "warn" : "good"}>
                    {r.verdict}
                  </b>
                </div>
              ))
            ) : (
              <p>No verdicts yet. Run chaos replay to generate traffic.</p>
            )}
          </div>
          <div className="chain">
            <ShieldCheck />
            {data?.chain.verified
              ? "Hash chain verified"
              : data
                ? "Mismatch at " + data.chain.first_bad_index
                : "Checking ledger…"}
          </div>
        </div>
        <div className="panel">
          <div className="between">
            <strong>Evidence bundles</strong>
            <button className="outline" onClick={save}>
              <FileCheck2 />
              Create
            </button>
          </div>
          {data?.bundles.map((id) => (
            <div className="bundle" key={id}>
              <Box size={17} />
              <code>{id.slice(0, 18)}…</code>
              <button onClick={() => verify(id)}>Verify</button>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
export default function Console({
  valid = true,
  online = true,
}: {
  valid?: boolean;
  online?: boolean;
}) {
  const [tab, T] = useState(0),
    [demo, D] = useState(true),
    [minutes, H] = useState(60),
    [data, set] = useState<Summary | null>(null),
    [run, R] = useState<Run | null>(null),
    [busy, B] = useState(false),
    [message, notify] = useState(""),
    [help, Help] = useState(false),
    [connected, C] = useState(online);
  const stream = useRef<EventSource | null>(null);
  function go(i: number) {
    T(i);
    location.hash = tabs[i].toLowerCase();
    window.scrollTo(0, 0);
  }
  async function refresh() {
    try {
      set(await api("/api/ops/summary?minutes=" + minutes));
      C(true);
    } catch {
      C(false);
    }
  }
  useEffect(() => {
    function read() {
      T(
        Math.max(
          0,
          tabs.findIndex((t) => location.hash === "#" + t.toLowerCase()),
        ),
      );
    }
    read();
    window.addEventListener("hashchange", read);
    return () => {
      stream.current?.close();
      window.removeEventListener("hashchange", read);
    };
  }, []);
  useEffect(() => {
    refresh();
    const t = setInterval(refresh, 5000);
    return () => clearInterval(t);
  }, [minutes]);
  useEffect(() => {
    const t = setTimeout(() => notify(""), 5500);
    return () => clearTimeout(t);
  }, [message]);
  async function start(p?: object) {
    B(true);
    go(1);
    try {
      const r = await api("/simulate/" + (p ? "replay" : "chaos3"), p || {});
      R(r);
      const source = new EventSource("/simulate/runs/" + r.id + "/stream");
      stream.current = source;
      source.onmessage = (e) => {
        const next = JSON.parse(e.data);
        R(next);
        if (next.done) {
          source.close();
          B(false);
          refresh();
        }
      };
      source.onerror = () => {
        source.close();
        B(false);
        notify("Replay stream interrupted.");
      };
    } catch (e) {
      B(false);
      notify((e as Error).message);
    }
  }
  async function change(p: Pack) {
    try {
      const mode = p.mode === "shadow" ? "enforce" : "shadow";
      await api("/v1/policies/" + p.name + "/mode", { mode });
      await refresh();
      notify(p.name + " · " + mode);
    } catch {
      notify("Policy update failed");
    }
  }
  async function save() {
    try {
      const r = await api(
        "/api/ops/evidence",
        tab === 1 ? { id: run?.id } : {},
      );
      await refresh();
      go(2);
      notify("Evidence bundle created · " + r.id.slice(0, 8));
    } catch {
      notify("Could not create evidence bundle");
    }
  }
  async function verify(id: string) {
    try {
      const r = await api("/api/ops/evidence/" + id + "/verify");
      notify(
        r.verified
          ? `Verified · ${r.checked_files} files matched`
          : `Verification failed · ${r.reason}`,
      );
    } catch {
      notify("Verification unavailable");
    }
  }
  return (
    <>
      <div className="mast">
        <div className="mastInner">
          <div className="wordmark">
            <svg viewBox="0 0 36 36">
              <path fill="#73acff" d="M1 11 10 2H35L26 11Z" />
              <path fill="#4784ff" d="M1 22 10 13H35L26 22Z" />
              <path fill="#2a60f4" d="M1 33 10 24H35L26 33Z" />
            </svg>
            Sluice<span>v2</span>
          </div>
          <div className="primaryNav">
            {tabs.map((s, i) => {
              const I = nav[i];
              return (
                <button
                  key={s}
                  aria-current={tab === i ? "page" : undefined}
                  onClick={() => go(i)}
                >
                  <I />
                  {s}
                </button>
              );
            })}
          </div>
          <div className="mastRight">
            <span className={connected ? "good" : "warn"}>
              <i />
              {connected ? "System online" : "Connecting"}
            </span>
            <div className="selectbox">
              <Server />
              <select
                aria-label="Data source"
                value={demo ? "demo" : "live"}
                onChange={(e) => D(e.target.value === "demo")}
              >
                <option value="demo">Demo</option>
                <option value="live">Ledger</option>
              </select>
              <ChevronDown />
            </div>
            <button title="Console guide" onClick={() => Help(true)}>
              <CircleHelp />
            </button>
          </div>
        </div>
      </div>
      {tab === 3 ? (
        <div className="canvasWrap">
          <Explorer valid={valid} online={connected} />
        </div>
      ) : (
        <div className="console">
          <div className="heading">
            <div>
              <h1>
                {["Dataplane overview", "Replay lab", "Policy guard"][tab]}
              </h1>
              <div className="sub">
                {
                  [
                    "Admission, routing, and policy enforcement",
                    "Compare naive and routed execution on workload W1",
                    "Inspect contract transitions and verify ledger evidence",
                  ][tab]
                }
              </div>
            </div>
            <div className="actions">
              {!tab && (
                <div className="selectbox">
                  <Clock3 />
                  <select
                    aria-label="Time range"
                    value={minutes}
                    onChange={(e) => H(+e.target.value)}
                  >
                    {[15, 60, 360, 1440].map((m, i) => (
                      <option key={m} value={m}>
                        {
                          [
                            "Last 15 min",
                            "Last hour",
                            "Last 6 hours",
                            "Last 24 hours",
                          ][i]
                        }
                      </option>
                    ))}
                  </select>
                  <ChevronDown />
                </div>
              )}
              <button
                className="primary"
                disabled={busy}
                onClick={() => start()}
              >
                <Zap />
                Run chaos replay
              </button>
            </div>
          </div>
          {tab === 0 ? (
            <Pulse data={data} minutes={minutes} demo={demo} change={change} />
          ) : tab === 1 ? (
            <Prove run={run} start={start} save={save} busy={busy} />
          ) : (
            <Guard data={data} change={change} verify={verify} save={save} />
          )}
          <div className="footnote">
            <RefreshCw size={13} />
            Refresh every 5s ·{" "}
            {demo && tab === 0
              ? "Modeled demo metrics · E1 price deck"
              : "Demo tenant"}{" "}
          </div>
        </div>
      )}
      {message && (
        <button onClick={() => notify("")} className="notice">
          {message}
          <X />
        </button>
      )}
      {help && (
        <div className="back" onClick={() => Help(false)}>
          <section className="modal" onClick={(e) => e.stopPropagation()}>
            <h2>
              Console guide
              <button onClick={() => Help(false)}>
                <X />
              </button>
            </h2>
            <p>
              Pulse displays modeled traffic in Demo. Choose Ledger to inspect
              recorded requests. Policy mode changes affect the demo tenant in
              either view.
            </p>
            <p>
              Prove replays W1. Chaos replay adds SQL violations, rate limits
              and duplicate traffic, then checks 100 recovery requests.
            </p>
            <p>
              Guard shows decisions and verifies signed bundles. Canvas explores
              the architecture and source artifacts.
            </p>
          </section>
        </div>
      )}
    </>
  );
}
