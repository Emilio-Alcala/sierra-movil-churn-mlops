"""Utilidades comunes del pipeline: rutas, parámetros y versión de Git."""
import subprocess
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parents[1]
FEATURES = ["gender", "SeniorCitizen", "Partner", "Dependents", "tenure", "PhoneService",
            "MultipleLines", "InternetService", "OnlineSecurity", "OnlineBackup",
            "DeviceProtection", "TechSupport", "StreamingTV", "StreamingMovies", "Contract",
            "PaperlessBilling", "PaymentMethod", "MonthlyCharges", "TotalCharges"]


def cargar_params(ruta: Path | str = RAIZ / "params.yaml") -> dict:
    with open(ruta, encoding="utf-8") as f:
        return yaml.safe_load(f)


def git_sha() -> str:
    """Commit exacto del código que produjo un artefacto (trazabilidad)."""
    try:
        return subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd=RAIZ,
                                       text=True, stderr=subprocess.DEVNULL).strip()
    except (OSError, subprocess.CalledProcessError):
        return "sin-git"
