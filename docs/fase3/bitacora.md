# Bitácora de trabajo - Fase III

Registro de decisiones, problemas y resultados (evidencia de autenticidad del proceso).

| Fecha | Paso | Qué se hizo / decidió | Resultado o evidencia |
|---|---|---|---|
| 2026-11-27 | 0. Inventario | Revisión de entregables previos (Act. 5, 6, 8, 9 y Fase II). La Act. 9 no traía `monitoring/` (se toma de la Act. 8). | Lista de componentes reutilizables y huecos |
| 2026-11-27 | 0. Inventario | Hueco: no había script de entrenamiento en el repo desplegado (el modelo venía del notebook de la Act. 6). Se recupera `fuentes/train.py` de la Act. 5. | Reentrenar con C=10, 80/20, semilla 42 reproduce `model.skops` (diferencia máx. de probabilidad 7.7e-12; AUC 0.8415, recall 0.874, precisión 0.457) |
| 2026-11-27 | 1. Repo | Nuevo repo `sierra-movil-churn-mlops` que consolida Fase I, Act. 5, Fase II, Act. 8 y Act. 9. Parámetros en `params.yaml`; contrato de datos en `data/schema.json`. | 34 pruebas PASS (API, observabilidad, datos, modelo) |
| 2026-11-27 | 1. Repo | Problema: el primer quality gate (brecha de recall ≤ 0.10) **rechazó al propio modelo en producción** (brecha por adulto mayor 0.143; por dependientes 0.193). | Se alinea el gate con el plan de escalamiento responsable de la Act. 9: etapa 1 = no superar la línea base de ~19 pp (tope 0.20) ni empeorar > 2 pp frente a producción; metas 0.15 y 0.10 en etapas 2 y 3 |
| 2026-11-27 | 1. Repo | Lint con ruff (reglas de errores reales: sintaxis, nombres indefinidos, imports sin uso). | 2 hallazgos en código previo corregidos (import y variable sin uso) |
| 2026-11-27 | 1. Repo | Primer push a GitHub; Actions habilitado en el repo público. | Commit inicial en `main` |
| 2026-11-27 | 2. Pipeline | Se diseñan 4 workflows separados por responsabilidad (CI, CT, release, deploy) en lugar de uno solo: cada uno tiene su disparador y su evidencia. | `ci.yml`, `train.yml`, `release.yml`, `deploy.yml` validados con actionlint |
| 2026-11-27 | 2. Pipeline | Decisión: la imagen se construye y prueba **antes** de publicarse en GHCR (no se publica una imagen rota). Versión y commit se inyectan en la imagen y se verifican en `/info`. | Smoke test local: 15/15 casos PASS; versión incorrecta detectada como FAIL |
| 2026-11-27 | 2. Pipeline | Decisión GitOps: el despliegue se dispara por un cambio en `deploy/staging.env` vía PR (estado deseado en Git), no por el tag. | Rollback = revertir el commit del manifiesto |
| 2026-11-27 | 2. Pipeline | Push de workflows; CI, Train (manual) y Release v1.1.0 ejecutados en GitHub. | Imagen en GHCR + GitHub Release v1.1.0 |
| 2026-11-27 | 3. GitOps | Protección de `main` (ruleset): solo por PR, CI obligatorio en verde, sin force push ni borrado. Plantilla de PR con checklist. | Captura del ruleset |
| 2026-11-27 | 3. GitOps | Primer despliegue a staging por PR: se crea `deploy/staging.env` con `IMAGE_TAG=1.1.0`. | Run de `Deploy` + entorno `staging` en GitHub |
| 2026-11-27 | 3. GitOps | Simulación 1 (datos): actualización mensual con plan nuevo "Fiber optic 1Gbps" y TotalCharges vacíos. | CI bloquea el PR (contrato de datos FAIL); PR cerrado sin fusionar |
| 2026-11-27 | 3. GitOps | Simulación 2 (modelo): `class_weight=balanced` para subir recall. Recall 0.97 pero precisión 0.387 con umbral 0.188 (contactaría a casi todos). | Quality gate RECHAZADO; se revierte el cambio y el PR vuelve a verde |
