import os
import time
from pathlib import Path


os.system("cls" if os.name == "nt" else "clear")

DELAY_PER_PICK_SECONDS = 1.0


def main():
    model_path = Path(__file__).resolve().with_name("ppo_despaletizacao.zip")

    if not model_path.exists():
        print(f"Modelo não encontrado em '{model_path.name}'.")
        print("Treine o agente primeiro com: python train_ppo.py")
        return 1

    try:
        from model_loader import load_ppo_model
        from depalletizing_env import DepalletizingEnv
    except ModuleNotFoundError:
        print("Dependências ausentes. Instale-as com:")
        print("python -m pip install -r requirements.txt")
        return 1

    try:
        model = load_ppo_model("ppo_despaletizacao.zip", device="cpu")
    except Exception as exc:
        print(f"Não foi possível carregar o modelo '{model_path.name}'.")
        print("O arquivo pode estar corrompido ou incompatível. Treine e salve um novo modelo com: python train_ppo.py")
        print(f"Detalhes: {exc}")
        return 1

    try:
        env = DepalletizingEnv()
    except Exception as exc:
        print("Não foi possível conectar ao CoppeliaSim ou inicializar a cena.")
        print("Verifique se o CoppeliaSim está aberto e se a cena contém a palete.")
        print(f"Detalhes: {exc}")
        return 1

    try:
        obs, info = env.reset()
        total_reward = 0.0
        successful_picks = 0
        terminated = truncated = False

        while not (terminated or truncated):
            action, _ = model.predict(obs, deterministic=True)
            obs, reward, terminated, truncated, info = env.step(action)
            total_reward += reward
            successful_picks += int(info["success"])
            if info["success"]:
                time.sleep(DELAY_PER_PICK_SECONDS)

        print("Retiradas virtuais:", successful_picks)
        print("Recompensa total:", round(total_reward, 3))
        print("Tarefa concluída:", terminated)
        print("Limite de passos atingido:", truncated)
        return 0
    except Exception as exc:
        print(f"Erro durante a execução da simulação: {exc}")
        return 1
    finally:
        env.close()


if __name__ == "__main__":
    raise SystemExit(main())
