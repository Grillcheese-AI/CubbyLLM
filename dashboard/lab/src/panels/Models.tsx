import { useEffect, useState } from "react";
import { ApiError, get, post } from "../api";
import type { LabState, Models, Trunk } from "../types";

interface Props { state: LabState | null; onChanged: () => void; busy: boolean }

const KIND: Record<string, string> = { programs: "emitter", talk: "talk" }; // the trunk's own (seats_450m.KINDS)

/** The adapters a seat can take: its kind (any kind for a seat the trunk does not name), not the one on it now. */
export function fits(adapters: Models["adapters"], role: string, now: string): Models["adapters"] {
  const want = KIND[role];
  const last = (s: string) => s.split("/").pop() || s;
  return adapters.filter((a) => (!want || a.kind === want) && last(a.name) !== last(now));
}

function Seat({ trunk, i, role, adapters, onChanged, busy }: { trunk: Trunk; i: number; role: string; adapters: Models["adapters"]; onChanged: () => void; busy: boolean }) {
  const [pick, setPick] = useState("");
  const [msg, setMsg] = useState<{ ok: boolean; text: string } | null>(null);
  const [working, setWorking] = useState(false);
  const swap = async () => {
    setWorking(true);
    setMsg(null);
    try {
      const r = await post<{ replaced: string }>("/lab/api/swap", { trunk: i, role, adapter: pick });
      setMsg({ ok: true, text: `Swapped: ${role} now runs ${pick} (was ${r.replaced}).` });
      setPick("");
      onChanged();
    } catch (e) {
      setMsg({ ok: false, text: e instanceof ApiError ? e.message : String(e) });
    } finally {
      setWorking(false);
    }
  };
  return (
    <div className="seat">
      <div className="seat-head">
        <span className="role">{role}</span>
        <code>{trunk.seats[role]}</code>
        {trunk.active === role ? <span className="tg ok">in the projections</span> : null}
      </div>
      <div className="row">
        <select id={`swap-${i}-${role}`} aria-label={`Adapter for the ${role} seat`} value={pick} onChange={(e) => setPick(e.target.value)}>
          <option value="">pick another adapter…</option>
          {fits(adapters, role, trunk.seats[role]).map((a) => (
            <option key={a.name} value={a.name}>
              {a.name} · {a.kind}
              {a.rank ? ` · r${a.rank}` : ""}
              {a.mb ? ` · ${a.mb} MB` : ""}
            </option>
          ))}
        </select>
        <button className="send" disabled={!pick || working || busy} onClick={swap}>
          {working ? "Swapping…" : "Swap"}
        </button>
      </div>
      {msg ? <p className={msg.ok ? "ok-line" : "reply err"}>{msg.text}</p> : null}
    </div>
  );
}

export function ModelsPanel({ state, onChanged, busy }: Props) {
  const [models, setModels] = useState<Models | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const load = () => get<Models>("/lab/api/models").then(setModels).catch((e) => setErr(e instanceof ApiError ? e.message : String(e)));
  useEffect(() => { load(); }, []);

  return (
    <main className="pages">
      <section className="panel">
        <div className="panel-head">
          <h2>Seats</h2>
          <button className="ghost" onClick={() => { load(); onChanged(); }}>Rescan</button>
        </div>
        <p className="hint">
          An adapter swap is hot: the trunk checks the LoRA layout and the base the adapter names, then copies the new delta in on the
          seat's next use, so it takes seconds and refuses (changing nothing) when the adapter was trained on another base. A swap
          holds until the next swap or a restart; the served preset does not change.
        </p>
        {!state ? <p className="hint">Waiting for the server.</p> : null}
        {state && !state.trunks.length ? <p className="hint">This server runs no 450M trunk (start it with a cubby450m preset).</p> : null}
        {state?.trunks.map((t, i) => (
          <div key={i} className="trunk">
            <div className="sub">
              Trunk {i} · base <code>{t.base}</code> · {t.loaded ? "on the card" : "not loaded yet"} · {t.swaps || 0} swaps
            </div>
            {Object.keys(t.seats).map((role) => (
              <Seat key={role} trunk={t} i={i} role={role} adapters={models?.adapters || []} onChanged={onChanged} busy={busy} />
            ))}
          </div>
        ))}
      </section>
      <section className="panel">
        <div className="panel-head">
          <h2>In the models' folder</h2>
        </div>
        {err ? <p className="reply err">{err}</p> : null}
        {models?.error ? <p className="hint">{models.error}</p> : null}
        <div className="sub">Adapters · {models?.adapters.length ?? 0}</div>
        <div className="grid-wrap">
          <table className="list">
            <thead>
              <tr><th>folder</th><th>kind</th><th className="num">rank</th><th className="num">MB</th><th>base</th></tr>
            </thead>
            <tbody>
              {(models?.adapters || []).map((a) => (
                <tr key={a.name + a.kind}>
                  <td><code>{a.name}</code></td><td>{a.kind}</td><td className="num">{a.rank ?? "–"}</td><td className="num">{a.mb ?? "–"}</td><td><code>{a.base || "–"}</code></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <div className="sub">Base exports · {models?.exports.length ?? 0}</div>
        <div className="grid-wrap">
          <table className="list">
            <thead>
              <tr><th>folder</th><th className="num">MB</th></tr>
            </thead>
            <tbody>
              {(models?.exports || []).map((x) => (
                <tr key={x.name}><td><code>{x.name}</code></td><td className="num">{x.mb}</td></tr>
              ))}
            </tbody>
          </table>
        </div>
        <p className="hint">A base swap reloads the trunk on the card; it is not in this first step. Today a base change is a restart with another preset.</p>
      </section>
    </main>
  );
}
