from coppeliasim_zmqremoteapi_client import RemoteAPIClient

def main():
    client = RemoteAPIClient()
    sim = client.require("sim")
    print("Conexão com CoppeliaSim estabelecida.")
    print("Tempo de simulação:", sim.getSimulationTime())
    print("Estado da simulação:", sim.getSimulationState())

if __name__ == "__main__":
    main()
