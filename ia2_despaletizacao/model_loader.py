
import io
import torch
from stable_baselines3 import PPO

_torch_load_original = torch.load


def _torch_load_compat(f, *args, **kwargs):
    if hasattr(f, "read"):
        f = io.BytesIO(f.read())
    return _torch_load_original(f, *args, **kwargs)


def load_ppo_model(path, device="cpu"):
    torch.load = _torch_load_compat
    try:
        return PPO.load(path, device=device)
    finally:
        torch.load = _torch_load_original
