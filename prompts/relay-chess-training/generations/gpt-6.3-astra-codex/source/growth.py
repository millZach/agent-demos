"""Preserve the function of a chess network when adding channels and blocks.

These are the Relay tower and the growth operation used in the training run.
The test takes pre-encoded planes and compares every output before the legal
move mask. It needs PyTorch on CPU. There are no engine or weight downloads.
"""

import argparse

import torch
from torch import nn
from torch.nn import functional as F


class Conv(nn.Module):
    def __init__(self, ci, co, k=3, activation=True):
        super().__init__()
        self.activation = activation
        self.conv = nn.Conv2d(ci, co, k, padding=k // 2, bias=False)
        self.norm = nn.BatchNorm2d(co, eps=1e-5, momentum=0.04)
        nn.init.kaiming_normal_(self.conv.weight, mode="fan_in", nonlinearity="relu")

    def forward(self, x):
        x = self.norm(self.conv(x))
        return F.relu(x) if self.activation else x


class Residual(nn.Module):
    def __init__(self, c, excite):
        super().__init__()
        self.a = Conv(c, c)
        self.b = Conv(c, c, activation=False)
        self.s1 = nn.Linear(c, excite)
        self.s2 = nn.Linear(excite, 2 * c)
        nn.init.constant_(self.b.norm.weight, 0.65)
        nn.init.zeros_(self.s2.bias)

    def forward(self, x):
        z = self.b(self.a(x))
        v = self.s2(F.relu(self.s1(z.mean((2, 3)))))
        g, b = v.chunk(2, 1)
        return F.relu(x + z * g.sigmoid()[:, :, None, None] + b[:, :, None, None])


class Net(nn.Module):
    def __init__(self, width=128, depth=10, excite=32, value_channels=32, hidden=128):
        super().__init__()
        self.cfg = {
            "width": width,
            "depth": depth,
            "excite": excite,
            "value_channels": value_channels,
            "hidden": hidden,
        }
        self.input = Conv(112, width)
        self.tower = nn.ModuleList([Residual(width, excite) for _ in range(depth)])
        self.policy1 = Conv(width, width)
        self.policy = nn.Conv2d(width, 80, 3, padding=1, bias=True)
        self.value = Conv(width, value_channels, k=1)
        self.fc1 = nn.Linear(64 * value_channels, hidden)
        self.fc2 = nn.Linear(hidden, 3)

    def forward(self, planes):
        x = self.input(planes)
        for block in self.tower:
            x = block(x)
        policy = self.policy(self.policy1(x)).flatten(1)
        outcomes = self.fc2(F.relu(self.fc1(self.value(x).flatten(1))))
        return policy, outcomes


def transfer(old, width, depth, seed):
    torch.manual_seed(seed)
    shape = dict(old.cfg)
    w = shape["width"]
    l = shape["depth"]
    assert w <= width <= 2 * w and depth >= l
    shape.update(width=width, depth=depth)
    new = Net(**shape)
    repeats = torch.randperm(w)[: width - w]
    channel = torch.cat([torch.arange(w), repeats])
    counts = channel.bincount(minlength=w).float()

    def apply_weight(source, output=None, inputs=False):
        arr = source.detach().clone()
        if output is not None:
            arr = arr[output].clone()
        if inputs:
            a = arr[:, channel].clone()
            scale = counts[channel].reshape(1, -1, *([1] * (arr.ndim - 2)))
            a.div_(scale)
            if len(repeats):
                delta = torch.randn_like(a[:, w:]) * arr.std() * 0.015
                a[:, w:] += delta
                a[:, repeats] -= delta
                assert (a[:, w:] + a[:, repeats] - arr[:, repeats]).abs().max() < 1e-6
            arr = a
        return arr

    def conv(a, b, wide_in=True, wide_out=True):
        dst = channel if wide_out else None
        b.conv.weight.copy_(apply_weight(a.conv.weight, dst, wide_in))
        for k in ("running_mean", "running_var", "weight", "bias"):
            v = getattr(a.norm, k)
            getattr(b.norm, k).copy_(v[channel] if wide_out else v)
        b.norm.num_batches_tracked.copy_(a.norm.num_batches_tracked)

    layers = [(i * depth) // l for i in range(l)]
    with torch.no_grad():
        conv(old.input, new.input, False, True)
        for i, j in enumerate(layers):
            a, b = old.tower[i], new.tower[j]
            conv(a.a, b.a)
            conv(a.b, b.b)
            b.s1.weight.copy_(apply_weight(a.s1.weight, None, True))
            b.s1.bias.copy_(a.s1.bias)
            se = torch.cat([channel, channel + w])
            b.s2.weight.copy_(a.s2.weight[se])
            b.s2.bias.copy_(a.s2.bias[se])
        for j, b in enumerate(new.tower):
            if j not in layers:
                b.b.norm.weight.zero_()
                b.b.norm.bias.zero_()
                b.s1.bias.zero_()
                b.s2.bias.zero_()
        conv(old.policy1, new.policy1)
        new.policy.weight.copy_(apply_weight(old.policy.weight, None, True))
        new.policy.bias.copy_(old.policy.bias)
        conv(old.value, new.value, True, False)
        new.fc1.load_state_dict(old.fc1.state_dict())
        new.fc2.load_state_dict(old.fc2.state_dict())
    return new.eval(), {
        "seed": seed,
        "layer_indices": layers,
        "channels": channel.tolist(),
    }


@torch.no_grad()
def check(full=False):
    """Compare both heads on seeded inputs. This checks algebra, not playing strength."""
    torch.set_num_threads(1)
    torch.manual_seed(279001)
    width, depth, after, blocks = (256, 20, 320, 24) if full else (24, 3, 32, 5)
    model = Net(width, depth).eval()
    planes = torch.rand((2, 112, 8, 8))
    # Exercise nondefault normalization and nonzero squeeze-and-excitation biases.
    for module in model.modules():
        if isinstance(module, nn.BatchNorm2d):
            module.running_mean.uniform_(-0.05, 0.05)
            module.running_var.uniform_(0.95, 1.05)
        if isinstance(module, Residual):
            module.s2.bias.uniform_(-0.03, 0.03)
    original = [t.clone() for t in model(planes)]
    identical, _ = transfer(model, width, depth, 330613)
    for key, tensor in model.state_dict().items():
        if not torch.equal(tensor, identical.state_dict()[key]):
            raise ValueError("Unchanged shape failed at " + key)
    del identical
    bigger, spec = transfer(model, after, blocks, 330613)
    counts = tuple(sum(p.numel() for p in net.parameters()) for net in (model, bigger))
    if full and counts != (25420051, 46769811):
        raise ValueError(counts)
    if len(spec["channels"]) != after or len(set(spec["layer_indices"])) != depth:
        raise ValueError("Channel or layer mapping changed")
    print("Trainable parameters", *counts)
    for name, small, large in zip(
        ("move", "outcome"), original, bigger(planes), strict=True
    ):
        left = small.softmax(1)
        right = large.softmax(1)
        torch.testing.assert_close(left, right, rtol=1e-4, atol=1e-5)
        torch.testing.assert_close(left.argmax(1), right.argmax(1))
        print(name, "largest probability difference", float((left - right).abs().max()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--full", action="store_true", help="Use the two original tower sizes"
    )
    check(parser.parse_args().full)
