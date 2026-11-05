import gymnasium as gym
import numpy as np
from gymnasium import spaces
from coppeliasim_zmqremoteapi_client import RemoteAPIClient

from config import (
    COLS, GAP, LAYERS, MAX_STEPS_PER_EPISODE, PALLET_Z, PENALTY_INVALID_PLACE,
    PIECE_X, PIECE_Y, PIECE_Z, REWARD_PALLET_COMPLETE, REWARD_PLACE, ROWS
)


class PalletizingEnv(gym.Env):
    # Protótipo virtual; não comanda o ABB nem a garra.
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

        self.handles = []
        for k in range(LAYERS):
            for j in range(ROWS):
                for i in range(COLS):
                    self.handles.append(
                        self.sim.getObject(f"/Piece_{k}_{j}_{i}")
                    )

        self.occupancy = np.zeros(self.n_pieces, dtype=np.float32)
        self.placed_pieces = 0
        self.steps = 0
        self.last_col = 0
        self.source_center = [0.8, 0.0, 0.3]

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

    def _source_position(self, piece_index):
        k, remainder = divmod(piece_index, ROWS * COLS)
        j, i = divmod(remainder, COLS)
        return [
            self.source_center[0] + (i - (COLS - 1) / 2) * (PIECE_X + GAP),
            self.source_center[1] + (j - (ROWS - 1) / 2) * (PIECE_Y + GAP),
            self.source_center[2] + k * (PIECE_Z + GAP),
        ]

    def _pallet_position(self, k, j, i):
        return [
            (i - (COLS - 1) / 2) * (PIECE_X + GAP),
            (j - (ROWS - 1) / 2) * (PIECE_Y + GAP),
            PALLET_Z + PIECE_Z / 2 + k * (PIECE_Z + GAP),
        ]

    def reset(self, seed=None, options=None):
        super().reset(seed=seed)
        if self.sim.getSimulationState() != self.sim.simulation_stopped:
            self.sim.stopSimulation()

        for piece_index, handle in enumerate(self.handles):
            self.sim.setObjectPosition(
                handle, -1, self._source_position(piece_index)
            )

        self.occupancy[:] = 0.0
        self.placed_pieces = 0
        self.steps = 0
        self.last_col = 0
        self.sim.startSimulation()
        self.sim.step()
        return self._get_obs(), {}

    def step(self, action):
        self.steps += 1
        action = int(action)
        j, i = divmod(action, COLS)

        target = None
        for k in range(LAYERS):
            idx = self._idx(k, j, i)
            if self.occupancy[idx] < 0.5:
                target = (k, j, i, idx)
                break

        success = target is not None
        if success:
            k, j, i, idx = target
            handle = self.handles[self.placed_pieces]
            self.sim.setObjectPosition(
                handle, -1, self._pallet_position(k, j, i)
            )
            self.sim.step()
            self.occupancy[idx] = 1.0
            self.placed_pieces += 1
            reward = REWARD_PLACE - 0.2 * abs(action - self.last_col)
            self.last_col = action
        else:
            reward = PENALTY_INVALID_PLACE

        terminated = self.placed_pieces >= self.n_pieces
        truncated = self.steps >= MAX_STEPS_PER_EPISODE and not terminated
        if terminated:
            reward += REWARD_PALLET_COMPLETE

        return (
            self._get_obs(), float(reward), terminated, truncated,
            {"success": success, "placed_pieces": self.placed_pieces}
        )

    def close(self):
        if self.sim.getSimulationState() != self.sim.simulation_stopped:
            self.sim.stopSimulation()
