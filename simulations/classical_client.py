import sys
from collections import Counter

import numpy as np
from qiskit import QuantumCircuit, transpile
from qiskit_aer import AerSimulator
from qiskit_aer.noise import NoiseModel, ReadoutError

sys.stdout.reconfigure(encoding="utf-8")


# Función auxiliar
def one_shot(qc: QuantumCircuit, backend: AerSimulator) -> str:
    res = backend.run(transpile(qc, backend), shots=1).result()
    return next(iter(res.get_counts()))


def run_simulation(
    shots, p_chsh, readout_err, deltas=(np.pi / 4, np.pi / 2, np.pi / 4)
):
    # Parámetros
    SHOTS = shots  # rondas totales
    P_CHSH = p_chsh  # probabilidad por operación de ser trampa
    READOUT_ERR = readout_err  # error de lectura
    DELTAS = deltas  # ángulos a aplicar

    # Backend con ruido de lectura
    noise = NoiseModel()
    ro_error = ReadoutError(
        [[1 - READOUT_ERR, READOUT_ERR], [READOUT_ERR, 1 - READOUT_ERR]]
    )
    noise.add_all_qubit_readout_error(ro_error)
    backend = AerSimulator(noise_model=noise)

    # Contadores
    client_results, cnt_A, cnt_B = Counter(), Counter(), Counter()
    chsh_tests = chsh_hits = 0

    # Bucle principal
    for _ in range(SHOTS):
        # Rondas CHSH (trampas)
        if np.random.rand() < P_CHSH:
            chsh_tests += 1
            x, y = np.random.randint(2, size=2)

            ch = QuantumCircuit(2, 2)
            ch.h(0)
            ch.cx(0, 1)  # EPR
            if x:
                ch.h(0)
            ch.ry(-np.pi / 4 if y == 0 else +np.pi / 4, 1)
            ch.measure([0, 1], [0, 1])

            a, b = map(int, one_shot(ch, backend)[::-1])
            chsh_hits += (a ^ b) == (x & y)

        # Rondas reales (T-H-T)
        r, s, t = np.random.randint(2, size=3)
        dA, dB, dC = [d + k * np.pi for d, k in zip(DELTAS, (r, s, t))]

        qc = QuantumCircuit(2, 3)
        qc.h(0)
        qc.cx(0, 1)  # EPR

        # primera T (Servidor A)
        qc.rz(-dA, 0)
        qc.h(0)
        qc.measure(0, 0)

        # bloque H  (Servidor B)
        qc.h(1)
        if r ^ s:
            qc.x(1)
        with qc.if_test((qc.clbits[0], 1)):
            qc.x(1)
        qc.rx(dB, 1)
        qc.h(1)
        qc.measure(1, 1)

        # segunda T (Servidor B)
        qc.h(1)
        if s ^ t:
            qc.x(1)
        with qc.if_test((qc.clbits[1], 1)):
            qc.x(1)
        qc.rz(dC, 1)
        qc.h(1)
        qc.measure(1, 2)

        # Registro de resultados
        m0, m1, m2 = map(int, one_shot(qc, backend)[::-1])
        cnt_A[str(m0)] += 1
        cnt_B[str(m2)] += 1
        client_results[str(m2 ^ m1 ^ t)] += 1

    return (client_results, cnt_A, cnt_B, chsh_tests, chsh_hits)


if __name__ == "__main__":
    from utils.theory_verification import theory_THT

    # Parámetros
    SHOTS = 256
    P_CHSH = 0.25
    READOUT_ERR = 0.15
    DELTAS = (np.pi / 4, np.pi / 2, np.pi / 4)
    THRESHOLD = 0.55 if READOUT_ERR else 0.82
    TAU = 1 - THRESHOLD

    client_results, cnt_A, cnt_B, chsh_tests, chsh_hits = run_simulation(
        SHOTS, P_CHSH, READOUT_ERR, DELTAS
    )

    theory_p0 = theory_THT(shots=4096)

    total = sum(client_results.values()) or 1
    client_p0 = client_results["0"] / total
    p_pass = chsh_hits / chsh_tests if chsh_tests else 0

    serverA_p0 = cnt_A["0"] / sum(cnt_A.values()) if sum(cnt_A.values()) else 0
    serverB_p0 = cnt_B["0"] / sum(cnt_B.values()) if sum(cnt_B.values()) else 0

    # Resultados
    print("\nResultados:")
    print(f"Teorico:  {theory_p0:.1%} / {1 - theory_p0:.1%}")
    print(f"Cliente:  {client_p0:.1%} / {1 - client_p0:.1%}")
    print(f"Error:    {abs(theory_p0 - client_p0):.1%}")

    print("\nServidor A (primera T):")
    print(f"p(0) ≈ {serverA_p0:.1%} / {1 - serverA_p0:.1%}")

    print("\nServidor B (H + segunda T):")
    print(f"p(0) ≈ {serverB_p0:.1%} / {1 - serverB_p0:.1%}")

    if chsh_tests > 0:
        print("\nVerificación con tests CHSH:")
        print(f"Tests: {chsh_tests}")
        print(f"Aciertos:   {chsh_hits}")
        print(f"Tasa error:  {1 - p_pass:.3f}")
        print(
            f"Aceptación: {'ACEPTA' if (p_pass is None) or (1 - p_pass <= TAU) else 'RECHAZA'} (umbral {TAU:.2%})"
        )
    else:
        print("\nVerificación con trampas: no se generaron trampas.")
