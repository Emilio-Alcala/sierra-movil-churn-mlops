"""Inferencia compilada (Fase III, optimización v1.2.0).

Problema medido: en cada solicitud, predict_proba de scikit-learn tardaba ~7 ms, casi todo
en armar el DataFrame y pasarlo por ColumnTransformer + OneHotEncoder. Con un solo proceso,
ese costo limitaba el rendimiento (Actividad 9: p95 de hasta 234 ms con 20 clientes).

Solución: una regresión logística es  p = 1 / (1 + e^-(b0 + sum(w_i * x_i))).
Al arrancar la API se "compilan" los coeficientes del MISMO model.skops en:
  - numéricas: peso / escala y media del StandardScaler,
  - categóricas: una tabla {(columna, valor): peso} del OneHotEncoder.
Predecir se vuelve una suma de ~20 números, sin pandas ni scikit-learn por solicitud.

Equivalencia: tests/test_inferencia.py compara contra predict_proba en los 7,043 clientes
(diferencia < 1e-9). Si el modelo no es Pipeline(StandardScaler + OneHotEncoder +
LogisticRegression), se usa el camino normal de scikit-learn (fallback automático).
"""
import math

import pandas as pd


class ModeloCompilado:
    """Regresión logística reducida a una suma de pesos (sin dependencias por solicitud)."""

    def __init__(self, pipeline):
        prep = pipeline.named_steps["prep"]
        clf = pipeline.named_steps["clf"]
        if clf.__class__.__name__ != "LogisticRegression" or clf.coef_.shape[0] != 1:
            raise TypeError("Solo se compila una regresión logística binaria")
        pesos = clf.coef_[0]
        self.intercepto = float(clf.intercept_[0])
        self.numericas = []          # (columna, peso_escalado, media)
        self.categorias = {}         # (columna, valor) -> peso
        pos = 0
        for nombre, trans, columnas in prep.transformers_:
            tipo = trans.__class__.__name__
            if nombre == "remainder" and trans == "drop":
                continue
            if tipo == "StandardScaler":
                for j, col in enumerate(columnas):
                    escala = float(trans.scale_[j]) if trans.with_std else 1.0
                    media = float(trans.mean_[j]) if trans.with_mean else 0.0
                    self.numericas.append((col, float(pesos[pos]) / escala, media))
                    pos += 1
            elif tipo == "OneHotEncoder" and trans.drop_idx_ is None:
                for col, valores in zip(columnas, trans.categories_):
                    for v in valores:
                        self.categorias[(col, str(v))] = float(pesos[pos])
                        pos += 1
            else:
                raise TypeError(f"Transformador no soportado: {nombre}={tipo}")
        if pos != len(pesos):
            raise TypeError("El número de pesos no coincide con las variables transformadas")
        self.columnas_cat = sorted({c for c, _ in self.categorias})

    def probabilidad(self, cliente: dict) -> float:
        z = self.intercepto
        for col, w, media in self.numericas:
            z += w * (float(cliente[col]) - media)
        for col in self.columnas_cat:
            z += self.categorias.get((col, str(cliente[col])), 0.0)  # categoría nueva = ignorar (handle_unknown)
        return 1.0 / (1.0 + math.exp(-z))


class Predictor:
    """Usa la versión compilada si se puede; si no, el Pipeline de scikit-learn."""

    def __init__(self, pipeline):
        self.pipeline = pipeline
        try:
            self.compilado = ModeloCompilado(pipeline)
            self.modo = "compilado"
        except (TypeError, AttributeError, KeyError):
            self.compilado = None
            self.modo = "sklearn"

    def probabilidad(self, cliente: dict) -> float:
        if self.compilado is not None:
            return self.compilado.probabilidad(cliente)
        return float(self.pipeline.predict_proba(pd.DataFrame([cliente]))[0, 1])
