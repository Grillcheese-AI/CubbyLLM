import { useState } from "react";
import type { Rec, Turn, TurnOut } from "../types";
import { said, settingsLine, summarize, timeline, verdict } from "../util";

const FACTS = ["kind", "tier", "verified", "reason", "asked_as", "talk_mode", "emotion", "route", "wall_s"];

function Times({ rec }: { rec: Rec }) {
  const times = rec.times;
  if (!times) return <p className="hint">Where the time went shows here when the server runs with <code>CB_STAGE_TIMES=1</code>.</p>;
  const rows = Object.entries(times)
    .filter(([k, v]) => k !== "total" && typeof v?.s === "number")
    .map(([k, v]) => ({ k, s: v.s as number, n: v.n }))
    .sort((a, b) => b.s - a.s);
  const total = typeof times.total?.s === "number" ? (times.total.s as number) : Math.max(...rows.map((r) => r.s), 0.001);
  return (
    <div className="times">
      <div className="sub">Where the time went · {Math.round(1000 * total)} ms in all</div>
      {rows.map((r) => (
        <div key={r.k} className="trow" title={`${r.k}: ${Math.round(1000 * r.s)} ms${r.n ? `, ${r.n} calls` : ""}`}>
          <span className="tk">{r.k}</span>
          <span className="tbar">
            <span style={{ width: `${Math.max(1, (100 * r.s) / total)}%` }} />
          </span>
          <span className="tv">{Math.round(1000 * r.s)} ms</span>
        </div>
      ))}
    </div>
  );
}

function Timeline({ out, live }: { out?: TurnOut; live?: Turn["live"] }) {
  const [open, setOpen] = useState<number | null>(null);
  const evs = out ? out.events : live || [];
  const rows = timeline(evs);
  if (!rows.length) return <p className="hint">{out ? "This turn emitted no loop events (a chat turn, or a reply from memory)." : "Waiting for the loop's first event…"}</p>;
  return (
    <ol className="events" aria-label="The turn's events">
      {rows.map(({ ev, depth, dt }) => (
        <li key={ev.id} className={open === ev.id ? "ev open" : "ev"}>
          <button onClick={() => setOpen(open === ev.id ? null : ev.id)} style={{ paddingLeft: `${8 + 14 * Math.min(depth, 8)}px` }}>
            <span className="dt">+{dt} ms</span>
            <span className={`kind k-${ev.kind}`}>{ev.kind}</span>
            <span className="sum">{summarize(ev)}</span>
          </button>
          {open === ev.id ? <pre>{JSON.stringify(ev, null, 2)}</pre> : null}
        </li>
      ))}
    </ol>
  );
}

export function Trace({ turn, arm }: { turn: Turn | null; arm?: "a" | "b" }) {
  if (!turn)
    return (
      <section className="panel trace" aria-label="Trace">
        <div className="panel-head">
          <h2>Trace</h2>
        </div>
        <p className="hint">Send a message. Its route, the program, the VM's certificate or refusal, and every loop event show here.</p>
      </section>
    );
  const out = turn.ab ? turn.ab[arm || "a"] : turn.out;
  const rec = out?.rec;
  const v = rec ? verdict(rec) : null;
  return (
    <section className="panel trace" aria-label="Trace">
      <div className="panel-head">
        <h2>Trace{turn.ab ? `, arm ${(arm || "a").toUpperCase()}` : ""}</h2>
        {out ? <span className="chip">{Math.round(out.ms)} ms</span> : turn.pending ? <span className="chip up">live</span> : null}
      </div>
      <div className="q big">{turn.q}</div>
      {rec ? (
        <>
          <div className="said big">{said(rec) || "(nothing said)"}</div>
          <dl className="facts">
            {v ? (
              <div>
                <dt>verdict</dt>
                <dd className={`tone-${v.tone}`}>{v.label}</dd>
              </div>
            ) : null}
            {FACTS.filter((k) => rec[k] !== undefined && rec[k] !== null && rec[k] !== "").map((k) => (
              <div key={k}>
                <dt>{k.replace(/_/g, " ")}</dt>
                <dd>{typeof rec[k] === "object" ? JSON.stringify(rec[k]) : String(rec[k])}</dd>
              </div>
            ))}
            {out?.swap ? (
              <div>
                <dt>swap</dt>
                <dd>{out.swap.role} = {out.swap.adapter}</dd>
              </div>
            ) : null}
            {out && settingsLine(out.settings) ? (
              <div>
                <dt>settings</dt>
                <dd>{settingsLine(out.settings)}</dd>
              </div>
            ) : null}
          </dl>
          <Times rec={rec} />
        </>
      ) : turn.error ? (
        <p className="reply err">{turn.error}</p>
      ) : (
        <p className="hint">Running. These are the loop's events as they arrive: every turn's, this one's and any other served now.</p>
      )}
      <div className="sub">Events{out ? ` · ${out.events.length}, this turn's own` : turn.pending ? ` · ${turn.live.length} so far` : ""}</div>
      <Timeline out={out} live={turn.pending ? turn.live : undefined} />
      {rec ? (
        <details className="raw">
          <summary>The whole record</summary>
          <pre>{JSON.stringify(rec, null, 2)}</pre>
        </details>
      ) : null}
    </section>
  );
}
