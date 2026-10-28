import time
from coppeliasim_zmqremoteapi_client import RemoteAPIClient

client = RemoteAPIClient()
sim = client.require("sim")
simIK = client.require("simIK")  # Módulo nativo de cinemática inversa

# --- CONFIGURAÇÃO DA CADEIA CINEMÁTICA ---
BASE_ROBO = "/UR10"
PONTA_ROBO = "/UR10/joint/link/joint/link/joint/link/joint/link/joint/link/joint/link" # link6

def inicializar_ambiente_ik():
    print("🔧 Configurando solucionador matemático de IK (API Atualizada)...")
    
    # 1. Obtém as referências físicas da cena
    base_handle = sim.getObject(BASE_ROBO)
    ponta_handle = sim.getObject(PONTA_ROBO)
    
    # 2. Cria o ambiente virtual de cálculo de IK
    ik_env = simIK.createEnvironment()
    ik_group = simIK.createGroup(ik_env)
    
    # Corrreção do AttributeError: Usa a função e constantes corretas da nova API
    simIK.setGroupCalculation(ik_env, ik_group, simIK.method_pseudo_inverse, 0.0, 10)
    
    # 3. Define os elementos da cadeia cinemática (Base -> Ponta)
    # Usamos constraint_pose para rastrear posição e orientação
    ik_element = simIK.addElementFromScene(ik_env, ik_group, base_handle, ponta_handle, -1, simIK.constraint_pose)
    
    # 4. Cria o alvo virtual em memória
    ik_target = simIK.createDummy(ik_env)
    
    # Sincroniza a posição inicial do alvo com a ponta real do robô
    pos_ponta = sim.getObjectPosition(ponta_handle, sim.handle_world)
    ori_ponta = sim.getObjectQuaternion(ponta_handle, sim.handle_world)
    
    simIK.setObjectPosition(ik_target, pos_ponta, sim.handle_world)
    simIK.setObjectQuaternion(ik_target, ori_ponta, sim.handle_world)
    
    # Vincula a ponta ao nosso alvo virtual
    simIK.setElementTargetDummy(ik_env, ik_group, ik_element, ik_target)
    
    print("✅ Ambiente IK inicializado com sucesso!")
    return ik_env, ik_group, ik_target, ponta_handle

def mover_para_coordenada(ik_env, ik_group, ik_target, pos_final, passos=80):
    """Interpola a posição do alvo no espaço e resolve as juntas a cada frame."""
    pos_inicial = simIK.getObjectPosition(ik_target, sim.handle_world)
    
    for i in range(1, passos + 1):
        t = i / passos
        
        pos_atual = [
            pos_inicial[j] + t * (pos_final[j] - pos_inicial[j])
            for j in range(3)
        ]
        
        # Move o alvo virtual no espaço tridimensional
        simIK.setObjectPosition(ik_target, pos_atual, sim.handle_world)
        
        # Executa o cálculo matemático para achar as posições das juntas e aplica na cena
        simIK.handleGroup(ik_env, ik_group, {"syncWorlds": True})
        
        # Avança o frame físico da simulação
        sim.step()

def esperar_frames(quantidade):
    for _ in range(quantidade):
        sim.step()

# --- EXECUÇÃO DA SIMULAÇÃO ---
sim.setStepping(True)
sim.startSimulation()

try:
    # Prepara o sistema de IK virtual
    ik_env, ik_group, ik_target, ponta = inicializar_ambiente_ik()
    
    print("🚀 Iniciando trajetórias espaciais (X, Y, Z)...")
    
    # 1. Mover sobre a caixa no pallet (Aproximação alta)
    mover_para_coordenada(ik_env, ik_group, ik_target, [-0.17, -0.67, 1.42], passos=60)
    esperar_frames(30)
    
    # 2. Descer até tocar o topo da caixa
    mover_para_coordenada(ik_env, ik_group, ik_target, [-0.17, -0.67, 1.15], passos=40)
    esperar_frames(40)
    print("📦 Ponto de contato atingido. Ativar ventosa aqui.")
    
    # 3. Subir com a caixa erguida
    mover_para_coordenada(ik_env, ik_group, ik_target, [-0.17, -0.67, 1.42], passos=40)
    esperar_frames(30)
    
    # 4. Transladar horizontalmente até a área de descarga
    mover_para_coordenada(ik_env, ik_group, ik_target, [0.55, 0.15, 1.42], passos=80)
    esperar_frames(30)
    
    # 5. Descer na plataforma/esteira de destino
    mover_para_coordenada(ik_env, ik_group, ik_target, [0.55, 0.15, 1.135], passos=40)
    esperar_frames(40)
    
    print("✅ Sequência de IK finalizada com sucesso.")

finally:
    sim.stopSimulation()
