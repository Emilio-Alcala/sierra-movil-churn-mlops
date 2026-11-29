"""Equivalencia de la inferencia compilada (v1.2.0) contra scikit-learn en TODO el dataset."""
import numpy as np
import pandas as pd
import pytest
import skops.io as sio

from app.inferencia import ModeloCompilado, Predictor
from src.utils import RAIZ, cargar_params

P = cargar_params()


@pytest.fixture(scope="module")
def modelo():
    ruta = RAIZ / "model" / "model.skops"
    return sio.load(ruta, trusted=sio.get_untrusted_types(file=ruta))


@pytest.fixture(scope="module")
def clientes():
    return pd.read_csv(RAIZ / P["datos"]["limpio"]).drop(columns=["customerID", "Churn"])


def test_misma_probabilidad_que_sklearn_en_todos_los_clientes(modelo, clientes):
    comp = ModeloCompilado(modelo)
    rapida = np.array([comp.probabilidad(r) for r in clientes.to_dict("records")])
    original = modelo.predict_proba(clientes)[:, 1]
    assert np.abs(rapida - original).max() < 1e-9
    umbral = P["negocio"]["umbral"]
    assert ((rapida >= umbral) == (original >= umbral)).all()   # ninguna decisión cambia


def test_categoria_nueva_se_ignora_como_onehot(modelo, clientes):
    cliente = clientes.iloc[0].to_dict() | {"Contract": "Five year"}
    esperado = modelo.predict_proba(pd.DataFrame([cliente]))[0, 1]
    assert ModeloCompilado(modelo).probabilidad(cliente) == pytest.approx(esperado, abs=1e-9)


def test_fallback_a_sklearn_si_el_modelo_no_es_compilable(clientes):
    from sklearn.dummy import DummyClassifier
    from sklearn.pipeline import Pipeline
    from sklearn.preprocessing import OneHotEncoder
    pipe = Pipeline([("prep", OneHotEncoder(handle_unknown="ignore")), ("clf", DummyClassifier())])
    pipe.fit(clientes[["Contract"]], [0, 1] * (len(clientes) // 2) + [0] * (len(clientes) % 2))
    assert Predictor(pipe).modo == "sklearn"
