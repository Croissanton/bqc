import sys
from collections import Counter

import numpy as np
from qiskit import QuantumCircuit
from qiskit_aer import AerSimulator
from qiskit_aer.noise import NoiseModel, ReadoutError

sys.stdout.reconfigure(encoding="utf-8")


def run_simulation(
    shots, p_trap, p_dummies, readout_err, deltas=(np.pi / 4, np.pi / 2, np.pi / 4)
):
    # Parámetros
    SHOTS = shots  # rondas totales
    P_TRAP = p_trap  # probabilidad por operación de ser trampa
    P_DUMMIES = p_dummies  # fracción de operaciones que son dummy
    READOUT_ERR = readout_err  # error de lectura
    DELTAS = deltas  # ángulos a aplicar

    # Backends y modelo de ruido
    noise_model = NoiseModel()
    ro_error = ReadoutError(
        [[1 - READOUT_ERR, READOUT_ERR], [READOUT_ERR, 1 - READOUT_ERR]]
    )
    noise_model.add_all_qubit_readout_error(ro_error)
    backend = AerSimulator(noise_model=noise_model)

    pi = np.pi

    # Contadores
    client_results = Counter()
    server_results = [Counter() for _ in range(len(DELTAS))]  # T1, H, T2
    server_dummy_results = Counter()

    trap_total = 0
    trap_hits = 0

    rotations = list(DELTAS)  # T, H, T

    # Bucle principal
    for _ in range(SHOTS):
        real_ops = len(DELTAS)
        dummy_ops = np.random.binomial(real_ops, P_DUMMIES)
        n_ops_now = real_ops + dummy_ops
        n_traps = np.random.binomial(n_ops_now, P_TRAP)

        real_gates = ["real"] * real_ops
        dummy_gates = ["dummy"] * dummy_ops
        trap_gates = ["trap"] * n_traps

        all_operations = real_gates + dummy_gates + trap_gates
        np.random.shuffle(all_operations)

        real_gate_idx = 0

        for op_type in all_operations:
            # Trap
            if op_type == "trap":
                trap_total += 1

                qc = QuantumCircuit(1, 1)

                # El servidor prepara el circuito con el estado que envía Alice
                theta_t = np.random.uniform(0, 2 * pi)
                qc.h(0)
                qc.rz(theta_t, 0)

                # Ángulo cegado que “envía” Alice
                r = np.random.randint(0, 2)
                delta = theta_t + r * pi

                # Medición
                qc.rz(-delta, 0)
                qc.h(0)
                qc.measure(0, 0)

                result = backend.run(qc, shots=1).result().get_counts()
                m = int(list(result.keys())[0])

                corrected = m ^ r
                expected = 0
                if corrected == expected:
                    trap_hits += 1
                continue

            # Real o Dummy
            theta = np.random.uniform(0, 2 * pi, 2)
            r = np.random.randint(0, 2)

            qc = QuantumCircuit(2, 2)
            for i in range(2):
                qc.h(i)
                qc.rz(theta[i], i)
            qc.cz(0, 1)

            if op_type == "real":
                delta = rotations[real_gate_idx] + theta[0] + r * pi
            else:
                delta = np.random.uniform(0, 2 * pi) + theta[0] + r * pi

            qc.rz(-delta, 0)
            qc.h(0)
            qc.measure_all()

            result = backend.run(qc, shots=1).result().get_counts()
            bitstring = list(result.keys())[0]
            m0, m1 = int(bitstring[0]), int(bitstring[1])

            if op_type == "real":
                server_results[real_gate_idx][str(m1)] += 1
                if real_gate_idx == 2:
                    client_results[str(m1 ^ (m0 ^ r))] += 1
                real_gate_idx += 1
            else:
                server_dummy_results[str(m1)] += 1

    return (client_results, server_results, server_dummy_results, trap_total, trap_hits)


# main
if __name__ == "__main__":
    from utils.theory_verification import theory_THT

    SHOTS = 1024
    P_TRAP = 0.25
    P_DUMMIES = 0.10
    READOUT_ERR = 0.1
    DELTAS = (np.pi / 4, np.pi / 2, np.pi / 4)
    TAU = 0.05
    client_results, server_results, server_dummy_results, trap_total, trap_hits = (
        run_simulation(
            shots=SHOTS,
            p_trap=P_TRAP,
            p_dummies=P_DUMMIES,
            readout_err=READOUT_ERR,
            deltas=DELTAS,
        )
    )

    total = sum(client_results.values())
    client_p0 = client_results.get("0", 0) / max(1, total)
    trap_error = None if trap_total == 0 else 1 - (trap_hits / trap_total)

    theory_p0 = theory_THT(shots=4096)

    # Resultados
    print("\nResultados:")
    print(f"Teorico:  {theory_p0:.1%} / {1 - theory_p0:.1%}")
    print(f"Cliente:  {client_p0:.1%} / {1 - client_p0:.1%}")
    print(f"Error:    {abs(theory_p0 - client_p0):.1%}")

    print("\nServidor ve en gates reales:")
    gates = ["T1", "H ", "T2"]
    for i, counts in enumerate(server_results):
        denom = max(1, sum(counts.values()))
        server_p0 = counts.get("0", 0) / denom
        print(f"{gates[i]}: {server_p0:.1%} / {1 - server_p0:.1%}")

    dummy_total = sum(server_dummy_results.values())
    if dummy_total > 0:
        p0_dummy = server_dummy_results.get("0", 0) / dummy_total
        print("\nServidor ve en operaciones dummy:")
        print(f"Dummy: {p0_dummy:.1%} / {1 - p0_dummy:.1%}")
        print(f"Total ops dummy: {dummy_total}")

    if trap_total > 0:
        print("\nVerificación con traps:")
        print(f"Trampas totales: {trap_total}")
        print(f"Aciertos traps:   {trap_hits}")
        print(f"Tasa error trap:  {trap_error:.2%}")
        print(
            f"Aceptación (tau): {'ACEPTA' if (trap_error is None) or (trap_error <= TAU) else 'RECHAZA'} (umbral {TAU:.2%})"
        )
    else:
        print("\nVerificación con traps: no se generaron traps.")
