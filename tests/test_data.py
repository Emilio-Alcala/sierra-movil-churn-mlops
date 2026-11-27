"""Pruebas automatizadas de DATOS (Fase III): contrato, limpieza reproducible y casos corruptos."""
import json

import pandas as pd
import pytest

from src.prep import limpiar_datos
from src.utils import RAIZ, cargar_params
from src.validate_data import validar

P = cargar_params()
ESQUEMA = json.loads((RAIZ / P["datos"]["esquema"]).read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def limpio():
    return pd.read_csv(RAIZ / P["datos"]["limpio"])


def test_datos_limpios_cumplen_contrato(limpio):
    assert validar(limpio, ESQUEMA) == []


def test_limpieza_es_reproducible(limpio):
    # El crudo de Kaggle debe producir exactamente el CSV limpio versionado (Actividad 5)
    regenerado = limpiar_datos(pd.read_csv(RAIZ / P["datos"]["crudo"]))
    pd.testing.assert_frame_equal(regenerado, limpio, check_dtype=False)


@pytest.mark.parametrize("corrupcion, mensaje", [
    (lambda d: d.drop(columns=["tenure"]), "Columnas"),
    (lambda d: d.assign(TotalCharges=d["TotalCharges"].where(d.index > 10)), "nulos"),
    (lambda d: d.assign(Contract=d["Contract"].replace("One year", "1 año")), "Contract"),
    (lambda d: d.assign(MonthlyCharges=d["MonthlyCharges"] * 10), "MonthlyCharges"),
    (lambda d: pd.concat([d, d.head(5)]), "duplicados"),
    (lambda d: d.assign(Churn=1), "Tasa de churn"),
    (lambda d: d.head(1000), "Filas insuficientes"),
])
def test_validador_detecta_datos_corruptos(limpio, corrupcion, mensaje):
    errores = validar(corrupcion(limpio.copy()), ESQUEMA)
    assert any(mensaje in e for e in errores), errores
