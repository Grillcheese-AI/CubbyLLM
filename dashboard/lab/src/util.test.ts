import { describe, expect, it } from "vitest";
import { cleanSettings, said, settingsLine, summarize, timeline, verdict } from "./util";

describe("said", () => {
  it("prefers the reply, then the answer", () => {
    expect(said({ reply: "Hi!", answer: "x" })).toBe("Hi!");
    expect(said({ answer: "Paris" })).toBe("Paris");
  });
  it("a refusal with nothing to say says it does not know", () => {
    expect(said({ verified: false })).toBe("I don't know that one yet.");
  });
  it("a clarification lists its choices", () => {
    expect(said({ clarify: { question: "Which one?", choices: [{ label: "A", detail: "x" }, { label: "B" }] } })).toBe("Which one? A (x) · B");
  });
});

describe("verdict", () => {
  it("names the tier of a certified answer", () => expect(verdict({ verified: true, tier: "vm_certified" })).toEqual({ label: "vm certified", tone: "ok" }));
  it("names a refusal", () => expect(verdict({ verified: false })).toEqual({ label: "refused", tone: "no" }));
  it("names chat plainly", () => expect(verdict({ kind: "chat" })).toEqual({ label: "chat", tone: "plain" }));
});

describe("settings", () => {
  it("drops empty seats and unset keys", () => {
    expect(cleanSettings({ "*": {}, talk: { temperature: 0.9, top_k: undefined } })).toEqual({ talk: { temperature: 0.9 } });
  });
  it("keeps the talk mode", () => expect(cleanSettings({ talk_mode: "direct" })).toEqual({ talk_mode: "direct" }));
  it("reads as one line", () => expect(settingsLine({ "*": { temperature: 0.7 }, talk: { top_k: 40 }, talk_mode: "chatty" })).toBe("T 0.7 · talk k 40 · chatty"));
});

describe("trace", () => {
  const evs = [
    { id: 12, t: 10.25, kind: "plan", parent: 11, op: "count" },
    { id: 11, t: 10.0, kind: "question", parent: null, text: "how many?" },
    { id: 13, t: 10.5, kind: "vm", parent: 12, result: 3 },
    { id: 20, t: 10.6, kind: "answer", parent: 99, answer: "3" },
  ];
  it("orders by id, with depth under the parent and time from the first", () => {
    expect(timeline(evs).map((r) => [r.ev.id, r.depth, r.dt])).toEqual([[11, 0, 0], [12, 1, 250], [13, 2, 500], [20, 0, 600]]);
  });
  it("says the event's own fields first", () => {
    expect(summarize(evs[1])).toBe("text: how many?");
    expect(summarize(evs[0])).toBe("op: count");
  });
});

import { fits } from "./panels/Models";

describe("a seat's adapters", () => {
  const ads = [
    { name: "talk_v3a", kind: "talk", mb: 30, rank: 16, base: "" },
    { name: "talk_v2", kind: "talk", mb: 30, rank: 16, base: "" },
    { name: "cubby450m_v12e", kind: "emitter", mb: 30, rank: 16, base: "" },
  ];
  it("offers its own kind, not the one on it now", () => {
    expect(fits(ads, "talk", "models/talk_v3a").map((a) => a.name)).toEqual(["talk_v2"]);
    expect(fits(ads, "programs", "models/other").map((a) => a.name)).toEqual(["cubby450m_v12e"]);
    expect(fits(ads, "plugin_x", "models/x").length).toBe(3);
  });
});
