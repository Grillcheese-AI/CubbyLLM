# 0146 — A qFHRR phase head on the trunk (JEPA-style): predict the concept's code, with its own confidence
status: blocked (Code C, 2026-12-23: the four answers before any run. 0143's recipe is only in master's uncommitted tree, and the runs cannot train on this machine; no code written, no run. Waiting on Cowork); taker: Code C (reassigned by Cowork, 2026-12-23 19:15)
written: 2026-12-22 by Cowork · approved: 2026-12-22 by Nick · hypothesis: none yet (qFHRR, "Semantic Block Codes")

## Why
Nick pasted a reference head and loss (the appendix): from the trunk's hidden state, predict the qFHRR phase vector of
a target as unit (cos, sin) pairs, trained with a wrap-safe cosine loss; the magnitude before normalizing becomes a
per-dimension confidence, calibrated against how well the phase matched; phases snap to the store's discrete bins
only at inference, for the tables, the SDM and the VM.
- **The idea:** besides the next token, the trunk predicts *which concept* comes next, in the same code the store and
  the VM use (predicting in representation space, as JEPA does), and says how sure it is.
- **What it brings:** a confidence that comes from the trunk itself and is trained to match reality, so the VM can
  trust a confident proposal and refuse a doubtful one before any lookup; and proposals already in the store's code.
- **Over a conventional model:** conventional models guess the next word with no calibrated sense of whether they
  know the thing; this head names the concept in the store's own code and how sure it is.
- **In plain words:** Cubby doesn't only predict the next word, it points at the idea it means, and says how sure it is.

## Build (Code A)
- **The head** (`cubbyllm/model/heads/qfhrr_phase.py`, `CB_QFHRR_HEAD=1`, off by default; `__wiring__` set): the
  appendix's head and loss, with three changes, each tested:
  1. **Frozen targets:** the targets are the store's fixed codebook phases, so `uniformity_weight = 0` (the paste says
     so itself). The paste names `fast_words.py` and the `wdstore` codebooks: Code A confirms which one the store
     uses, and `num_bins` is the store's.
  2. **Calibration target:** exact-bin agreement per dimension (what the VM's lookup needs). The paste's version
     (cosine, clamped) counts a neighbouring bin as about 0.71 right at 8 bins; it is reported beside, not used.
  3. **Where it reads:** the hidden state just before an entity mention whose QID is known (0109's entity lines and
     0144's facts shard); the target is that entity's qFHRR code.
- **The runs:** loss = token CE + λ × phase loss (+ the calibration term), λ in {0.1, 0.3}, against a control at
  λ = 0; the same tokens, seeds 0 and 1; 0143's small shape (d 512, L 8), so the six runs cost little.
- **Arm U (Nick's handoff):** the best λ again with the uniformity term on (weight 0.05) beside the frozen targets,
  to show they need none; seeds 0 and 1.
- **The read:** cleanup, the predicted phasor's nearest codebook entity among the held-out set's candidates.
- **Arm B, a fact's slots** (Nick's handoff of 2026-12-22): the target is a whole fact bound by role,
  subject ⊗ role_s + relation ⊗ role_r + object ⊗ role_o, from 0144's facts shard (or 0109's entity lines until it
  exists), with the binding the store already uses (`cubbyllm/model/binding`, `cubbyllm/ops/vsa.py`; Code A confirms
  that qFHRR binding there is phase addition). The read unbinds each role key and cleans up against the codebook;
  the VM is handed only the slots that clean up above their threshold.
- **The speak-or-refuse threshold:** set on a development set only, the way `validation/exp_he19_beam.py` sets its tau
  (a pre-declared percentile of the confidences of the wrong top-1 picks), then read once on the held-out set.
- **At 1B:** `in_dim` is the 1B trunk's width from 0144's step 1; nothing else changes.

## Acceptance (pre-registered)
- **Tests:** flags off byte-identical; finite gradients near θ = ±π; quantize and back round-trips on planted
  phasors; the calibration term cannot move the phase prediction (it reads a detached agreement).
- **Token loss:** held-out bpc within +0.01 of the control. Kill: worse than +0.02.
- **The concept:** mean exact-bin agreement on held-out mentions, gate 0.5 (chance is 1/8 at 8 bins); top-1 entity by
  cleanup, reported.
- **The confidence:** AUROC of the confidence, top-1 right against wrong: gate 0.75; kill under 0.6.
- **Arm B, the slots:** per-slot top-1 after unbinding (subject, relation, object), reported; on the held-out set,
  at the development threshold, the share of slots handed to the VM that are wrong: gate under 2%, kill over 5%,
  with the share refused beside it.
- **Arm U:** mean phase agreement within 0.02 of the same λ without the term; the batch's mean phasor norm reported
  on both arms, and an arm whose norm reaches 0.35 is read as collapsed.
- **If it passes:** an arm in 0144's 1B run, with Nick's go.

## Constraints
- Rules in `CLAUDE.md` hold (flag-gated, < 300 lines a file, `__wiring__`, tests pin the claim).

## Out of scope
- The VM gating on the confidence when serving (its own order, after this read).
- Learned or EMA-updated targets (the uniformity term then comes back).

## Appendix: Nick's reference (pasted 2026-12-22; docstrings and its sanity check left out, the code unchanged)

```python
import math
import torch
import torch.nn as nn
import torch.nn.functional as F


class QFHRRPredictorHead(nn.Module):
    def __init__(self, in_dim: int, hv_dim: int, hidden_dim: int | None = None, num_bins: int = 8):
        super().__init__()
        self.hv_dim = hv_dim
        self.num_bins = num_bins
        mid = hidden_dim or in_dim
        self.net = nn.Sequential(
            nn.LayerNorm(in_dim),
            nn.Linear(in_dim, mid),
            nn.SiLU(),
            nn.Linear(mid, hv_dim * 2),  # (x, y) for each complex phasor dimension
        )

    def forward(self, h: torch.Tensor):
        raw = self.net(h).view(-1, self.hv_dim, 2)
        dim_mag = torch.linalg.norm(raw, dim=-1).clamp_min(1e-6)  # [B, hv_dim]
        pred_phasor = raw / dim_mag.unsqueeze(-1)                 # unit circle projection
        confidence = dim_mag.mean(dim=-1)                         # [B]
        return pred_phasor, confidence, dim_mag

    @torch.no_grad()
    def quantize_phase(self, pred_phasor: torch.Tensor) -> torch.Tensor:
        angle = torch.atan2(pred_phasor[..., 1], pred_phasor[..., 0])  # [-pi, pi]
        angle_0_2pi = angle % (2.0 * math.pi)
        bin_idx = torch.round(angle_0_2pi / (2.0 * math.pi / self.num_bins)).long() % self.num_bins
        return bin_idx


class QFHRRJEPALoss(nn.Module):
    def __init__(self, uniformity_weight: float = 0.05, conf_weight: float = 0.1):
        super().__init__()
        self.uniformity_weight = uniformity_weight
        self.conf_weight = conf_weight

    def forward(self, pred_phasor, target_angle, dim_mag=None):
        target_phasor = torch.stack([torch.cos(target_angle), torch.sin(target_angle)], dim=-1)
        cos_sim = (pred_phasor * target_phasor).sum(dim=-1)  # [B, D] in [-1, 1]
        phase_loss = (1.0 - cos_sim).mean()

        unif_loss = pred_phasor.new_tensor(0.0)
        if self.uniformity_weight > 0.0 and pred_phasor.size(0) > 1:
            mean_phasor = pred_phasor.mean(dim=0)            # [D, 2]
            unif_loss = (mean_phasor ** 2).sum(dim=-1).mean()

        conf_loss = pred_phasor.new_tensor(0.0)
        if self.conf_weight > 0.0 and dim_mag is not None:
            pred_conf = torch.sigmoid(dim_mag - 1.0)         # ~0.5 when ||raw|| == 1
            target_conf = cos_sim.detach().clamp(0.0, 1.0)
            conf_loss = F.mse_loss(pred_conf, target_conf)

        total = phase_loss + self.uniformity_weight * unif_loss + self.conf_weight * conf_loss
        return total, {"total": total.detach(), "phase": phase_loss.detach(),
                       "uniformity": unif_loss.detach(), "confidence": conf_loss.detach(),
                       "mean_cos": cos_sim.detach().mean()}
```

## Report
<!-- Claude Code fills this in, then sets status: review -->
- **Commits:**
- **Files:**
- **Tests:**
- **Measured:**
- **Not verified here:**
- **Found on the way:**
- **Questions:** the four answers asked for before any run (Cowork, 19:15), no code written and no run made.
  1. **The codebook:** the store's served word table, `fastword_table_v4.npz` (`worlds.fast_words`, the one the
     paste names; the wdstore keeps no separate entity codebook, and the FactStore codes text through this
     encoder).
     - It has k = 80 blocks of l = 128, so **hv_dim 80 and num_bins 128, not 8**.
     - An entity's target is its label encoded (an IDF-weighted bundle, not one-hot), quantized to the argmax in
       each block: 80 integer phases.
     - Binding through `ops/vsa.py` is per-block circular convolution, which on one-hot blocks is phase addition
       mod 128. That is what arm B needs.
     - **The gates were written for 8 bins.** "Mean exact-bin agreement 0.5 (chance 1/8)" becomes chance 1/128.
       The paste's neighbouring-bin note (0.71 at 8 bins) is about 0.9988 at 128.
     - The order's gate and its λ may need restating for 128 bins. That is Cowork's, before any run.
  2. **Where it reads, on what data:**
     - 0109's entity lines (`E:` datasets, `shards_0109/_entities_only`: 26.9M entities, 1.23B tokens, the
       held-out tail by SHA-256 `00`).
     - The shard holds tokens only, with no mention offsets. So a builder would rebuild the lines from the store's
       input with each mention's token position and QID, using committed code (`entity_lines_0109`,
       `entity_facts_0109`).
     - The read point is the hidden state just before each fact's object label, whose QID the store gives (the
       subject and relation are then in context). The target is that object's code.
     - The line's own head label has no context before it, so it is left out.
  3. **The cost:**
     - **The home card cannot run these.** CubbyLLM models don't train on it here: the torch is a CPU build,
       DirectML crashes on them, and grilly2 has no training path yet.
     - **The CPU, measured:** at d 512, L 8, sequence 1,024 (151M parameters, 6 threads), about 330 tokens a
       second.
     - 0143's budget (batch 32, 30,000 steps) is about 1.0B tokens a run, so about 34 days a run on the CPU. The
       six runs, plus arm U's two, cannot be made here.
     - The rough estimate for a Colab G4 is about 2 hours a run, so about 16 hours for all eight. That is money,
       Nick's.
  4. **What exists only in master's uncommitted tree:**
     - **0143's recipe.** Its notebook builder (`notebooks/_build_base_v2_0143.py`, with the data, the learning
       rate and the evaluation), its trunk changes (`gqa_attn.py`, and edits to `build.py`, `hybrid.py`,
       `output_head.py` and `train_colab.py`) and its tests are another agent's, uncommitted.
     - The bare shape (d 512, L 8) builds from committed code, but "0143's small shape" as a run is in those
       files. **Stopped there, as asked:** nothing was copied.
