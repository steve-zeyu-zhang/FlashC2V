"""PyTorch 2.9 runs bf16 Conv3d very slowly. The patch embedding of the Qwen vision towers has kernel = stride and gets one patch per
row, so it is a matrix product; this replaces the convolution by that product with the same weights."""
import types

import torch.nn.functional as F


def linear_patch_embed(module) -> None:
    conv = module.proj
    if tuple(conv.kernel_size) != tuple(conv.stride) or any(conv.padding) or conv.groups != 1:
        raise ValueError("the patch embedding is not a plain matrix product")

    def forward(self, hidden_states):
        w, b = self.proj.weight, self.proj.bias
        return F.linear(hidden_states.to(w.dtype).reshape(-1, w[0].numel()), w.reshape(w.shape[0], -1), b)

    module.forward = types.MethodType(forward, module)
