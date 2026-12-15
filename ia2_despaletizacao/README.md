# Projeto IA II — Despaletização UR10 + CoppeliaSim + PPO

Este pacote contém um protótipo de despaletização virtual no CoppeliaSim,
com comunicação por ZeroMQ Remote API e um agente PPO com Stable-Baselines3.

## Importante
O `scene_setup.py` carrega o modelo UR10 fornecido com o CoppeliaSim, cria a palete e a
plataforma de descarga. Se o CoppeliaSim estiver instalado em outro local, defina
`COPPELIASIM_ROOT` para a pasta da instalação antes de executar o script. O ambiente gera
waypoints cartesianos de aproximação, retirada, elevação e descarga; o módulo `simIK`
resolve a cinemática inversa usando um TCP virtual com offset montado no flange do UR10.
O alvo da IK também é um dummy da cena, sincronizado pelo `simIK`, como exige
`addElementFromScene`.
A peça é temporariamente parentada a esse TCP para simular a pega. A cena padrão não inclui
uma ventosa física; isto não equivale a uma simulação validada de contato ou sucção.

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
4. Execute `python train_ppo.py` para treinar o modelo com o UR10; ao final, os gráficos de métricas e da curva de aprendizagem com perdas são salvos como `ppo_despaletizacao_training.png` e `ppo_despaletizacao_learning_loss.png`.
5. Execute `python evaluate.py` para avaliar a despaletização.

Não execute `scene_setup.py` várias vezes na mesma cena sem apagar os objetos antigos.

## Ações, trajetórias e recompensa
- Cada ação seleciona uma das nove colunas; o estado inclui ocupação, posição das seis juntas e posição cartesiana da ferramenta.
- A trajetória usa segmentos lineares interpolados no espaço cartesiano e IK por `simIK`; pontos inalcançáveis recebem penalidade.
- Para uma retirada válida, a recompensa é `10 - (1.0 × distância_m + 0.5 × tempo_simulado_s + 0.1 × esforço_proxy_rad)`. A conclusão acrescenta 20; ação sem peça recebe -5 e trajetória inalcançável recebe -8.
- `esforço_proxy_rad` é a soma dos deslocamentos angulares absolutos das juntas, não uma medição de torque ou energia do motor.

## Limitações
- A interpolação não faz planeamento de caminho com deteção/evitação de colisões.
- Os pesos da recompensa, a pose do robô e as posições de retirada/descarga devem ser calibrados para a cena.
- O modelo de treino anterior usa outro tamanho de observação; treine novamente antes de executar a avaliação.
- Valide limites articulares, colisões, ferramenta e controladores no simulador antes de interpretar os resultados como desempenho robótico.
