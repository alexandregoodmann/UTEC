
import io
import torch
from stable_baselines3 import PPO

# Guarda a função original
torch_load_original = torch.load

# Faz a leitura através de um fluxo em memória
def torch_load_compatível(f, *args, **kwargs):
    if hasattr(f, "read"):
        f = io.BytesIO(f.read())
    return torch_load_original(f, *args, **kwargs)

# Aplica a correção antes de carregar o modelo
torch.load = torch_load_compatível

try:
    modelo = PPO.load("ppo_despaletizacao.zip", device="cpu")
    print("Modelo carregado com sucesso!")
except Exception as erro:
    print("Falha ao carregar:", repr(erro))
finally:
    torch.load = torch_load_original
