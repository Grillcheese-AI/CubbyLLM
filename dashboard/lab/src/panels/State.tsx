import type { LabState } from "../types";
import { clock, uptime } from "../util";

export function StatePanel({ state }: { state: LabState | null }) {
  if (!state) return <main className="pages"><section className="panel"><p className="hint">Waiting for the server.</p></section></main>;
  const flags = Object.entries(state.flags);
  return (
    <main className="pages">
      <section className="panel">
        <div className="panel-head"><h2>Seats on the card</h2><span className="chip up">up {uptime(state.uptime_s)}</span></div>
        {!state.trunks.length ? <p className="hint">No 450M trunk in this server.</p> : null}
        <div className="grid-wrap">
          <table className="list">
            <thead><tr><th>trunk</th><th>base</th><th>seat</th><th>adapter</th><th>state</th></tr></thead>
            <tbody>
              {state.trunks.flatMap((t, i) =>
                Object.entries(t.seats).map(([role, ad]) => (
                  <tr key={`${i}-${role}`}>
                    <td className="num">{i}</td><td><code>{t.base}</code></td><td>{role}</td><td><code>{ad}</code></td>
                    <td>{t.active === role ? "in the projections" : t.loaded ? "host tensors" : "not loaded"}</td>
                  </tr>
                )),
              )}
            </tbody>
          </table>
        </div>
        <p className="hint">
          The card's lock (order 0132):{" "}
          {state.card ? <><strong>held by {state.card.holder}</strong> since {clock(state.card.since)}</> : "free"}.
        </p>
      </section>
      <section className="panel">
        <div className="panel-head"><h2>Flags in effect</h2><span className="chip">{flags.length}</span></div>
        <p className="hint">Read at boot. Changing one where Cubby is served is Nick's call; long values and paths show as "(set)".</p>
        <div className="grid-wrap">
          <table className="list">
            <thead><tr><th>flag</th><th>value</th></tr></thead>
            <tbody>
              {flags.map(([k, v]) => (
                <tr key={k}><td><code>{k}</code></td><td><code>{v}</code></td></tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </main>
  );
}
