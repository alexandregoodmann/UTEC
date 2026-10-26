import gymnasium as gym
import numpy as np
from gymnasium import spaces
from coppeliasim_zmqremoteapi_client import RemoteAPIClient

from config import (
    COLS, ROWS, LAYERS, REWARD_PICK, PENALTY_INVALID,
    REWARD_COMPLETE, MAX_STEPS_PER_EPISODE
)


class DepalletizingEnv(gym.Env):
    # Protótipo: retirada virtual; não comanda a garra nem o ABB.
    metadata = {"render_modes": []}

    def __init__(self):
        super().__init__()
        self.client = RemoteAPIClient()
        self.sim = self.client.require("sim")
        self.sim.setStepping(True)

        self.n_cols = COLS * ROWS
        self.n_pieces = COLS * ROWS * LAYERS
        self.action_space = spaces.Discrete(self.n_cols)
        self.observation_space = spaces.Box(
            low=0.0, high=1.0, shape=(self.n_pieces + 1,),
            dtype=np.float32
        )

        self.handles = {}
        self.initial_positions = {}
        self.occupancy = np.ones(self.n_pieces, dtype=np.float32)
        self.steps = 0
        self.last_col = 0
        self.destination = [0.8, 0.0, 0.3]

        for k in range(LAYERS):
            for j in range(ROWS):
                for i in range(COLS):
                    name = f"Piece_{k}_{j}_{i}"
                    handle = self.sim.getObject("/" + name)
                    self.handles[(k, j, i)] = handle
                    self.initial_positions[(k, j, i)] = (
                        self.sim.getObjectPosition(handle, -1)
                    )

    def _idx(self, k, j, i):
        return k * ROWS * COLS + j * COLS + i

    def _get_obs(self):
        return np.concatenate((
            self.occupancy,
            np.array(
                [self.last_col / max(1, self.n_cols - 1)],
                dtype=np.float32
            )
        )).astype(np.float32)

    def reset(self, seed=None, options=None):
        super().reset(seed=seed)
        state = self.sim.getSimulationState()
        if state != self.sim.simulation_stopped:
            self.sim.stopSimulation()

        for key, handle in self.handles.items():
            self.sim.setObjectPosition(
                handle, -1, self.initial_positions[key]
            )

        self.occupancy[:] = 1.0
        self.steps = 0
        self.last_col = 0
        self.sim.startSimulation()
        self.sim.step()
        return self._get_obs(), {}

    def step(self, action):
        self.steps += 1
        action = int(action)
        j, i = divmod(action, COLS)

        top = None
        for k in reversed(range(LAYERS)):
            idx = self._idx(k, j, i)
            if self.occupancy[idx] > 0.5:
                top = (k, j, i, idx)
                break

        success = top is not None
        if success:
            k, j, i, idx = top
            handle = self.handles[(k, j, i)]
            # Retirada virtual; substituir por controlador ABB e garra.
            self.sim.setObjectPosition(handle, -1, self.destination)
            self.sim.step()
            self.occupancy[idx] = 0.0
            reward = REWARD_PICK - 0.2 * abs(action - self.last_col)
            self.last_col = action
        else:
            reward = PENALTY_INVALID

        terminated = bool(np.sum(self.occupancy) < 0.5)
        truncated = self.steps >= MAX_STEPS_PER_EPISODE and not terminated
        if terminated:
            reward += REWARD_COMPLETE

        return (
            self._get_obs(), float(reward), terminated, truncated,
            {"success": success}
        )

    def close(self):
        if self.sim.getSimulationState() != self.sim.simulation_stopped:
            self.sim.stopSimulation()
