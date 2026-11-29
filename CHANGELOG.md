# Changelog

Versionado semántico. Código, datos y modelo se versionan juntos con tags `vX.Y.Z`.

## [Unreleased] - Fase III
### Agregado
- Pipeline de datos y entrenamiento reproducible: `src/prep.py`, `src/validate_data.py`, `src/train.py`, `params.yaml`.
- Contrato de datos `data/schema.json` y quality gate (desempeño, negocio, fairness, no regresión).
- Pruebas de datos (`tests/test_data.py`) y de modelo (`tests/test_model.py`).
- Workflows de GitHub Actions: `ci.yml`, `train.yml`, `release.yml` (GHCR + GitHub Release) y `deploy.yml` (GitOps).
- `scripts/smoke_test.py` y `scripts/simular_cambio.py` (simulación de cambios que los gates deben detener); plantilla de PR.
- La API expone versión y commit (`APP_VERSION`, `GIT_SHA`) en `/info`.
- Consolidación de documentación previa en `docs/` (Fase I, Act. 5, Fase II, Act. 8, Act. 9).

## [1.0.0] - Fase II / Actividades 8 y 9 (antecedentes)
- API FastAPI + frontend, Docker, pruebas de API (Fase II).
- Observabilidad, monitoreo de drift y runbooks (Act. 8). Pruebas de carga y lote (Act. 9).
- Modelo: regresión logística (C=10), umbral 0.188 por costos de la Fase I (Act. 5 y 6).
