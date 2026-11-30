"""Gráfica antes/después del benchmark (Figura 3 del documento de operación).

Lee los CSV de escalabilidad/load_test.py (columnas clientes, p95_ms, req_s) de dos versiones.
Uso:  python scripts/grafica_benchmark.py <csv_antes> <csv_despues> <salida.png> [--titulo "..."]
Ej.:  python scripts/grafica_benchmark.py docs/fase3/evidencias/benchmark_github/carga_1.1.0.csv \
          docs/fase3/evidencias/benchmark_github/carga_1.2.0.csv docs/fase3/figuras/benchmark.png
"""
import argparse
import csv

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402


def leer(ruta):
    with open(ruta, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("antes"); ap.add_argument("despues"); ap.add_argument("salida")
    ap.add_argument("--etiquetas", default="v1.1.0 (scikit-learn),v1.2.0 (compilado)")
    ap.add_argument("--titulo", default="Benchmark en GitHub Actions (mismo runner, 15 s por nivel)")
    ap.add_argument("--slo", type=float, default=200)
    a = ap.parse_args()
    A, B = leer(a.antes), leer(a.despues)
    ea, eb = a.etiquetas.split(",")
    x = [r["clientes"] for r in A]
    i, w = np.arange(len(x)), 0.38
    fig, ax = plt.subplots(1, 2, figsize=(10, 3.9), dpi=160)
    for k, (col, tit) in enumerate([("p95_ms", "Latencia p95 (ms) · menor es mejor"),
                                    ("req_s", "Solicitudes por segundo · mayor es mejor")]):
        va, vb = [float(r[col]) for r in A], [float(r[col]) for r in B]
        ax[k].bar(i - w / 2, va, w, label=ea, color="#9AA5B1")
        ax[k].bar(i + w / 2, vb, w, label=eb, color="#1565C0")
        for j, (p, q) in enumerate(zip(va, vb)):
            ax[k].text(j - w / 2, p, f"{p:g}", ha="center", va="bottom", fontsize=8)
            ax[k].text(j + w / 2, q, f"{q:g}", ha="center", va="bottom", fontsize=8)
        if col == "p95_ms":
            ax[k].axhline(a.slo, ls="--", color="#C62828", lw=1)
            ax[k].text(len(x) - 0.6, a.slo * 1.02, f"SLO {a.slo:g} ms", color="#C62828", fontsize=8, ha="right")
            ax[k].set_ylim(0, max(max(va), a.slo) * 1.45)
        ax[k].set_xticks(i, x); ax[k].set_xlabel("Clientes concurrentes"); ax[k].set_title(tit, fontsize=10)
        ax[k].spines[["top", "right"]].set_visible(False)
    ax[0].legend(fontsize=8, frameon=False, loc="upper left")
    fig.suptitle(a.titulo, fontsize=11)
    plt.tight_layout(); plt.savefig(a.salida)
    print("Guardada:", a.salida)


if __name__ == "__main__":
    main()
