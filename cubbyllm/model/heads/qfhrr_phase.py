"""cubbyllm/model/heads/qfhrr_phase.py -- order 0146's qFHRR heads on the trunk: predict an item's code, with a confidence.

From the hidden state just before an entity mention, predict that entity's code (T2: 80 blocks of 128 bins,
``qfhrr_codes.py``). Two arms read the same position, target and width:

- **Arm P, the paste's head** (Nick's ``QFHRRPredictorHead``, 0146's appendix) unchanged but for ``num_bins`` = 128,
  the store's: two numbers a block, projected to the unit circle; bin b is the angle 2 pi b / 128. Its loss
  (``PhaseLoss``) is the paste's ``1 - cos`` with 0146's two changes:
  1. **Frozen targets**, so ``uniformity_weight`` is 0 by default (arm U sets 0.05 to show none is needed).
  2. **The calibration target is exact-bin agreement a block** (what cleanup needs), detached: the paste's clamped
     cosine counts a neighbouring bin as 0.9988 right at 128 bins. It is reported beside (``conf_cos_target``), not
     used. The confidence ``sigmoid(|raw| - 1)`` reads only the length of each block's two numbers, so its gradient
     on them is radial and cannot turn a predicted angle.
- **Arm C, one of 128 a block** (``BinHead``; 0146: the bins are categories, a cosine settles between two likely
  items on a third bin): 128 logits a block, the mean cross-entropy over the 80 blocks divided by ln 128 (1.0 at a
  uniform start, as the cosine loss is at a random angle); a block's confidence is its top probability.

- **Arm B and arm B-D, a fact's slots** (Cowork, 2026-12-25 07:35): the same two heads, the target a whole fact
  (``qfhrr_codes.fact_angle`` and ``fact_bins``). Arm B's loss takes the bundle's angle where arm P's takes a bin's
  (``target_angle``); its calibration target is the angle's nearest bin. Arm B-D's cross-entropy is against 1/3 at
  each of a block's three bound bins (a target of shape ``[..., K, 3]``), over ln 128.

``CB_QFHRR_HEAD``: off (unset or 0) builds no head, so the trainer's outputs are unchanged; ``P`` or ``1`` arm P,
``C`` arm C, ``B`` arm B, ``BD`` arm B-D. ``CB_QFHRR_LAMBDA`` (default 0.3), ``CB_QFHRR_UNIF`` (default 0),
``CB_QFHRR_CONF`` (default 0.1).

Wired: STANDALONE (the trainer's hook, behind ``CB_QFHRR_HEAD``, comes with order 0146's targets, item 3).
"""
from __future__ import annotations

import math
import os

import torch
import torch.nn as nn
import torch.nn.functional as F

from .qfhrr_codes import K, L

__wiring__ = "STANDALONE"
BIN_ARMS = ("C", "BD")                 # the arms on the bin head
FACT_ARMS = ("B", "BD")                # the arms whose target is a whole fact


def _mlp(in_dim: int, out_dim: int, hidden_dim: int | None) -> nn.Sequential:
    mid = hidden_dim or in_dim
    return nn.Sequential(nn.LayerNorm(in_dim), nn.Linear(in_dim, mid), nn.SiLU(), nn.Linear(mid, out_dim))


class PhaseHead(nn.Module):
    """Arm P: the paste's ``QFHRRPredictorHead`` (two numbers a block, put on the unit circle)."""

    def __init__(self, in_dim: int, hv_dim: int = K, hidden_dim: int | None = None, num_bins: int = L):
        super().__init__()
        self.hv_dim, self.num_bins = hv_dim, num_bins
        self.net = _mlp(in_dim, hv_dim * 2, hidden_dim)

    def forward(self, h: torch.Tensor):
        raw = self.net(h).view(-1, self.hv_dim, 2)
        dim_mag = torch.linalg.norm(raw, dim=-1).clamp_min(1e-6)        # [B, hv_dim]
        pred_phasor = raw / dim_mag.unsqueeze(-1)                       # on the unit circle
        return pred_phasor, dim_mag.mean(dim=-1), dim_mag

    @torch.no_grad()
    def quantize_phase(self, pred_phasor: torch.Tensor) -> torch.Tensor:
        """The paste's: the nearest bin of each block's angle."""
        angle = torch.atan2(pred_phasor[..., 1], pred_phasor[..., 0]) % (2.0 * math.pi)
        return torch.round(angle / (2.0 * math.pi / self.num_bins)).long() % self.num_bins

    def bins_to_angle(self, bins: torch.Tensor) -> torch.Tensor:
        return bins.to(torch.float32) * (2.0 * math.pi / self.num_bins)

    @staticmethod
    def block_confidence(dim_mag: torch.Tensor) -> torch.Tensor:
        """A block's calibrated chance of its exact bin: ``sigmoid(|raw| - 1)`` (the paste's, 0.5 at length 1)."""
        return torch.sigmoid(dim_mag - 1.0)


class PhaseLoss(nn.Module):
    """The paste's ``QFHRRJEPALoss`` with 0146's two changes (frozen targets; exact-bin calibration)."""

    def __init__(self, uniformity_weight: float = 0.0, conf_weight: float = 0.1, num_bins: int = L):
        super().__init__()
        self.uniformity_weight, self.conf_weight, self.num_bins = uniformity_weight, conf_weight, num_bins

    def forward(self, pred_phasor, target_bins, dim_mag=None, target_angle=None):
        if target_angle is None:                                          # arm P: the bin's angle
            target_angle = target_bins.to(torch.float32) * (2.0 * math.pi / self.num_bins)
        target_phasor = torch.stack([torch.cos(target_angle), torch.sin(target_angle)], dim=-1)
        cos_sim = (pred_phasor * target_phasor).sum(dim=-1)              # [B, D]
        phase_loss = (1.0 - cos_sim).mean()
        unif_loss = pred_phasor.new_tensor(0.0)
        if self.uniformity_weight > 0.0 and pred_phasor.size(0) > 1:
            unif_loss = (pred_phasor.mean(dim=0) ** 2).sum(dim=-1).mean()
        with torch.no_grad():
            angle = torch.atan2(pred_phasor[..., 1], pred_phasor[..., 0]) % (2.0 * math.pi)
            bins = torch.round(angle / (2.0 * math.pi / self.num_bins)).long() % self.num_bins
            exact = (bins == target_bins.long()).to(pred_phasor.dtype)    # the calibration target (detached)
            conf_cos_target = cos_sim.clamp(0.0, 1.0)                    # the paste's, reported beside only
        conf_loss = pred_phasor.new_tensor(0.0)
        if self.conf_weight > 0.0 and dim_mag is not None:
            conf_loss = F.mse_loss(torch.sigmoid(dim_mag - 1.0), exact)
        total = phase_loss + self.uniformity_weight * unif_loss + self.conf_weight * conf_loss
        return total, {"total": total.detach(), "phase": phase_loss.detach(), "uniformity": unif_loss.detach(),
                       "confidence": conf_loss.detach(), "mean_cos": cos_sim.detach().mean(),
                       "block_agreement": exact.mean(), "conf_cos_target": conf_cos_target.mean(),
                       "mean_phasor_norm": torch.linalg.norm(pred_phasor.detach().mean(dim=0), dim=-1).mean()}


class BinHead(nn.Module):
    """Arm C: 128 logits a block; the loss is the mean cross-entropy over the blocks over ln(num_bins)."""

    def __init__(self, in_dim: int, hv_dim: int = K, hidden_dim: int | None = None, num_bins: int = L):
        super().__init__()
        self.hv_dim, self.num_bins = hv_dim, num_bins
        self.net = _mlp(in_dim, hv_dim * num_bins, hidden_dim)

    def forward(self, h: torch.Tensor) -> torch.Tensor:
        return self.net(h).view(-1, self.hv_dim, self.num_bins)          # [B, hv_dim, num_bins]

    def loss(self, logits: torch.Tensor, target_bins: torch.Tensor):
        """One bin a block ``[B, hv_dim]``, or arm B-D's three ``[B, hv_dim, 3]`` with 1/3 on each."""
        if target_bins.dim() == logits.dim():                             # arm B-D: a soft target, bins that coincide add
            logp = logits.float().log_softmax(dim=-1)
            ce = -logp.gather(-1, target_bins.long()).mean()
        else:
            ce = F.cross_entropy(logits.float().reshape(-1, self.num_bins), target_bins.long().reshape(-1))
        total = ce / math.log(self.num_bins)
        with torch.no_grad():
            p = logits.float().softmax(dim=-1)
            top = p.argmax(dim=-1, keepdim=True)
            t = target_bins.long() if target_bins.dim() == logits.dim() else target_bins.long().unsqueeze(-1)
            agree = (top == t).any(dim=-1).float().mean()
        return total, {"total": total.detach(), "block_agreement": agree, "top_prob": p.max(dim=-1).values.mean()}

    @torch.no_grad()
    def predict(self, logits: torch.Tensor):
        """(bins [B, hv_dim], each block's top probability [B, hv_dim])."""
        p = logits.float().softmax(dim=-1)
        top = p.max(dim=-1)
        return top.indices, top.values


def arm() -> str:
    """``CB_QFHRR_HEAD``: "" (off), "P" (the paste's head), "C" (one of 128 a block), "B" or "BD" (a fact's slots)."""
    v = (os.environ.get("CB_QFHRR_HEAD") or "0").strip().upper()
    return "" if v in ("", "0", "OFF") else "P" if v in ("1", "P") else v if v in ("C", "B", "BD") else ""


def head_from_env(in_dim: int):
    """(head, loss weight λ, PhaseLoss or None) for the arm ``CB_QFHRR_HEAD`` names; (None, 0.0, None) when off."""
    which = arm()
    if not which:
        return None, 0.0, None
    lam = float(os.environ.get("CB_QFHRR_LAMBDA") or 0.3)
    if which in BIN_ARMS:
        return BinHead(in_dim), lam, None
    loss = PhaseLoss(uniformity_weight=float(os.environ.get("CB_QFHRR_UNIF") or 0.0),
                     conf_weight=float(os.environ.get("CB_QFHRR_CONF") or 0.1))
    return PhaseHead(in_dim), lam, loss


__all__ = ["BIN_ARMS", "BinHead", "FACT_ARMS", "PhaseHead", "PhaseLoss", "arm", "head_from_env"]
