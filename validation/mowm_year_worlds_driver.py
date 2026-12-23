"""validation/mowm_year_worlds_driver.py -- run with MoWM's own interpreter (cwd: the MoWM checkout), JSON on stdin:
{"table": <FastWordEncoder .npz>, "worlds": {name: [fact lines]}, "question": text}. Mounts each world through
MoWM's own ``MoWMPossibility.add_world`` (cross_world off, no transition model), asks the question, and prints one
JSON line: the routed world, its score and margin, ``possible``'s verdict and ``answer``'s lines. Order 0134, 1i's
worlds (Cowork, 2026-12-23, 15:01). Imports nothing from CubbyLLM.

Wired: STANDALONE (run by ``check_year_worlds_0134.py``).
"""
import json
import sys

__wiring__ = "STANDALONE"


def main() -> None:
    req = json.loads(sys.stdin.read())
    from mowm import MoWMRouter
    from mowm.bridges import MoWMPossibility
    from mowm.encoding.semantic_words import FastWordEncoder
    enc = FastWordEncoder.from_npz(req["table"])
    router = MoWMRouter(k=enc.k, l=enc.l, max_worlds=len(req["worlds"]) + 8, top_k=2, tau_spawn=0.5, seed=0)
    B = MoWMPossibility(router, encode=enc.encode, predict=False, n_hylas=0, cross_world=False)
    for name, facts in req["worlds"].items():
        B.add_world(name, facts)
    name, score, margin = B.route(req["question"])
    p = B.possible(req["question"], kind="question")
    print(json.dumps({"routed": name, "score": float(score), "margin": None if margin is None else float(margin),
                      "possible": bool(p.possible), "verdict": str(p.verdict), "why": p.why,
                      "support": [[m, float(sc)] for m, sc in p.support], "tau_answer": B.tau_answer,
                      "answer": B.answer(req["question"])}))


if __name__ == "__main__":
    main()
