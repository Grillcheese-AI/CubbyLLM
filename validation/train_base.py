"""train_base — the 450M CubbyLLM base: one Colab A100, about 20 hours.

Route A, phase 1 of ``docs/research/2026-09-23-training-acceleration.md``:
a d1024/L32 hybrid (MinGRU, window-512 attention every 3rd layer) trained on
~3B tokens, later width-cloned to the d2048/L32 2B shape on an H100. Four
heads of 256, so doubling the width gives the 2B's eight heads of 256.

What differs from ``train_colab.py``, and why:

* **AdamW + WSD.** Decoupled weight decay 0.1 on matrices; linear warmup,
  flat peak, then a 1-sqrt decay to zero over the last 20%. Any stable-phase
  checkpoint can be cooled down on its own (``CB_DECAY_START``), so a run that
  loses its session still ends as a finished model.
* **~131k tokens per optimizer step** by gradient accumulation.
* **torch.compile of the whole loss** (FlexAttention needs it on CUDA).
* **Vocabulary padded to a multiple of 128.** The head is ~30% of this
  model's FLOPs; padded ids never occur in data and are masked in samples.
* **Size-proportional mix x quality multipliers.** The pinned
  ``corpus_sources.json`` weights are per *source* (all 1.0), so taken
  literally they draw as many windows from the 0.9M-token ``pretrain_ext`` as
  from the 6.4B-token ``unified`` (~300 epochs of one, 0.05 of the other).
  ``CB_MIX=pinned`` reproduces that anyway. The decay phase reweights toward
  the best sources (``DECAY``).
* **Held-out tail of every shard = validation**, scored per source.
* **Deterministic sampling** from (seed, step, micro-batch): a resumed run
  draws exactly the windows the uninterrupted run would have.
* **Checkpoints**: two alternating slots on Drive plus, unless
  ``CB_STABLE_END=0``, the stable-phase end (to re-run the decay), written
  from a local copy in a background thread. About 7 GB each with the
  optimizer state; the final export is weights only (~2.3 GB).
* **Causal context.** Needs the 2026-09-23 ``infer_context`` (per-position
  running mean) and per-row ``BasisHyperGenerator.apply``; training and
  decode see the same context.
* No hardener term: ``SnapshotHardener`` holds no snapshots in a from-scratch
  run, so its penalty is zero (as it is in train_colab).

Modes (``CB_MODE``): ``train`` (default), ``bench`` (micro-batch throughput on
random tokens, no corpus), ``lrprobe`` (short equal-data runs at several LRs).
Every knob is an env var, echoed at start.
"""
from __future__ import annotations

import gc
import glob
import json
import math
import os
import re
import queue
import shutil
import sys
import threading
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np  # noqa: E402
import torch  # noqa: E402
import torch.nn.functional as F  # noqa: E402

from cubbyllm.core.config import CubbyConfig  # noqa: E402
from cubbyllm.core.context import FrozenSlotRouter  # noqa: E402
from cubbyllm.core.decoding import DecodeConfig, generate  # noqa: E402
from cubbyllm.core.device import move_model  # noqa: E402
from cubbyllm.core.generation import BasisHyperGenerator, SnapshotHardener  # noqa: E402
from cubbyllm.model.assembly import CubbyModel  # noqa: E402
from cubbyllm.model.build import build_model as _build_model, spatial_link  # noqa: E402,F401 -- the
#   model from a meta lives in the package: the loci reader builds it too (order 0031)
from cubbyllm.model.backbone import HybridBackbone  # noqa: E402
from cubbyllm.model.binding import BindingHead  # noqa: E402
from cubbyllm.model.memory import MemoryLayer  # noqa: E402
from cubbyllm.model.vocab import HybridEmbedding, TopKRetrievalHead  # noqa: E402


def _env(k, d, cast=int):
    v = os.environ.get(k)
    return d if v in (None, "") else cast(v)


MODE = _env("CB_MODE", "train", str)
# ── shape ──────────────────────────────────────────────────────────────────
D = _env("CB_D", 1024)
L = _env("CB_L", 32)
HEADS = _env("CB_HEADS", 4)                 # 1024/4 = 256 per head, as the 2B's 2048/8
WINDOW = _env("CB_WINDOW", 512)
ATTN_EVERY = _env("CB_ATTN_EVERY", 3)
CTX = _env("CB_CTX", 32)
N_SLOTS = _env("CB_SLOTS", 8)
GEN_BASIS = _env("CB_GEN_BASIS", 16)
GEN_RANK = _env("CB_GEN_RANK", 8)
VOCAB_PAD = _env("CB_VOCAB_PAD", 128)
# the episodic memory (H-D5, cubbyllm/model/recall): a top-K read over the BEYOND-window past on every
# CB_MEM_EVERY-th layer. 0 = none (every base so far). It only has something to read when CB_S > window.
MEM_EVERY = _env("CB_MEM_EVERY", 0)
MEM_TOPK = _env("CB_MEM_TOPK", 8)
MEM_KEY = _env("CB_MEM_KEY", 64)
# the spatial link (cubbyllm/model/spatial): places bound into the input, a gated read of a scene
# vector from the trunk. 0 = none (every base so far); on, text is bit-identical until places are given.
SPATIAL = _env("CB_SPATIAL", 0)
SPATIAL_SCALE = _env("CB_SPATIAL_SCALE", 2.0, float)
SPATIAL_QUERY = os.environ.get("CB_SPATIAL_QUERY", "learned")   # "placed": a placed token asks about its own place (H-K10)
SPATIAL_BIND = os.environ.get("CB_SPATIAL_BIND", "placed")      # "writes": with roles, only writing tokens bound at the input
ROUTE_LOSS = _env("CB_ROUTE_LOSS", 0.0, float)      # the learned query taught its address at placed tokens (H-K10: 0.00 -> 0.82)
SPATIAL_GATE = _env("CB_SPATIAL_GATE", 0.0, float)  # the gate bias of a link ADDED by CB_INIT_FROM (o = 0 keeps step 0 exact)
# the link's copy path (model/spatial_copy.py, order 0001): the read cleaned up against the ids the document wrote ("ring")
# or the vocabulary ("table") and mixed into the output at asking tokens. "" = none (every run so far: the meta unchanged).
SPATIAL_COPY = _env("CB_SPATIAL_COPY", "", str)
SPATIAL_COPY_TAU = _env("CB_SPATIAL_COPY_TAU", 3.0, float)   # its starting log temperature (run 3's A0 writer gap 0.096 -> 3.04)
SPATIAL_COPY_BETA = _env("CB_SPATIAL_COPY_BETA", "", str)  # the read-aware gate's starting match threshold (cosine); "" = h alone
# held-out loci-token questions scored at every eval (exp_hypertoken_recall's teacher-forced exact), and the copy's lam there
PROBE_SHARDS = _env("CB_PROBE_SHARDS", "", str)
PROBE_DOCS = _env("CB_PROBE_DOCS", 64)
# ── batch / optimizer / schedule ───────────────────────────────────────────
SEQ = _env("CB_S", 1024)
MICRO = _env("CB_MICRO", 16)                 # sequences per forward/backward
# recompute each layer's activations in the backward instead of keeping them (HybridBackbone.grad_checkpoint):
# ~1/3 more compute a step, a fraction of the activation memory. Without it a 64-layer d1024 arm at S=2048 held
# micro 2 on a 96 GB RTX 6000 (2026-10-18: 64 layers of saved activations plus the 128k-vocab logits in float32
# are what fill the card, not the weights -- 22 GB with Adam). Off by default: every base so far.
GRAD_CKPT = bool(_env("CB_GRAD_CKPT", 0))
TOK_PER_STEP = _env("CB_TOKENS_PER_STEP", 131072)
LR = _env("CB_LR", 6e-4, float)              # peak; CB_MODE=lrprobe to choose it
# order 0005: "copy" trains only the link's copy path (model/spatial_copy.py) on a frozen trunk -- only its tensors
# require grad and enter the optimizer, at their own peak CB_COPY_LR (the same schedule shape); the trunk runs forward
# only (no graph, no update) and the checkpoint still saves every tensor. "" = every parameter trains (every run so far).
TRAIN_ONLY = _env("CB_TRAIN_ONLY", "", str)
COPY_LR = _env("CB_COPY_LR", 3e-3, float)
LINK_LR = _env("CB_LINK_LR", 1e-3, float)       # CB_TRAIN_ONLY=link,copy: the link's peak (order 0052 B)
BETA2 = _env("CB_BETA2", 0.95, float)
WD = _env("CB_WD", 0.1, float)
CLIP = _env("CB_CLIP", 1.0, float)
WARMUP = _env("CB_WARMUP", 300)              # optimizer steps (~39M tokens)
DECAY_FRAC = _env("CB_DECAY_FRAC", 0.2, float)
STEPS_ENV = _env("CB_STEPS", 0)              # 0 = size the run to CB_HOURS after measuring
DECAY_START_ENV = _env("CB_DECAY_START", 0)  # >0: start the decay here (cooldown branch)
HOURS = _env("CB_HOURS", 20.0, float)        # training budget, from script start
WALL_H = _env("CB_WALL_H", 22.5, float)      # hard stop (save + exit) before Colab's 24 h
OVERHEAD = _env("CB_OVERHEAD", 0.05, float)  # eval/gen/ckpt share of wall time
SEED = _env("CB_SEED", 0)
COMPILE = bool(_env("CB_COMPILE", 1))
# ── data ───────────────────────────────────────────────────────────────────
CORPUS = _env("CB_CORPUS", "", str)          # dir of <source>.u32 shards (local SSD)
SOURCES = _env("CB_SOURCES", "", str)        # corpus_sources.json (names + pinned weights)
MIX = _env("CB_MIX", "base", str)            # base | pinned
MIX_JSON = _env("CB_MIX_JSON", "", str)      # {"name": mult} overrides for the stable phase
DECAY_JSON = _env("CB_DECAY_JSON", "", str)  # {"name": mult} overrides for the decay phase
SHARE_JSON = _env("CB_SHARE_JSON", "", str)  # {"name": share} fixed shares of the draw, read apart (validation/mix_shares.py)
EVAL_START = _env("CB_EVAL_START", 0)         # 1: evaluate once before the first step of a fresh run (order 0109)
VAL_TOKENS = _env("CB_VAL_TOKENS", 2_000_000)  # held-out tail per shard (<= 5% of it)
TOKENIZER = _env("CUBBY_SPM", "", str)
# ── cadence / io ───────────────────────────────────────────────────────────
LOG_EVERY = _env("CB_LOG", 10)
EVAL_EVERY = _env("CB_EVAL", 250)
EVAL_WINDOWS = _env("CB_EVAL_WINDOWS", 8)    # windows per source per eval
GEN_EVERY = _env("CB_GEN", 500)
GEN_TOKENS = _env("CB_GEN_TOKENS", 48)
# order 0182 (CB_GEN_SET=<probes_0182.json>, off by default): the dashboard's probes instead of PROMPTS, the small set
# every CB_GEN steps and the full set at each checkpoint, logged in the metrics (gen_probe_0182); off: as before
GEN_SET = _env("CB_GEN_SET", "", str)
CKPT_MIN = _env("CB_CKPT_MIN", 45.0, float)
LOCAL_DIR = _env("CB_LOCAL_DIR", "/content/ckpt_base", str)
DRIVE_DIR = _env("CB_DRIVE_DIR", "", str)    # where checkpoints + metrics persist
NAME = _env("CB_NAME", "base450m", str)
CARD_LOCK = _env("CB_CARD_LOCK", 1)          # 0144 (Cowork, 2026-12-24): the run takes the card lock; 0 = a machine
                                            #   of its own (Colab, a rented box)
RESUME_FROM = _env("CB_RESUME_FROM", "", str)  # a specific checkpoint (else the newest slot)
# Weights only, for a run that starts from another model's weights (a grown base,
# validation/grow_base.py): step 0, a fresh optimizer and schedule. Used only
# when there is nothing to resume, so a restarted run continues from its own
# slots rather than starting over.
INIT_FROM = _env("CB_INIT_FROM", "", str)
FFN_MULT = _env("CB_FFN_MULT", 2)            # SwiGLU width / D; 2 = every base so far
# order 0108 (H-D6): "mixer" / "both" put highway gates in place of the MinGRU layers' norms (backbone/highway.py, with
# SwiGLU's trim on those layers); "off" = every base so far, and the meta is unchanged.
HIGHWAY = _env("CB_HIGHWAY", "off", str)
# order 0108 (H-D7), on the MinGRU mixer (gated, or with CB_HIGHWAY=off inside today's norms: arm 3): a causal depthwise conv of width CB_CONV (0 | 4) on the value path, and an
# output gate CB_OUT_GATE (off | silu): m = h * SiLU(W_s x). Absent from the meta at their defaults.
CONV = _env("CB_CONV", 0)
OUT_GATE = _env("CB_OUT_GATE", "off", str)
# order 0144 (base-v2, 0143's pieces): CB_KV_HEADS key-value heads shared by the query heads (0 = one each, every base so
# far), every CB_ANCHOR_EVERY-th attention layer at a CB_ANCHOR_WINDOW-token window (0 = none), CB_TIE_EMBED=1 the head
# tied to the embedding. Absent from the meta at their defaults.
KV_HEADS = _env("CB_KV_HEADS", 0)
ANCHOR_EVERY = _env("CB_ANCHOR_EVERY", 0)
ANCHOR_WINDOW = _env("CB_ANCHOR_WINDOW", 2048)
TIE_EMBED = _env("CB_TIE_EMBED", 0)
# order 0108: a finished run's metrics to print beside this one's at every evaluation (validation/base_compare.py),
# and the stop rule: at the first evaluation at or after CB_STOP_AT, more than CB_STOP_MARGIN above it stops the run.
COMPARE = _env("CB_COMPARE", "", str)
STOP_AT = _env("CB_STOP_AT", 0)
STOP_MARGIN = _env("CB_STOP_MARGIN", 0.05, float)
# order 0108's short arms: CB_HALT_AT=N evaluates at step N, saves a slot, writes <name>_halted.json (the step's
# held-out mix and sources, copy, the [ref] values, the median logged gradient norm from CB_HALT_GN_FROM) and exits.
# The schedule still comes from CB_STEPS. A rerun that finds the file does nothing. 0 (the default): never.
HALT_AT = _env("CB_HALT_AT", 0)
HALT_GN_FROM = _env("CB_HALT_GN_FROM", 300)
# order 0144's trunk (Cowork 2026-12-31 11:46): CB_COPY_GATE, a JSON object {"bar", "by_step", "every", "rise_evals"},
# read at each evaluation by validation/copy_gate.py; a gate that fails breaks the run at that evaluation (its slot is
# saved there) and says why in <name>_gate.json; a passed gate is not read again; a stopped one does not resume.
# Empty (the default): never.
COPY_GATE = _env("CB_COPY_GATE", "", str)
STABLE_END = bool(_env("CB_STABLE_END", 1))  # also keep the pre-decay state (+7 GB on Drive)
# ── bench / probe ──────────────────────────────────────────────────────────
BENCH_MICRO = _env("CB_BENCH_MICRO", "8,16,24,32", str)
PROBE_LRS = _env("CB_PROBE_LRS", "3e-4,6e-4,1.2e-3", str)
PROBE_STEPS = _env("CB_PROBE_STEPS", 150)
PROBE_WARMUP = _env("CB_PROBE_WARMUP", 30)

# Stable-phase multipliers on the size-proportional base. Knowledge lives in
# the external store, so encyclopedic/legal/fact shards are down-weighted and
# the educational, book, QA and code shards (fluency, format, programs) up.
QUALITY = {"fineweb_edu": 2.0, "books": 1.5, "wikibooks": 1.5, "kbtxt": 1.5,
           "nemotron_qa": 1.0, "nemotron_code": 1.0, "unified": 1.0,
           "wikipedia": 1.0, "arxiv": 1.0, "pretrain_ext": 1.0,
           "wiki_full": 0.75, "verified_facts": 0.5, "nemotron_legal": 0.5}
# Decay phase (last CB_DECAY_FRAC of steps): the best data last.
DECAY = {"fineweb_edu": 3.0, "books": 2.0, "wikibooks": 2.0, "kbtxt": 2.0,
         "nemotron_qa": 2.0, "nemotron_code": 2.0, "unified": 1.0,
         "wikipedia": 1.0, "arxiv": 1.0, "pretrain_ext": 1.0,
         "wiki_full": 0.5, "verified_facts": 0.25, "nemotron_legal": 0.25}

PROMPTS = [
    "The history of Quebec City begins",
    "La ville de Lévis est située sur la rive sud",
    "Question: Why does ice float on water?\nAnswer:",
    "def is_prime(n):\n",
]

PEAK_TFLOPS = {"A100": 312, "H100": 989, "H200": 989, "B200": 2250, "L40S": 362, "L4": 121,
               "A10": 125, "T4": 65, "RTX PRO 6000": 503, "4090": 165}


# ─────────────────────────────────────────────────────────────────────────────
# data
# ─────────────────────────────────────────────────────────────────────────────
WRITE, ASK, START = 1, 2, 4                     # a token's role flags (``Tokens.flags``)


class Tokens:
    """A micro-batch's input when a shard carries places: the ids (B, S), each token's place
    (B, S, 3) int64, ``NO_PLACE`` where it has none (``make_spatial_shard.py``'s ``.pos.i16``),
    and optionally its role flags (B, S) uint8 -- ``WRITE`` (a thing at a place: into the
    scene), ``ASK`` (a question about a place: reads there), ``START`` (a document begins:
    the scene restarts). Without flags a placed token both writes and asks (the first
    shards). Moves like a tensor; ``forward_batch`` unpacks it for ``model.forward``."""

    __slots__ = ("ids", "pos", "flags")

    def __init__(self, ids, pos, flags=None):
        self.ids, self.pos, self.flags = ids, pos, flags

    def to(self, *a, **k):
        return Tokens(self.ids.to(*a, **k), self.pos.to(*a, **k),
                      None if self.flags is None else self.flags.to(*a, **k))

    def pin_memory(self):
        return Tokens(self.ids.pin_memory(), self.pos.pin_memory(),
                      None if self.flags is None else self.flags.pin_memory())

    @property
    def shape(self):
        return self.ids.shape


def _shares():
    here = os.path.dirname(os.path.abspath(__file__))
    if here not in sys.path:
        sys.path.insert(0, here)
    import mix_shares
    return mix_shares


def _qfhrr():
    """Order 0146's hook (``qfhrr_train_0146``): with ``CB_QFHRR_HEAD`` off only its ``on()`` is called."""
    _shares()
    import qfhrr_train_0146
    return qfhrr_train_0146


def _q_extra(corpus) -> dict:
    """A checkpoint's part from order 0146's hook (the run's count of each item); empty with the head off."""
    return _qfhrr().extra() if getattr(corpus, "qfhrr", None) is not None else {}


class Corpus:
    """Memmapped ``<source>.u32`` shards; the tail of each is validation. A shard with a
    ``<source>.pos.i16`` beside it carries a place per token (the spatial shard); windows
    into a shard named in ``_align.json`` start on a multiple of its alignment, so a
    document built to that length is never cut."""

    def __init__(self, cache_dir: str, seq: int, val_tokens: int, seed: int):
        self.seq, self.seed = int(seq), int(seed)
        self.arrays, self.train_len, self.val_start = {}, {}, {}
        self.places, self.align, self.roles = {}, {}, {}
        ap = os.path.join(cache_dir, "_align.json")
        aligns = json.load(open(ap, encoding="utf-8")) if os.path.exists(ap) else {}
        # a subset built by make_base_cache.py keeps each shard's ORIGINAL
        # held-out tail and records its length here
        hp = os.path.join(cache_dir, "_holdout.json")
        holds = json.load(open(hp, encoding="utf-8")) if os.path.exists(hp) else {}
        sp = os.path.join(cache_dir, "_sizes.json")                 # original sizes
        self.orig = json.load(open(sp, encoding="utf-8")) if os.path.exists(sp) else {}
        for p in sorted(glob.glob(os.path.join(cache_dir, "*.u32"))):
            name = os.path.splitext(os.path.basename(p))[0]
            if re.search(r" \(\d+\)$", name):        # "facts_text (1)": a sync tool's conflict copy -- it would be
                print(f"  skip shard {name}: a duplicate copy")   # drawn twice, its held-out tail as training
                continue
            arr = np.memmap(p, dtype=np.uint32, mode="r")
            n = len(arr)
            hold = int(holds[name]) if name in holds else min(int(val_tokens), int(0.05 * n))
            if n - hold < 4 * (seq + 1) or hold < seq + 1:
                print(f"  skip shard {name}: {n:,} tokens is too small")
                continue
            self.arrays[name] = arr
            self.train_len[name] = n - hold
            self.val_start[name] = n - hold
            side = os.path.join(cache_dir, f"{name}.pos.i16")
            if os.path.exists(side):
                self.places[name] = np.memmap(side, dtype=np.int16, mode="r").reshape(-1, 3)
                rp = os.path.join(cache_dir, f"{name}.role.u8")     # WRITE / ASK per token (absent: both)
                if os.path.exists(rp):
                    self.roles[name] = np.memmap(rp, dtype=np.uint8, mode="r")
                assert len(self.places[name]) == n, f"{name}: {n:,} tokens but {len(self.places[name]):,} places"
            if name in aligns:
                self.align[name] = int(aligns[name])
        if not self.arrays:
            raise SystemExit(f"no usable .u32 shards in {cache_dir}")
        self.names = list(self.arrays)
        pinned = {}
        if SOURCES and os.path.exists(SOURCES):
            pinned = {s["name"]: float(s.get("weight", 1.0))
                      for s in json.load(open(SOURCES, encoding="utf-8"))["sources"]}
        stable, decay = dict(QUALITY), dict(DECAY)
        if MIX_JSON:
            stable.update(json.loads(MIX_JSON))
        if DECAY_JSON:
            decay.update(json.loads(DECAY_JSON))
        if MIX == "pinned":
            base = {n: pinned.get(n, 1.0) for n in self.names}
            self.probs = {"stable": self._norm(base), "decay": self._norm(base)}
        else:
            size = {n: float(self.orig.get(n, self.train_len[n])) for n in self.names}
            self.probs = {
                "stable": self._norm({n: size[n] * stable.get(n, 1.0) for n in self.names}),
                "decay": self._norm({n: size[n] * decay.get(n, 1.0) for n in self.names}),
            }
        self.shares = _shares().parse(SHARE_JSON)               # order 0109; empty: the probs as before
        self.probs = {k: _shares().apply(v, self.names, self.shares) for k, v in self.probs.items()}

    def _norm(self, w: dict) -> np.ndarray:
        v = np.array([max(float(w[n]), 0.0) for n in self.names], dtype=np.float64)
        return v / v.sum()

    def _window(self, name: str, i: int):
        """The window at ``i`` (aligned for an aligned shard): ids and, when the shard has
        them, ``(places, flags)`` -- the flags carry the roles (both when the shard has no role
        file) and ``START`` at every document boundary of an aligned shard."""
        a = self.align.get(name)
        if a:
            i = (i // a) * a
        n = self.seq + 1
        ids = np.asarray(self.arrays[name][i:i + n], dtype=np.int64)
        pos = self.places.get(name)
        if pos is None:
            return ids, None
        from cubbyllm.model.spatial import NO_PLACE
        p = np.asarray(pos[i:i + n], dtype=np.int64)
        role = self.roles.get(name)
        f = (np.array(role[i:i + n], dtype=np.uint8) if role is not None          # a copy: the memmap is read-only
             else np.where(p[:, 0] != NO_PLACE, WRITE | ASK, 0).astype(np.uint8))
        if a:
            f[(-(i % a)) % a::a] |= START                   # the windows start on a document: every a-th token
        return ids, (p, f)

    def _pack(self, ids: np.ndarray, pos: list):
        """``(x, y)`` from windows; ``x`` is a ``Tokens`` when any window carries places."""
        t = torch.from_numpy(ids)
        if not self.places:
            return t[:, :-1], t[:, 1:]
        from cubbyllm.model.spatial import NO_PLACE
        p = np.full((ids.shape[0], ids.shape[1], 3), NO_PLACE, dtype=np.int64)
        f = np.zeros(ids.shape, dtype=np.uint8)
        for j, w in enumerate(pos):
            if w is not None:
                p[j], f[j] = w
        return Tokens(t[:, :-1], torch.from_numpy(p)[:, :-1], torch.from_numpy(f)[:, :-1]), t[:, 1:]

    def batch(self, step: int, micro: int, b: int, phase: str):
        rng = np.random.default_rng([self.seed, int(step), int(micro)])
        picks = rng.choice(len(self.names), size=b, p=self.probs[phase])
        ids = np.empty((b, self.seq + 1), dtype=np.int64)
        pos, wins = [], []
        for j, k in enumerate(picks):
            name = self.names[k]
            i = int(rng.integers(0, self.train_len[name] - self.seq - 1))
            ids[j], w = self._window(name, i)
            pos.append(w)
            wins.append((j, name, (i // self.align[name]) * self.align[name] if name in self.align else i))
        xy = self._pack(ids, pos)                   # order 0146: the head's marks only with CB_QFHRR_HEAD on
        return xy if getattr(self, "qfhrr", None) is None else _qfhrr().mark(self.qfhrr, xy, wins, self.seq)

    def val_batch(self, name: str, n: int):
        """``n`` fixed, evenly spaced windows from ``name``'s held-out tail."""
        arr, s0 = self.arrays[name], self.val_start[name]
        span = len(arr) - s0 - self.seq - 1
        starts = [s0 + (span * i) // max(n - 1, 1) for i in range(n)] if span > 0 else [s0] * n
        wins = [self._window(name, s) for s in starts]
        return self._pack(np.stack([w[0] for w in wins]), [w[1] for w in wins])

    def report(self, stable_tokens: float, decay_tokens: float) -> str:
        rows = ["  source            tokens(train)  stable%  decay%  epochs this run"]
        for i, n in enumerate(self.names):
            drawn = stable_tokens * self.probs["stable"][i] + decay_tokens * self.probs["decay"][i]
            ep = drawn / self.train_len[n]
            flag = "  <-- repeats" if ep > 4 else ""
            rows.append(f"  {n:16s} {self.train_len[n]:>14,}  {100*self.probs['stable'][i]:6.2f}"
                        f"  {100*self.probs['decay'][i]:6.2f}  {ep:8.2f}{flag}")
        return "\n".join(rows)


class Prefetch:
    """Builds micro-batches ahead on a thread; the phase comes from ``sched``
    at build time, so a schedule change reaches the queue within its depth."""

    def __init__(self, corpus, sched, start_step, accum, micro, dev, depth=8):
        self.q = queue.Queue(maxsize=depth)
        self.stop = False
        pin = dev.type == "cuda"

        def run():
            try:
                produce()
            except BaseException as e:            # surface it in get(), don't hang
                self.q.put(e)

        def produce():
            step = start_step
            while not self.stop:
                step += 1
                phase = "decay" if step > sched["decay_start"] else "stable"
                for m in range(accum):
                    x, y = corpus.batch(step, m, micro, phase)
                    if pin:
                        x, y = x.pin_memory(), y.pin_memory()
                    while not self.stop:
                        try:
                            self.q.put((step, m, x, y), timeout=0.5)
                            break
                        except queue.Full:
                            continue
        self.t = threading.Thread(target=run, daemon=True)
        self.t.start()

    def get(self):
        item = self.q.get()
        if isinstance(item, BaseException):
            raise item
        return item

    def close(self):
        self.stop = True


# ─────────────────────────────────────────────────────────────────────────────
# model
# ─────────────────────────────────────────────────────────────────────────────
def arch_meta(vocab_real: int, vocab: int) -> dict:
    meta = {"kind": "cubby_base", "D": D, "L": L, "heads": HEADS, "window": WINDOW,
            "attn_every": ATTN_EVERY, "ctx": CTX, "slots": N_SLOTS,
            "gen_basis": GEN_BASIS, "gen_rank": GEN_RANK, "vocab": vocab,
            "vocab_real": vocab_real, "mem_every": MEM_EVERY, "tied": False,
            "causal_ctx": True}
    if FFN_MULT != 2:                 # absent at 2, so every earlier checkpoint's meta still matches
        meta["ffn_mult"] = FFN_MULT
    if HIGHWAY != "off":              # absent off, for the same reason
        meta["highway"] = HIGHWAY
    if CONV:
        meta["conv"] = CONV
    if OUT_GATE != "off":
        meta["out_gate"] = OUT_GATE
    if KV_HEADS:
        meta["kv_heads"] = KV_HEADS
    if ANCHOR_EVERY:
        meta["anchor_every"], meta["anchor_window"] = ANCHOR_EVERY, ANCHOR_WINDOW
    if TIE_EMBED:
        meta["tie_embed"] = True
    if MEM_EVERY:                     # absent at 0, for the same reason
        meta["mem_topk"], meta["mem_key"] = MEM_TOPK, MEM_KEY
    if SPATIAL:                       # absent at 0, for the same reason
        meta["spatial"] = {"scale": SPATIAL_SCALE, "seed": 0, "at": L // 2}
        if SPATIAL_QUERY != "learned":  # absent at the default, so earlier spatial metas still match
            meta["spatial"]["query"] = SPATIAL_QUERY
        if SPATIAL_BIND != "placed":
            meta["spatial"]["bind"] = SPATIAL_BIND
        if SPATIAL_COPY:              # absent without it, so every earlier spatial meta still matches
            meta["spatial"].update(copy=SPATIAL_COPY, copy_tau=SPATIAL_COPY_TAU)
            if SPATIAL_COPY_BETA:
                meta["spatial"]["copy_beta"] = float(SPATIAL_COPY_BETA)
    return meta


def build_model(meta: dict, dev, seed: int = 0) -> CubbyModel:
    """The model a meta describes (cubbyllm/model/build.py), with this run's gradient checkpointing."""
    return _build_model(meta, dev, seed, grad_checkpoint=GRAD_CKPT)


def flops_per_token(model: CubbyModel, meta: dict, seq: int) -> float:
    """Model FLOPs per token, forward + backward (6 per matmul weight, plus
    windowed attention's score and value products)."""
    n_mm = sum(p.numel() for p in model.backbone.parameters() if p.dim() >= 2)
    n_mm += meta["vocab"] * meta["D"]                                   # head
    n_mm += 2 * meta["D"] * meta["gen_basis"] * meta["gen_rank"]        # adapter
    n_attn = sum(1 for i in range(meta["L"]) if i % meta["attn_every"] == 0)
    w_avg = sum(min(t + 1, meta["window"]) for t in range(seq)) / seq
    return 6.0 * n_mm + 12.0 * meta["D"] * w_avg * n_attn


def peak_flops(dev) -> float:
    if os.environ.get("CB_PEAK_TFLOPS"):
        return float(os.environ["CB_PEAK_TFLOPS"]) * 1e12
    if dev.type != "cuda":
        return float("nan")
    name = torch.cuda.get_device_name()
    for k, v in PEAK_TFLOPS.items():
        if k in name:
            return v * 1e12
    return float("nan")


def make_opt(model: CubbyModel, lr: float, dev):
    decay, no_decay = [], []
    for p in model.parameters():                    # the ones that require grad: with CB_TRAIN_ONLY, the part's
        (decay if p.dim() >= 2 else no_decay).append(p)
    groups = [{"params": decay, "weight_decay": WD},
              {"params": no_decay, "weight_decay": 0.0}]
    kw = dict(lr=lr, betas=(0.9, BETA2), eps=1e-8)
    if dev.type == "cuda":
        kw["fused"] = True
    return torch.optim.AdamW(groups, **kw)


def train_only(model: CubbyModel) -> float:
    """``CB_TRAIN_ONLY``: every tensor but the named part's stops requiring grad, so the trunk's forward
    builds no graph and keeps no activations, and ``make_opt`` takes only the part. Returns the peak
    learning rate the run trains at (``CB_LR`` without the flag). ``CubbyModel.parameters()`` yields only
    the tensors that require grad, so the full list is kept first, as the checkpoint's (``params_of``).
    ``copy``: the copy path alone (order 0005, at ``CB_COPY_LR``). ``link,copy``: the whole link -- the read's
    query, gate, output and norm, and the copy path -- on a frozen trunk (order 0052 B, at ``CB_LINK_LR``), so the
    trunk's tensors stay those of the checkpoint it started from."""
    if not TRAIN_ONLY:
        return LR
    cp = model.spatial.copy_path if model.spatial is not None else None
    if TRAIN_ONLY not in ("copy", "link,copy") or cp is None:
        raise SystemExit(f"CB_TRAIN_ONLY={TRAIN_ONLY!r}: 'copy' or 'link,copy', and either needs the link's copy path"
                         " (CB_SPATIAL=1 CB_SPATIAL_COPY=ring)")
    model.full_params = list(model.parameters())
    own = {id(p) for p in (cp if TRAIN_ONLY == "copy" else model.spatial).parameters()}
    for p in model.full_params:
        p.requires_grad_(id(p) in own)
    return COPY_LR if TRAIN_ONLY == "copy" else LINK_LR


def params_of(model: CubbyModel) -> list:
    """The checkpoint's tensor list: every parameter in ``model.parameters()``'s order, those
    ``train_only`` froze included."""
    return getattr(model, "full_params", None) or list(model.parameters())


def forward_batch(model: CubbyModel, x):
    """``model.forward`` over a plain id tensor, or over a ``Tokens`` (ids + places): the
    places bind into the input and the placed tokens make the scene (``model/spatial.py``)."""
    if not isinstance(x, Tokens):
        return model.forward(x)
    from cubbyllm.model.spatial import NO_PLACE
    placed = x.pos[..., 0] != NO_PLACE
    if not bool(placed.any()):
        return model.forward(x.ids)                 # a text batch: the plain path, bit for bit
    positions = torch.where(placed.unsqueeze(-1), x.pos, torch.zeros_like(x.pos)).float()
    if x.flags is None:
        return model.forward(x.ids, positions=positions, placed=placed)
    f = x.flags.long()
    return model.forward(x.ids, positions=positions, placed=placed, writes=placed & ((f & WRITE) != 0),
                         asks=placed & ((f & ASK) != 0), starts=(f & START) != 0)


def make_fns(model: CubbyModel, vocab: int, dev):
    amp = dev.type == "cuda"
    route_w, taps = (ROUTE_LOSS if model.spatial is not None else 0.0), []
    if route_w:
        if GRAD_CKPT:
            raise SystemExit("CB_ROUTE_LOSS taps the query in the forward: needs CB_GRAD_CKPT=0")
        model.spatial.q.register_forward_hook(                         # training forwards only: eval and samples
            lambda _m, _i, out: taps.append(out) if torch.is_grad_enabled() else None)   # must not pile up activations

    from cubbyllm.model.vocab import fused_ce
    fused = fused_ce.on() and model.spatial is None and getattr(model.head, "learnable", False)
    temp = float(getattr(model.head, "temperature", 1.0))   # a tied head's 1/sqrt(d) (0143): h is scaled by it instead
    if fused_ce.on():
        print("  loss: " + ("chunked cross-entropy, the logits never stored (CB_FUSED_CE=1)" if fused else
                            "CB_FUSED_CE=1 asked, but the model has a link or a fixed head: the full loss"), flush=True)
    qon = getattr(model, "qfhrr", None) is not None     # order 0146: attached only with CB_QFHRR_HEAD on
    if qon and not fused:
        raise SystemExit("CB_QFHRR_HEAD reads the hidden state on the fused path: set CB_FUSED_CE=1")

    def loss_fn(x, y):
        taps.clear()
        y, marks = (y.y, y) if qon and isinstance(y, _qfhrr().Marked) else (y, None)
        if fused:                                    # CB_FUSED_CE=1 (order 0050 2a): the same loss, the logits never
            ids = x.ids if isinstance(x, Tokens) else x                      # stored (no link: the head is plain h W^T)
            with torch.autocast("cuda", dtype=torch.bfloat16, enabled=amp):
                h = hq = model.features(ids)
            if temp != 1.0:                          # (h t) W^T = (h W^T) t: the head's own logits
                h = h * temp
            ce = fused_ce.chunked_cross_entropy(h, model.head._codes(), y,      # the matmuls in bf16, as
                                                dtype=torch.bfloat16 if amp else None)  # the full head runs
            return ce if marks is None else _qfhrr().combine(model, ce, hq, marks)
        with torch.autocast("cuda", dtype=torch.bfloat16, enabled=amp):
            logits = forward_batch(model, x)
        loss = F.cross_entropy(logits.float().reshape(-1, vocab), y.reshape(-1))
        if route_w and isinstance(x, Tokens) and taps:                 # the route loss (H-K10): at a placed token
            from cubbyllm.model.spatial import NO_PLACE                   # the learned query must land on S(p)
            placed = x.pos[..., 0] != NO_PLACE
            if bool(placed.any()):
                s = model.spatial.encode(torch.where(placed.unsqueeze(-1), x.pos, torch.zeros_like(x.pos)).float())
                q = model.spatial.unitary(taps[0].float()[placed])
                loss = loss + route_w * (1.0 - F.cosine_similarity(q, s[placed], dim=-1).mean())
        return loss

    def tok_loss_fn(x, y):
        if fused:                                    # CB_FUSED_CE=1: the validation through the same fused loss (0144
            ids = x.ids if isinstance(x, Tokens) else x      # guard 2a; unfused it held 18 GiB of logits on the pilot)
            with torch.no_grad(), torch.autocast("cuda", dtype=torch.bfloat16, enabled=amp):
                h = model.features(ids)
            return fused_ce.token_losses(h * temp if temp != 1.0 else h, model.head._codes(), y,
                                         dtype=torch.bfloat16 if amp else None)
        with torch.no_grad(), torch.autocast("cuda", dtype=torch.bfloat16, enabled=amp):
            logits = forward_batch(model, x)
            return F.cross_entropy(logits.float().reshape(-1, vocab), y.reshape(-1),
                                   reduction="none").reshape(y.shape)

    if COMPILE and dev.type == "cuda" and not qon:   # 0146's marks change in count batch by batch: not compiled
        return torch.compile(loss_fn), torch.compile(tok_loss_fn)
    return loss_fn, tok_loss_fn


def lr_at(step: int, sched: dict, peak: float) -> float:
    w, t, ds = sched["warmup"], sched["steps"], sched["decay_start"]
    if w and step <= w:
        return peak * step / w
    if step <= ds:
        return peak
    frac = min(1.0, (step - ds) / max(t - ds, 1))
    return peak * max(0.0, 1.0 - math.sqrt(frac))                     # 1-sqrt to zero


# ─────────────────────────────────────────────────────────────────────────────
# checkpoints
# ─────────────────────────────────────────────────────────────────────────────
def _write_json(path, obj):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f)


class Checkpoints:
    """Local write, then a background copy to one of two alternating Drive
    slots. A slot's sidecar json is invalidated before its file is
    overwritten and rewritten after the copy completes, so a kill mid-copy
    leaves the other slot as the newest valid checkpoint."""

    def __init__(self, local_dir: str, drive_dir: str, name: str):
        self.local_dir, self.drive_dir, self.name = local_dir, drive_dir, name
        os.makedirs(local_dir, exist_ok=True)
        if drive_dir:
            os.makedirs(drive_dir, exist_ok=True)
        self._copy: "threading.Thread | None" = None

    def _side(self, base):
        return base + ".json"

    def _slots(self):
        return [os.path.join(self.drive_dir, f"{self.name}_slot{s}.pt") for s in "ab"]

    def _read_side(self, path):
        try:
            meta = json.load(open(self._side(path), encoding="utf-8"))
            if meta.get("step", -1) >= 0 and os.path.getsize(path) == meta.get("bytes"):
                return meta
        except (OSError, ValueError):
            pass
        return None

    def wait(self):
        if self._copy is not None:
            self._copy.join()
            self._copy = None

    def save(self, payload: dict, tag: str = "") -> str:
        self.wait()                                     # one copy in flight at a time
        local = os.path.join(self.local_dir, f"{self.name}_{tag or 'latest'}.pt")
        torch.save(payload, local + ".tmp")
        os.replace(local + ".tmp", local)
        side = {"step": int(payload["step"]), "bytes": os.path.getsize(local),
                "time": time.strftime("%F %T")}
        _write_json(self._side(local), side)
        if not self.drive_dir:
            return local
        if tag:
            dst = os.path.join(self.drive_dir, f"{self.name}_{tag}.pt")
        else:                                           # the older (or invalid) slot
            a, b = self._slots()
            sa, sb = self._read_side(a), self._read_side(b)
            dst = a if (sa is None or (sb is not None and sa["step"] <= sb["step"])) else b

        def copy():
            try:
                _write_json(self._side(dst), {"step": -1})
                shutil.copyfile(local, dst)
                _write_json(self._side(dst), side)
                print(f"  [ckpt] step {side['step']} -> {dst}", flush=True)
            except OSError as e:
                print(f"  [ckpt] copy to Drive FAILED ({e}); local copy kept at {local}",
                      flush=True)
        self._copy = threading.Thread(target=copy, daemon=True)
        self._copy.start()
        return local

    def latest(self) -> "str | None":
        cands = [os.path.join(self.local_dir, f"{self.name}_latest.pt")]
        if self.drive_dir:
            cands += self._slots()
        best, best_step = None, -1
        for c in cands:
            meta = self._read_side(c) if os.path.exists(c) else None
            if meta and meta["step"] > best_step:
                best, best_step = c, meta["step"]
        return best


def payload(model, opt, step, meta, sched, extra) -> dict:
    return {"step": int(step), "meta": meta, "sched": dict(sched),
            "params": [p.detach() for p in params_of(model)],
            "router": [p.detach() for p in model.context_source.parameters()],
            "opt": opt.state_dict() if opt is not None else None, **extra}


def restore(path, model, opt, dev, meta, ck=None) -> dict:
    ck = ck if ck is not None else torch.load(path, map_location=dev, weights_only=False)
    params = params_of(model)
    if ck["meta"] != meta or len(ck["params"]) != len(params):
        raise SystemExit(f"checkpoint {path} is a different model:\n  {ck['meta']}\n  vs {meta}")
    with torch.no_grad():
        for p, s in zip(params, ck["params"]):
            p.copy_(s.to(p.device))
        for p, s in zip(model.context_source.parameters(), ck["router"]):
            p.copy_(s.to(p.device))
    if opt is not None and ck.get("opt") is not None:
        opt.load_state_dict(ck["opt"])
    return ck


def init_from(path, model, dev, meta) -> dict:
    """``CB_INIT_FROM``: the weights of ``path`` into this model (a fresh optimizer follows). The
    same model, or the same trunk with a spatial link ADDED -- the checkpoint's meta is this one's
    without ``spatial``: the trunk's tensors load, the link keeps its init (``o`` zero, so on text
    the step-0 function is the checkpoint's exactly) and its gate bias starts at ``CB_SPATIAL_GATE``
    (0: the gate half open, so ``o`` learns at full rate; growth's -4 kept the small trunk's read
    shut, 2026-10-20). The link's tensors come last in ``model.parameters()``."""
    ck = torch.load(path, map_location=dev, weights_only=False)
    if getattr(model, "qfhrr", None) is not None and "qfhrr" not in ck["meta"]:    # order 0146, arm F: the trunk
        return _qfhrr().init_trunk(path, ck, model, meta)                           # loads, the head keeps its init
    added = (model.spatial is not None and "spatial" not in ck["meta"]
             and ck["meta"] == {k: v for k, v in meta.items() if k != "spatial"})
    if not added and model.spatial is not None and model.spatial.copy_path is not None:
        return init_copy(path, model, dev, meta, ck)
    if not added:
        return restore(path, model, None, dev, meta, ck)
    link = {id(p) for p in model.spatial.parameters()}
    trunk = [p for p in params_of(model) if id(p) not in link]
    if len(ck["params"]) != len(trunk) or any(p.shape != s.shape for p, s in zip(trunk, ck["params"])):
        raise SystemExit(f"checkpoint {path}: its trunk is not this model's ({len(ck['params'])} vs {len(trunk)} tensors)")
    with torch.no_grad():
        for p, s in zip(trunk, ck["params"]):
            p.copy_(s.to(p.device))
        for p, s in zip(model.context_source.parameters(), ck["router"]):
            p.copy_(s.to(p.device))
        model.spatial.gate.bias.fill_(SPATIAL_GATE)
    ck["link_added"] = True
    return ck


def init_copy(path, model, dev, meta, ck) -> dict:
    """``CB_INIT_FROM`` a linked checkpoint into the same model with the link's copy path ADDED (the
    checkpoint's spatial meta is this one's without the ``copy*`` keys): every tensor loads but the
    copy's three (they come last), which keep their init -- lam 0.1, tau ``CB_SPATIAL_COPY_TAU``."""
    sp = {k: v for k, v in meta["spatial"].items() if not k.startswith("copy")}
    if ck["meta"] != dict(meta, spatial=sp):
        return restore(path, model, None, dev, meta, ck)
    own = {id(p) for p in model.spatial.copy_path.parameters()}
    rest = [p for p in params_of(model) if id(p) not in own]
    if len(ck["params"]) != len(rest) or any(p.shape != s.shape for p, s in zip(rest, ck["params"])):
        raise SystemExit(f"checkpoint {path}: not this model without its copy path")
    with torch.no_grad():
        for p, s in zip(rest, ck["params"]):
            p.copy_(s.to(p.device))
        for p, s in zip(model.context_source.parameters(), ck["router"]):
            p.copy_(s.to(p.device))
    ck["copy_added"] = True
    return ck


@torch.no_grad()
def fact_probe(model: CubbyModel, dev) -> dict:
    """``CB_PROBE_SHARDS``: each shard's last ``CB_PROBE_DOCS`` held-out documents scored by
    ``recall_split.score`` (``exp_hypertoken_recall``'s first token and exact; the pieces split into
    first / later / end; the copy's lam where the asked address holds a written piece and where it is
    empty), and the copy's mean lam over all its asking tokens (None without a copy path)."""
    had = os.environ.get("CB_NO_FLEX")
    import recall_split as rs                           # it imports exp_hypertoken_recall, whose import defaults CB_NO_FLEX=1,
    if had is None:                                     # which the backbone reads at every forward: the run would leave flex
        os.environ.pop("CB_NO_FLEX", None)              # mid-training
    from tokenizers import Tokenizer
    rs.hr.CORPUS = CORPUS
    tk = fact_probe.__dict__.get("tk") or fact_probe.__dict__.setdefault("tk", Tokenizer.from_file(TOKENIZER))   # loaded once
    out = {n: rs.score(model, tk, *rs.hr.heldout_docs(n, PROBE_DOCS), dev) for n in PROBE_SHARDS.split(",")}
    asks = sum(v.get("asks", 0) for v in out.values())
    out["_lam"] = (sum(v[f"lam_{c}"] * v[f"n_{c}"] for v in out.values() for c in ("present", "empty")
                       if v.get(f"lam_{c}") is not None) / asks) if asks else None
    return out


def load_base(path: str, device="cpu") -> CubbyModel:
    """Rebuild a trained base from a checkpoint or final export, for decode,
    evaluation or width-cloning. Returns a CubbyModel on ``device``."""
    ck = torch.load(path, map_location="cpu", weights_only=False)
    model = build_model(ck["meta"], torch.device(device))
    restore(path, model, None, torch.device(device), ck["meta"])
    return model


# ─────────────────────────────────────────────────────────────────────────────
# evaluation and samples
# ─────────────────────────────────────────────────────────────────────────────
def evaluate(corpus, tok_loss_fn, dev, probs) -> dict:
    out, mix = {}, 0.0
    for i, n in enumerate(corpus.names):
        x, y = corpus.val_batch(n, EVAL_WINDOWS)
        out[n] = float(tok_loss_fn(x.to(dev), y.to(dev)).mean())
        mix += probs[i] * out[n]
    out["_mix"] = mix if not getattr(corpus, "shares", None) else _shares().mix(out, corpus.names, probs, corpus.shares)
    # in-context copy: a random half-sequence, then the same again. Loss on the
    # repeat falls toward 0 once an induction/copy circuit exists.
    g = torch.Generator().manual_seed(1234)
    half = SEQ // 2
    v = vocab_sizes()[2]                             # a tiny vocabulary (the pod runner's smoke, order 0045) draws
    lo, hi = (1000, 30000) if v >= 30000 else (1, v)  #   within it; a real one exactly as before
    a = torch.randint(lo, hi, (EVAL_WINDOWS, half + 1), generator=g)
    seq = torch.cat([a[:, :half], a[:, :half + 1]], dim=1)[:, :SEQ + 1]
    tl = tok_loss_fn(seq[:, :-1].to(dev), seq[:, 1:].to(dev))
    out["_copy"] = float(tl[:, half:].mean())
    return out


def samples(model, dev, encode, decode, vocab_real, step, prompts=None) -> list:
    rows = []
    cfg = DecodeConfig(max_new_tokens=GEN_TOKENS, temperature=0.8, top_k=40,
                       repetition_penalty=1.3, no_repeat_ngram=3, seed=int(step))

    def step_fn(tok, state):
        return model.step(tok.to(dev), state)
    with torch.no_grad():
        for p in (PROMPTS if prompts is None else prompts):
            ids = encode(p)
            out, _ = generate(model, ids, cfg, state=model.init_state(1, dev), step=step_fn)
            rows.append((p, decode([t for t in out if t < vocab_real])))
    return rows


# ─────────────────────────────────────────────────────────────────────────────
# modes
# ─────────────────────────────────────────────────────────────────────────────
def device():
    dev = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    if dev.type == "cuda":
        torch.backends.cuda.matmul.allow_tf32 = True
        torch.backends.cudnn.allow_tf32 = True
        print(f"device: {torch.cuda.get_device_name()} | "
              f"{torch.cuda.get_device_properties(0).total_memory/1e9:.0f} GB | torch {torch.__version__}")
    else:
        print(f"device: cpu | torch {torch.__version__}")
    return dev


def vocab_sizes():
    if TOKENIZER:
        from cubbyllm.training.data import _load_tokenizer
        enc, dec, eos, v = _load_tokenizer(TOKENIZER)
    else:
        enc = dec = None
        v = _env("CB_VOCAB", 127996)
    padded = ((v + VOCAB_PAD - 1) // VOCAB_PAD) * VOCAB_PAD
    return enc, dec, v, padded


def bench(dev):
    _, _, v, vp = vocab_sizes()
    meta = arch_meta(v, vp)
    pk = peak_flops(dev)
    print(f"bench: D{D}/L{L} heads {HEADS} S{SEQ} vocab {v}->{vp} | micro {BENCH_MICRO}")
    rows = []
    for mb in [int(s) for s in BENCH_MICRO.split(",")]:
        model = opt = None
        try:
            model = build_model(meta, dev, SEED)
            opt = make_opt(model, 1e-4, dev)
            loss_fn, _ = make_fns(model, vp, dev)
            fpt = flops_per_token(model, meta, SEQ)
            n_params = sum(p.numel() for p in model.parameters())
            x = torch.randint(0, v, (mb, SEQ), device=dev)
            y = torch.randint(0, v, (mb, SEQ), device=dev)
            if dev.type == "cuda":
                torch.cuda.reset_peak_memory_stats()
            t_c = time.perf_counter()
            for _ in range(3):                                      # compile + warm
                loss_fn(x, y).backward()
            opt.step(); opt.zero_grad(set_to_none=True)
            if dev.type == "cuda":
                torch.cuda.synchronize()
            t_c = time.perf_counter() - t_c
            n = 12
            t0 = time.perf_counter()
            for i in range(n):
                loss_fn(x, y).backward()
                if i % 4 == 3:
                    opt.step(); opt.zero_grad(set_to_none=True)
            if dev.type == "cuda":
                torch.cuda.synchronize()
            dt = (time.perf_counter() - t0) / n
            tps = mb * SEQ / dt
            mem = torch.cuda.max_memory_allocated() / 1e9 if dev.type == "cuda" else float("nan")
            mfu = tps * fpt / pk
            rows.append((mb, tps, mfu, mem))
            print(f"  micro {mb:3d}: {1e3*dt:7.1f} ms/micro  {tps:9,.0f} tok/s  MFU {100*mfu:5.1f}%"
                  f"  peak {mem:5.1f} GB  | {n_params/1e6:.0f}M params, {fpt/1e9:.2f} GFLOP/tok,"
                  f" compile+warm {t_c:.0f}s", flush=True)
        except torch.cuda.OutOfMemoryError:
            print(f"  micro {mb:3d}: out of memory")
        finally:
            del model, opt
            gc.collect()
            if dev.type == "cuda":
                torch.cuda.empty_cache()
            torch._dynamo.reset()
    if rows:
        mb, tps, mfu, mem = max(rows, key=lambda r: r[1])
        tokens = tps * HOURS * 3600 * (1 - OVERHEAD)
        print(f"\nfastest: CB_MICRO={mb} ({tps:,.0f} tok/s, MFU {100*mfu:.1f}%, {mem:.0f} GB)."
              f" {HOURS:.0f} h ~ {tokens/1e9:.2f}B tokens ~ {int(tokens // TOK_PER_STEP):,}"
              f" optimizer steps of {TOK_PER_STEP:,} tokens.")


def lrprobe(dev):
    enc, dec, v, vp = vocab_sizes()
    meta = arch_meta(v, vp)
    corpus = Corpus(CORPUS, SEQ, VAL_TOKENS, SEED)
    accum = max(1, TOK_PER_STEP // (MICRO * SEQ))
    lrs = [float(s) for s in PROBE_LRS.split(",")]
    sched = {"warmup": PROBE_WARMUP, "steps": 10**9, "decay_start": 10**9}
    print(f"lrprobe: {lrs} x {PROBE_STEPS} steps x {accum*MICRO*SEQ:,} tokens, same windows per arm")
    res = []
    for lr in lrs:
        model = build_model(meta, dev, SEED)
        opt = make_opt(model, lr, dev)
        loss_fn, tok_loss_fn = make_fns(model, vp, dev)
        t0, losses, dead = time.perf_counter(), [], False
        for step in range(1, PROBE_STEPS + 1):
            for g in opt.param_groups:
                g["lr"] = lr_at(step, sched, lr)
            tot = 0.0
            for m in range(accum):
                x, y = corpus.batch(step, m, MICRO, "stable")
                loss = loss_fn(x.to(dev, non_blocking=True), y.to(dev, non_blocking=True)) / accum
                loss.backward()
                tot += float(loss.detach())
            torch.nn.utils.clip_grad_norm_(model.parameters(), CLIP)
            opt.step(); opt.zero_grad(set_to_none=True)
            losses.append(tot)
            if not math.isfinite(tot):
                dead = True
                break
            if step % 25 == 0:
                print(f"  lr {lr:.1e} step {step:4d} loss {np.mean(losses[-25:]):.3f}", flush=True)
        ev = evaluate(corpus, tok_loss_fn, dev, corpus.probs["stable"]) if not dead else {"_mix": float("nan")}
        res.append((lr, ev["_mix"], dead, time.perf_counter() - t0))
        print(f"  lr {lr:.1e}: val_mix {ev['_mix']:.4f}{'  DIVERGED' if dead else ''}"
              f"  ({res[-1][3]/60:.1f} min)", flush=True)
        del model, opt
        gc.collect()
        if dev.type == "cuda":
            torch.cuda.empty_cache()
        torch._dynamo.reset()
    ok = [r for r in res if not r[2] and math.isfinite(r[1])]
    if ok:
        best = min(ok, key=lambda r: r[1])
        print(f"\nbest at {PROBE_STEPS} steps: CB_LR={best[0]:g} (val_mix {best[1]:.4f})."
              " Short probes favour high LRs; if the next-lower LR is within ~0.02,"
              " take the lower one for the full run.")


def train(dev):
    halted = os.path.join(DRIVE_DIR or LOCAL_DIR, f"{NAME}_halted.json")
    if HALT_AT and os.path.exists(halted):           # the arm is done: a rerun changes nothing
        print(f"halted at step {HALT_AT} in an earlier session ({halted}); nothing to do", flush=True)
        return
    enc, dec, v, vp = vocab_sizes()
    meta = arch_meta(v, vp)
    corpus = Corpus(CORPUS, SEQ, VAL_TOKENS, SEED)
    accum = max(1, TOK_PER_STEP // (MICRO * SEQ))
    tps_step = accum * MICRO * SEQ
    print(f"config: D{D}/L{L} heads {HEADS} window {WINDOW} 1:{ATTN_EVERY} | vocab {v}->{vp}"
          f" | S{SEQ} micro {MICRO} x accum {accum} = {tps_step:,} tok/step"
          f" | lr {LR:g} b2 {BETA2} wd {WD} clip {CLIP} warmup {WARMUP}"
          f" decay {DECAY_FRAC:.0%} | mix {MIX} | hours {HOURS} wall {WALL_H}")

    model = build_model(meta, dev, SEED)
    if _qfhrr().on():                                # order 0146: the head, its targets, arm F's freeze
        corpus.qfhrr = _qfhrr().attach(model, meta, dev)
        print(f"  qfhrr head: {meta['qfhrr']}", flush=True)
    peak = train_only(model)                         # CB_LR, or the part's own peak with the rest frozen
    opt = make_opt(model, peak, dev)
    n_params = sum(p.numel() for p in params_of(model))
    n_train = sum(p.numel() for p in model.parameters() if p.requires_grad)
    fpt = flops_per_token(model, meta, SEQ) / (3 if TRAIN_ONLY else 1)   # a frozen trunk: the forward's third
    pk = peak_flops(dev)
    print(f"params {n_params/1e6:.1f}M (trainable; embedding + head "
          f"{2*vp*D/1e6:.0f}M) | {fpt/1e9:.2f} GFLOP/token")
    if TRAIN_ONLY:
        print(f"trunk FROZEN (CB_TRAIN_ONLY={TRAIN_ONLY}): {n_train:,} trainable parameters, "
              f"{'the copy path' if TRAIN_ONLY == 'copy' else 'the link and its copy'}'s, at peak lr {peak:g}; the trunk's"
              f" tensors never update{'' if TRAIN_ONLY == 'copy' else ' (the layers above the read carry its backward)'};"
              f" MFU counts the forward")

    ck = Checkpoints(LOCAL_DIR, DRIVE_DIR, NAME)
    sched = {"warmup": WARMUP, "steps": STEPS_ENV or 10**9,
             "decay_start": 10**9, "tokens_per_step": tps_step, "sized": bool(STEPS_ENV)}
    if STEPS_ENV:
        sched["decay_start"] = int(STEPS_ENV * (1 - DECAY_FRAC))
    start, tokens_seen, hours_before = 0, 0, 0.0
    path = RESUME_FROM or ck.latest()
    if path:
        c = restore(path, model, opt, dev, meta)
        if getattr(corpus, "qfhrr", None) is not None:   # order 0146: the run's count of each item, as it was saved
            _qfhrr().restored(c)
        start, tokens_seen = c["step"], c.get("tokens_seen", 0)
        hours_before = c.get("train_hours", 0.0)
        sched = dict(c["sched"])
        if c["sched"].get("tokens_per_step") != tps_step:
            raise SystemExit(f"tokens/step changed ({c['sched'].get('tokens_per_step')} -> "
                             f"{tps_step}); keep CB_MICRO x accum the same on resume.")
        print(f"resumed {path} @ step {start} ({tokens_seen/1e9:.2f}B tokens, "
              f"{hours_before:.1f} h trained)")
        del c
    elif INIT_FROM:
        c = init_from(INIT_FROM, model, dev, meta)          # weights only; meta must match, or add a link
        print(f"initialised from {INIT_FROM} (its step {c.get('step')}; "
              f"{'grown from ' + str(c['grown_from']['checkpoint']) if c.get('grown_from') else 'not grown'})"
              f" -> step 0, fresh optimizer and schedule"
              + (f"; spatial link ADDED (o = 0: text exact at step 0; gate bias {SPATIAL_GATE:+.1f})" if c.get("link_added") else "")
              + (f"; copy path ADDED ({SPATIAL_COPY}, lam 0.1, tau {SPATIAL_COPY_TAU:.2f})" if c.get("copy_added") else ""))
        del c
    if STEPS_ENV and STEPS_ENV != sched["steps"]:
        sched.update(steps=STEPS_ENV, sized=True)
        sched["decay_start"] = min(sched["decay_start"], int(STEPS_ENV * (1 - DECAY_FRAC)))
    if DECAY_START_ENV:
        if DECAY_START_ENV < start:
            raise SystemExit(f"CB_DECAY_START={DECAY_START_ENV} is before the resumed step {start};"
                             f" a cooldown branch starts at or after the checkpoint it resumes.")
        sched["decay_start"] = DECAY_START_ENV
        if not STEPS_ENV:
            sched["steps"] = DECAY_START_ENV + max(1, int(DECAY_START_ENV * DECAY_FRAC / (1 - DECAY_FRAC)))
        sched["sized"] = True
        print(f"cooldown branch: decay {sched['decay_start']} -> {sched['steps']}")
    if sched["sized"]:
        print(f"schedule: {sched['steps']:,} steps, decay from {sched['decay_start']:,}")
        est = corpus.report((sched["decay_start"]) * tps_step,
                            (sched["steps"] - sched["decay_start"]) * tps_step)
        print(est)

    from cubbyllm.model.backbone import mingru as _mg
    from base_compare import cache_manifest
    print(f"cache manifest {cache_manifest(CORPUS)[:16]} ({CORPUS})", flush=True)
    print(f"scan: {'the fused Triton kernel' if _mg.TRITON else 'the torch log-domain scan'} (CB_MINGRU_TRITON)"
          f" | highway {meta.get('highway', 'off')} conv {meta.get('conv', 0)} out_gate {meta.get('out_gate', 'off')}",
          flush=True)
    ref = None
    if COMPARE:
        from base_compare import Reference
        ref = Reference(COMPARE, STOP_AT, STOP_MARGIN, start=start)
        stopped = os.path.join(DRIVE_DIR or LOCAL_DIR, f"{NAME}_stopped.json")
        if os.path.exists(stopped):                  # the stop rule fired in an earlier session: never resume past it
            raise SystemExit(f"the stop rule stopped this run ({stopped}); it does not resume")
        print(f"compared with {COMPARE} ({len(ref.steps)} evaluations)"
              + (f"; stop rule at step {STOP_AT}: more than +{STOP_MARGIN} stops" if STOP_AT else ""), flush=True)
    gate = None
    if COPY_GATE:
        from copy_gate import CopyGate
        gate = CopyGate.from_env(COPY_GATE, os.path.join(DRIVE_DIR or LOCAL_DIR, f"{NAME}_gate.json"))
        if gate.stopped:                             # a new line decides; the run does not train on past its gate
            raise SystemExit(f"the copy gate stopped this run at step {gate.stopped['step']}: {gate.stopped['why']}")
        print(f"the copy gate: {gate.spec()}" + (f"; passed at step {gate.passed['step']}" if gate.passed else ""), flush=True)
    stop_rule, halt = None, None
    loss_fn, tok_loss_fn = make_fns(model, vp, dev)
    metrics_path = os.path.join(DRIVE_DIR or LOCAL_DIR, f"{NAME}_metrics.jsonl")
    mlog = open(metrics_path, "a", encoding="utf-8")

    def log(rec):
        mlog.write(json.dumps(rec) + "\n")
        mlog.flush()
    if sched["sized"]:                    # sized from the start (CB_STEPS, the kit's pair): the page's total, never "sized"
        log({"event": "steps_total", "steps": sched["steps"], "decay_start": sched["decay_start"]})
    if TRAIN_ONLY:
        log({"event": "train_only", "part": TRAIN_ONLY, "trainable": n_train, "peak_lr": peak})

    if EVAL_START and start == 0:                   # order 0109 (CB_EVAL_START=1): the start's held-out losses, logged
        ev = evaluate(corpus, tok_loss_fn, dev, corpus.probs["stable"])
        print(f"  [val] step 0  mix {ev['_mix']:.4f}  copy {ev['_copy']:.3f}", flush=True)
        log({"step": 0, "val": ev})
    probe = None
    if GEN_SET and GEN_EVERY and enc is not None:
        import gen_probe_0182
        probe = gen_probe_0182.Probe(GEN_SET, every=GEN_EVERY)

        def probe_gen(at):
            return lambda texts: [t for _, t in samples(model, dev, enc, dec, v, at, texts)]
    t_start = time.perf_counter()
    last_ckpt = t_start
    stable_saved = start >= sched["decay_start"]
    last_saved = start
    pf = Prefetch(corpus, sched, start, accum, MICRO, dev)
    win_loss, win_t, win_steps = [], time.perf_counter(), 0
    measure_from = None
    step, poisoned, done = start, False, start       # done = last COMPLETED optimizer step
    try:
        while step < sched["steps"]:
            step += 1
            lr = lr_at(step, sched, peak)
            for g in opt.param_groups:
                g["lr"] = lr
            tot = 0.0
            for m in range(accum):
                s_, m_, x, y = pf.get()
                assert (s_, m_) == (step, m), f"prefetch out of order: {(s_, m_)} != {(step, m)}"
                loss = loss_fn(x.to(dev, non_blocking=True), y.to(dev, non_blocking=True)) / accum
                if loss.requires_grad or not TRAIN_ONLY:    # frozen trunk: a micro-batch the copy never acted in has no graph
                    loss.backward()
                tot += loss.detach()
            gnorm = torch.nn.utils.clip_grad_norm_(model.parameters(), CLIP)
            opt.step()
            opt.zero_grad(set_to_none=True)
            done = step
            tokens_seen += tps_step
            win_steps += 1
            if step % LOG_EVERY == 0 or step == start + 1:
                tot, gn = float(tot), float(gnorm)
                if not math.isfinite(tot):
                    print(f"  step {step}: loss {tot} NON-FINITE. Stopping WITHOUT saving; the "
                          f"last checkpoint is intact. Resume with a lower CB_LR.", flush=True)
                    poisoned = True
                    break
                if dev.type == "cuda":
                    torch.cuda.synchronize()
                now = time.perf_counter()
                tps = win_steps * tps_step / (now - win_t)
                el = (now - t_start) / 3600
                # size the run from measured speed (once, fresh runs only)
                if not sched["sized"]:
                    if measure_from is None and step >= start + 10:
                        measure_from = (step, now)
                    elif measure_from and step >= measure_from[0] + 30:
                        sps = (now - measure_from[1]) / (step - measure_from[0])
                        # the budget is the whole run's: a session resumed before the run was sized has
                        # CB_HOURS less the hours earlier sessions trained (order 0144)
                        left = HOURS * 3600 * (1 - OVERHEAD) - hours_before * 3600 - (now - t_start)
                        sched["steps"] = step + max(1, int(left / sps))
                        sched["decay_start"] = max(step, int(sched["steps"] * (1 - DECAY_FRAC)))
                        sched["sized"] = True
                        print(f"  sized: {sps:.2f} s/step -> {sched['steps']:,} steps "
                              f"({sched['steps']*tps_step/1e9:.2f}B tokens), decay from "
                              f"{sched['decay_start']:,}", flush=True)
                        print(corpus.report(sched["decay_start"] * tps_step,
                                            (sched["steps"] - sched["decay_start"]) * tps_step))
                        log({"event": "sized", **sched})
                eta = ((sched["steps"] - step) * (now - win_t) / win_steps / 3600
                       if sched["sized"] else float("nan"))
                phase = "decay" if step > sched["decay_start"] else ("warm" if step <= WARMUP else "stable")
                print(f"  step {step:6d} {phase:6s} loss {tot:6.3f}  lr {lr:.2e}  gnorm {gn:5.2f}"
                      f"  {tps:8,.0f} tok/s  MFU {100*tps*fpt/pk:4.1f}%  {tokens_seen/1e9:6.3f}B tok"
                      f"  {el:5.2f} h  eta {eta:5.2f} h", flush=True)
                qs = _qfhrr().stats() if getattr(corpus, "qfhrr", None) is not None else None
                if qs:
                    print("    qfhrr " + "  ".join(f"{k} {v:.4f}" for k, v in qs.items()), flush=True)
                log({"step": step, "loss": tot, "lr": lr, "gnorm": gn, "tok_s": tps, "tokens": tokens_seen, "hours": hours_before + el,
                     "phase": phase, **{k: v for k, v in (("mfu", tps * fpt / pk), ("eta_h", eta)) if math.isfinite(v)}, **({"qfhrr": qs} if qs else {})})
                win_t, win_steps = now, 0
            if step % EVAL_EVERY == 0 or step == sched["steps"] or step == HALT_AT:
                t_val = time.perf_counter()
                ev = evaluate(corpus, tok_loss_fn, dev, corpus.probs["stable"])
                per = "  ".join(f"{k}:{v:.2f}" for k, v in ev.items() if not k.startswith("_"))
                print(f"  [val] step {step}  mix {ev['_mix']:.4f}  copy {ev['_copy']:.3f}"
                      f"  | {per}", flush=True)
                log({"step": step, "val": ev, "val_s": round(time.perf_counter() - t_val, 2)})   # its seconds: 0144's estimate
                if ref is not None:
                    c = ref.compare(step, ev)
                    print(ref.line(step, c), flush=True)
                    log({"step": step, "compare": c})
                    stop_rule = ref.stop(step, c)
                    if stop_rule:
                        print(f"  {stop_rule}", flush=True)
                        log({"event": "stop_rule", "step": step, **c})
                        _write_json(stopped, {"step": step, "reason": stop_rule, **c})
                        break
                if gate is not None:
                    why = gate.see(step, ev["_copy"], ev["_mix"])
                    if why:
                        print(f"  the copy gate: {why}; saving the slot and stopping", flush=True)
                        log({"event": "copy_gate", "step": step, "why": why})
                        break
                    if gate.passed and gate.passed["step"] == step:
                        print(f"  the copy gate is passed: copy {ev['_copy']:.3f} under {gate.bar:g} at step {step}", flush=True)
                        log({"event": "copy_gate_passed", "step": step, "copy": ev["_copy"]})
                if step == HALT_AT:
                    from base_compare import halt_record
                    halt = halt_record(metrics_path, step, ev, c if ref is not None else None, HALT_GN_FROM)
                    print(f"  halt at step {step}: mix {ev['_mix']:.4f}  median gnorm from {HALT_GN_FROM}"
                          f" {halt['gnorm_median']}", flush=True)
                    log({"event": "halt", "step": step})
                    break
                if PROBE_SHARDS:
                    pr = fact_probe(model, dev)
                    import recall_split                 # fact_probe imported it (and undid its CB_NO_FLEX default)
                    print(f"  [probe] step {step}  {recall_split.line(pr)}", flush=True)
                    log({"step": step, "probe": pr})
            if probe is not None:                   # order 0182: the probe set, logged for the page
                if probe.due(step, sched["steps"]):
                    probe.run(step, probe_gen(step), log)
            elif GEN_EVERY and enc is not None and (step % GEN_EVERY == 0 or step == sched["steps"]):
                for p, text in samples(model, dev, enc, dec, v, step):
                    print(f"  [gen {step}] {p!r} -> {text!r}", flush=True)
            now = time.perf_counter()
            extra = {"tokens_seen": tokens_seen,
                     "train_hours": hours_before + (now - t_start) / 3600}
            if STABLE_END and not stable_saved and step >= sched["decay_start"]:
                ck.save(payload(model, opt, step, meta, sched, extra | _q_extra(corpus)), tag="stable_end")
                stable_saved = True
                last_ckpt = now
            elif (now - last_ckpt) / 60 >= CKPT_MIN:
                ck.save(payload(model, opt, step, meta, sched, extra | _q_extra(corpus)))
                log({"event": "ckpt", "step": step, "save_s": round(time.perf_counter() - now, 2)})   # the stall a slot costs
                last_ckpt, last_saved = now, step
                if probe is not None:               # order 0182: the full set at each checkpoint
                    probe.run(step, probe_gen(step), log, "full")
            if (now - t_start) / 3600 >= WALL_H:
                print(f"  wall limit {WALL_H} h reached at step {step}; saving and stopping."
                      f" Rerun to resume.", flush=True)
                break
    except KeyboardInterrupt:
        step = done                                  # a half-accumulated step is dropped
        print(f"  interrupted; saving the last completed step, {step}.", flush=True)
    finally:
        pf.close()
    if poisoned:
        ck.wait()
        mlog.close()
        return
    extra = {"tokens_seen": tokens_seen,
             "train_hours": hours_before + (time.perf_counter() - t_start) / 3600} | _q_extra(corpus)
    if step != last_saved:
        ck.save(payload(model, opt, step, meta, sched, extra))
    if step >= sched["steps"]:
        final = payload(model, None, step, meta, sched, extra)
        final.pop("opt")
        ck.save(final, tag="final")
        print(f"finished: {step:,} steps, {tokens_seen/1e9:.2f}B tokens -> {NAME}_final.pt")
        if probe is not None:                       # order 0182: the full set at the last checkpoint too
            probe.run(step, probe_gen(step), log, "full")
    ck.wait()
    mlog.close()
    if halt is not None:                             # after the slot is saved: the file means the slot exists
        _write_json(halted, halt)
        print(f"halted: {halted}", flush=True)


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    import signal

    def _stop(signum, frame):                       # SIGTERM (a stopped cell) saves like Ctrl-C
        raise KeyboardInterrupt
    signal.signal(signal.SIGTERM, _stop)
    # Order 0144 (Cowork, 14:32): a run of the trainer takes the card's lock and doesn't start while another job holds
    # it -- the card (grilly's Vulkan core, unless CB_NO_GRILLY=1) and the machine's memory are shared.
    from cubbyllm import card_lock
    holder = f"train_base {MODE} {NAME}"
    if CARD_LOCK and not card_lock.take(holder):
        raise SystemExit(f"not starting: the card is held by {card_lock.held_by()} ({card_lock.path()})")
    try:
        dev = device()
        if MODE == "bench":
            bench(dev)
        elif MODE == "lrprobe":
            lrprobe(dev)
        else:
            train(dev)
    finally:
        if CARD_LOCK:
            card_lock.release(holder)


if __name__ == "__main__":
    main()
