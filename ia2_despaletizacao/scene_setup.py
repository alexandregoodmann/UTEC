import os
from pathlib import Path

from coppeliasim_zmqremoteapi_client import RemoteAPIClient
from config import (
    COLS,
    DESTINATION_PLATFORM_POSITION,
    DESTINATION_PLATFORM_SIZE,
    GAP,
    LAYERS,
    PALLET_X,
    PALLET_Y,
    PALLET_Z,
    PIECE_X,
    PIECE_Y,
    PIECE_Z,
    ROWS,
    UR10_BASE_PATH,
    UR10_BASE_POSITION,
)


def ensure_ur10(sim):
    objects = sim.getObjectsInTree(sim.handle_scene, sim.handle_all, 0)
    existing_robot = next(
        (
            handle
            for handle in objects
            if sim.getObjectAlias(handle) == UR10_BASE_PATH[1:]
        ),
        None,
    )
    if existing_robot is not None:
        sim.setObjectPosition(existing_robot, -1, UR10_BASE_POSITION)
        return

    coppelia_root = Path(os.environ.get(
        "COPPELIASIM_ROOT",
        r"C:\Program Files\CoppeliaRobotics\CoppeliaSimEdu",
    ))
    model_path = coppelia_root / "models" / "robots" / "non-mobile" / "UR10.ttm"
    if not model_path.is_file():
        raise FileNotFoundError(
            f"Modelo UR10 nao encontrado: {model_path}. "
            "Defina COPPELIASIM_ROOT para a pasta de instalacao do CoppeliaSim."
        )

    robot = sim.loadModel(str(model_path))
    sim.setObjectAlias(robot, UR10_BASE_PATH[1:])
    sim.setObjectPosition(robot, -1, UR10_BASE_POSITION)


def main():
    client = RemoteAPIClient()
    sim = client.require("sim")

    if sim.getSimulationState() != sim.simulation_stopped:
        raise RuntimeError("Pare a simulação antes de criar a palete.")

    ensure_ur10(sim)

    pallet = sim.createPrimitiveShape(
        sim.primitiveshape_cuboid, [PALLET_X, PALLET_Y, PALLET_Z], 0
    )
    sim.setObjectAlias(pallet, "Pallet")
    sim.setObjectPosition(pallet, -1, [0.0, 0.0, PALLET_Z / 2])

    destination_platform = sim.createPrimitiveShape(
        sim.primitiveshape_cuboid, DESTINATION_PLATFORM_SIZE, 0
    )
    sim.setObjectAlias(destination_platform, "DestinationPlatform")
    sim.setObjectPosition(
        destination_platform, -1, DESTINATION_PLATFORM_POSITION
    )

    created = 0
    for k in range(LAYERS):
        for j in range(ROWS):
            for i in range(COLS):
                x = (i - (COLS - 1) / 2) * (PIECE_X + GAP)
                y = (j - (ROWS - 1) / 2) * (PIECE_Y + GAP)
                z = PALLET_Z + PIECE_Z / 2 + k * (PIECE_Z + GAP)

                piece = sim.createPrimitiveShape(
                    sim.primitiveshape_cuboid, [PIECE_X, PIECE_Y, PIECE_Z], 0
                )
                sim.setObjectAlias(piece, f"Piece_{k}_{j}_{i}")
                sim.setObjectPosition(piece, -1, [x, y, z])
                created += 1

    print(f"Criada a palete com {created} peças.")
    print("Guarde a cena no CoppeliaSim para reutilizá-la.")

if __name__ == "__main__":
    main()
