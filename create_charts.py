from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd


def plot_vs_shots(
    data_csv: Path,
    out_png: Path,
    value_col: str,
    legend_col: str | None = None,
    shots_col: str = "shots",
    theory_csv: Path | None = None,
    theory_val_col: str | None = None,
    y_label: str | None = None,
    title: str | None = None,
) -> None:
    usecols = [shots_col, value_col] + ([legend_col] if legend_col else [])
    df = (
        pd.read_csv(data_csv, usecols=usecols)
        .apply(pd.to_numeric, errors="coerce")
        .dropna()
        .sort_values(shots_col)
    )
    if legend_col:
        df = df.drop_duplicates([shots_col, legend_col])
    else:
        df = df.drop_duplicates(shots_col)

    fig, ax = plt.subplots(figsize=(7, 4))

    if legend_col:
        for key, grp in df.groupby(legend_col):
            ax.plot(grp[shots_col], grp[value_col], "o-", label=f"{legend_col}={key}")
    else:
        ax.plot(df[shots_col], df[value_col], "o-", label=value_col)

    # curva teórica opcional
    if theory_csv is not None and theory_val_col is not None:
        theory = (
            pd.read_csv(theory_csv, usecols=[shots_col, theory_val_col])
            .rename(columns={theory_val_col: value_col})
            .apply(pd.to_numeric, errors="coerce")
            .dropna()
            .sort_values(shots_col)
        )
        ax.plot(theory[shots_col], theory[value_col], "--k", lw=2, label="teórico")

    ax.set_xscale("log", base=2)
    ax.set_xticks(df[shots_col].unique())
    ax.set_xlabel("shots")
    ax.set_ylabel(y_label or value_col)
    ax.grid(True, which="both", linestyle=":")
    if title is not None:
        ax.set_title(title)

    if len(ax.get_legend_handles_labels()[0]) > 1:
        n_handles = len(ax.get_legend_handles_labels()[0])
        ncol = min(3, n_handles)
        ax.legend(
            bbox_to_anchor=(0.5, -0.25),
            loc="upper center",
            ncol=ncol,
            title=legend_col if legend_col else "",
            fontsize=8,
        )

    fig.tight_layout()
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=300)
    plt.close(fig)


def plot_quantum_blindness(
    data_csv: Path,
    out_png: Path,
    cols: tuple[str, ...] = ("server_T1_p0", "server_H_p0", "server_T2_p0"),
    shots_col="shots",
    shots_min=1024,
) -> None:
    df = (
        pd.read_csv(data_csv, usecols=[shots_col, *cols])
        .apply(pd.to_numeric, errors="coerce")
        .dropna(how="any")
        .loc[lambda x: x[shots_col] > shots_min]
    )

    fig, ax = plt.subplots(figsize=(6, 2.5))

    order = ["server_T2_p0", "server_H_p0", "server_T1_p0"]
    labels = ["T2", "H", "T1"]

    ax.boxplot(
        [df[c] for c in order],
        vert=False,
        tick_labels=labels,
        patch_artist=True,
        boxprops=dict(linewidth=1.2),
        whiskerprops=dict(linewidth=1.2),
        capprops=dict(linewidth=1.2),
        medianprops=dict(color="orange", linewidth=1.2),
    )
    ax.axvline(0.5, ls="--", lw=1)
    ax.minorticks_off()

    ax.axvline(0.5, color="k", linestyle="--", lw=1)
    ax.set_xlabel("p0")
    ax.grid(axis="x", linestyle=":", alpha=0.6)

    fig.tight_layout()
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=300)
    plt.close(fig)


def plot_classic_blindness(
    data_csv: Path,
    out_png: Path,
    cols: tuple[str, ...] = ("sA_p0", "sB_p0"),
    shots_col="shots",
    shots_min=1024,
) -> None:
    df = (
        pd.read_csv(data_csv, usecols=[shots_col, *cols])
        .apply(pd.to_numeric, errors="coerce")
        .dropna(how="any")
        .loc[lambda x: x[shots_col] > shots_min]
    )

    fig, ax = plt.subplots(figsize=(6, 2.5))

    order = ["sB_p0", "sA_p0"]
    labels = ["B (H + T)", "A (T)"]

    ax.boxplot(
        [df[c] for c in order],
        vert=False,
        tick_labels=labels,
        patch_artist=True,
        boxprops=dict(linewidth=1.2),
        whiskerprops=dict(linewidth=1.2),
        capprops=dict(linewidth=1.2),
        medianprops=dict(color="orange", linewidth=1.2),
    )
    ax.axvline(0.5, ls="--", lw=1)
    ax.minorticks_off()

    ax.axvline(0.5, color="k", linestyle="--", lw=1)
    ax.set_xlabel("p0")
    ax.grid(axis="x", linestyle=":", alpha=0.6)

    fig.tight_layout()
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=300)
    plt.close(fig)


# Ejecución
if __name__ == "__main__":
    # P0 by noise
    plot_vs_shots(
        data_csv=Path("data/theory/theory_data.csv"),
        out_png=Path("figs/theory/p0_vs_shots.png"),
        value_col="p0",
        y_label="p0",
    )
    plot_vs_shots(
        data_csv=Path("data/quantum/quantum_data_r_err.csv"),
        theory_csv=Path("data/theory/theory_data.csv"),
        out_png=Path("figs/quantum/p0_vs_shots_by_noise.png"),
        theory_val_col="p0",
        value_col="c_p0",
        legend_col="r_err",
        y_label="p0",
    )
    plot_vs_shots(
        data_csv=Path("data/classical/classical_data_r_err.csv"),
        theory_csv=Path("data/theory/theory_data.csv"),
        out_png=Path("figs/classical/p0_vs_shots_by_noise.png"),
        theory_val_col="p0",
        value_col="c_p0",
        legend_col="r_err",
        y_label="p0",
    )
    # Error by noise
    plot_vs_shots(
        data_csv=Path("data/quantum/quantum_data_r_err.csv"),
        out_png=Path("figs/quantum/t_err_vs_shots_by_noise.png"),
        value_col="t_err",
        legend_col="r_err",
        y_label="t_err",
    )

    plot_vs_shots(
        data_csv=Path("data/classical/classical_data_r_err.csv"),
        out_png=Path("figs/classical/p_pass_vs_shots_by_noise.png"),
        value_col="p_pass",
        legend_col="r_err",
        y_label="p_pass",
    )

    # Lecturas del/los servidor(es)
    plot_quantum_blindness(
        data_csv=Path("data/quantum/quantum_data_r_err.csv"),
        out_png=Path("figs/quantum/server_blindness.png"),
    )
    plot_classic_blindness(
        data_csv=Path("data/classical/classical_data_r_err.csv"),
        out_png=Path("figs/classical/server_blindness.png"),
    )

    # Rendimiento
    plot_vs_shots(
        data_csv=Path("data/quantum/quantum_data_p_dummies.csv"),
        out_png=Path("figs/quantum/elapsed_vs_shots_dummies.png"),
        value_col="elapsed",
        legend_col="p_dummies",
        y_label="tiempo (s)",
    )
    plot_vs_shots(
        data_csv=Path("data/quantum/quantum_data.csv"),
        out_png=Path("figs/quantum/elapsed_vs_shots_trap.png"),
        value_col="elapsed",
        legend_col="p_trap",
        y_label="tiempo (s)",
    )
    plot_vs_shots(
        data_csv=Path("data/classical/classical_data.csv"),
        out_png=Path("figs/classical/elapsed_vs_shots_chsh.png"),
        value_col="elapsed",
        legend_col="p_chsh",
        y_label="tiempo (s)",
    )
