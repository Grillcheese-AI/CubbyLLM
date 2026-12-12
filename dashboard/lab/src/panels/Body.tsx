import { useEffect, useRef, useState, type MouseEvent } from "react";
import { ApiError, get } from "../api";
import type { BodyNow, BodySample } from "../types";

// Five series in the validated categorical order (dark steps, checked against the panel's #0F1A2A: CVD worst ΔE 11.1).
const HORMONES: { key: string; short: string; name: string; color: string }[] = [
  { key: "dopamine", short: "DA", name: "dopamine", color: "#338ced" },
  { key: "serotonin", short: "5-HT", name: "serotonin", color: "#e76624" },
  { key: "noradrenaline", short: "NE", name: "noradrenaline", color: "#00a888" },
  { key: "oxytocin", short: "OT", name: "oxytocin", color: "#d28e05" },
  { key: "cortisol", short: "C", name: "cortisol", color: "#e24d8b" },
];
const SCALES = ["joy", "trust", "fear", "surprise", "sadness", "disgust", "anger", "anticipation"];
const OTHER = ["valence", "arousal", "stress", "pain", "craving"];

const W = 360, H = 170, L = 30, R = 8, T = 10, B = 22;

function Curves({ series }: { series: BodySample[] }) {
  const [hover, setHover] = useState<number | null>(null);
  const box = useRef<SVGSVGElement>(null);
  if (series.length < 2) return <p className="hint">Collecting: one sample every 2 s while the Lab is open, and one after each turn.</p>;
  const t0 = series[0].t, t1 = series[series.length - 1].t;
  const span = Math.max(t1 - t0, 1);
  const top = Math.max(1, ...series.flatMap((s) => HORMONES.map((h) => (typeof s[h.key] === "number" ? s[h.key] : 0))));
  const x = (t: number) => L + ((W - L - R) * (t - t0)) / span;
  const y = (v: number) => T + (H - T - B) * (1 - v / top);
  const ticks = top > 1 ? [0, top / 2, top] : [0, 0.5, 1];
  const onMove = (e: MouseEvent<SVGSVGElement>) => {
    const r = box.current?.getBoundingClientRect();
    if (!r) return;
    const tx = t0 + ((((e.clientX - r.left) / r.width) * W - L) / (W - L - R)) * span;
    let best = 0;
    series.forEach((s, i) => { if (Math.abs(s.t - tx) < Math.abs(series[best].t - tx)) best = i; });
    setHover(best);
  };
  const hs = hover !== null ? series[hover] : null;
  return (
    <div className="curves">
      <svg ref={box} viewBox={`0 0 ${W} ${H}`} role="img" aria-label="The five hormones over the last minutes" onMouseMove={onMove} onMouseLeave={() => setHover(null)}>
        {ticks.map((v) => (
          <g key={v}>
            <line x1={L} x2={W - R} y1={y(v)} y2={y(v)} className="grid" />
            <text x={L - 6} y={y(v) + 4} textAnchor="end" className="axis">{v.toFixed(v % 1 ? 1 : 0)}</text>
          </g>
        ))}
        <text x={L} y={H - 6} className="axis">{Math.round(span / 60) ? `${Math.round(span / 60)} min ago` : `${Math.round(span)} s ago`}</text>
        <text x={W - R} y={H - 6} textAnchor="end" className="axis">now</text>
        {HORMONES.map((h) => (
          <polyline
            key={h.key}
            fill="none"
            stroke={h.color}
            strokeWidth={2}
            strokeLinejoin="round"
            strokeLinecap="round"
            points={series.filter((s) => typeof s[h.key] === "number").map((s) => `${x(s.t).toFixed(1)},${y(s[h.key]).toFixed(1)}`).join(" ")}
          />
        ))}
        {hs ? (
          <g>
            <line x1={x(hs.t)} x2={x(hs.t)} y1={T} y2={H - B} className="cross" />
            {HORMONES.map((h) => (typeof hs[h.key] === "number" ? <circle key={h.key} cx={x(hs.t)} cy={y(hs[h.key])} r={4} fill={h.color} className="dot" /> : null))}
          </g>
        ) : null}
      </svg>
      {hs ? (
        <div className="tip" style={{ left: `${(100 * x(hs.t)) / W}%` }}>
          <div className="sub">{new Date(hs.t * 1000).toLocaleTimeString()}</div>
          {HORMONES.map((h) => (
            <div key={h.key} className="tiprow">
              <i style={{ background: h.color }} />
              {h.short} <b>{typeof hs[h.key] === "number" ? hs[h.key].toFixed(3) : "–"}</b>
            </div>
          ))}
        </div>
      ) : null}
    </div>
  );
}

function Cube({ pos, emotion }: { pos: [number, number, number]; emotion?: string | null }) {
  const a = 70, cx = 110, cy = 92;
  const P = (x: number, y: number, z: number) => [cx + (x - y) * a * 0.866, cy + (x + y) * a * 0.5 - z * a] as const;
  const corners = [0, 1].flatMap((x) => [0, 1].flatMap((y) => [0, 1].map((z) => [x, y, z] as const)));
  const edges = corners.flatMap((c, i) => corners.slice(i + 1).filter((d) => Math.abs(c[0] - d[0]) + Math.abs(c[1] - d[1]) + Math.abs(c[2] - d[2]) === 1).map((d) => [c, d] as const));
  const [px, py] = P(...pos), [fx, fy] = P(pos[0], pos[1], 0), [qx, qy] = P(0.5, 0.5, 0.5);
  const [sx, sy] = P(1.12, 0, 0), [dx, dy] = P(0, 1.12, 0), [nx, ny] = P(0, 0, 1.1);
  return (
    <svg viewBox="0 0 220 192" role="img" aria-label={`Lövheim cube: serotonin ${pos[0].toFixed(2)}, dopamine ${pos[1].toFixed(2)}, noradrenaline ${pos[2].toFixed(2)}`} className="cube">
      {edges.map(([c, d], i) => {
        const [x1, y1] = P(...c), [x2, y2] = P(...d);
        return <line key={i} x1={x1} y1={y1} x2={x2} y2={y2} className="edge" />;
      })}
      <circle cx={qx} cy={qy} r={3} className="quiet" />
      <line x1={px} y1={py} x2={fx} y2={fy} className="drop" />
      <circle cx={fx} cy={fy} r={2.5} className="shadow" />
      <circle cx={px} cy={py} r={6} fill="#338ced" className="dot" />
      <text x={sx} y={sy + 4} className="axis">5-HT</text>
      <text x={dx} y={dy + 4} textAnchor="end" className="axis">DA</text>
      <text x={nx + 6} y={ny} className="axis">NE</text>
      <text x={110} y={186} textAnchor="middle" className="label">{emotion || ""}</text>
    </svg>
  );
}

function Scales({ scales }: { scales: Record<string, number> }) {
  return (
    <div className="scales" role="table" aria-label="The eight Plutchik scales, -10 to +10">
      {SCALES.map((k) => {
        const v = scales[k] ?? 0;
        const w = (Math.min(10, Math.abs(v)) / 10) * 50;
        return (
          <div key={k} className="srow" role="row">
            <span className="sk" role="cell">{k}</span>
            <span className="sbar" role="cell" aria-label={`${k} ${v}`}>
              <span className="mid" />
              <span className={v >= 0 ? "pos" : "neg"} style={v >= 0 ? { left: "50%", width: `${w}%` } : { left: `${50 - w}%`, width: `${w}%` }} />
            </span>
            <span className="sv" role="cell">{v > 0 ? `+${v}` : v}</span>
          </div>
        );
      })}
    </div>
  );
}

export function Body({ pulse }: { pulse: number }) {
  const [b, setB] = useState<BodyNow | null>(null);
  const [err, setErr] = useState<string | null>(null);
  useEffect(() => {
    let live = true;
    const pull = () =>
      get<BodyNow>("/lab/api/body")
        .then((x) => { if (live) { setB(x); setErr(null); } })
        .catch((e) => { if (live) setErr(e instanceof ApiError ? `${e.status}: ${e.message}` : String(e)); });
    pull();
    const t = setInterval(pull, 2000);
    return () => { live = false; clearInterval(t); };
  }, [pulse]);

  const now = b?.now || {};
  return (
    <section className="panel body" aria-label="Body">
      <div className="panel-head">
        <h2>Body</h2>
        {b?.emotion ? <span className="chip">{b.emotion}</span> : null}
      </div>
      {err ? <p className="reply err">{err}</p> : null}
      {b && !b.built ? <p className="hint">This server has no neurochemistry on its chat.</p> : null}
      {b?.built ? (
        <>
          <div className="sub">Hormones</div>
          <Curves series={b.series} />
          <ul className="legend">
            {HORMONES.map((h) => (
              <li key={h.key}>
                <i style={{ background: h.color }} />
                <span>{h.short} <span className="dim">{h.name}</span></span>
                <b>{typeof now[h.key] === "number" ? (now[h.key] as number).toFixed(3) : "–"}</b>
              </li>
            ))}
          </ul>
          {b.cube ? (
            <>
              <div className="sub">Lövheim cube</div>
              <Cube pos={b.cube} emotion={b.emotion} />
            </>
          ) : null}
          <div className="sub">Plutchik, −10 to +10</div>
          {b.scales ? <Scales scales={b.scales} /> : <p className="hint">{b.scales_error || "No scales."}</p>}
          <dl className="facts small">
            {OTHER.filter((k) => typeof now[k] === "number").map((k) => (
              <div key={k}>
                <dt>{k}</dt>
                <dd>{(now[k] as number).toFixed(3)}</dd>
              </div>
            ))}
          </dl>
        </>
      ) : null}
    </section>
  );
}
