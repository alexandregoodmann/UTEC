import math

import numpy as np

from config import (
    MAX_CARTESIAN_STEP,
    PIECE_Z,
    ROUTE_CLEARANCE,
    UR10_BASE_PATH,
    UR10_FLANGE_PATH,
    UR10_TCP_OFFSET,
    UR10_TOOL_ORIENTATION,
)


class TrajectoryPlanningError(RuntimeError):
    pass


class UR10TrajectoryController:
    def __init__(self, sim, sim_ik):
        self.sim = sim
        self.sim_ik = sim_ik
        self.base = sim.getObject(UR10_BASE_PATH)
        self.flange = sim.getObject(UR10_FLANGE_PATH)
        self.tip = sim.createDummy(0.01)
        sim.setObjectAlias(self.tip, "UR10_TCP")
        sim.setObjectParent(self.tip, self.flange, True)
        sim.setObjectPosition(
            self.tip,
            self.flange,
            [0.0, 0.0, UR10_TCP_OFFSET],
        )
        sim.setObjectQuaternion(
            self.tip,
            UR10_TOOL_ORIENTATION,
            sim.handle_world,
        )
        self.ik_target = sim.createDummy(0.01)
        sim.setObjectAlias(self.ik_target, "UR10_IK_Target")
        sim.setObjectPosition(
            self.ik_target,
            sim.handle_world,
            sim.getObjectPosition(self.tip, sim.handle_world),
        )
        sim.setObjectQuaternion(
            self.ik_target,
            UR10_TOOL_ORIENTATION,
            sim.handle_world,
        )
        self.joints = self._get_joint_chain()
        if len(self.joints) != 6:
            raise RuntimeError(
                f"Esperadas 6 juntas no UR10; encontradas {len(self.joints)}."
            )

        self.initial_joint_positions = [
            sim.getJointPosition(joint) for joint in self.joints
        ]
        self.ik_environment = sim_ik.createEnvironment()
        self.ik_group = sim_ik.createGroup(self.ik_environment)
        sim_ik.setGroupCalculation(
            self.ik_environment,
            self.ik_group,
            sim_ik.method_damped_least_squares,
            0.05,
            100,
        )
        ik_flags = sim_ik.getGroupFlags(self.ik_environment, self.ik_group)
        ik_flags |= sim_ik.group_avoidlimits | sim_ik.group_stoponlimithit
        sim_ik.setGroupFlags(self.ik_environment, self.ik_group, ik_flags)
        sim_ik.addElementFromScene(
            self.ik_environment,
            self.ik_group,
            self.base,
            self.tip,
            self.ik_target,
            sim_ik.constraint_pose,
        )
        self.tool_quaternion = UR10_TOOL_ORIENTATION

    def _get_joint_chain(self):
        joints = []
        current = self.tip
        while current != self.base:
            if self.sim.getObjectType(current) == self.sim.sceneobject_joint:
                joints.append(current)
            current = self.sim.getObjectParent(current)
            if current < 0:
                raise RuntimeError(
                    "A ponta configurada nao pertence a cadeia do UR10."
                )
        return list(reversed(joints))

    def joint_positions(self):
        return [self.sim.getJointPosition(joint) for joint in self.joints]

    def tool_position(self):
        return self.sim.getObjectPosition(self.tip, self.sim.handle_world)

    def reset(self):
        for joint, position in zip(self.joints, self.initial_joint_positions):
            self.sim.setJointPosition(joint, position)

    def _solve_target(self, position):
        self.sim.setObjectPosition(
            self.ik_target,
            self.sim.handle_world,
            position,
        )
        self.sim.setObjectQuaternion(
            self.ik_target,
            self.tool_quaternion,
            self.sim.handle_world,
        )
        result = self.sim_ik.handleGroup(
            self.ik_environment,
            self.ik_group,
            {"syncWorlds": True},
        )
        if isinstance(result, (tuple, list)):
            result = result[0]
        if result != self.sim_ik.result_success:
            raise TrajectoryPlanningError(
                f"O UR10 nao alcancou o ponto cartesiano {position}."
            )

    def _move_line(self, target):
        start = np.asarray(self.tool_position(), dtype=np.float64)
        target = np.asarray(target, dtype=np.float64)
        distance = float(np.linalg.norm(target - start))
        steps = max(1, math.ceil(distance / MAX_CARTESIAN_STEP))
        effort = 0.0

        for step in range(1, steps + 1):
            fraction = step / steps
            point = start + fraction * (target - start)
            previous_joints = self.joint_positions()
            self._solve_target(point.tolist())
            self.sim.step()
            current_joints = self.joint_positions()
            effort += sum(
                abs(current - previous)
                for current, previous in zip(current_joints, previous_joints)
            )

        return distance, effort

    def execute_pick_and_place(self, piece_handle, piece_position, destination):
        piece_position = list(piece_position)
        pick_contact = [
            piece_position[0],
            piece_position[1],
            piece_position[2] + PIECE_Z / 2,
        ]
        drop_contact = [
            destination[0],
            destination[1],
            destination[2] + PIECE_Z / 2,
        ]
        current = self.tool_position()
        transit_z = max(pick_contact[2], drop_contact[2]) + ROUTE_CLEARANCE
        pick_approach = [pick_contact[0], pick_contact[1], transit_z]
        drop_approach = [drop_contact[0], drop_contact[1], transit_z]
        transit_at_start = [current[0], current[1], transit_z]
        transit_at_pick = [pick_contact[0], pick_contact[1], transit_z]
        transit_at_drop = [drop_contact[0], drop_contact[1], transit_z]

        waypoints_to_pick = [
            transit_at_start,
            transit_at_pick,
            pick_approach,
            pick_contact,
        ]
        waypoints_to_drop = [
            pick_approach,
            transit_at_pick,
            transit_at_drop,
            drop_approach,
            drop_contact,
            drop_approach,
        ]

        total_distance = 0.0
        total_effort = 0.0
        start_time = self.sim.getSimulationTime()
        original_parent = self.sim.getObjectParent(piece_handle)
        attached = False

        try:
            for waypoint in waypoints_to_pick:
                distance, effort = self._move_line(waypoint)
                total_distance += distance
                total_effort += effort

            self.sim.setObjectParent(piece_handle, self.tip, True)
            attached = True

            for waypoint in waypoints_to_drop:
                distance, effort = self._move_line(waypoint)
                total_distance += distance
                total_effort += effort

            self.sim.setObjectParent(piece_handle, self.sim.handle_world, True)
            attached = False
        finally:
            if attached:
                self.sim.setObjectParent(piece_handle, original_parent, True)
                self.sim.setObjectPosition(
                    piece_handle, self.sim.handle_world, piece_position
                )

        return {
            "distance_m": total_distance,
            "simulated_time_s": self.sim.getSimulationTime() - start_time,
            "joint_effort_proxy_rad": total_effort,
        }

    def close(self):
        self.sim_ik.eraseEnvironment(self.ik_environment)
        self.sim.removeObject(self.ik_target)
        self.sim.removeObject(self.tip)
