import { useEffect, useState } from "react";
import { get } from "../api";
import { fits } from "./Models";
import type { LabState, Models, Role, SeatSettings, Settings, Swap, TalkMode } from "../types";
import { ROLES } from "../types";
import { settingsLine } from "../util";

interface Props {
  value: Settings;
  onChange: (s: Settings) => void;
  title: string;
  state?: LabState | null; // arm B only: a seat swap for the arm
  swap?: Swap | null;
  onSwap?: (s: Swap | null) => void;
}

const ROLE_LABEL: Record<Role, string> = { "*": "Every seat", programs: "Programs", talk: "Talk" };
const KEYS: { key: keyof SeatSettings; label: string; min: number; max: number; step: number }[] = [
  { key: "temperature", label: "Temperature", min: 0, max: 2, step: 0.05 },
  { key: "top_k", label: "Top-k", min: 1, max: 1000, step: 1 },
  { key: "max_new_tokens", label: "Max new tokens", min: 1, max: 4096, step: 1 },
];

export function SettingsPanel({ value, onChange, title, state, swap, onSwap }: Props) {
  const id = title.replace(/\W+/g, "-").toLowerCase();
  const set = (role: Role, key: keyof SeatSettings, raw: string) => {
    const seat: SeatSettings = { ...(value[role] || {}) };
    if (raw === "") delete seat[key];
    else seat[key] = Number(raw);
    onChange({ ...value, [role]: seat });
  };
  const all = value["*"]?.temperature;
  const [adapters, setAdapters] = useState<Models["adapters"]>([]);
  useEffect(() => {
    if (!onSwap) return;
    get<Models>("/lab/api/models").then((m) => setAdapters(m.adapters)).catch(() => setAdapters([]));
  }, [onSwap]);
  const seatNow = swap && state ? state.trunks[swap.trunk]?.seats[swap.role] || "" : "";
  const line = settingsLine(value);

  return (
    <section className="panel settings" aria-label={title}>
      <div className="panel-head">
        <h2>{title}</h2>
        <button className="ghost" onClick={() => onChange({})} disabled={!line}>
          Reset
        </button>
      </div>
      <label className="row" htmlFor={`${id}-t`}>
        <span>Temperature, every seat</span>
        <input
          id={`${id}-t`}
          type="range"
          min={0}
          max={2}
          step={0.05}
          value={all ?? 0}
          onChange={(e) => set("*", "temperature", e.target.value)}
        />
        <output className="num">{all === undefined ? "default" : all.toFixed(2)}</output>
      </label>
      <div className="grid-wrap">
        <table className="grid">
          <thead>
            <tr>
              <th />
              {ROLES.map((r) => (
                <th key={r}>{ROLE_LABEL[r]}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {KEYS.map((k) => (
              <tr key={k.key}>
                <th scope="row">{k.label}</th>
                {ROLES.map((r) => (
                  <td key={r}>
                    <input
                      id={`${id}-${r === "*" ? "all" : r}-${k.key}`}
                      aria-label={`${k.label}, ${ROLE_LABEL[r]}`}
                      type="number"
                      min={k.min}
                      max={k.max}
                      step={k.step}
                      placeholder="default"
                      value={value[r]?.[k.key] ?? ""}
                      onChange={(e) => set(r, k.key, e.target.value)}
                    />
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <label className="row" htmlFor={`${id}-mode`}>
        <span>Talk mode</span>
        <select
          id={`${id}-mode`}
          value={value.talk_mode || ""}
          onChange={(e) => onChange({ ...value, talk_mode: (e.target.value || undefined) as TalkMode | undefined })}
        >
          <option value="">the conversation's</option>
          <option value="direct">direct: just the answer</option>
          <option value="chatty">chatty: the answer said</option>
        </select>
      </label>
      {onSwap ? (
        <div className="row swaprow">
          <span>Seat for B</span>
          <select
            id={`${id}-swap-role`}
            aria-label="Seat to swap for arm B"
            value={swap ? `${swap.trunk}:${swap.role}` : ""}
            onChange={(e) => {
              if (!e.target.value) return onSwap(null);
              const [tr, role] = e.target.value.split(":");
              onSwap({ trunk: Number(tr), role, adapter: swap?.adapter || "" });
            }}
          >
            <option value="">no swap</option>
            {(state?.trunks || []).flatMap((t, i) =>
              Object.keys(t.seats).map((role) => (
                <option key={`${i}:${role}`} value={`${i}:${role}`}>
                  {role} (now {t.seats[role]})
                </option>
              )),
            )}
          </select>
          {swap ? (
            <select
              id={`${id}-swap-adapter`}
              aria-label="Adapter for arm B"
              value={swap.adapter}
              onChange={(e) => onSwap({ ...swap, adapter: e.target.value })}
            >
              <option value="">pick an adapter</option>
              {fits(adapters, swap.role, seatNow).map((a) => (
                <option key={a.name} value={a.name}>
                  {a.name}
                </option>
              ))}
            </select>
          ) : null}
        </div>
      ) : null}
      <p className="hint">
        {line ? `Sent with each turn: ${line}.` : "Nothing set: the seats' own defaults."} These hold for the Lab's turns only; a board or
        API turn served at the same time keeps its own.
      </p>
    </section>
  );
}
