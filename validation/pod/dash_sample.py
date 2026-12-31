"""dash_sample -- order 0182: a made state for the dashboard's page, so the page opens at home before any box exists.

Every number and every line here is made up, and the state says ``sample``: the page then says "sample" in every
view. The probe lines stand in for Cowork's sets until hers are in. No line is from a held set, a test set, GSM8K
or the mix. Deterministic: the same state on every call.

Wired: STANDALONE (dash_view.py --sample).
"""
from __future__ import annotations

import json
import math
import os

__wiring__ = "STANDALONE"

STEPS = (11500, 12000, 12500)            # the last three probe steps, 500 apart

# (style, id, lang, prompt, [the output at each of STEPS, oldest first]); multi-turn probes add turns below
LINES = [
    ("chat", "chat_01", "en", "Hi Cubby, how's your evening going?",
     ["Evening is evening going well.", "It's going well, thanks. How about yours?",
      "Quiet and good, thanks for asking. How's yours been?"]),
    ("chat", "chat_02", "fr", "Salut, tu fais quoi ce soir ?",
     ["Je fais ce soir.", "Pas grand-chose, et toi ?", "Pas grand-chose de spécial. Et toi, une soirée tranquille ?"]),
    ("bilingual", "bi_01", "en", "Can you say good morning in French?",
     ["Good morning French.", "In French you say « bonjour ».", "« Bonjour », or « bon matin » in Quebec."]),
    ("bilingual", "bi_02", "fr", "Comment on dit « merci beaucoup » en anglais ?",
     ["Merci en anglais.", "On dit « thank you very much ».", "On dit « thank you very much », ou « thanks a lot »."]),
    ("bilingual", "bi_03", "en", "Let's switch: pourquoi le ciel est bleu ?",
     ["The sky blue.", "Le ciel est bleu à cause de la lumière.",
      "Parce que l'air diffuse davantage la lumière bleue que la rouge."]),
    ("historical", "hist_01", "en", "What was daily life like in a medieval village?",
     ["A village was medieval.", "People farmed and lived near the church.",
      "Most people farmed strips of land, and the year followed the seasons and the church calendar."]),
    ("historical", "hist_02", "fr", "Que s'est-il passé en France en 1789 ?",
     ["En 1789 la France.", "La Révolution française a commencé.",
      "La Révolution a commencé : les états généraux, puis la prise de la Bastille en juillet."]),
    ("facts", "fact_01", "en", "What is the boiling point of water at sea level?",
     ["Water is boiling.", "It boils at 100 degrees.", "100 °C (212 °F) at sea level."]),
    ("facts", "fact_02", "fr", "Quelle est la capitale de l'Australie ?",
     ["L'Australie capitale.", "Sydney.", "Canberra."]),
    ("instructions", "inst_01", "en", "Give me three tips for sleeping better, one line each.",
     ["Sleep better tips.", "1. Go to bed early. 2. No screens. 3. Dark room.",
      "1. Keep the same bedtime. 2. No screens for the last hour. 3. A cool, dark room."]),
    ("instructions", "inst_02", "fr", "Résume en une phrase : la pluie a retardé le match de deux heures.",
     ["La pluie match.", "Le match a été retardé.", "Le match a commencé deux heures en retard à cause de la pluie."]),
    ("maths", "math_01", "en", "What is 47 + 38?", ["74", "84", "85"]),
    ("maths", "math_02", "en", "A shop sells pens in packs of 6. Lena buys 4 packs and gives away 9 pens. "
     "How many pens does she have left?", ["She has pens.", "She has 24 pens.", "4 × 6 = 24, and 24 − 9 = 15. She has 15."]),
    ("programs", "prog_py", "en", "Write a Python function that returns the largest number in a list.",
     ["def largest(xs): return xs", "def largest(xs):\n    return sorted(xs)[0]", "def largest(xs):\n    return max(xs)"]),
    ("programs", "prog_js", "en", "Write a JavaScript function that reverses a string.",
     ["function rev(s) { return s; }", "function rev(s) { return s.split(''); }",
      "function rev(s) { return s.split('').reverse().join(''); }"]),
    ("programs", "prog_sql", "en", "Write an SQL query that counts the rows of a table named orders.",
     ["SELECT orders;", "SELECT * FROM orders;", "SELECT COUNT(*) FROM orders;"]),
    ("programs", "prog_sh", "en", "Write a Bash line that counts the lines of notes.txt.",
     ["cat notes.txt", "wc notes.txt", "wc -l < notes.txt"]),
]
THREAD = [("user", "I'm planning a garden this spring."), ("cubby", "Nice. What would you like to grow?"),
          ("user", "Tomatoes and some herbs."), ("cubby", "Tomatoes like sun. Which herbs?"),
          ("user", "Basil and mint, maybe."), ("cubby", "Mint spreads: a pot keeps it in place."),
          ("user", "Good idea. When should I plant the tomatoes?"), ("cubby", "After the last frost, once nights are warm.")]
NEXT = {2: ["Grow garden.", "Tomatoes are nice.", "Tomatoes are a good start. Do you have a sunny spot for them?"],
        4: ["Herbs grow.", "Basil and mint are easy.", "Both are easy. Basil wants sun; mint is happy with less."],
        8: ["Plant them.", "Plant them in spring.", "So, tomatoes after the frost and mint in a pot. Want a planting list?"]}


def _loss(step: int) -> float:
    return round(2.55 + 9.3 * math.exp(-step / 1400) + 0.04 * math.sin(step / 333), 4)


# 0182's budget table (Nick, 2026-12-31): the ledger's envelopes, from the queue's file as the box reads them
ENVELOPES = tuple((e["name"], e["usd"]) for e in
                  json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "jobs.json"),
                                 encoding="utf-8"))["envelopes"])


def sample_state() -> dict:
    gens = [{"step": st, "style": style, "id": pid, "lang": lang, "prompt": prompt, "output": outs[i]}
            for style, pid, lang, prompt, outs in LINES for i, st in enumerate(STEPS)]
    for at, outs in NEXT.items():
        turns = [{"who": w, "text": t} for w, t in THREAD[:at]]
        gens += [{"step": st, "style": "multi_turn", "id": f"thread_at_{at}", "lang": "en", "at_turn": at,
                  "turns": turns, "prompt": f"The next turn, {at} turns in", "output": outs[i]}
                 for i, st in enumerate(STEPS)]
    loss = [{"step": s, "train": _loss(s), "val": round(_loss(s) + 0.09, 4) if s % 1000 == 0 and s else None}
            for s in range(0, 12501, 250)]
    return {"sample": True, "written": "2026-12-31T03:40:00Z",
            "job": {"id": "sample-job", "order": "0144", "block": "rate", "until": "rate"},
            "step": 12500, "steps_total": 30000, "steps_per_s": 0.95, "loss": loss, "tokens_per_s": 19400,
            "card": {"use_pct": 96, "mem_used_gb": 71.4, "mem_total_gb": 96.0},
            "box": {"type": "g7e.2xlarge", "started": "2026-12-30T23:55:00Z"},
            "spend": {"job_usd": 12.61, "ceiling_usd": 40.0, "program_usd": 12.61, "price_usd_h": 3.36312,
                      "envelopes": [dict(name=n, usd=u) for n, u in ENVELOPES]},
            "probe": {"every": 500, "share_pct": 1.7, "widened": False}, "generations": gens}
