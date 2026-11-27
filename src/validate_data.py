"""Validación de datos contra el contrato data/schema.json (pruebas automatizadas de datos).

Revisa: columnas y orden, nulos, IDs duplicados, categorías permitidas, rangos numéricos,
número mínimo de filas, tasa de churn esperada y que la objetivo sea 0/1.
Si algo falla, termina con código 1 y el pipeline de CI se detiene.

Uso:  python -m src.validate_data [--csv ruta] [--salida reports/data_validation.json]
"""
import argparse
import json
import sys
from pathlib import Path

import pandas as pd

from src.utils import RAIZ, cargar_params


def validar(df: pd.DataFrame, esquema: dict) -> list[str]:
    """Regresa la lista de errores (vacía = datos válidos)."""
    errores = []
    reglas = esquema["reglas"]

    if list(df.columns) != esquema["columnas"]:
        faltan = set(esquema["columnas"]) - set(df.columns)
        sobran = set(df.columns) - set(esquema["columnas"])
        errores.append(f"Columnas distintas al contrato. Faltan: {sorted(faltan)}; sobran: {sorted(sobran)}")
        return errores  # sin columnas correctas no tiene caso seguir

    if len(df) < reglas["filas_min"]:
        errores.append(f"Filas insuficientes: {len(df)} < {reglas['filas_min']}")

    nulos = int(df.isna().sum().sum())
    if nulos > reglas["nulos_max"]:
        errores.append(f"Valores nulos: {nulos} (columnas: {df.columns[df.isna().any()].tolist()})")

    dup = int(df[esquema["id"]].duplicated().sum())
    if dup > reglas["ids_duplicados_max"]:
        errores.append(f"IDs duplicados: {dup}")

    for col, permitidos in esquema["categoricas"].items():
        extra = set(df[col].dropna().astype(str)) - set(permitidos)
        if extra:
            errores.append(f"{col}: categorías no permitidas {sorted(extra)}")

    for col, r in esquema["numericas"].items():
        serie = pd.to_numeric(df[col], errors="coerce")
        if serie.isna().any():
            errores.append(f"{col}: valores no numéricos")
        fuera = int(((serie < r["min"]) | (serie > r["max"])).sum())
        if fuera:
            errores.append(f"{col}: {fuera} valores fuera de [{r['min']}, {r['max']}]")

    y = df[esquema["objetivo"]]
    if not set(y.unique()) <= {0, 1}:
        errores.append(f"{esquema['objetivo']}: debe ser 0/1, se encontró {sorted(y.unique().tolist())}")
    else:
        tasa = float(y.mean())
        lo, hi = reglas["tasa_churn"]
        if not lo <= tasa <= hi:
            errores.append(f"Tasa de churn {tasa:.3f} fuera del rango esperado [{lo}, {hi}]")
    return errores


def main() -> int:
    p = cargar_params()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--csv", default=str(RAIZ / p["datos"]["limpio"]))
    ap.add_argument("--salida", default=str(RAIZ / "reports" / "data_validation.json"))
    a = ap.parse_args()

    esquema = json.loads((RAIZ / p["datos"]["esquema"]).read_text(encoding="utf-8"))
    df = pd.read_csv(a.csv)
    errores = validar(df, esquema)

    resultado = {"archivo": Path(a.csv).name, "filas": len(df), "columnas": df.shape[1],
                 "tasa_churn": round(float(df["Churn"].mean()), 4) if "Churn" in df else None,
                 "valido": not errores, "errores": errores}
    Path(a.salida).parent.mkdir(parents=True, exist_ok=True)
    Path(a.salida).write_text(json.dumps(resultado, indent=2, ensure_ascii=False), encoding="utf-8")

    if errores:
        print("VALIDACIÓN DE DATOS: FAIL")
        for e in errores:
            print("  -", e)
        return 1
    print(f"VALIDACIÓN DE DATOS: PASS ({len(df)} filas, churn {resultado['tasa_churn']})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
