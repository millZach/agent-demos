"""Raw light in parts of a picture: python src/meadow_levels.py <exr> [<exr> ...] -> mean colour in a 6 x 4 grid of boxes, brightness only, then colour of the top row"""
import sys, os; sys.path.insert(0, "src"); import post, numpy as np
for p in sys.argv[1:]:
    x = np.asarray(post.load(p))[..., :3]; H, W = x.shape[:2]; B = x[:H // 4 * 4, :W // 6 * 6].reshape(4, H // 4, 6, W // 6, 3).mean((1, 3)); print(os.path.basename(p)); print((B @ [.21, .72, .07]).round(2)); print("top row colour", (B[0] / B[0].mean(-1, keepdims=True)).round(2).tolist())
