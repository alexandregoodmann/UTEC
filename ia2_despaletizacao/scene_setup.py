from coppeliasim_zmqremoteapi_client import RemoteAPIClient
from config import (
    COLS, ROWS, LAYERS, PIECE_X, PIECE_Y, PIECE_Z, GAP,
    PALLET_X, PALLET_Y, PALLET_Z
)

def main():
    client = RemoteAPIClient()
    sim = client.require("sim")

    if sim.getSimulationState() != sim.simulation_stopped:
        raise RuntimeError("Pare a simulação antes de criar a palete.")

    pallet = sim.createPrimitiveShape(
        sim.primitiveshape_cuboid, [PALLET_X, PALLET_Y, PALLET_Z], 0
    )
    sim.setObjectAlias(pallet, "Pallet")
    sim.setObjectPosition(pallet, -1, [0.0, 0.0, PALLET_Z / 2])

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
