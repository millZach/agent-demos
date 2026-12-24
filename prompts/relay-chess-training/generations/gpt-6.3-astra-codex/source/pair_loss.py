"""Two ways to train on moves whose preference changes across a position pair.

Rows come in pairs. The first column in each row is its own preferred move.
The second column is the competing move. The joint loss can place extra
pressure on the hard half of the pair. The independent loss has the same
gradient at zero margins. The original CPU checks exercise both properties.
"""

import math

import torch
from torch.nn import functional as F


def margins(logits):
    z = logits[:, :2].float().view(-1, 2, 2)
    return z[:, :, 0] - z[:, :, 1]


def penalties(d):
    x = 1 - d.float()
    joint = torch.logsumexp(torch.cat((torch.zeros_like(x[:, :1]), x), dim=1), dim=1)
    independent = F.softplus(x).mean(dim=1) * (
        2.0 * (1.0 + math.e) / (1.0 + 2.0 * math.e)
    )
    return joint, independent


def smoke():
    torch.set_num_threads(1)
    # Centered and isolated errors, simultaneous errors and logits of extreme magnitude.
    d = torch.tensor(
        [
            [0.0, 0.0],
            [6.0, -3.0],
            [-3.0, 6.0],
            [0.0, 8.0],
            [0.0, -8.0],
            [1.0e4, -1.0e4],
        ],
        requires_grad=True,
    )
    j, s = penalties(d)
    gj = torch.autograd.grad(j.sum(), d, retain_graph=True)[0]
    gs = torch.autograd.grad(s.sum(), d)[0]
    assert torch.allclose(gj[0], gs[0], rtol=1.0e-6)
    assert gj[1, 1] < gj[1, 0] <= 0 and j[1] == j[2]
    assert torch.allclose(gj[1], gj[2].flip(0))
    assert (gj <= 0).all() and torch.isfinite(gj).all() and torch.isfinite(j).all()
    assert gj[3, 0] < gj[4, 0] and gs[3, 0] == gs[4, 0]
    t = torch.tensor(
        [[4.0, 2.0, 6.0], [3.0, -3.0, -5.0], [0.0, 1.0, 2.0], [5.0, -3.0, 4.0]]
    )
    assert torch.equal(margins(t), torch.tensor([[2.0, 6.0], [-1.0, 8.0]]))
    print("LOSS_TESTS_OK", len(d), gj[0].tolist(), gj[1].tolist(), flush=True)


if __name__ == "__main__":
    smoke()
