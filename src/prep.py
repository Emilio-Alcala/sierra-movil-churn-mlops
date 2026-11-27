"""Limpieza del dataset Telco Customer Churn (crudo de Kaggle -> limpio).

Origen: fuentes/datos_prep.py de la Actividad 5; solo cambian las rutas, que ahora
salen de params.yaml. Es determinista: el mismo crudo produce el mismo CSV limpio
(lo verifica tests/test_data.py).

Uso:  python -m src.prep
"""
from pathlib import Path

import pandas as pd

from src.utils import RAIZ, cargar_params

COLS_INTERNET = ["OnlineSecurity", "OnlineBackup", "DeviceProtection",
                 "TechSupport", "StreamingTV", "StreamingMovies"]


def metricas_calidad(df: pd.DataFrame) -> dict:
    """Métricas de calidad para comparar antes y después."""
    vacios = df.replace(r"^\s*$", pd.NA, regex=True)
    if pd.api.types.is_numeric_dtype(df["Churn"]):
        tasa_churn = float(df["Churn"].mean())
    else:
        tasa_churn = float((df["Churn"] == "Yes").mean())
    return {
        "Filas": len(df),
        "Columnas": df.shape[1],
        "customerID duplicados": int(df["customerID"].duplicated().sum()),
        "Filas duplicadas completas": int(df.duplicated().sum()),
        "Valores nulos o vacíos": int(vacios.isna().sum().sum()),
        "Tipo de TotalCharges": str(df["TotalCharges"].dtype),
        "Valores únicos en MultipleLines": int(df["MultipleLines"].nunique()),
        "Valores únicos en OnlineSecurity": int(df["OnlineSecurity"].nunique()),
        "Tasa de churn": round(tasa_churn, 4),
    }


def limpiar_datos(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    # 1. Quitar espacios sobrantes en texto
    for c in df.select_dtypes(include=["object", "string"]).columns:
        df[c] = df[c].str.strip()
    # 2. Deduplicar por identificador
    df = df.drop_duplicates(subset="customerID", keep="first")
    # 3. TotalCharges: texto -> número; vacíos con tenure 0 -> 0 (cliente aún sin facturar)
    df["TotalCharges"] = pd.to_numeric(df["TotalCharges"], errors="coerce")
    sin_facturar = df["TotalCharges"].isna() & (df["tenure"] == 0)
    df.loc[sin_facturar, "TotalCharges"] = 0.0
    if df["TotalCharges"].isna().any():
        raise ValueError("TotalCharges tiene nulos que no corresponden a tenure = 0")
    # 4. SeniorCitizen 0/1 -> No/Yes
    df["SeniorCitizen"] = df["SeniorCitizen"].map({0: "No", 1: "Yes"})
    # 5. Categorías redundantes
    for c in COLS_INTERNET:
        df[c] = df[c].replace("No internet service", "No")
    df["MultipleLines"] = df["MultipleLines"].replace("No phone service", "No")
    # 6. Variable objetivo a 0/1
    df["Churn"] = df["Churn"].map({"No": 0, "Yes": 1}).astype("int8")
    return df.reset_index(drop=True)


def escribir_reporte(antes: dict, despues: dict, ruta: Path) -> None:
    lineas = ["# Reporte de calidad de datos - Telco Customer Churn", "",
              "| Métrica | Antes | Después |", "|---|---|---|"]
    lineas += [f"| {k} | {antes[k]} | {despues[k]} |" for k in antes]
    lineas += ["", "## Transformaciones aplicadas",
               "- Eliminación de espacios sobrantes en columnas de texto.",
               "- Deduplicación por customerID.",
               "- TotalCharges convertido a numérico; 11 vacíos (tenure = 0) "
               "imputados con 0 por regla de negocio (cliente aún sin facturar).",
               "- SeniorCitizen estandarizado de 0/1 a No/Yes.",
               "- 'No internet service' y 'No phone service' colapsados a 'No'.",
               "- Churn convertido a 0/1 (1 = el cliente se dio de baja).",
               "- Escalado y codificación: se aplican dentro del Pipeline de "
               "entrenamiento (src/train.py) para evitar fuga de datos."]
    ruta.write_text("\n".join(lineas), encoding="utf-8")


def main() -> None:
    p = cargar_params()
    crudo = pd.read_csv(RAIZ / p["datos"]["crudo"])
    limpio = limpiar_datos(crudo)
    destino = RAIZ / p["datos"]["limpio"]
    destino.parent.mkdir(parents=True, exist_ok=True)
    limpio.to_csv(destino, index=False)
    antes, despues = metricas_calidad(crudo), metricas_calidad(limpio)
    escribir_reporte(antes, despues, destino.parent / "reporte_calidad.md")
    for k in antes:
        print(f"{k}: {antes[k]} -> {despues[k]}")
    print(f"Guardado: {destino.relative_to(RAIZ)}")


if __name__ == "__main__":
    main()
