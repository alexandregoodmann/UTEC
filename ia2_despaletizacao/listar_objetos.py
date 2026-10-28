
from coppeliasim_zmqremoteapi_client import RemoteAPIClient

client = RemoteAPIClient()
sim = client.require("sim")

def listar_hierarquia(handle, nivel=0):
    nome = sim.getObjectAlias(handle)
    print("  " * nivel + f"{nome} (handle={handle})")

    filhos = sim.getObjectsInTree(
        handle,
        sim.handle_all,
        1
    )

    for filho in filhos:
        if filho != handle:
            print(
                "  " * (nivel + 1)
                + f"{sim.getObjectAlias(filho)} "
                + f"(handle={filho})"
            )

print("=== Objetos da cena ===")

objetos = sim.getObjectsInTree(
    sim.handle_scene,
    sim.handle_all,
    0
)

for obj in objetos:
    try:
        print(
            f"Alias: {sim.getObjectAlias(obj)} | "
            f"Handle: {obj} | "
            f"Caminho: {sim.getObjectPath(obj)}"
        )
    except Exception:
        print(f"Handle: {obj}")
