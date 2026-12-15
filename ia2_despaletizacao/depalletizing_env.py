import gymnasium as gym
import numpy as np
from gymnasium import spaces
from coppeliasim_zmqremoteapi_client import RemoteAPIClient

from config import (
    COLS,
    DESTINATION_POSITION,
    LAYERS,
    MAX_STEPS_PER_EPISODE,
    OBSERVATION_POSITION_MAX,
    OBSERVATION_POSITION_MIN,
    PENALTY_INVALID,
    PENALTY_UNREACHABLE,
    REWARD_COMPLETE,
    REWARD_PICK,
    ROUTE_DISTANCE_WEIGHT,
    ROUTE_EFFORT_WEIGHT,
    ROUTE_TIME_WEIGHT,
    ROWS,
)
from robot_controller import TrajectoryPlanningError, UR10TrajectoryController


class DepalletizingEnv(gym.Env):
    metadata = {"render_modes": []}

    def __init__(self):
        super().__init__()
        self.client = RemoteAPIClient()
        self.sim = self.client.require("sim")
        self.sim_ik = self.client.require("simIK")
        self.sim.setStepping(True)

        self.n_cols = COLS * ROWS
        self.n_pieces = COLS * ROWS * LAYERS
        self.action_space = spaces.Discrete(self.n_cols)
        observation_size = self.n_pieces + 12 + 3 + 1
        self.observation_space = spaces.Box(
            low=np.concatenate((
                np.zeros(self.n_pieces, dtype=np.float32),
                -np.ones(16, dtype=np.float32),
            )),
            high=np.ones(observation_size, dtype=np.float32),
            dtype=np.float32,
        )

        self.handles = {}
        self.initial_positions = {}
        self.initial_parents = {}
        for k in range(LAYERS):
            for j in range(ROWS):
                for i in range(COLS):
                    name = f"Piece_{k}_{j}_{i}"
                    handle = self.sim.getObject("/" + name)
                    key = (k, j, i)
                    self.handles[key] = handle
                    self.initial_positions[key] = self.sim.getObjectPosition(
                        handle, self.sim.handle_world
                    )
                    self.initial_parents[key] = self.sim.getObjectParent(handle)

        self.robot = UR10TrajectoryController(self.sim, self.sim_ik)
        self.occupancy = np.ones(self.n_pieces, dtype=np.float32)
        self.steps = 0
        self.last_col = 0
        self.episode_distance_m = 0.0
        self.episode_simulated_time_s = 0.0
        self.episode_joint_effort_proxy_rad = 0.0

    def _idx(self, k, j, i):
        return k * ROWS * COLS + j * COLS + i

    def _get_obs(self):
        joint_positions = np.asarray(self.robot.joint_positions())
        joint_features = np.stack(
            (np.sin(joint_positions), np.cos(joint_positions)), axis=1
        ).reshape(-1)

        low = np.asarray(OBSERVATION_POSITION_MIN, dtype=np.float32)
        high = np.asarray(OBSERVATION_POSITION_MAX, dtype=np.float32)
        tool_position = np.asarray(self.robot.tool_position(), dtype=np.float32)
        normalized_position = (
            2.0 * (tool_position - low) / (high - low) - 1.0
        )
        normalized_position = np.clip(normalized_position, -1.0, 1.0)
        normalized_last_col = (
            2.0 * self.last_col / max(1, self.n_cols - 1) - 1.0
        )

        return np.concatenate((
            self.occupancy,
            joint_features.astype(np.float32),
            normalized_position.astype(np.float32),
            np.array([normalized_last_col], dtype=np.float32),
        )).astype(np.float32)

    def reset(self, seed=None, options=None):
        super().reset(seed=seed)
        if self.sim.getSimulationState() != self.sim.simulation_stopped:
            self.sim.stopSimulation()

        for key, handle in self.handles.items():
            self.sim.setObjectParent(
                handle, self.initial_parents[key], True
            )
            self.sim.setObjectPosition(
                handle, self.sim.handle_world, self.initial_positions[key]
            )

        self.robot.reset()
        self.occupancy[:] = 1.0
        self.steps = 0
        self.last_col = 0
        self.episode_distance_m = 0.0
        self.episode_simulated_time_s = 0.0
        self.episode_joint_effort_proxy_rad = 0.0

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
        route_metrics = {
            "distance_m": 0.0,
            "simulated_time_s": 0.0,
            "joint_effort_proxy_rad": 0.0,
        }
        trajectory_error = None

        if success:
            k, j, i, idx = top
            handle = self.handles[(k, j, i)]
            try:
                route_metrics = self.robot.execute_pick_and_place(
                    handle,
                    self.sim.getObjectPosition(handle, self.sim.handle_world),
                    DESTINATION_POSITION,
                )
            except TrajectoryPlanningError as exc:
                success = False
                trajectory_error = str(exc)
                reward = PENALTY_UNREACHABLE
            else:
                self.occupancy[idx] = 0.0
                self.last_col = action
                route_cost = (
                    ROUTE_DISTANCE_WEIGHT * route_metrics["distance_m"]
                    + ROUTE_TIME_WEIGHT
                    * route_metrics["simulated_time_s"]
                    + ROUTE_EFFORT_WEIGHT
                    * route_metrics["joint_effort_proxy_rad"]
                )
                reward = REWARD_PICK - route_cost
                self.episode_distance_m += route_metrics["distance_m"]
                self.episode_simulated_time_s += route_metrics[
                    "simulated_time_s"
                ]
                self.episode_joint_effort_proxy_rad += route_metrics[
                    "joint_effort_proxy_rad"
                ]
        else:
            reward = PENALTY_INVALID
            self.sim.step()

        terminated = bool(np.sum(self.occupancy) < 0.5)
        truncated = self.steps >= MAX_STEPS_PER_EPISODE and not terminated
        if terminated:
            reward += REWARD_COMPLETE

        info = {
            "success": success,
            **route_metrics,
            "episode_distance_m": self.episode_distance_m,
            "episode_simulated_time_s": self.episode_simulated_time_s,
            "episode_joint_effort_proxy_rad": (
                self.episode_joint_effort_proxy_rad
            ),
        }
        if trajectory_error is not None:
            info["trajectory_error"] = trajectory_error

        return (
            self._get_obs(),
            float(reward),
            terminated,
            truncated,
            info,
        )

    def close(self):
        if self.sim.getSimulationState() != self.sim.simulation_stopped:
            self.sim.stopSimulation()
        self.robot.close()
