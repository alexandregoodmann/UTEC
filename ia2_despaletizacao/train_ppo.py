
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from stable_baselines3 import PPO
from stable_baselines3.common.callbacks import BaseCallback
from stable_baselines3.common.env_checker import check_env
from stable_baselines3.common.monitor import Monitor

from depalletizing_env import DepalletizingEnv
from config import TOTAL_TIMESTEPS
from model_loader import load_ppo_model


MODEL_PATH = Path(__file__).resolve().with_name("ppo_despaletizacao")


class TrainingLossCallback(BaseCallback):
    def __init__(self):
        super().__init__()
        self.update_timesteps = []
        self.policy_losses = []
        self.value_losses = []
        self.last_update = 0

    def _on_step(self):
        return True

    def _on_rollout_start(self):
        self._capture_latest_losses()

    def _on_training_end(self):
        self._capture_latest_losses()

    def _capture_latest_losses(self):
        update = self.model._n_updates
        if update <= self.last_update:
            return

        metrics = self.logger.name_to_value
        required_metrics = (
            "train/policy_gradient_loss",
            "train/value_loss",
        )
        missing_metrics = [key for key in required_metrics if key not in metrics]
        if missing_metrics:
            raise RuntimeError(
                f"Metricas de perda ausentes no logger PPO: {missing_metrics}"
            )

        self.update_timesteps.append(self.model.num_timesteps)
        self.policy_losses.append(metrics["train/policy_gradient_loss"])
        self.value_losses.append(metrics["train/value_loss"])
        self.last_update = update


def _episode_timesteps(episode_lengths):
    timesteps = []
    elapsed_steps = 0
    for episode_length in episode_lengths:
        elapsed_steps += episode_length
        timesteps.append(elapsed_steps)
    return timesteps


def _rolling_mean(values, window):
    return [
        sum(values[max(0, i - window + 1):i + 1])
        / len(values[max(0, i - window + 1):i + 1])
        for i in range(len(values))
    ]


def save_training_chart(episode_rewards, episode_lengths, chart_path):
    if not episode_rewards:
        raise RuntimeError("Nenhum episodio foi concluido durante o treino.")
    if len(episode_rewards) != len(episode_lengths):
        raise ValueError("As metricas de recompensa e duracao nao correspondem.")

    timesteps = _episode_timesteps(episode_lengths)
    window = min(20, len(episode_rewards))
    rolling_rewards = _rolling_mean(episode_rewards, window)

    figure, (reward_axis, length_axis) = plt.subplots(
        2, 1, figsize=(10, 8), sharex=True
    )
    try:
        reward_axis.scatter(
            timesteps, episode_rewards, alpha=0.45, s=14,
            label="Recompensa por episodio"
        )
        reward_axis.plot(
            timesteps, rolling_rewards, color="tab:red", linewidth=2,
            label=f"Media movel ({window} episodios)"
        )
        reward_axis.set_ylabel("Recompensa acumulada")
        reward_axis.set_title("Metricas de treinamento PPO")
        reward_axis.grid(True, alpha=0.3)
        reward_axis.legend()

        length_axis.plot(timesteps, episode_lengths, color="tab:green")
        length_axis.set_xlabel("Passos de treinamento")
        length_axis.set_ylabel("Passos por episodio")
        length_axis.grid(True, alpha=0.3)

        figure.tight_layout()
        figure.savefig(chart_path, dpi=150)
    finally:
        plt.close(figure)


def save_learning_loss_chart(
    episode_rewards,
    episode_lengths,
    update_timesteps,
    policy_losses,
    value_losses,
    chart_path,
):
    if not episode_rewards:
        raise RuntimeError("Nenhum episodio foi concluido durante o treino.")
    if not update_timesteps:
        raise RuntimeError("O PPO nao registrou atualizacoes de perda.")
    if not (
        len(update_timesteps) == len(policy_losses) == len(value_losses)
    ):
        raise ValueError("As metricas de perda nao correspondem.")

    episode_steps = _episode_timesteps(episode_lengths)
    window = min(20, len(episode_rewards))
    rolling_rewards = _rolling_mean(episode_rewards, window)

    figure, (reward_axis, policy_axis, value_axis) = plt.subplots(
        3, 1, figsize=(10, 11), sharex=True
    )
    try:
        reward_axis.scatter(
            episode_steps, episode_rewards, alpha=0.4, s=14,
            label="Recompensa por episodio"
        )
        reward_axis.plot(
            episode_steps, rolling_rewards, color="tab:red", linewidth=2,
            label=f"Media movel ({window} episodios)"
        )
        reward_axis.set_ylabel("Recompensa acumulada")
        reward_axis.set_title("Curva de aprendizagem e perdas do PPO")
        reward_axis.grid(True, alpha=0.3)
        reward_axis.legend()

        policy_axis.plot(
            update_timesteps, policy_losses, color="tab:purple"
        )
        policy_axis.set_ylabel("Perda da politica")
        policy_axis.grid(True, alpha=0.3)

        value_axis.plot(update_timesteps, value_losses, color="tab:orange")
        value_axis.set_xlabel("Passos de treinamento")
        value_axis.set_ylabel("Perda da funcao de valor")
        value_axis.grid(True, alpha=0.3)

        figure.tight_layout()
        figure.savefig(chart_path, dpi=150)
    finally:
        plt.close(figure)


def main():
    env = DepalletizingEnv()

    try:
        check_env(env, warn=True)
        monitored_env = Monitor(env)

        model = PPO(
            "MlpPolicy",
            monitored_env,
            learning_rate=3e-4,
            n_steps=256,
            batch_size=64,
            gamma=0.99,
            verbose=1,
            seed=42,
        )

        loss_callback = TrainingLossCallback()
        print("A iniciar o treino...")
        model.learn(
            total_timesteps=TOTAL_TIMESTEPS,
            callback=loss_callback,
        )

        chart_path = MODEL_PATH.with_name(
            f"{MODEL_PATH.name}_training.png"
        )
        save_training_chart(
            monitored_env.get_episode_rewards(),
            monitored_env.get_episode_lengths(),
            chart_path,
        )
        print(f"Grafico de treinamento: {chart_path.resolve()}")

        learning_loss_chart_path = MODEL_PATH.with_name(
            f"{MODEL_PATH.name}_learning_loss.png"
        )
        save_learning_loss_chart(
            monitored_env.get_episode_rewards(),
            monitored_env.get_episode_lengths(),
            loss_callback.update_timesteps,
            loss_callback.policy_losses,
            loss_callback.value_losses,
            learning_loss_chart_path,
        )
        print(
            "Grafico de curva de aprendizagem e perdas: "
            f"{learning_loss_chart_path.resolve()}"
        )

        print("A guardar o modelo...")
        model.save(str(MODEL_PATH))

        # Confirmar que o modelo guardado é válido
        model_file = MODEL_PATH.with_suffix(".zip")

        if not model_file.exists():
            raise FileNotFoundError(
                f"Modelo não encontrado: {model_file.resolve()}"
            )

        load_ppo_model(str(model_file), device="cpu")

        print("Modelo guardado e validado!")
        print(f"Ficheiro: {model_file.resolve()}")
        print(f"Tamanho: {model_file.stat().st_size} bytes")

    finally:
        env.close()


if __name__ == "__main__":
    main()
