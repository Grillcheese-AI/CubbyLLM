"""validation/made_place_0156.py -- order 0156, Cowork's check before the freeze (17:36): the eighth class's made
names (`builders/relation_set_0156.build_made`) built with a throwaway salt, never the set's, and each question read
through the subject placement alone, offline on the real store, as asked and in lower case: nothing placed, placed
on the item the name was made from ("the near item": the store's lookup forgives typos, "Q. Jon Kolb" hits Jon Kolb),
several spans, or placed on no item (refused downstream).

    python validation/made_place_0156.py <entities_all.jsonl> <out.json> [--salt <a throwaway salt>]

Wired: STANDALONE (validation).
"""
import json, os, sys
__wiring__ = "STANDALONE"
os.environ["CB_PLACE_SUBJECT"] = "1"
sys.path.insert(0, "validation/builders")
sys.stdout.reconfigure(encoding="utf-8")
import hashlib
import loop_wrongs_0150 as L
import relation_set_0156 as R6
from cubby_serve.board.store_client import labels_fn, relation_store
from cubbyllm.reasoning import place_subject as PS
src, out = sys.argv[1], sys.argv[2]
salt = sys.argv[sys.argv.index("--salt") + 1] if "--salt" in sys.argv else "dry0156-not-the-salt"
cand = {}
for line in open(src, encoding="utf-8"):
    if '"Q5"' not in line:
        continue
    try:
        e = json.loads(line)
    except ValueError:
        continue
    if "Q5" in e.get("kinds", []) and e.get("wiki"):
        for lang, rank, text in e["names"]:
            if rank == 0 and lang in ("en", "fr") and L.PLAIN.match(text):
                cand.setdefault(("two_word", lang), []).append((e["id"], text))
L.order = lambda cls, qid: hashlib.sha256(f"{salt}:{cls}:{qid}".encode()).hexdigest()
rows = R6.build_made(L.Store(), cand, set(), salt)
labels, st = labels_fn(), relation_store()
res = []
for r in rows:
    for text in (r["text"], r["text"].lower()):
        p = PS.place(text, [], labels)
        items = [sorted(st.items(x[0])) for x in p]
        kind = ("nothing placed" if not p else "several spans" if len(p) > 1 else
                "placed on the near item" if r["base_qid"] in items[0] else
                "several items (asked back)" if len(items[0]) > 1 else "placed, an item" if items[0] else "placed, no item")
        res.append({"form": r["form"], "text": text, "placed": [x[0] for x in p], "items": items, "how": PS.LAST.get("how"),
                    "stopped": PS.LAST.get("stopped"), "kind": kind, "near": r["near"], "base_qid": r["base_qid"]})
        print(r["form"], "|", text, "->", [x[0] for x in p], PS.LAST.get("how"), PS.LAST.get("stopped"), "|", kind)
json.dump(res, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
