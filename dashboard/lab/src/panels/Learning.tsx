// Step 3 of order 0133, for orders 0130 and 0132: the card's lock, the naps and the night, the inner dialogue (the
// questions Cubby practised, each try and the VM's mark), and the stress axes. Read-only, polled every 5 s.
import { useEffect, useState } from "react";
import { get } from "../api";
import type { Learning, NapLine, Practised } from "../types";
import { clock } from "../util";
import { LEARNING, SlotCards } from "./Slots";

const LEVELS = ["threat", "adrenaline", "noradrenaline", "crh", "acth", "cortisol", "load"];

function napLine(n: NapLine): string {
  if (n.kind === "night") return n.start ? `the night, ${clock(n.start)}: ${n.ended}` : `the night of ${n.day}: ${n.ended}${n.held_by ? ` (${n.held_by})` : ""}`;
  if (n.kind === "nap") return `${clock(n.start ?? 0)} to ${clock(n.end ?? 0)}: ${n.steps} step${n.steps === 1 ? "" : "s"}, ${n.ended}`;
  return `an error in the napper's loop`;
}

function Item({ p }: { p: Practised }) {
  return (
    <details className="practised">
      <summary>
        <span className={p.certified ? "tone-ok" : "tone-no"}>{p.certified ? `certified (${p.certified.voice})` : "still refused"}</span>{" "}
        {p.question} <span className="hint">{p.tries.length} tr{p.tries.length === 1 ? "y" : "ies"}, {p.s.toFixed(1)} s</span>
      </summary>
      <table className="list">
        <thead><tr><th>voice</th><th>asked</th><th>the VM</th><th className="num">s</th></tr></thead>
        <tbody>
          {p.tries.map((t, i) => (
            <tr key={i}>
              <td>{t.voice}</td><td>{t.asked}</td>
              <td className={t.verified ? "tone-ok" : ""}>{t.verified ? "certified" : t.reason ?? "refused"}</td>
              <td className="num">{t.s.toFixed(2)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </details>
  );
}

export function LearningPanel() {
  const [got, setGot] = useState<Learning | null>(null);
  const [err, setErr] = useState<string | null>(null);
  useEffect(() => {
    let live = true;
    const load = async () => {
      try {
        const g = await get<Learning>("/lab/api/learning");
        if (live) { setGot(g); setErr(null); }
      } catch (e) {
        if (live) setErr(String((e as Error).message || e));
      }
    };
    load();
    const t = setInterval(load, 5000);
    return () => { live = false; clearInterval(t); };
  }, []);
  const naps = got?.naps, s = got?.stress;
  return (
    <main className="pages">
      {err ? <section className="panel"><p className="hint">{err}</p></section> : null}
      <section className="panel">
        <div className="panel-head">
          <h2>Naps and the night</h2>
          <span className={naps?.napping ? "chip up" : "chip"}>{!naps ? "…" : !naps.mounted ? "off" : naps.napping ? "napping" : "awake"}</span>
        </div>
        <p className="hint">
          The card's lock: {got?.card ? <strong>held by {got.card.holder} since {clock(got.card.since)}</strong> : "free"}.{" "}
          {naps?.mounted
            ? <>A nap starts after {Math.round((naps.idle_s ?? 0) / 60)} idle minutes when the card is free; the night {naps.night_at ? `at ${naps.night_at}` : "is off (CB_NIGHT_AT)"}. {naps.turns === 1 ? "1 turn has" : `${naps.turns} turns have`} come since it was mounted.</>
            : "Naps are off (CB_NAPS=1 turns them on where Cubby is served: Nick's call)."}
        </p>
        {naps?.log?.length ? <ul className="naps">{[...naps.log].reverse().map((n, i) => <li key={i}>{napLine(n)}</li>)}</ul> : null}
      </section>
      <section className="panel">
        <div className="panel-head"><h2>The inner dialogue</h2><span className="chip">{got?.dialogue.length ?? 0}</span></div>
        <p className="hint">Today's refusals asked again in naps, with no turn budget. The VM marks every try; a certified one is kept for tomorrow. The owner's view only.</p>
        {got?.dialogue.length ? [...got.dialogue].reverse().map((p) => <Item key={p.item + (p.at ?? "")} p={p} />) : <p className="hint">Nothing practised yet.</p>}
      </section>
      <section className="panel">
        <div className="panel-head"><h2>The stress axes</h2><span className="chip">order 0130</span></div>
        {!s ? null : !s.levels && !s.arms ? <p className="hint">Off (CB_HPA=1 for the axes, CB_STRESS_BUDGET=1 for the budget).</p> : (
          <>
            {s.levels ? (
              <table className="list"><tbody>
                {LEVELS.map((k) => <tr key={k}><td>{k}</td><td className="num">{k === "threat" || k === "load" ? s.levels![k].toFixed(3) : `${s.levels![k].toFixed(2)}×`}</td></tr>)}
              </tbody></table>
            ) : null}
            {s.arms ? <p className="hint">The budget's arms: SAM {s.arms.sam.toFixed(2)}, HPA {s.arms.hpa.toFixed(2)}{s.budget ? "" : " (the budget is off: shown, not applied)"}.</p> : null}
          </>
        )}
      </section>
      <SlotCards items={LEARNING} skip={["0132"]} />
    </main>
  );
}
