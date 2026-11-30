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
| 2026-11-29 | 3. GitOps | Ruleset, PR de herramientas, primer deploy a staging (1.1.0) y simulaciones de datos y modelo ejecutados. | Todo verde/rojo según lo esperado (capturas F3_09 a F3_16) |
| 2026-11-29 | 4. Optimización | Perfilado: `predict_proba` tarda ~7 ms por solicitud (DataFrame + ColumnTransformer + OneHotEncoder); explica el techo de la Act. 9 (p95 hasta 234 ms, 25-99 req/s). | Medición con 300 repeticiones |
| 2026-11-29 | 4. Optimización | Decisión: inferencia compilada (suma de pesos del mismo modelo) con fallback a scikit-learn; no se reentrena ni cambia el modelo. | 37 pruebas PASS; equivalencia < 1e-9 en 7,043 clientes; ninguna decisión cambia |
| 2026-11-29 | 4. Optimización | Benchmark local (8 s por nivel). 20 clientes: p95 383 → 30 ms; 64 → 878 req/s; 0% errores. | `docs/fase3/evidencias/benchmark_local/` |
| 2026-11-29 | 5. Documentos | Documento del pipeline (9 págs.) y documento técnico de operación (10 págs.) en .docx, con diagrama del pipeline y gráfica del benchmark. | `docs/fase3/` |
| 2026-11-29 | 4. Optimización | Benchmark #1 en GitHub Actions (mismo runner, 15 s por nivel). 20 clientes: p95 186.3 → 30.9 ms; 148.6 → 753.6 req/s (5.1×); errores 0.28%. La mejora es menor que en la laptop pero consistente en todos los niveles. | Captura F3_17; `scripts/grafica_benchmark.py` genera la Figura 3 |
| 2026-11-29 | 6. Portfolio | Portfolio de 10 diapositivas en PowerPoint con notas del orador que sirven de guion del video. | `docs/fase3/` |
