"""Smoke test de un despliegue en ejecución (contenedor local, runner de CI o nube).

1. Espera a que /health responda (hasta --espera segundos).
2. Verifica que la versión desplegada sea la esperada (la del tag o del manifiesto GitOps).
3. Ejecuta los casos funcionales, extremos e inválidos de la Fase II (tests/pruebas_api.py).

Uso:  python scripts/smoke_test.py http://localhost:8000 --version 1.1.0
"""
import argparse
import subprocess
import sys
import time
from pathlib import Path

import requests

RAIZ = Path(__file__).resolve().parents[1]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("url")
    ap.add_argument("--version", help="versión esperada en /info (opcional)")
    ap.add_argument("--espera", type=int, default=60)
    a = ap.parse_args()
    url = a.url.rstrip("/")

    limite = time.time() + a.espera
    while True:
        try:
            r = requests.get(f"{url}/health", timeout=3)
            if r.ok and r.json().get("modelo_cargado"):
                print(f"[PASS] /health -> {r.json()}")
                break
        except requests.RequestException:
            pass
        if time.time() > limite:
            print(f"[FAIL] el servicio no respondió en {a.espera} s")
            return 1
        time.sleep(2)

    info = requests.get(f"{url}/info", timeout=5).json()
    print(f"[INFO] /info -> versión {info.get('version_api')} · commit {info.get('git_sha')} · umbral {info.get('umbral')}")
    if a.version and info.get("version_api") != a.version:
        print(f"[FAIL] versión desplegada {info.get('version_api')} != esperada {a.version}")
        return 1

    return subprocess.call([sys.executable, str(RAIZ / "tests" / "pruebas_api.py"), url])


if __name__ == "__main__":
    sys.exit(main())
