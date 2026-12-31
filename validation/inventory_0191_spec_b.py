"""validation/inventory_0191_spec_b.py -- order 0191's list, second part: the seven sources Nick opened (0144,
2026-12-31) and his temporal folder, in `inventory_0191_spec`'s form. `special` names a measure of
`inventory_0191_special.py` for what the generic count can't do (labels only, months only, counts only).

Wired: STANDALONE (read by `inventory_0191.py`).
"""
from inventory_0191_spec import DS, TD, WD, E

__wiring__ = "STANDALONE"
HF = "$CUBBY_HF"                         # master's standin/data/hf (the conversation sets 0144's inventory read)
TH = f"{TD}/temporal/historical"
NICK = "Nick 2026-12-31 (0144: opened for this prototype)"

SHARED = {"conversations_svc", "Dolly-15k", "chatbot_arena", "FineInstructions", "SystemChat", "everyday"}
ROWS = [
    E("WorldReasoner", "$CUBBY_EVAL/worldreasoner-v2.1", ["benchmark/*.json", "metadata/*"], "held or test",
      "0134 step 1g (its outside check; 2026 edges read once with 1c)", "WorldReasoner v2.1's events, causal edges, "
      "questions and forecasts (its structured records only)", lic="README.md", lic_grep="licen|non-commercial|canary",
      cls="non-commercial", who="its authors (the README does not say whether people or a model drew the edges)",
      held="all of it: a benchmark with anti-contamination terms, and 0134's outside check"),
    E("EM-DAT", f"{WD}/emdat", ["*.xlsx", "*.csv"], "new", NICK + "; 0134 reads it (results only)",
      "EM-DAT's disaster records (CRED)", cls="non-commercial", who="people (CRED)",
      special="counts_only", split_in="the records (Nick's personal licence: his call, 0144)"),
    E("Mitchell's book", f"{WD}/mitchell", ["**/*"], "new", NICK + "; 0134's tables read from it",
      "a book of historical statistics: the PDF and 0134's series read from its tables", cls="held-not-cleared",
      who="its author (the tables); 0134's OCR (the series)", special="counts_only",
      split_in="the series (the PDF's text is not a corpus without its own builder)"),
    E("MELD", f"{DS}/emotion/meld", ["*.csv"], "new", NICK, "MELD's utterances with emotion labels (a show's scripts)",
      cls="non-commercial", who="a TV show's writers (its dialogue), annotated by MELD's authors", lic="LICENSE",
      read=["Utterance"], files_read=["train_sent_emo.csv"], split_in="train",
      held="dev and test (a benchmark's splits)"),
    E("conversations_svc", TD, ["conversations_svc_*.jsonl"], "new", NICK + " (his: 'Mine or written by us')",
      "Nick's conversation lines with his annotations (svc, pos, deps, realm)", cls="own",
      who="by the role labels counted (no client data: a third speaker stops the file)", special="svc_labels",
      split_in="the turns Nick wrote; a model's turns are model-written (no fact from them)"),
    E("Dolly-15k", f"{DS}/dolly15k", [], "new", NICK, "Dolly-15k: see the row dolly15k (counted once)",
      cls="share-alike", split_in="dolly15k's row"),
    E("chatbot_arena", f"{DS}/domains/conversation", ["chatbot_arena.jsonl"], "new", NICK,
      "LMSYS's arena conversations (people's prompts, 20 models' replies)", cls="unstated",
      who="people (prompts) and models (replies)", lic="repo:validation/logs/conv_inventory_0144_2026-12-25.json",
      lic_grep="chatbot_arena", read=["text@user"], split_in="the people's turns (0144's inventory: the models' turns out)"),
    E("Claire FR", f"{HF}/claire/FR", ["*/train.txt"], "in already", NICK + "; 0144's conversation_new holds it (its inventory, 2026-12-25)" + "; 0144's inventory classed each subset",
      "transcribed French speech, 16 subsets", cls="non-commercial", who="people (transcribed speech)",
      lic="repo:validation/logs/conv_inventory_0144_2026-12-25.json", lic_grep="claire", read=[], split_in="train.txt of each subset but OTG (contact first)",
      held="each subset's test.txt (0144's inventory)"),
    E("FineInstructions", f"{DS}/domains/instruction", ["nemotron_fineinstructions.jsonl"], "in already",
      "the nemotron_qa shard (one of the 13)", "the only FineInstructions file on disk: nemotron_qa's source",
      cls="unstated", split_in="none (in already)"),
    E("SystemChat", HF, ["systemchats_train.parquet"], "in already", NICK + "; 0144's conversation_new holds it (its inventory, 2026-12-25)", "SystemChat-2.0 via SmolTalk", cls="model-written",
      who="models", lic="repo:validation/logs/conv_inventory_0144_2026-12-25.json", lic_grep="systemchat",
      read=[], split_in="all"),
    E("everyday", HF, ["everyday_train.parquet"], "in already", NICK + "; 0144's conversation_new holds it (its inventory, 2026-12-25)", "everyday-conversations (Llama-3.1-70B)",
      cls="model-written", who="a model", lic="repo:validation/logs/conv_inventory_0144_2026-12-25.json",
      lic_grep="everyday", read=["messages"], split_in="all"),
    E("historical/epub_pdf_consolidated", TH, ["epub_pdf_consolidated.json"], "new", "Nick's temporal folder",
      "dated events parsed from history books by a rule-based parser (Nick)", cls="held-not-cleared",
      who="a rule-based parser over books (dates, entities); its summary, precursor and llm_* fields a model",
      special="epub_fields", split_in="the rule-parsed fields only (0144: no fact written by a model)"),
    E("historical/arkona_intermediate_3000_detailed", TH, ["arkona_intermediate_3000_detailed.json"], "new",
      "Nick's temporal folder", "student and expert dialogues over 62 books", cls="model-written",
      who="by its form a model (two speakers, 18,441 lines over 62 books): needs Nick's word", read=["message"],
      split_in="none until Nick says who wrote it"),
    E("historical/events_1800-1850", TH, ["historical_events_1800-1850.jsonl"], "new", "Nick's temporal folder",
      "events with a model's causal, similarity and 'butterfly effect' analysis, and the source text",
      cls="model-written", who="a model (the analyses), books (source_text)", read=["source_text"],
      split_in="source_text only, if its books are not in the mix already"),
    E("historical/events_1800-1900", TH, ["historical_events_1800-1900.jsonl"], "new", "Nick's temporal folder",
      "the same, 1800 to 1900", cls="model-written", who="a model (the analyses), books (source_text)",
      read=["source_text"], split_in="source_text only, if its books are not in the mix already"),
    E("historical/high_confidence_831", TH, ["historical_high_confidence_831_samples.json"], "new",
      "Nick's temporal folder", "questions by a template over '10k_years_human_history' events, with answers",
      key="training_data", cls="unstated", who="a template (3 to 7 openings) over a set whose writer is not recorded",
      read=["question", "answer"], split_in="none until its source's writer is known"),
    E("historical/modern_history_771", TH, ["historical_modern_history_771_samples.json"], "new",
      "Nick's temporal folder", "the same form, modern history", key="training_data", cls="unstated",
      who="as above", read=["question", "answer"], split_in="none until its source's writer is known"),
    E("historical/wars_conflicts_648", TH, ["historical_wars_conflicts_648_samples.json"], "new",
      "Nick's temporal folder", "the same form, wars and conflicts", key="training_data", cls="unstated",
      who="as above", read=["question", "answer"], split_in="none until its source's writer is known"),
    E("historical/inventions", TH, ["inventions.json"], "new", "Nick's temporal folder",
      "155 dated inventions parsed from one 306-page book", key="events", cls="held-not-cleared",
      who="a parser over a book", read=["title", "description"], split_in="all, if the book is not in the mix"),
    E("historical/train_augmented", TH, ["train_augmented.jsonl"], "new", "Nick's temporal folder",
      "4,000 event texts over 1,285 titles, half their periods labelled by a 'teacher'", cls="model-written",
      who="by its name and its 'teacher' labels, augmented by a model: needs Nick's word", read=["text"],
      split_in="none until Nick says who wrote it"),
    E("nyt_data", f"{TD}/temporal/nyt_data", ["*_*.json"], "new", "Nick 2026-12-31 ('Put NYT in anyway')",
      "the New York Times' Archive API listings, a file a month", cls="held-not-cleared",
      who="the Times (its headlines, abstracts and lead paragraphs)", special="nyt_months",
      split_in="the months held, 2026 never (0134 holds it out)"),
]
for _r in ROWS:                              # these share a folder with others: their own files are counted
    if _r["name"] in SHARED or _r["name"].startswith("historical/"):
        _r["whole"] = False

# a row with no card: what is known of its licence, and who said it (licence_of adds it beside "none found")
NOTES = {
    "EM-DAT": "Nick's personal licence from CRED (his words to Code C, 0134: \"it's under me personally\"): "
              "non-commercial, non-transferable, his own research",
    "Mitchell's book": "a published book, not cleared (0134 read its tables for counts); no card in its folder",
    "conversations_svc": "Nick's (the order: \"his, or written by the lab\"); the speakers' labels counted",
    "nyt_data": "the Times' terms are not in the folder (its key file beside it is not opened); Nick put it in "
                "knowing what its terms are reported to say (0144)",
    "Dolly-15k": "see dolly15k (CC BY-SA 3.0, its README)",
}
for _r in ROWS:
    if _r["name"] in NOTES:
        _r["lic_note"] = NOTES[_r["name"]]
    elif _r["name"].startswith("historical/"):
        _r["lic_note"] = "Nick's temporal folder: its writers are in `who`; no card beside the files"
