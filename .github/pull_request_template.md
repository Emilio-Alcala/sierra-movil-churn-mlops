## Qué cambia y por qué
<!-- Una o dos líneas. Liga el issue o la decisión de la bitácora si aplica. -->

## Tipo de cambio
- [ ] Código de la API / app
- [ ] Datos (`data/`)
- [ ] Modelo o parámetros (`src/`, `params.yaml`)
- [ ] Despliegue (`deploy/`): versión que se despliega: `____`
- [ ] Documentación

## Checklist
- [ ] CI en verde (lint, contrato de datos, pytest)
- [ ] Si toca datos/modelo: quality gate de `Train` APROBADO y métricas revisadas en el resumen del run
- [ ] Si toca `deploy/`: la imagen existe en GHCR (Release en verde) y se conoce la versión anterior para rollback
- [ ] Bitácora (`docs/fase3/bitacora.md`) y `CHANGELOG.md` actualizados
