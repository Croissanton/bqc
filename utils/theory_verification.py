from qiskit import QuantumCircuit
from qiskit_aer import AerSimulator


def theory_THT(shots) -> int:
    # Verificación teórica (sin ruido)
    backend_noiseless = AerSimulator()
    qc_theory = QuantumCircuit(1, 1)
    qc_theory.h(0)  # necesitamos partir de |+>
    qc_theory.t(0)
    qc_theory.h(0)
    qc_theory.t(0)
    qc_theory.measure(0, 0)
    theory_p0 = (
        backend_noiseless.run(qc_theory, shots=shots).result().get_counts().get("0", 0)
        / shots
    )
    return theory_p0
