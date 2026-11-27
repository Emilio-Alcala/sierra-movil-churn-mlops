"""Entrenamiento reproducible + quality gate + registro en MLflow (Fase III).

Origen: fuentes/train.py de la Actividad 5. Cambios para el pipeline:
  - Hiperparámetros, umbral y mínimos del quality gate salen de params.yaml (versionado en Git).
  - Por defecto entrena solo el modelo aprobado (regresión logística, C=10); --grid repite
    el Grid Search de la Actividad 5 para un reentrenamiento mayor.
  - Compara al candidato contra el modelo en producción (model/model.skops) en la misma
    partición de prueba y revisa la brecha de recall por grupo (fairness, Actividad 9).
  - Escribe artefactos en artifacts/candidate/ y termina con código 1 si el gate falla,
    lo que detiene el pipeline (el modelo malo nunca llega a producción).

Uso:  python -m src.train [--grid] [--mlflow] [--salida artifacts/candidate]
"""
import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import skops.io as sio
import sklearn
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, f1_score, precision_score, recall_score,
                             roc_auc_score)
from sklearn.model_selection import GridSearchCV, StratifiedKFold, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from src.utils import RAIZ, cargar_params, git_sha

MODELO_PRODUCCION = RAIZ / "model" / "model.skops"
GRUPOS_FAIRNESS = ["gender", "SeniorCitizen", "Dependents"]


def cargar_particion(p: dict):
    df = pd.read_csv(RAIZ / p["datos"]["limpio"])
    X = df.drop(columns=["customerID", "Churn"])
    y = df["Churn"]
    return train_test_split(X, y, test_size=p["particion"]["test_size"], stratify=y,
                            random_state=p["particion"]["semilla"])


def crear_pipeline(p: dict, X: pd.DataFrame) -> Pipeline:
    num = p["modelo"]["numericas"]
    cat = [c for c in X.columns if c not in num]
    prep = ColumnTransformer([("num", StandardScaler(), num),
                              ("cat", OneHotEncoder(handle_unknown="ignore"), cat)])
    clf = LogisticRegression(C=p["modelo"]["C"], class_weight=p["modelo"]["class_weight"],
                             max_iter=p["modelo"]["max_iter"], random_state=p["particion"]["semilla"])
    return Pipeline([("prep", prep), ("clf", clf)])


def evaluar(modelo, X: pd.DataFrame, y: pd.Series, p: dict) -> dict:
    """Métricas técnicas y de negocio con el umbral de la Fase I."""
    neg = p["negocio"]
    proba = modelo.predict_proba(X)[:, 1]
    pred = (proba >= neg["umbral"]).astype(int)
    y_arr = np.asarray(y)

    n_top = int(np.ceil(len(y_arr) * neg["top_k"]))
    top = np.argsort(proba)[::-1][:n_top]
    vp_top = int(y_arr[top].sum())

    vp = int(((pred == 1) & (y_arr == 1)).sum())
    contactados = int(pred.sum())
    valor_neto = vp * neg["beneficio_vp"] - contactados * neg["costo_contacto"]

    m = {
        "auc": roc_auc_score(y_arr, proba),
        "accuracy": accuracy_score(y_arr, pred),
        "precision": precision_score(y_arr, pred, zero_division=0),
        "recall": recall_score(y_arr, pred),
        "f1": f1_score(y_arr, pred),
        "pct_marcados": contactados / len(y_arr),
        "precision_top15": vp_top / n_top,
        "recall_top15": vp_top / y_arr.sum(),
        "valor_neto_por_cliente_mxn": valor_neto / len(y_arr),
    }
    # Fairness: recall por grupo y brecha máxima (Actividad 9)
    for g in GRUPOS_FAIRNESS:
        recalls = {}
        for valor in sorted(X[g].unique()):
            mask = (X[g].values == valor) & (y_arr == 1)
            recalls[valor] = float(pred[mask].mean()) if mask.any() else float("nan")
        m[f"recall_por_{g}"] = recalls
        m[f"brecha_recall_{g}"] = max(recalls.values()) - min(recalls.values())
    return {k: (round(float(v), 4) if isinstance(v, (float, np.floating)) else v) for k, v in m.items()}


def quality_gate(cand: dict, prod: dict | None, p: dict) -> dict:
    qg = p["quality_gate"]
    reglas = {
        f"AUC >= {qg['auc_min']}": cand["auc"] >= qg["auc_min"],
        f"Recall (umbral {p['negocio']['umbral']}) >= {qg['recall_min']}": cand["recall"] >= qg["recall_min"],
        f"Precisión >= {qg['precision_min']}": cand["precision"] >= qg["precision_min"],
    }
    for g in GRUPOS_FAIRNESS:
        reglas[f"Brecha de recall por {g} <= {qg['max_brecha_recall_grupos']}"] = (
            cand[f"brecha_recall_{g}"] <= qg["max_brecha_recall_grupos"])
    if prod is not None:
        for g in GRUPOS_FAIRNESS:
            reglas[f"Brecha por {g} no aumenta > {qg['max_aumento_brecha_vs_produccion']} vs producción"] = (
                cand[f"brecha_recall_{g}"] - prod[f"brecha_recall_{g}"] <= qg["max_aumento_brecha_vs_produccion"])
        reglas[f"Caída de AUC vs producción <= {qg['max_caida_auc_vs_produccion']}"] = (
            prod["auc"] - cand["auc"] <= qg["max_caida_auc_vs_produccion"])
    return {"aprobado": all(reglas.values()), "reglas": reglas}


def model_card(meta: dict) -> str:
    c, g = meta["metricas_candidato"], meta["quality_gate"]
    filas = "\n".join(f"| {r} | {'PASS' if ok else 'FAIL'} |" for r, ok in g["reglas"].items())
    return f"""# Model card - Churn Sierra Móvil

| Campo | Valor |
|---|---|
| Modelo | {meta['modelo']} |
| Hiperparámetros | {meta['hiperparametros']} |
| Datos | {meta['datos']} ({meta['n_train']} entrenamiento / {meta['n_test']} prueba) |
| Commit (git) | {meta['git_sha']} |
| Fecha (UTC) | {meta['fecha_utc']} |
| scikit-learn | {meta['sklearn']} |

## Métricas en prueba (umbral {meta['umbral']})
AUC {c['auc']} · Recall {c['recall']} · Precisión {c['precision']} · F1 {c['f1']} ·
Marcados {c['pct_marcados']:.1%} · Valor neto ${c['valor_neto_por_cliente_mxn']} MXN por cliente ·
Precisión top 15% {c['precision_top15']}

## Quality gate: {'APROBADO' if g['aprobado'] else 'RECHAZADO'}
| Regla | Resultado |
|---|---|
{filas}

## Uso previsto y límites
Priorizar clientes para campañas de retención (no para negar servicio ni fijar precios).
Variables sensibles (género, adulto mayor) se monitorean por brecha de recall; Partner y
Dependents pueden actuar como proxies (Actividad 9).
"""


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--params", default=str(RAIZ / "params.yaml"))
    ap.add_argument("--salida", default=str(RAIZ / "artifacts" / "candidate"))
    ap.add_argument("--grid", action="store_true", help="Grid Search de la Actividad 5 (más lento)")
    ap.add_argument("--mlflow", action="store_true", help="Registrar la corrida en MLflow (sqlite local)")
    a = ap.parse_args()

    p = cargar_params(a.params)
    X_train, X_test, y_train, y_test = cargar_particion(p)
    pipe = crear_pipeline(p, X_train)

    if a.grid:
        cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=p["particion"]["semilla"])
        gs = GridSearchCV(pipe, {"clf__C": [0.01, 0.1, 1, 10], "clf__class_weight": [None, "balanced"]},
                          cv=cv, scoring="roc_auc", n_jobs=-1).fit(X_train, y_train)
        modelo, hiper = gs.best_estimator_, {k.replace("clf__", ""): v for k, v in gs.best_params_.items()}
    else:
        modelo = pipe.fit(X_train, y_train)
        hiper = {"C": p["modelo"]["C"], "class_weight": p["modelo"]["class_weight"]}

    cand = evaluar(modelo, X_test, y_test, p)
    prod = None
    if MODELO_PRODUCCION.exists():
        prod_modelo = sio.load(MODELO_PRODUCCION, trusted=sio.get_untrusted_types(file=MODELO_PRODUCCION))
        prod = evaluar(prod_modelo, X_test, y_test, p)
    gate = quality_gate(cand, prod, p)

    meta = {
        "modelo": p["modelo"]["tipo"], "hiperparametros": hiper, "datos": p["datos"]["version"],
        "n_train": len(X_train), "n_test": len(X_test), "umbral": p["negocio"]["umbral"],
        "git_sha": git_sha(), "fecha_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M"),
        "sklearn": sklearn.__version__, "metricas_candidato": cand, "metricas_produccion": prod,
        "quality_gate": gate,
    }

    salida = Path(a.salida)
    salida.mkdir(parents=True, exist_ok=True)
    sio.dump(modelo, salida / "model.skops")
    (salida / "metrics.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
    (salida / "model_card.md").write_text(model_card(meta), encoding="utf-8")

    if a.mlflow:
        import mlflow
        mlflow.set_tracking_uri(f"sqlite:///{(RAIZ / 'mlflow.db').as_posix()}")
        mlflow.set_experiment(p["mlflow"]["experimento"])
        with mlflow.start_run(run_name=f"train_{meta['git_sha']}"):
            mlflow.set_tags({"git_sha": meta["git_sha"], "data_version": meta["datos"],
                             "quality_gate": "APROBADO" if gate["aprobado"] else "RECHAZADO"})
            mlflow.log_params({**hiper, "umbral": meta["umbral"], "semilla": p["particion"]["semilla"]})
            mlflow.log_metrics({k: v for k, v in cand.items() if isinstance(v, (int, float))})
            mlflow.log_artifacts(str(salida))

    print(f"Candidato: AUC {cand['auc']} | recall {cand['recall']} | precisión {cand['precision']}")
    if prod:
        print(f"Producción: AUC {prod['auc']} | recall {prod['recall']} | precisión {prod['precision']}")
    for regla, ok in gate["reglas"].items():
        print(f"  [{'PASS' if ok else 'FAIL'}] {regla}")
    print("QUALITY GATE:", "APROBADO" if gate["aprobado"] else "RECHAZADO")
    return 0 if gate["aprobado"] else 1


if __name__ == "__main__":
    sys.exit(main())
