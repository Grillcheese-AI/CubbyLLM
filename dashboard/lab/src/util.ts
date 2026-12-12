import type { LoopEvent, Rec, Role, SeatSettings, Settings } from "./types";

/** What Cubby said in a record (the board's own rule, dashboard/board/chat.js). */
export function said(rec: Rec): string {
  if (rec.error) return String(rec.error);
  if (rec.reply || rec.answer) return String(rec.reply || rec.answer);
  if (rec.clarify && rec.clarify.question) {
    const opts = (rec.clarify.choices || []).map((c) => (c.detail ? `${c.label} (${c.detail})` : c.label)).filter(Boolean);
    return opts.length ? `${rec.clarify.question} ${opts.join(" · ")}` : rec.clarify.question;
  }
  return rec.verified ? "" : "I don't know that one yet.";
}

export type Tone = "ok" | "no" | "plain";

/** The record's verdict as the board names it: chat kinds, a certified tier, or refused. */
export function verdict(rec: Rec): { label: string; tone: Tone } {
  if (rec.error) return { label: "error", tone: "no" };
  if (rec.kind === "chat" || rec.kind === "help" || rec.kind === "learn" || rec.kind === "talk_mode")
    return { label: rec.kind.replace(/_/g, " "), tone: "plain" };
  if (rec.verified || rec.reply) return { label: rec.tier ? String(rec.tier).replace(/_/g, " ") : "answered", tone: "ok" };
  return { label: "refused", tone: "no" };
}

/** Settings without empty seats or unset keys: what the server is sent. */
export function cleanSettings(s: Settings): Settings {
  const out: Settings = {};
  for (const role of ["*", "programs", "talk"] as Role[]) {
    const kv = s[role];
    if (!kv) continue;
    const got: SeatSettings = {};
    for (const k of ["temperature", "top_k", "max_new_tokens"] as (keyof SeatSettings)[]) {
      const v = kv[k];
      if (typeof v === "number" && Number.isFinite(v)) got[k] = v;
    }
    if (Object.keys(got).length) out[role] = got;
  }
  if (s.talk_mode) out.talk_mode = s.talk_mode;
  return out;
}

/** A short line for a settings object, for the turn's badge ("T 0.9 · talk k 40 · direct"). */
export function settingsLine(s: Settings): string {
  const parts: string[] = [];
  for (const role of ["*", "programs", "talk"] as Role[]) {
    const kv = s[role];
    if (!kv) continue;
    const who = role === "*" ? "" : `${role} `;
    if (kv.temperature !== undefined) parts.push(`${who}T ${kv.temperature}`);
    if (kv.top_k !== undefined) parts.push(`${who}k ${kv.top_k}`);
    if (kv.max_new_tokens !== undefined) parts.push(`${who}max ${kv.max_new_tokens}`);
  }
  if (s.talk_mode) parts.push(s.talk_mode);
  return parts.join(" · ");
}

const SKIP = new Set(["id", "t", "kind", "parent"]);
const FIRST = ["text", "question", "answer", "verdict", "reason", "code", "relation", "entity", "fact", "op", "result", "source", "tier"];

function short(v: unknown): string {
  if (v === null || v === undefined) return "";
  if (typeof v === "string") return v.length > 90 ? v.slice(0, 87) + "…" : v;
  if (typeof v === "number" || typeof v === "boolean") return String(v);
  const s = JSON.stringify(v);
  return s.length > 90 ? s.slice(0, 87) + "…" : s;
}

/** The two or three fields that say what an event was. */
export function summarize(ev: LoopEvent): string {
  const keys = Object.keys(ev).filter((k) => !SKIP.has(k));
  const ordered = [...FIRST.filter((k) => keys.includes(k)), ...keys.filter((k) => !FIRST.includes(k))];
  return ordered
    .filter((k) => ev[k] !== null && ev[k] !== undefined && ev[k] !== "")
    .slice(0, 3)
    .map((k) => `${k}: ${short(ev[k])}`)
    .join("  ·  ");
}

export interface Row { ev: LoopEvent; depth: number; dt: number }

/** Events in order, each with its depth under its parent (within the set) and its time from the first. */
export function timeline(evs: LoopEvent[]): Row[] {
  const sorted = [...evs].sort((a, b) => a.id - b.id);
  const depth = new Map<number, number>();
  const t0 = sorted.length ? sorted[0].t : 0;
  return sorted.map((ev) => {
    const d = ev.parent !== null && depth.has(ev.parent) ? (depth.get(ev.parent) as number) + 1 : 0;
    depth.set(ev.id, d);
    return { ev, depth: d, dt: Math.round(1000 * (ev.t - t0)) };
  });
}

/** A server time (seconds since the epoch) as the local clock, hh:mm:ss. */
export function clock(t: number): string {
  return new Date(t * 1000).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" });
}

export function uptime(s: number): string {
  const h = Math.floor(s / 3600), m = Math.floor((s % 3600) / 60);
  return h ? `${h} h ${m} min` : m ? `${m} min` : `${s} s`;
}

/** Local storage that never throws (a private window, blocked site data). */
export const keep = {
  get<T>(key: string, fallback: T): T {
    try {
      const v = localStorage.getItem(key);
      return v ? (JSON.parse(v) as T) : fallback;
    } catch {
      return fallback;
    }
  },
  set(key: string, v: unknown): void {
    try {
      localStorage.setItem(key, JSON.stringify(v));
    } catch {
      /* not kept: fine */
    }
  },
};
