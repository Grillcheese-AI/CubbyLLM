"""Tests for validation/bench_0141.py: baseline reproduction, 0141 re-ranking, and zero text leakage."""
from __future__ import annotations

import json

from validation import bench_0141 as b


def test_bench_0141_reproduces_today_and_promotes_grounded_non_question():
    user_turn_1 = "Hello there"
    q_reply = "Hey! How is your day going?"
    user_turn_2 = "My friend Alice lent me The Hobbit in 1937"
    vague_q = "Oh neat, what do you think?"
    grounded_stmt = "Alice lent you The Hobbit from 1937, a real classic."

    pool = [
        {
            "id": "c1",
            "lang": "en",
            "turns": [
                {
                    "user": user_turn_1,
                    "facts": [],
                    "drafts": [{"text": q_reply, "why": None}],
                    "scores": [{"text": q_reply, "score": 1.0, "safe": False}],
                    "reply": q_reply,
                    "spoke_safe": False,
                },
                {
                    "user": user_turn_2,
                    "facts": ["The Hobbit — published: 1937"],
                    "drafts": [{"text": vague_q, "why": None}, {"text": grounded_stmt, "why": None}],
                    # vague_q leads narrowly today because grounded_stmt had unbacked specifics
                    # and vague_q got the +0.25 question bonus (0.3 * 0.25 = 0.075).
                    "scores": [
                        {"text": vague_q, "score": 0.90, "safe": False},
                        {"text": grounded_stmt, "score": 0.85, "safe": False},
                    ],
                    "reply": vague_q,
                    "spoke_safe": False,
                },
            ],
        }
    ]
    read = {"c1.1": ["G"], "c1.2": ["N", "G"]}

    today = b.bench_pool(pool, read, "today", set(), set())
    assert today["spoken_good"] == 1
    assert today["changed"] == 0
    assert today["ended_question"] == 2

    arm_0141 = b.bench_pool(pool, read, "0141", set(), set())
    assert arm_0141["spoken_good"] == 2
    assert arm_0141["changed"] == 1
    assert arm_0141["ended_question"] == 1


def test_bench_0141_coverage_report_leaks_no_text():
    secret = "UNIQUE_USER_TOKEN_XYZ123"
    cov = b.audit_coverage([f"My friend {secret} lives in Paris", "What's your mood?"])
    dump = json.dumps(cov)
    assert secret not in dump
    assert "Paris" not in dump
    assert cov["about_cubby_0141"] >= cov["about_cubby_today"]
    assert cov["self_record_tuples_en"]["full_block"] > cov["self_record_tuples_en"]["block"]
    assert cov["core_facts_subject_turns"] >= 1
