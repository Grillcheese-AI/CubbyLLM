import { useCallback, useEffect, useRef, useState } from "react";
import { ApiError, get, post, whoAmI, type Who } from "./api";
import type { LabState, LoopEvent, Settings, Swap, Turn, TurnOut } from "./types";
import { cleanSettings, keep, uptime } from "./util";
import { Chat } from "./panels/Chat";
import { SettingsPanel } from "./panels/Settings";
import { Trace } from "./panels/Trace";
import { Body } from "./panels/Body";
import { ModelsPanel } from "./panels/Models";
import { StatePanel } from "./panels/State";
import { Slots } from "./panels/Slots";
import { LearningPanel } from "./panels/Learning";

type Tab = "live" | "models" | "state" | "senses" | "learning";
const TABS: { id: Tab; label: string }[] = [
  { id: "live", label: "Live" },
  { id: "models", label: "Models" },
  { id: "state", label: "State" },
  { id: "senses", label: "Senses" },
  { id: "learning", label: "Learning" },
];

export interface Selection { id: number; arm?: "a" | "b" }

const sleep = (ms: number) => new Promise((ok) => setTimeout(ok, ms));
const message = (e: unknown) => (e instanceof ApiError ? `${e.status}: ${e.message}` : e instanceof Error ? e.message : String(e));

export function App() {
  const [who, setWho] = useState<Who | null>(null);
  const [state, setState] = useState<LabState | null>(null);
  const [denied, setDenied] = useState<string | null>(null);
  const [tab, setTabRaw] = useState<Tab>(() => keep.get<Tab>("lab.tab", "live"));
  const [turns, setTurns] = useState<Turn[]>([]);
  const [sel, setSel] = useState<Selection | null>(null);
  const [settings, setSettingsRaw] = useState<Settings>(() => keep.get<Settings>("lab.settings", {}));
  const [settingsB, setSettingsBRaw] = useState<Settings>(() => keep.get<Settings>("lab.settingsB", {}));
  const [abOn, setAbOn] = useState(false);
  const [swapB, setSwapB] = useState<Swap | null>(null);
  const [busy, setBusy] = useState(false);
  const [pulse, setPulse] = useState(0);
  const nextId = useRef(1);

  const setTab = (t: Tab) => { setTabRaw(t); keep.set("lab.tab", t); };
  const setSettings = (s: Settings) => { setSettingsRaw(s); keep.set("lab.settings", s); };
  const setSettingsB = (s: Settings) => { setSettingsBRaw(s); keep.set("lab.settingsB", s); };

  const refresh = useCallback(async () => {
    try {
      setState(await get<LabState>("/lab/api/state"));
      setDenied(null);
    } catch (e) {
      if (e instanceof ApiError && (e.status === 403 || e.status === 401)) setDenied(e.message);
      else setDenied(message(e));
    }
  }, []);

  useEffect(() => {
    whoAmI().then((w) => { setWho(w); refresh(); });
    const t = setInterval(refresh, 15000);
    return () => clearInterval(t);
  }, [refresh]);

  const update = (id: number, f: (t: Turn) => Turn) => setTurns((ts) => ts.map((t) => (t.id === id ? f(t) : t)));

  async function send(text: string) {
    const id = nextId.current++;
    const s = cleanSettings(settings);
    setTurns((ts) => [...ts, { id, q: text, at: Date.now(), settings: s, pending: true, live: [] }]);
    setSel({ id, arm: abOn ? "a" : undefined });
    setBusy(true);
    let since = -1, stop = false;
    try { since = (await get<{ next: number }>("/lab/api/live?since=-1")).next; } catch { /* no ring: the trace comes with the reply */ }
    (async () => {
      while (!stop && since >= 0) {
        await sleep(350);
        try {
          const r = await get<{ next: number; events: LoopEvent[] }>(`/lab/api/live?since=${since}`);
          since = r.next;
          if (r.events.length && !stop) update(id, (t) => ({ ...t, live: [...t.live, ...r.events].slice(-800) }));
        } catch { /* the next poll */ }
      }
    })();
    try {
      if (abOn) {
        const b: { settings: Settings; swap?: Swap } = { settings: cleanSettings(settingsB) };
        if (swapB && swapB.adapter) b.swap = swapB;
        const r = await post<{ a: TurnOut; b: TurnOut }>("/lab/api/ab", { text, a: { settings: s }, b });
        update(id, (t) => ({ ...t, pending: false, ab: r }));
      } else {
        const r = await post<TurnOut>("/lab/api/turn", { text, settings: s });
        update(id, (t) => ({ ...t, pending: false, out: r }));
      }
    } catch (e) {
      update(id, (t) => ({ ...t, pending: false, error: message(e) }));
    } finally {
      stop = true;
      setBusy(false);
      setPulse((p) => p + 1);
      refresh();
    }
  }

  const selected = turns.find((t) => sel && t.id === sel.id) || null;

  return (
    <div className="lab">
      <header className="top">
        <div className="brand">
          <img src="/brand/cubby-logo.png" alt="" width={30} height={30} />
          <div>
            <div className="eyebrow">CubbyLLM · owner only</div>
            <h1>Cubby Lab</h1>
          </div>
        </div>
        <nav className="tabs" aria-label="Lab sections">
          {TABS.map((t) => (
            <button key={t.id} className={tab === t.id ? "tab on" : "tab"} onClick={() => setTab(t.id)} aria-current={tab === t.id}>
              {t.label}
            </button>
          ))}
        </nav>
        <div className="status">
          {state ? (
            <>
              <span className="chip up">server up {uptime(state.uptime_s)}</span>
              <span className="chip">{state.trunks.length ? `${state.trunks.length} trunk${state.trunks.length > 1 ? "s" : ""}` : "no 450M trunk"}</span>
              {who?.signedIn ? <span className="chip">signed in</span> : null}
            </>
          ) : (
            <span className="chip">connecting…</span>
          )}
        </div>
      </header>

      {denied ? (
        <section className="panel denied">
          <h2>The Lab is the owner's</h2>
          <p>
            The server said <code>{denied}</code>. Open the Lab as <code>/lab?token=…</code> with the audit token (the board's), or sign in
            with an account that has <code>board:audit</code> and <code>lab:use</code>.
          </p>
        </section>
      ) : null}

      {tab === "live" ? (
        <main className="live">
          <div className="col">
            <Chat turns={turns} sel={sel} onSelect={setSel} onSend={send} busy={busy} abOn={abOn} setAbOn={setAbOn} />
            <SettingsPanel
              value={settings}
              onChange={setSettings}
              title={abOn ? "Settings, arm A" : "Settings for the Lab's turns"}
            />
            {abOn ? (
              <SettingsPanel value={settingsB} onChange={setSettingsB} title="Settings, arm B" state={state} swap={swapB} onSwap={setSwapB} />
            ) : null}
          </div>
          <div className="col wide">
            <Trace turn={selected} arm={sel?.arm} />
          </div>
          <div className="col">
            <Body pulse={pulse} />
          </div>
        </main>
      ) : null}
      {tab === "models" ? <ModelsPanel state={state} onChanged={refresh} busy={busy} /> : null}
      {tab === "state" ? <StatePanel state={state} /> : null}
      {tab === "senses" ? <Slots which="senses" /> : null}
      {tab === "learning" ? <LearningPanel /> : null}
    </div>
  );
}
