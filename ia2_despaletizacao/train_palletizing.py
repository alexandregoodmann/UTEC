from pathlib import Path

from stable_baselines3 import PPO
from stable_baselines3.common.env_checker import check_env

from config import TOTAL_TIMESTEPS
from palletizing_env import PalletizingEnv


MODEL_PATH = Path(__file__).resolve().with_name("ppo_paletizacao")


def main():
    env = PalletizingEnv()

    try:
        check_env(env, warn=True)
        model = PPO(
            "MlpPolicy",
            env,
            learning_rate=3e-4,
            n_steps=256,
            batch_size=64,
            gamma=0.99,
            verbose=1,
            seed=42,
        )

        print("A iniciar o treino da paletização...")
        model.learn(total_timesteps=TOTAL_TIMESTEPS)

        print("A guardar o modelo...")
        model.save(str(MODEL_PATH))

        model_file = MODEL_PATH.with_suffix(".zip")
        if not model_file.exists():
            raise FileNotFoundError(
                f"Modelo não encontrado: {model_file.resolve()}"
            )

        PPO.load(str(MODEL_PATH), device="cpu")
        print("Modelo de paletização guardado e validado!")
        print(f"Ficheiro: {model_file.resolve()}")
        print(f"Tamanho: {model_file.stat().st_size} bytes")
    finally:
        env.close()


if __name__ == "__main__":
    main()
