"""Order 0125: ResNet-18 in grilly2's torch-style API (`cubbyllm.ops.grilly_vision`). On torch (CPU) here: the network
against torchvision's ``resnet18`` (random weights with random BatchNorm statistics, and the ImageNet weights where the
file is), the composed max pool against torch's, the input against the textbook transform, batching unchanged. On
grilly2 (the card, where this Python has it): the composed path equals the torch run."""
import numpy as np
import pytest

torch = pytest.importorskip("torch")
torchvision = pytest.importorskip("torchvision")
import torch.nn.functional as F  # noqa: E402

from cubbyllm.ops import grilly_vision as V  # noqa: E402

card = pytest.mark.skipif(not V.available(), reason="no grilly2 (conv2d, interpolate) in this Python")


def _rel(a, b):
    return float((np.linalg.norm(a - b, axis=1) / np.linalg.norm(b, axis=1)).max())


@pytest.fixture(scope="module")
def net():
    """torchvision's resnet18, seeded random weights, BatchNorm statistics and affines away from 0 / 1."""
    torch.manual_seed(0)
    m = torchvision.models.resnet18(weights=None)
    for mod in m.modules():
        if isinstance(mod, torch.nn.BatchNorm2d):
            mod.running_mean.uniform_(-0.2, 0.2)
            mod.running_var.uniform_(0.5, 2.0)
            mod.weight.data.uniform_(0.5, 1.5)
            mod.bias.data.uniform_(-0.2, 0.2)
    m.fc = torch.nn.Identity()
    return m.eval()


def _ref(m, x):
    with torch.no_grad():
        v = m(x)
    return (v / v.norm(dim=1, keepdim=True)).numpy()


def _frames(n, h=120, w=160, seed=1):
    rng = np.random.default_rng(seed)
    return [rng.integers(0, 256, (h, w, 3), dtype=np.uint8) for _ in range(n)]


def test_network_equals_torchvision_random_weights(net):
    x = torch.randn(3, 3, 224, 224, generator=torch.Generator().manual_seed(2))
    W = {k: torch.from_numpy(v) for k, v in V.fold(net.state_dict()).items()}
    with torch.no_grad():
        ours = V.forward(torch, F, W, x).numpy()
    assert ours.shape == (3, 512)
    assert np.allclose(np.linalg.norm(ours, axis=1), 1.0, atol=1e-5)
    assert _rel(ours, _ref(net, x)) < 1e-4


@pytest.mark.parametrize("hw", [(112, 112), (57, 90), (8, 9)])
def test_max_pool_equals_torch(hw):
    x = torch.relu(torch.randn(2, 4, *hw, generator=torch.Generator().manual_seed(3)))
    assert torch.equal(V.max_pool(torch, x), F.max_pool2d(x, 3, 2, 1))


def test_prepare_equals_the_textbook_transform():
    frames = _frames(2)
    got = V.prepare(torch, F, frames).numpy()
    rgb = torch.from_numpy(np.stack([f[:, :, ::-1] for f in frames]).astype(np.float32) / 255.0).permute(0, 3, 1, 2)
    want = F.interpolate(rgb, size=(224, 224), mode="bilinear", align_corners=False)
    want = ((want - torch.tensor(V.MEAN).view(1, 3, 1, 1)) / torch.tensor(V.STD).view(1, 3, 1, 1)).numpy()
    assert np.abs(got - want).max() < 1e-4
    blue = np.zeros((32, 32, 3), np.uint8)
    blue[:, :, 0] = 255                                          # OpenCV's BGR: blue first
    x = V.prepare(torch, F, [blue]).numpy()[0]
    assert x[2].mean() > 2.0 and x[0].mean() < -1.5             # RGB order after prepare


def test_batches_and_upload_chunks_change_nothing(net, monkeypatch):
    W = V.fold(net.state_dict())
    frames = _frames(5)
    whole = V.Encoder("torch", batch=5, weights=W).encode(frames)
    monkeypatch.setattr(V, "PREP_BYTES", 1)                      # one frame uploaded at a time
    split = V.Encoder("torch", batch=2, weights=W).encode(frames)
    assert whole.shape == (5, 512) and _rel(split, whole) < 1e-5
    assert V.Encoder("torch", weights=W).encode([]).shape == (0, 512)


@pytest.mark.skipif(not __import__("os").path.exists(V.weights_path()), reason="no resnet18-f37072fd.pth here")
def test_imagenet_weights_against_torchvision():
    m = torchvision.models.resnet18()
    m.load_state_dict(torch.load(V.weights_path(), map_location="cpu", weights_only=True))
    m.fc = torch.nn.Identity()
    frames = _frames(4, 240, 320, seed=5)
    ours = V.Encoder("torch", batch=4).encode(frames)
    assert _rel(ours, _ref(m.eval(), V.prepare(torch, F, frames))) < 1e-3     # the order's equality line


def test_available_reads_files_and_never_imports_grilly(monkeypatch):
    import sys
    for name in [n for n in sys.modules if n == "grilly" or n.startswith("grilly.")]:
        monkeypatch.delitem(sys.modules, name)                   # importing any grilly opens the card
    assert V.available() in (True, False)
    assert "grilly" not in sys.modules


@card
def test_grilly2_equals_torch(net):
    W = V.fold(net.state_dict())
    frames = _frames(6, 144, 176, seed=7)
    on_card = V.Encoder("grilly", batch=4, weights=W).encode(frames)
    on_cpu = V.Encoder("torch", batch=4, weights=W).encode(frames)
    assert _rel(on_card, on_cpu) < 1e-4
