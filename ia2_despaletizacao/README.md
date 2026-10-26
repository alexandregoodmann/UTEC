# Projeto IA II — Despaletização ABB + CoppeliaSim + PPO

Este pacote contém um protótipo inicial para criar uma palete regular no CoppeliaSim,
comunicar por ZeroMQ Remote API e treinar um agente PPO com Stable-Baselines3.

## Importante
Esta versão é um protótipo de software. A retirada é virtual (a peça selecionada é movida
para uma posição de destino); ainda não controla as juntas do ABB nem implementa agarramento
físico realista. O controlador depende do modelo ABB, das juntas, da ferramenta e da cinemática inversa.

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
4. Execute `python train_ppo.py` para treinar PPO.
5. Execute `python evaluate.py` para avaliar um episódio.

Não execute `scene_setup.py` várias vezes na mesma cena sem apagar os objetos antigos.

## Limitações
- A retirada é virtual; não há controlo de trajetória nem da garra.
- O ABB precisa ser importado e configurado separadamente.
- O destino e as dimensões devem ser ajustados à cena.
- Antes de reportar desempenho robótico, implemente e valide o controlador físico simulado.
