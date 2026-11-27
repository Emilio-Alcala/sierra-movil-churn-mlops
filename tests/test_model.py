"""Pruebas automatizadas del MODELO (Fase III): reproducibilidad, desempeño mínimo y quality gate."""
import numpy as np
import pytest
import skops.io as sio

from src.train import MODELO_PRODUCCION, cargar_particion, crear_pipeline, evaluar, quality_gate
from src.utils import cargar_params

P = cargar_params()


@pytest.fixture(scope="module")
def particion():
    return cargar_particion(P)


@pytest.fixture(scope="module")
def produccion():
    return sio.load(MODELO_PRODUCCION, trusted=sio.get_untrusted_types(file=MODELO_PRODUCCION))


def test_reentrenamiento_reproduce_modelo_en_produccion(particion, produccion):
    X_train, X_test, y_train, _ = particion
    nuevo = crear_pipeline(P, X_train).fit(X_train, y_train)
    diff = np.abs(nuevo.predict_proba(X_test)[:, 1] - produccion.predict_proba(X_test)[:, 1]).max()
    assert diff < 1e-6


def test_modelo_en_produccion_cumple_quality_gate(particion, produccion):
    _, X_test, _, y_test = particion
    m = evaluar(produccion, X_test, y_test, P)
    assert quality_gate(m, None, P)["aprobado"], m
    assert m["recall"] == pytest.approx(0.874, abs=1e-3)      # Actividad 6
    assert m["precision"] == pytest.approx(0.457, abs=1e-3)


def test_quality_gate_rechaza_modelo_degradado(particion, produccion):
    _, X_test, _, y_test = particion
    prod = evaluar(produccion, X_test, y_test, P)
    malo = dict(prod, auc=0.75, recall=0.60)
    gate = quality_gate(malo, prod, P)
    assert not gate["aprobado"]
