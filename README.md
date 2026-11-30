# Sierra Móvil · Predicción de churn con MLOps/GitOps

[![CI](https://github.com/Emilio-Alcala/sierra-movil-churn-mlops/actions/workflows/ci.yml/badge.svg)](https://github.com/Emilio-Alcala/sierra-movil-churn-mlops/actions/workflows/ci.yml)
[![Train](https://github.com/Emilio-Alcala/sierra-movil-churn-mlops/actions/workflows/train.yml/badge.svg)](https://github.com/Emilio-Alcala/sierra-movil-churn-mlops/actions/workflows/train.yml)
[![Release](https://github.com/Emilio-Alcala/sierra-movil-churn-mlops/actions/workflows/release.yml/badge.svg)](https://github.com/Emilio-Alcala/sierra-movil-churn-mlops/actions/workflows/release.yml)
[![Deploy](https://github.com/Emilio-Alcala/sierra-movil-churn-mlops/actions/workflows/deploy.yml/badge.svg)](https://github.com/Emilio-Alcala/sierra-movil-churn-mlops/actions/workflows/deploy.yml)

Solución de IA para **priorizar campañas de retención** en Sierra Móvil (empresa ficticia de telecomunicaciones del norte de México, ~400,000 clientes). Un modelo estima la probabilidad de que cada cliente cancele, y una regla de costos de la Fase I decide a quién contactar.

> Proyecto integrador (Fase III) de *Gestión de Proyectos de Inteligencia Artificial*. Este repositorio consolida el recorrido completo: **Fase I** (¿vale la pena?) → **Fase II** (¿podemos construirlo?) → **Fase III** (¿podemos operarlo y defenderlo?).

## Resultado clave

| Métrica (prueba, 1,409 clientes) | Valor |
|---|---|
| AUC | 0.842 |
| Recall con umbral 0.188 | 0.874 (detecta 87% de las bajas) |
| Precisión con umbral 0.188 | 0.457 |
| Latencia p95 con 20 clientes (v1.2.0, GitHub Actions) | 30.9 ms (antes 186.3 ms; 5.1x más solicitudes por segundo) |
| Umbral de decisión | 0.188 = costo de contacto $46 / beneficio por baja evitada $244.80 |

Datos: [Telco Customer Churn (IBM, Kaggle)](https://www.kaggle.com/datasets/blastchar/telco-customer-churn), 7,043 clientes, 26.5% de churn.

## Pipeline MLOps/GitOps

```mermaid
flowchart LR
    A[Cambio en Git<br/>código · datos · params] --> B{CI<br/>ci.yml}
    B -->|ruff| B1[Lint]
    B1 --> B2[Contrato de datos]
    B2 --> B3[pytest<br/>API · datos · modelo]
    A -->|data/ src/ params.yaml| C[Train<br/>train.yml]
    C --> C1[prep → validar → entrenar]
    C1 --> C2{Quality gate}
    C2 -->|FAIL| X[Se detiene<br/>modelo rechazado]
    C2 -->|PASS| C3[Artefactos + MLflow<br/>model card]
    T[Tag vX.Y.Z] --> D[Release<br/>release.yml]
    D --> D1[Build Docker] --> D2[Smoke test] --> D3[Push GHCR<br/>+ GitHub Release]
    P[PR que cambia<br/>deploy/staging.env] --> E[Deploy<br/>deploy.yml]
    E --> E1[Pull imagen] --> E2[Smoke test<br/>staging] --> M[Monitoreo<br/>Act. 8]
```

| Workflow | Disparador | Qué garantiza |
|---|---|---|
| `ci.yml` | Cada push y PR | Código sin errores, datos que cumplen el contrato, 37 pruebas en verde |
| `train.yml` | Cambios en `data/`, `src/` o `params.yaml` | Reentrenamiento reproducible; un modelo que no pasa el quality gate no avanza |
| `release.yml` | Tag `vX.Y.Z` | La imagen se publica en GHCR solo si su smoke test pasa; el modelo y su model card quedan en un GitHub Release |
| `benchmark.yml` | Manual (dos versiones) | Comparación de carga antes/después en el mismo runner (optimización basada en datos) |
| `deploy.yml` | PR fusionado que cambia `deploy/staging.env` | GitOps: Git es la fuente de verdad del despliegue; rollback = revertir el commit |

## Estructura

```
src/            pipeline de ML: prep.py (limpieza) · validate_data.py (contrato) · train.py (entrenamiento + quality gate)
params.yaml     hiperparámetros, supuestos de negocio y mínimos del quality gate (versionados en Git)
data/           raw/ (Kaggle) · processed/ (limpio) · schema.json (contrato de datos)
model/          modelo en producción (model.skops, formato seguro sin pickle)
app/            API FastAPI + frontend HTML + observabilidad (logs y trazas por solicitud)
scripts/        smoke_test.py (prueba de un despliegue en ejecución)
.github/        workflows de CI, entrenamiento, release y deploy
tests/          pruebas de API, observabilidad, datos y modelo (pytest)
monitoring/     monitoreo de drift, SLO, alertas, respuesta a incidentes y runbooks (Act. 8)
escalabilidad/  pruebas de carga y de lote, análisis FinOps (Act. 9)
docs/           documentación por fase (fase1, act5, fase2, act8, act9, fase3) y bitácora
```

## Ejecución local (Windows, PowerShell)

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt

python -m src.prep            # crudo -> limpio (determinista)
python -m src.validate_data   # contrato de datos: PASS / FAIL
python -m src.train --mlflow  # entrena, compara con producción y aplica el quality gate
pytest                        # 37 pruebas: API, observabilidad, datos y modelo
uvicorn app.main:app --reload # API en http://127.0.0.1:8000
```

## Quality gate (el modelo no llega a producción si falla cualquiera)

| Regla | Mínimo |
|---|---|
| AUC | ≥ 0.80 |
| Recall con umbral de negocio | ≥ 0.80 |
| Precisión con umbral de negocio | ≥ 0.40 |
| Caída de AUC frente a producción | ≤ 0.01 |
| Brecha de recall por género, adulto mayor y dependientes | ≤ 0.20 y sin aumentar > 2 pp frente a producción |

Las reglas de fairness siguen el plan de escalamiento responsable de la Actividad 9 (etapa 1: línea base de 19 pp; metas de 15 y 10 pp).

## Trazabilidad entre fases

| Fase / actividad | Aporte | Dónde |
|---|---|---|
| Fase I | Business case, ROI, umbral por costos | `docs/fase1/` |
| Act. 5 | Limpieza de datos, Grid Search, MLflow | `src/prep.py`, `src/train.py`, `docs/act5/` |
| Act. 6 | Evaluación y umbral 0.188 | `model/`, `tests/data/` |
| Fase II | API, Docker, pruebas, despliegue en nube | `app/`, `Dockerfile`, `docs/fase2/` |
| Act. 8 | Monitoreo, incidentes y runbooks | `monitoring/`, `docs/act8/` |
| Act. 9 | Escalabilidad, FinOps, auditoría ética | `escalabilidad/`, `docs/act9/` |
| Fase III | CI/CD, pruebas de datos y modelo, versionado, GitOps | `.github/workflows/`, `src/`, `docs/fase3/` |

Autor: Emilio Alcalá Aguirre ([@Emilio-Alcala](https://github.com/Emilio-Alcala)) · Licencia: uso académico.
