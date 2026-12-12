// The Lab's one door to the server it came from. Owner only: the audit token (open the page as /lab?token=..., the
// board's token, kept for the tab in sessionStorage), or behind cubby-auth a signed-in account with board:audit and
// lab:use. The page itself carries no data; every /lab/api route checks who asks.

const KEY = "cubby-board-token"; // the board's key: opened from the board, the Lab already has it
let token: string | null = null;
let signedIn = false;

try {
  const q = new URLSearchParams(location.search);
  token = q.get("token") || sessionStorage.getItem(KEY);
  if (token) sessionStorage.setItem(KEY, token);
  if (q.has("token")) history.replaceState(null, "", location.pathname + location.hash); // not left in the bar
} catch {
  /* a private window: the token lives in memory for this load */
}

export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message);
  }
}

export interface Who { signedIn: boolean; owner: boolean }

/** Who is asking: a cubby-auth account (when the server has sign-in) or the token. */
export async function whoAmI(): Promise<Who> {
  try {
    const r = await fetch("/auth/me", { cache: "no-store" });
    if (r.status === 401) {
      location.assign("/auth/login?next=" + encodeURIComponent(location.pathname));
      return { signedIn: false, owner: false };
    }
    if (r.ok) {
      const me = await r.json();
      signedIn = true;
      return { signedIn: true, owner: !!me.audit };
    }
  } catch {
    /* no sign-in on this server */
  }
  return { signedIn: false, owner: !!token };
}

function headers(json: boolean): Record<string, string> {
  const h: Record<string, string> = {};
  if (json) h["Content-Type"] = "application/json";
  if (signedIn) h["X-Cubby-Audience"] = "audit";
  else if (token) h["X-Audit-Token"] = token;
  return h;
}

async function read<T>(r: Response): Promise<T> {
  let body: unknown = null;
  try {
    body = await r.json();
  } catch {
    body = null;
  }
  if (!r.ok) {
    const msg = (body && typeof body === "object" && "error" in body ? String((body as { error: unknown }).error) : "") || r.statusText;
    throw new ApiError(r.status, msg);
  }
  return body as T;
}

export async function get<T>(path: string): Promise<T> {
  return read<T>(await fetch(path, { cache: "no-store", headers: headers(false) }));
}

export async function post<T>(path: string, body: unknown): Promise<T> {
  return read<T>(await fetch(path, { method: "POST", headers: headers(true), body: JSON.stringify(body) }));
}
