"""Order 0109: a shard built apart goes into the cache with its tail in `_holdout.json` and its training size in
`_sizes.json`; a second run changes nothing."""
import json
import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "validation")]

import add_shards_0109 as A  # noqa: E402


def test_add(tmp_path):
    cache, built = tmp_path / "cache", tmp_path / "built"
    cache.mkdir(); built.mkdir()
    (cache / "_holdout.json").write_text(json.dumps({"books": 7}))
    (cache / "_sizes.json").write_text(json.dumps({"books": 100}))
    np.arange(50, dtype=np.uint32).tofile(built / "entities.u32")
    (built / "entities_meta.json").write_text(json.dumps({"held_out_tokens": 12}))
    for _ in range(2):
        A.main(["--cache", str(cache), str(built)])
    assert json.loads((cache / "_holdout.json").read_text()) == {"books": 7, "entities": 12}
    assert json.loads((cache / "_sizes.json").read_text()) == {"books": 100, "entities": 38}
    assert (cache / "entities.u32").read_bytes() == (built / "entities.u32").read_bytes()
