"""mix_plan_0144 -- order 0144, step 4b: writes the proposed mix (``mix_0144.json``) for Cowork's approval.

    python validation/builders/mix_plan_0144.py validation/builders/mix_0144.json [<budget tokens>]

The tokens are the caches' ``_sizes.json`` (``token_cache_cont`` for the 13; ``token_cache_c3`` for 0109's and 0115's
shards), the licences their cards' (read 2026-12-25), the shares the order's: the pinned weights scaled to make room for
the new shards (option a), or the same with each fixed-share shard held to 2 passes (option b). The budget defaults to
the size rule's 15.05B tokens; step 4a's rate replaces it. Nothing is built from the file until Cowork approves it.

Wired: STANDALONE (writes a plan; nothing imports it).
"""
import json
import sys

__wiring__ = "STANDALONE"
B = float(sys.argv[2]) if len(sys.argv) > 2 else 15.05e9   # the size rule's tokens (0144: 14.5 a parameter)
T = {"unified": 6424274403, "wiki_full": 3042756203, "fineweb_edu": 1936323258, "nemotron_qa": 1634686250,
     "nemotron_code": 1269326808, "books": 968395234, "verified_facts": 822772286, "nemotron_legal": 722676124,
     "wikibooks": 427523143, "kbtxt": 337332444, "wikipedia": 123395015, "arxiv": 11640440, "pretrain_ext": 846185,
     "entities": 1225140899, "chat": 303032449, "math": 300753142, "plans": 154033970, "convs": 698511}
Q = {"fineweb_edu": 2.0, "books": 1.5, "wikibooks": 1.5, "kbtxt": 1.5, "nemotron_qa": 1.0, "nemotron_code": 1.0,
     "unified": 1.0, "wikipedia": 1.0, "arxiv": 1.0, "pretrain_ext": 1.0, "wiki_full": 0.75, "verified_facts": 0.5,
     "nemotron_legal": 0.5}                    # train_base.QUALITY, the stable phase's multipliers
THIRTEEN = [k for k in T if k not in ("entities", "chat", "math", "plans", "convs")]
LIC = {
 "unified": ("mixed", "11 files, 7 classes in one shard: see unified_files", "web"),
 "wiki_full": ("share-alike", "CC BY-SA 3.0 / GFDL (wikimedia/wikipedia card)", "reality"),
 "fineweb_edu": ("open", "ODC-By (HuggingFaceFW/fineweb-edu card)", "web"),
 "nemotron_qa": ("unstated", "fineinstructions-pretraining/nemotron_qa_1T_exp: no licence on the card", "web"),
 "nemotron_code": ("agreement", "NVIDIA Open Data License Agreement: training only; part model-written", "web"),
 "books": ("held-not-cleared", "the rights tracker says which works are cleared; fiction split out for its world", "reality|fiction"),
 "verified_facts": ("held-not-cleared", "retail history books among them (the rights tracker)", "reality"),
 "nemotron_legal": ("open", "CC BY 4.0 (nvidia/Nemotron-Pretraining-Legal-v1); part model-written", "reality"),
 "wikibooks": ("share-alike", "CC BY-SA (Wikibooks)", "reality"),
 "kbtxt": ("held-not-cleared", "knowledge-base textbooks (the rights tracker)", "web"),  # holds fiction (kbtxt_fiction_0144)
 "wikipedia": ("share-alike", "CC BY-SA 3.0 / GFDL", "reality"),
 "arxiv": ("open", "arXiv abstracts: arXiv's metadata is CC0 (to confirm on arXiv's own page)", "reality"),
 "pretrain_ext": ("unstated", "origin not recorded in the corpus manifest ('small clean'); 0.85M tokens", "web"),
 "entities": ("open", "Wikidata, CC0 (0109's entity lines)", "reality"),
 "chat": ("model-written", "nvidia/Nemotron-SFT-Instruction-Following-Chat-v3: CC BY 4.0 / ODC-By (shard_0109's docstring)", "web"),
 "math": ("agreement", "nvidia/Nemotron-CC-Math-v1 4plus: NVIDIA data agreement, training only", "web"),
 "plans": ("model-written", "TinyGSM, MIT, through the VM (0115)", "web"),
 "convs": ("model-written", "0079's drafted chats (the drafting models' terms: the lawyer's list)", "web"),
}
UNIFIED = [
 ("allenai_c4_realnewslike", "open", "ODC-By"), ("arnavl_twteval_pretraining_processed", "unstated", "no card, no licence"),
 ("infini_news_2017_2026_enfr", "held-not-cleared", "article text 'subject to publishers' copyright'; CC BY 4.0 covers the metadata only"),
 ("microsoft_orca_agentinstruct_1m_v1", "model-written", "CDLA-Permissive-2.0"),
 ("nemotron_cc_math_v1_4plus_mind", "agreement", "NVIDIA Open Data License Agreement, training only"),
 ("nemotron_cc_v2_high_quality", "agreement", "NVIDIA Data Agreement for Model Training, training only"),
 ("nemotron_personas_usa", "model-written", "CC BY 4.0"), ("openbmb_factnet_factsense_enfr", "share-alike", "CC BY-SA (its README)"),
 ("openbmb_ultradata_math_l1", "open", "Apache-2.0"), ("openbmb_ultradata_math_l2_preview", "open", "Apache-2.0"),
 ("openbmb_ultradata_math_l3_conversation_synthetic", "model-written", "Apache-2.0")]
PINNED = {"entities": 0.30, "math": 0.0, "plans": 0.05, "chat": 0.03, "convs": 0.0004}   # 0109 + 0115 (Nick: "a")
NEW = {"facts": 0.08, "creative": 0.03, "schema_plan": 0.005, "request_reading": 0.005, "route": 0.005,
       "commonsense": 0.01, "conversation_new": 0.01}
new = sum(NEW.values()); scale = 1 - new
def row(name, share, tokens):
    seen = share * B
    return {"share": round(share, 5), "tokens_seen_at_15B": int(seen), "passes": round(seen / tokens, 2) if tokens else None}
a, b = {}, {}
rest13 = 1 - sum(PINNED.values())
for k, v in PINNED.items():
    a[k] = v * scale
    b[k] = min(v * scale, 2 * T[k] / B) if v else 0.0          # (b): each fixed-share shard at most 2 passes
a13, b13 = rest13 * scale, 1 - new - sum(b.values())
src = []
for k in THIRTEEN:
    cls, why, world = LIC[k]
    w = T[k] * Q[k] / sum(T[x] * Q[x] for x in THIRTEEN)           # the base mix (CB_MIX=base): size x QUALITY
    src.append({"name": k, "group": "the 13 (pinned cache e03c991e)", "tokens_train": T[k], "class": cls, "licence": why,
                "world": world, "draw": "the base mix within the 13's share (size x train_base.QUALITY)", "quality": Q[k],
                "a": row(k, a13 * w, T[k]), "b": row(k, b13 * w, T[k])})
for k in PINNED:
    cls, why, world = LIC[k]
    src.append({"name": k, "group": "0109 / 0115 (token_cache_c3)", "tokens_train": T[k], "class": cls, "licence": why,
                "world": world, "draw": "a fixed share (CB_SHARE_JSON)", "a": row(k, a[k], T[k]), "b": row(k, b[k], T[k])})
NEWINFO = {
 "facts": ("open", "Wikidata CC0; frames may be model-written, values never (Nick, 2026-11-10)", "reality",
           "8% of 15.05B = 1.20B tokens; at about 12 tokens an exposure (measured: 9.7 EN, 12.1 FR a sentence) and 100 "
           "exposures, about 1.0M facts, so K is about 166,000 entities at 6.05 facts each"),
 "creative": ("open", "public domain, published before 1929 (Gutenberg's licence text kept)", "fiction",
              "inventory to come (0144 step 3): the books shard's fiction, the 78 Gutenberg plays, gutenberg_extra"),
 "schema_plan": ("own", "Code A's generator, dev-side families, trades and wordings only", "web", "with request_reading: at most 1% together"),
 "request_reading": ("own", "Code C's generator (0145), dev-side families F1-F4, F6, I1, I2, I4, A1 only", "web", "with schema_plan: at most 1%"),
 "route": ("as 0120's sources", "0120's rule-labelled train rows; its held sets never", "web", "at most 1% (0144 item 7)"),
 "commonsense": ("as 0142 sets them", "0142's shard (not built here; its allowlist and canary filter)", "reality", "0142's share; 1% proposed"),
 "conversation_new": ("mixed", "Topical-Chat without its held pool, DiaBLa (CC BY-SA 4.0), ESConv (CC BY-NC 4.0), MENTOS "
                      "(non-commercial); inventory to come (0144 item 6)", "web", "1% proposed until the inventory gives the tokens")}
for k, v in NEW.items():
    cls, why, world, note = NEWINFO[k]
    src.append({"name": k, "group": "new in 0144", "tokens_train": None, "class": cls, "licence": why, "world": world,
                "draw": "a fixed share", "a": {"share": v}, "b": {"share": v}, "note": note})
cls_share = {}
for opt in ("a", "b"):
    c = {}
    for s in src:
        if s["name"] == "unified":
            continue
        c[s["class"]] = c.get(s["class"], 0) + s[opt]["share"]
    u = next(s for s in src if s["name"] == "unified")[opt]["share"]
    c["mixed (unified)"] = u
    cls_share[opt] = {k: round(v, 4) for k, v in sorted(c.items(), key=lambda x: -x[1])}
out = {
 "_about": "Order 0144, step 4b: the mix, PROPOSED by Code A (2026-12-25) for Cowork's approval. Nothing is built from "
           "it before that. Shares are of the stable phase's draw; the decay phase's mix is decided with it. Tokens "
           "seen and passes are at the size rule's 15.05B tokens; the real budget is the rate step 4a measures times "
           "the hours, and every share scales with it. Two options: (a) as the order says, the pinned weights scaled "
           "to make room for the new shards; (b) the same, with each fixed-share shard held to at most 2 passes and "
           "the freed share given to the 13.",
 "budget_tokens_example": int(B),
 "classes": {"open": "open licences, public domain, CC0", "share-alike": "CC BY-SA and the like",
             "non-commercial": "NC licences", "model-written": "written by a model, under its own licence",
             "held-not-cleared": "held, not cleared (the books, by the rights tracker)",
             "agreement": "PROPOSED sixth class: a training-only data agreement (NVIDIA's)",
             "unstated": "PROPOSED seventh class: no licence on the card", "own": "made by our own generators"},
 "share_by_class": cls_share, "sources": src,
 "unified_files": [{"file": f, "class": c, "licence": l} for f, c, l in UNIFIED],
 "unified_note": "unified is one shard of 11 files with no per-file offsets (the cache keeps none), so a class inside "
                 "it can't be dropped by an option: that needs unified re-tokenized by file (6.42B tokens)."}
json.dump(out, open(sys.argv[1], "w", encoding="utf-8"), indent=1, ensure_ascii=False)
for opt in ("a", "b"):
    print(opt, cls_share[opt])
for s in src[:18]:
    print(f"{s['name']:16s} a {s['a']['share']:.4f} ({s['a']['passes']} passes)  b {s['b']['share']:.4f} ({s['b']['passes']} passes)")

KEPT_OUT = [
 ["0010", "Topical-Chat's held pool (13,861 user lines: valid and test minus train), and the 300 held-out turns", "held"],
 ["0018", "held-out entities and shapes; WebQuestions, NQ dev and test, GPQA, SEA-HELM", "held"],
 ["0028", "the plugin routing phrasings (v2, v3)", "spent"],
 ["0046/0047", "the 2,650 dev questions and Mintaka's test split (spent); R0's test split (held, unread)", "spent / held"],
 ["0049", "the stream's held maths problems (hash ad968cc8de05bf69)", "held"],
 ["0050/0068", "the 13 sources' held-out tails (_holdout.json: the 1B's base gate); heldout.npz, heldout_b.npz", "held"],
 ["0054, 0057, 0059, 0101", "the benchmarks' test splits (CANARD, Mintaka and others)", "held"],
 ["0067", "IFEval and IFBench (spent); asked_test, real_none_test, real_rule_test, real_asked_test, a seeded quarter of the structure phrases (held)", "spent / held"],
 ["0069/0070", "seed 2 and the fresh EL rows; the guard-test half", "spent"],
 ["0074", "long_rows_0074's dev, test, test_long, test_longer (seed 74)", "held"],
 ["0077", "test_real (OASST1, seed 77) and test_dolly: 0077 says Dolly is never trained on", "held"],
 ["0078/0086/0115/0121", "GSM8K test and dev, v12e val 329, the 236 program-first held-out, H-E18's 815, H-E8/H-E9 tests, MATH test; GSM-Symbolic and its canary; 0115's plans tail", "held"],
 ["0079", "the 40 held conversations (blind set and openers), the perspective set, Nick's held cards (one in five), the emotion read's held set, ground_sft's and gen-3's held splits, the dev set (0104)", "held"],
 ["0094/0097", "the 128 titles a test names; the routing set's 400 held turns", "held"],
 ["0106", "the short-input set (CLINC150 and its test)", "spent"],
 ["0109", "the entities' held-out tail (about 105,689 whole entities) and the era probe's 1,000", "held"],
 ["0110/0112/0113", "the held videos and questions; GoEmotions' test", "held"],
 ["0120", "the held sets of every route item (mixed 300)", "held"],
 ["0131", "Nick's held readings, the pangram tests", "held / spent"],
 ["0135", "the 60 premise questions", "spent"],
 ["0139/0148/0149", "every firm round (Brightwater, Cedar Row, Paysages Laforêt) and the schema-plan fresh test splits (seeds 3 and 4); no word of theirs in any shard", "spent"],
 ["0142", "commonsense's held-out tail; WorldReasoner's canary at 0", "held"],
 ["0144", "the facts' 5% unknown, the last two frames of each property and language, ended statements; the schema test (Q3, Q6, the second half of trades and wordings); the request-reading test (300)", "held"],
 ["0145", "the 150-request test set, the test's families, its half of the nouns, its unit forms, the spent sets", "held / spent"],
 ["0150-0158", "every person-question set (0150, 0152-0154, 0156, 0157 spent; 0155's and 0158's held)", "spent / held"]]
out["kept_out"] = [{"order": o, "what": w, "state": s} for o, w, s in KEPT_OUT]
out["kept_out_rule"] = ("No held or spent set enters a shard. The new shards draw only their dev sides. The pinned 13 "
                        "were built before most of these sets and were never screened for them; that is listed below.")
out["still_out_by_rule"] = ["WorldReasoner (0142's canary)", "EM-DAT (Nick's personal licence)", "Mitchell's book",
                            "conversations_svc (until Nick says whose they are)", "MELD (a show's scripts)",
                            "the unclassed conversation sets with no licence found: chatbot_arena, Claire FR's subsets, "
                            "FineInstructions chat, SystemChat, everyday"]
out["for_cowork"] = [
 "nemotron_qa (FineInstructions) and, inside unified, TWTEval state no licence; Infini-News's article text is the publishers'. "
 "All are in the 13 Nick said go in, so they are classed and kept, not dropped. Say if you read 'all 13' otherwise.",
 "Two classes beyond the order's five: 'agreement' (NVIDIA's training-only terms: CC-v2, CC-Math, Pretraining-Code; "
 "0109's math) and 'unstated'.",
 "unified holds 7 classes in one shard and no per-file offsets. Dropping one needs unified re-tokenized by file (6.42B "
 "tokens, CPU hours at home). It could be done in the same pass that writes the world lines.",
 "Dolly-15k: 0144 lists it among the share-alike sets that go in; 0077 keeps test_dolly and says Dolly is never trained "
 "on. As it stands, Dolly stays out.",
 "Option (a) has entities read 3.2 times, plans 4.2 times and convs 7.4 times at 15B tokens. Option (b) holds each to 2 "
 "passes and gives the rest to the 13 (0.51 passes of the 13 instead of 0.42).",
 "The facts share: 8% gives about 1.0M facts, so K is about 166,000 entities. The tokens an exposure are measured on "
 "the pilot's 6,052 facts with stand-in subject labels; the build measures them again.",
 "The 13 were never screened against the eval sets above (unified holds maths and instruction sets; GSM8K's test could "
 "be in them). A screen of the new shards is built in; one of the 13 would be its own job."]
json.dump(out, open(sys.argv[1], "w", encoding="utf-8"), indent=1, ensure_ascii=False)

# Cowork's rulings (2026-12-25 01:18) and unified's files measured (validation/logs/unified_tokens_0144_2026-12-25.json)
U_TOK = json.load(open("validation/logs/unified_tokens_0144_2026-12-25.json", encoding="utf-8"))["files"]
U_SUM = sum(v["tokens_est"] for v in U_TOK.values())
MATHS = ["nemotron_cc_math_v1_4plus_mind", "openbmb_ultradata_math_ultradata_math_l1",
         "openbmb_ultradata_math_ultradata_math_l2_preview", "openbmb_ultradata_math_ultradata_math_l3_conversation_synthetic"]
for f in out["unified_files"]:
    k = next(k for k in U_TOK if k.replace("ultradata_math_ultradata_math", "ultradata_math").startswith(f["file"]))
    f["tokens_est"], f["fraction_of_unified"] = U_TOK[k]["tokens_est"], round(U_TOK[k]["tokens_est"] / U_SUM, 4)
f_maths = sum(U_TOK[k]["tokens_est"] for k in MATHS) / U_SUM
share = {s["name"]: s for s in out["sources"]}
out["maths"] = {"unified_fraction": round(f_maths, 4), "unified_maths_tokens_est": int(f_maths * T["unified"]),
                "why_math_is_0": "order 0115, Nick's 'a': the 450M's continuation gave math's 5% to plans (TinyGSM's "
                                 "plans as the emitter's step rows); this manifest carried 0109's shares forward",
                "note": "0109's math shard is Nemotron-CC-Math 4plus; unified's is its MIND rewrite (4plus_mind): the "
                        "same pages, rewritten as dialogues, can be in both"}
for o in ("a", "b"):
    u, p = share["unified"][o]["share"] * f_maths, share["plans"][o]["share"]
    out["maths"][o] = {"in_unified": round(u, 4), "plans": round(p, 4), "math": share["math"][o]["share"],
                       "total": round(u + p + share["math"][o]["share"], 4)}
out["ruled"] = {"by": "Cowork, 2026-12-25 01:18", "option": "b",
                "classes": "agreement and unstated are taken; everything in them stays in",
                "unified": "not tokenized again for this run", "dolly": "stays out (0077's test set)",
                "facts": "8% as the planning number; K is fixed after the small session's sweep",
                "conversation_new": "1% until the inventory; up to 2% if it holds enough at 2 passes or fewer",
                "waiting_on_nick": ["commonsense (0142's files)", "route (the route shard's taker)"],
                "screen_of_the_13": "its own job before the long run's corpus is uploaded; sized first"}
out["_about"] = out["_about"].replace("PROPOSED by Code A (2026-12-25) for Cowork's approval. Nothing is built from it "
                                      "before that.", "proposed by Code A (2026-12-25); option (b) approved by Cowork "
                                      "(2026-12-25 01:18, see 'ruled').")
CONV = json.load(open("validation/logs/conv_inventory_0144_2026-12-25.json", encoding="utf-8"))
CRE = json.load(open("validation/logs/creative_inventory_0144_2026-12-25.json", encoding="utf-8"))["by_tier_kind_lang"]
sure = sum(CRE.get(f"before_1929|creative|{l}", {}).get("tokens", 0) for l in ("en", "fr"))
wide = sure + sum(CRE.get(f"pg_us_public|creative|{l}", {}).get("tokens", 0) for l in ("en", "fr"))
out["inventories"] = {
    "conversation_new": {"tokens_in": CONV["in_tokens"], "by_class": CONV["in_by_class"],
                         "share_at_2_passes": round(2 * CONV["in_tokens"] / B, 4),
                         "passes_at_1pct": round(0.01 * B / CONV["in_tokens"], 2),
                         "log": "validation/logs/conv_inventory_0144_2026-12-25.json"},
    "creative": {"before_1929_en_fr": sure, "with_pg_us_public_en_fr": wide,
                 "share_at_2_passes": {"before_1929": round(2 * sure / B, 4), "with_pg_us_public": round(2 * wide / B, 4)},
                 "passes_at_3pct": {"before_1929": round(0.03 * B / sure, 2), "with_pg_us_public": round(0.03 * B / wide, 2)},
                 "already_in_books": "the domains folder's fiction, poetry, drama and unclassified Gutenberg books are in "
                                     "the pinned books shard (corpus_manifest), without a world line; a creative shard "
                                     "of them reads the same text again",
                 "log": "validation/logs/creative_inventory_0144_2026-12-25.json"}}
json.dump(out, open(sys.argv[1], "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print("maths", out["maths"]["a"], out["maths"]["b"])
print("inventories", json.dumps(out["inventories"], indent=1)[:900])
