# Projeto IA II — Despaletização ABB + CoppeliaSim + PPO

Este pacote contém um protótipo de despaletização virtual no CoppeliaSim,
com comunicação por ZeroMQ Remote API e um agente PPO com Stable-Baselines3.

## Importante
Esta versão é um protótipo de software. A retirada das peças é virtual: elas são movidas
diretamente para suas posições de destino, sem controlar as juntas do ABB nem implementar
agarramento físico. Um controlador físico dependerá do modelo ABB, das juntas, da ferramenta
e da cinemática inversa.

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
4. Execute `python train_ppo.py` para treinar o modelo de despaletização; ao final, os gráficos de métricas e da curva de aprendizagem com perdas da política e da função de valor são salvos como `ppo_despaletizacao_training.png` e `ppo_despaletizacao_learning_loss.png`.
5. Execute `python evaluate.py` para avaliar a despaletização.

Não execute `scene_setup.py` várias vezes na mesma cena sem apagar os objetos antigos.

## Limitações
- A retirada é virtual; não há controlo de trajetória nem da garra.
- O ABB precisa ser importado e configurado separadamente.
- O destino e as dimensões devem ser ajustados à cena.
- Antes de reportar desempenho robótico, implemente e valide o controlador físico simulado.
