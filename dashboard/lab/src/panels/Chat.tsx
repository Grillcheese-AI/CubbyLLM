import { useEffect, useRef, useState } from "react";
import type { Selection } from "../App";
import type { Turn, TurnOut } from "../types";
import { said, settingsLine, verdict } from "../util";

interface Props {
  turns: Turn[];
  sel: Selection | null;
  onSelect: (s: Selection) => void;
  onSend: (text: string) => void;
  busy: boolean;
  abOn: boolean;
  setAbOn: (v: boolean) => void;
}

function Reply({ out, label, on, onClick }: { out: TurnOut; label?: string; on: boolean; onClick: () => void }) {
  const v = verdict(out.rec);
  const line = settingsLine(out.settings);
  return (
    <button className={on ? "reply on" : "reply"} onClick={onClick}>
      {label ? <span className="arm">{label}</span> : null}
      <span className="said">{said(out.rec) || "(nothing said)"}</span>
      <span className="tags">
        <span className={`tg ${v.tone}`}>{v.label}</span>
        <span className="tg">{Math.round(out.ms)} ms</span>
        {out.rec.talk_mode ? <span className="tg">{String(out.rec.talk_mode)}</span> : null}
        {line ? <span className="tg set">{line}</span> : null}
        {out.swap ? <span className="tg set">{out.swap.role} = {out.swap.adapter}</span> : null}
      </span>
    </button>
  );
}

export function Chat({ turns, sel, onSelect, onSend, busy, abOn, setAbOn }: Props) {
  const [text, setText] = useState("");
  const end = useRef<HTMLDivElement>(null);
  useEffect(() => {
    end.current?.scrollIntoView({ block: "nearest" }); // newer browsers return a promise: never the effect's cleanup
  }, [turns.length]);

  const submit = () => {
    const t = text.trim();
    if (!t || busy) return;
    onSend(t);
    setText("");
  };

  return (
    <section className="panel chat" aria-label="Chat">
      <div className="panel-head">
        <h2>Chat</h2>
        <label className="switch">
          <input id="ab" type="checkbox" checked={abOn} onChange={(e) => setAbOn(e.target.checked)} />
          <span>A/B</span>
        </label>
      </div>
      <div className="turns">
        {turns.length === 0 ? (
          <p className="hint">
            Say hi, ask a question ("how many moons does Mars have?"), or try a talk-mode phrase. Each reply opens its trace; the Lab's
            turns are not kept in the board's chat.
          </p>
        ) : null}
        {turns.map((t) => (
          <div key={t.id} className="turn">
            <div className="q">{t.q}</div>
            {t.pending ? (
              <button className={sel?.id === t.id ? "reply on pending" : "reply pending"} onClick={() => onSelect({ id: t.id })}>
                <span className="said">thinking… {t.live.length ? `${t.live.length} events so far` : ""}</span>
              </button>
            ) : null}
            {t.error ? <div className="reply err">{t.error}</div> : null}
            {t.out ? <Reply out={t.out} on={sel?.id === t.id} onClick={() => onSelect({ id: t.id })} /> : null}
            {t.ab ? (
              <div className="ab">
                <Reply out={t.ab.a} label="A" on={sel?.id === t.id && sel.arm === "a"} onClick={() => onSelect({ id: t.id, arm: "a" })} />
                <Reply out={t.ab.b} label="B" on={sel?.id === t.id && sel.arm === "b"} onClick={() => onSelect({ id: t.id, arm: "b" })} />
              </div>
            ) : null}
          </div>
        ))}
        <div ref={end} />
      </div>
      <form
        className="composer"
        onSubmit={(e) => {
          e.preventDefault();
          submit();
        }}
      >
        <textarea
          id="say"
          value={text}
          rows={2}
          placeholder={abOn ? "One message, sent to A then B" : "Message Cubby"}
          onChange={(e) => setText(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter" && !e.shiftKey) {
              e.preventDefault();
              submit();
            }
          }}
        />
        <button type="submit" className="send" disabled={busy || !text.trim()}>
          {busy ? "Running…" : abOn ? "Send to A and B" : "Send"}
        </button>
      </form>
    </section>
  );
}
