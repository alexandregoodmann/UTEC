# Projeto IA II — Despaletização ABB + CoppeliaSim + PPO

Este pacote contém protótipos para paletização e despaletização virtuais no CoppeliaSim,
com comunicação por ZeroMQ Remote API e agentes PPO com Stable-Baselines3.

## Importante
Esta versão é um protótipo de software. As operações de paletização e despaletização são
virtuais; as peças são movidas diretamente para suas posições, sem controlar as juntas do
ABB nem implementar agarramento físico. O controlador depende do modelo ABB, das juntas,
da ferramenta e da cinemática inversa.

## Requisitos
- CoppeliaSim instalado e aberto.
- Python 3.10+ recomendado.
- Serviço ZeroMQ Remote API disponível no CoppeliaSim.

## Instalação (Windows)
Abra o terminal nesta pasta:

```
powershell
python -m venv .venv 
.venv\Scripts\activate
python -m pip install -r requirements.txt
```

## Passos
1. Abra uma cena limpa no CoppeliaSim e deixe a simulação parada.
2. Execute `python scene_setup.py` para criar uma palete com 27 peças.
3. Execute `python test_connection.py` para testar a conexão.
4. Execute `python train_ppo.py` para treinar o modelo de despaletização.
5. Execute `python evaluate.py` para avaliar a despaletização.
6. Execute `python train_palletizing.py` para treinar o modelo de paletização.
7. Execute `python evaluate_palletizing.py` para avaliar a paletização.

Não execute `scene_setup.py` várias vezes na mesma cena sem apagar os objetos antigos.

## Limitações
- A paletização e a retirada são virtuais; não há controlo de trajetória nem da garra.
- O ABB precisa ser importado e configurado separadamente.
- O destino e as dimensões devem ser ajustados à cena.
- Antes de reportar desempenho robótico, implemente e valide o controlador físico simulado.
