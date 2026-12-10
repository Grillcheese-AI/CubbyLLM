"""Order 0109 (Nick: "clean the ids"): a statement id goes, the blank line after it and everything else stays, a
boundary token the id only partly covers keeps its other text, a near miss stays, and the held-out tail is untouched."""
import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "validation")]

import strip_statement_ids as S  # noqa: E402

SID = "Q131162$A0ADEB43-1045-4BC8-86B8-F4BAFAABD5B7"


def _tok(merge_dot_q=False):
    """A character tokenizer; ``merge_dot_q`` adds one token ".Q", so the id starts mid-token."""
    chars = sorted(set("abcdefghijklmnopqrstuvwxyz ABCDEFQ0123456789$-.\nq"))
    pieces = chars + ([".Q"] if merge_dot_q else [])
    idx = {p: i for i, p in enumerate(pieces)}

    def encode(s):
        out, i = [], 0
        while i < len(s):
            if merge_dot_q and s.startswith(".Q", i):
                out.append(idx[".Q"]); i += 2
            else:
                out.append(idx[s[i]]); i += 1
        return out
    return pieces, encode


def _run(text, tail, merge_dot_q, tmp_path):
    pieces, enc = _tok(merge_dot_q)
    ids = np.array(enc(text + tail), dtype=np.uint32)
    src, dst = tmp_path / "s.u32", tmp_path / "d.u32"
    ids.tofile(src)
    arr = np.memmap(src, dtype=np.uint32, mode="r")
    dollar = np.array([i for i, p in enumerate(pieces) if "$" in p], dtype=np.uint32)
    hold = len(enc(tail))
    ed = S.edits(arr, len(arr) - hold, pieces, enc, dollar, chunk=7)
    S.write(arr, len(arr), ed, str(dst), block=5)
    out = np.fromfile(dst, dtype=np.uint32)
    return "".join(pieces[i] for i in out), len(ed)


def test_the_id_goes_the_rest_stays(tmp_path):
    text = f"de sabellius.{SID}\n\ndenys porte. prix 5$ et q12$abc.{SID}\n\nle"
    tail = f" fin.{SID}\n\nx"
    for merge in (False, True):
        got, n = _run(text, tail, merge, tmp_path)
        assert n == 2
        assert got == "de sabellius.\n\ndenys porte. prix 5$ et q12$abc.\n\nle" + tail
