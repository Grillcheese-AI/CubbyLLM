"""Order 0156 (Cowork, 17:36): the store's name lookup forgives typos ("Q. Jon Kolb" hits Jon Kolb, `typo2`), and an
added initial or ordinal is another name. The placement's two reads of the store never take a typo hit: `labels_fn`
holds a text only on an exact hit, `relation_store().items` names items only on an exact or folded one. A fake
`wdstore serve` answers as the real one does (each hit with its tier and the label it matched)."""
from cubby_serve.board import store_client as SC

HITS = {
    "Jon Kolb": [{"how": "exact", "id": "Q1", "key": "jon kolb"}],
    "Q. Jon Kolb": [{"how": "typo2", "id": "Q1", "key": "jon kolb"}],
    "Jon Kolb II": [{"how": "typo2", "id": "Q1", "key": "jon kolb"}],
    "J Cole": [{"how": "folded", "id": "Q2", "key": "j. cole"}],
}


class FakeClient:
    def __init__(self, exe, store):
        pass

    def ask(self, req):
        return {"hits": HITS.get(req.get("text"), [])} if req.get("op") == "name" else {"statements": []}


def _on(monkeypatch, tmp_path):
    exe = tmp_path / "wdstore.exe"
    exe.write_bytes(b"")
    monkeypatch.setattr(SC, "value", lambda k: {"CUBBY_WD_STORE": str(tmp_path), "CUBBY_WDSTORE_EXE": str(exe)}[k])
    monkeypatch.setattr(SC, "StoreClient", FakeClient)


def test_a_typo_hit_is_no_label(monkeypatch, tmp_path):
    _on(monkeypatch, tmp_path)
    labels = SC.labels_fn()
    assert labels("Jon Kolb") and not labels("Q. Jon Kolb") and not labels("Jon Kolb II")


def test_a_typo_hit_names_no_item(monkeypatch, tmp_path):
    _on(monkeypatch, tmp_path)
    st = SC.relation_store()
    assert st.items("Jon Kolb") == {"Q1"} and st.items("J Cole") == {"Q2"}
    assert st.items("Q. Jon Kolb") == set() and st.items("Jon Kolb II") == set()
