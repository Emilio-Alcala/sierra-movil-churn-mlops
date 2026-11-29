"""Simula cambios realistas que el pipeline DEBE detener (evidencia de los quality gates).

  datos   Una "actualización mensual" de datos llega con un plan nuevo de internet no previsto
          ("Fiber optic 1Gbps") y TotalCharges vacíos: típico cambio en el sistema origen (ETL).
          -> Lo detiene el job "Pruebas de datos (contrato)" de CI.
  modelo  Alguien activa class_weight=balanced en params.yaml para "subir el recall".
          -> Recall 0.97, pero con el umbral de negocio 0.188 se contactaría a casi todos:
             precisión < 0.40. Lo detiene el quality gate de train.yml.

Uso (en una rama, nunca en main):  python -m scripts.simular_cambio datos|modelo
Para deshacer: cerrar el PR sin fusionar o revertir el commit.
"""
import sys

import pandas as pd

from src.utils import RAIZ, cargar_params


def datos() -> None:
    ruta = RAIZ / cargar_params()["datos"]["limpio"]
    df = pd.read_csv(ruta)
    nuevos = df[df["InternetService"] == "Fiber optic"].sample(40, random_state=7).copy()
    nuevos["customerID"] = [f"NEW-{i:04d}" for i in range(len(nuevos))]
    nuevos["InternetService"] = "Fiber optic 1Gbps"
    nuevos.loc[nuevos.index[:15], "TotalCharges"] = None
    pd.concat([df, nuevos]).to_csv(ruta, index=False)
    print(f"Agregadas {len(nuevos)} filas con plan 'Fiber optic 1Gbps' (15 sin TotalCharges) a {ruta.name}")


def modelo() -> None:
    ruta = RAIZ / "params.yaml"
    texto = ruta.read_text(encoding="utf-8")
    if "class_weight: null" not in texto:
        sys.exit("params.yaml ya no tiene class_weight: null")
    ruta.write_text(texto.replace("class_weight: null", "class_weight: balanced"), encoding="utf-8")
    print("params.yaml: class_weight null -> balanced")


if __name__ == "__main__":
    opciones = {"datos": datos, "modelo": modelo}
    if len(sys.argv) != 2 or sys.argv[1] not in opciones:
        sys.exit(__doc__)
    opciones[sys.argv[1]]()
