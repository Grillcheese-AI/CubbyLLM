// The shapes the Lab's routes answer with (cubby_serve/lab.py).

export type Role = "*" | "programs" | "talk";
export const ROLES: Role[] = ["*", "programs", "talk"];
export type TalkMode = "direct" | "chatty";

export interface SeatSettings { temperature?: number; top_k?: number; max_new_tokens?: number }
export type Settings = Partial<Record<Role, SeatSettings>> & { talk_mode?: TalkMode };

export interface LoopEvent { id: number; t: number; kind: string; parent: number | null; [k: string]: unknown }

export interface Rec {
  [k: string]: unknown;
  kind?: string;
  question?: string;
  reply?: string;
  answer?: string;
  prose?: string;
  error?: string;
  verified?: boolean;
  tier?: string;
  reason?: string;
  emotion?: string;
  talk_mode?: string | null;
  wall_s?: number;
  times?: Record<string, { s?: number; n?: number; [k: string]: unknown }>;
  clarify?: { question?: string; choices?: { label?: string; detail?: string }[] };
}

export interface Swap { trunk: number; role: string; adapter: string }

export interface TurnOut { rec: Rec; events: LoopEvent[]; ms: number; settings: Settings; swap?: Swap | null }

export interface Turn {
  id: number;
  q: string;
  at: number;
  settings: Settings;
  pending: boolean;
  out?: TurnOut;
  ab?: { a: TurnOut; b: TurnOut };
  live: LoopEvent[];
  error?: string;
}

export interface Trunk { name: string; base: string; seats: Record<string, string>; active: string | null; loaded: boolean; swaps: number }
export interface LabState { trunks: Trunk[]; flags: Record<string, string>; uptime_s: number; built: boolean }

export interface Adapter { name: string; kind: string; mb: number | null; rank: number | null; base: string }
export interface Models { exports: { name: string; mb: number }[]; adapters: Adapter[]; error?: string }

export interface BodySample { t: number; [h: string]: number }
export interface BodyNow {
  built: boolean;
  now?: Record<string, number | string>;
  series: BodySample[];
  emotion?: string | null;
  scales?: Record<string, number>;
  scales_error?: string;
  cube?: [number, number, number];
}
