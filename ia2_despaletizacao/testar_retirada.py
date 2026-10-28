import time
import os

os.system("cls" if os.name == "nt" else "clear")

from coppeliasim_zmqremoteapi_client import RemoteAPIClient


client = RemoteAPIClient()
sim = client.require("sim")
sim_ik = client.require("simIK")

BASE_ROBO = "/UR10"
PONTA_ROBO = (
    "/UR10/joint/link/joint/link/joint/link/joint/link/"
    "joint/link/joint/link/connection/suctionPad"
)
PASSOS = 80
ATRASO_POR_PASSO = 0.05
ORIENTACAO_FERRAMENTA_PARA_BAIXO = [0.0, 1.0, 0.0, 0.0]


def mover_para_coordenada(ik_env, ik_group, alvo_ik, posicao_final):
    posicao_inicial = sim.getObjectPosition(alvo_ik, sim.handle_world)

    for passo in range(1, PASSOS + 1):
        proporcao = passo / PASSOS
        posicao = [
            posicao_inicial[eixo]
            + proporcao * (posicao_final[eixo] - posicao_inicial[eixo])
            for eixo in range(3)
        ]

        sim.setObjectPosition(alvo_ik, posicao, sim.handle_world)
        sim_ik.handleGroup(ik_env, ik_group, {"syncWorlds": True})
        sim.step()
        time.sleep(ATRASO_POR_PASSO)


def inicializar_ik(alvo_ik):
    base = sim.getObject(BASE_ROBO)
    ponta = sim.getObject(PONTA_ROBO)

    ik_env = sim_ik.createEnvironment()
    ik_group = sim_ik.createGroup(ik_env)
    sim_ik.setGroupCalculation(
        ik_env, ik_group, sim_ik.method_pseudo_inverse, 0.0, 10
    )
    posicao_inicial = sim.getObjectPosition(ponta, sim.handle_world)

    sim.setObjectPosition(alvo_ik, posicao_inicial, sim.handle_world)
    sim_ik.addElementFromScene(
        ik_env, ik_group, base, ponta, alvo_ik, sim_ik.constraint_pose
    )
    sim.setObjectQuaternion(
        alvo_ik, ORIENTACAO_FERRAMENTA_PARA_BAIXO, sim.handle_world
    )

    sim.setObjectPosition(
        alvo_ik, ponta, [0.2, 0.2, -0.31]
    )
    ponto_sugerido = sim.getObjectPosition(alvo_ik, sim.handle_world)
    sim.setObjectPosition(alvo_ik, posicao_inicial, sim.handle_world)

    return ik_env, ik_group, posicao_inicial, ponto_sugerido


sim.setStepping(True)
sim.startSimulation()

alvo_ik = None
try:
    alvo_ik = sim.createDummy(0.01)
    (
        ik_env,
        ik_group,
        posicao_inicial,
        ponto_sugerido,
    ) = inicializar_ik(alvo_ik)

    print(f"Posição atual da ponta: {posicao_inicial}")
    print(f"Ponto de destino: {ponto_sugerido}")
    time.sleep(2)
    mover_para_coordenada(ik_env, ik_group, alvo_ik, ponto_sugerido)
    print("Movimento concluído.")
finally:
    if alvo_ik is not None:
        sim.removeObject(alvo_ik)
    sim.stopSimulation()
