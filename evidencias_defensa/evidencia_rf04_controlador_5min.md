# Evidencia real de ejecución continua de 5 minutos — Controlador CYSA (RF-04 y RF-06)

- **Fecha y hora de inicio:** 2026-12-14T21:29:35-04:00
- **Fecha y hora de fin:** 2026-12-14T21:34:35-04:00
- **Duración real medida:** 300.047 s (5 minutos continuos)
- **Módulo ejecutado:** `controlador/cysa_controlador/run.py` (`ejecutar()`) con `controlador/config/demo_int_01.yaml`
- **Total de reportes de estado publicados:** 47 (validados con contrato Pydantic `Estado`)
- **Intervalo máximo entre reportes:** 10.047 s (criterio RF-04: <= 30 s; periodo configurado: 10 s)
- **Intervalo promedio entre reportes:** 6.429 s
- **Cumple RF-04 (5 min continuos, <= 30 s):** SI
- **Cumple RF-06 (paso a LOCAL_SEGURO >60 s sin latidos y retorno a CENTRO):** SI

## Transiciones principales de modo y plan registradas

| # | t (s) | Hora local | Modo | Estado contrato | Plan activo | Fase |
| ---: | ---: | --- | --- | --- | --- | --- |
| 1 | 0.00 | 2026-12-14T21:29:35.099-04:00 | CENTRO | conectado | LOCAL_SEGURO | L1_NS_VERDE |
| 6 | 31.02 | 2026-12-14T21:30:06.113-04:00 | CENTRO | conectado | DEMO_FIJO | F1_NS_VERDE |
| 23 | 145.31 | 2026-12-14T21:32:00.406-04:00 | LOCAL_SEGURO | desconectado | DEMO_FIJO | F1_NS_AMBAR |
| 25 | 149.72 | 2026-12-14T21:32:04.819-04:00 | LOCAL_SEGURO | desconectado | LOCAL_SEGURO | L1_NS_VERDE |
| 30 | 180.03 | 2026-12-14T21:32:35.124-04:00 | CENTRO | conectado | LOCAL_SEGURO | L1_TODO_ROJO |
| 31 | 180.73 | 2026-12-14T21:32:35.826-04:00 | CENTRO | conectado | DEMO_FIJO | F1_NS_VERDE |

## Archivos generados
- `evidencia_rf04_controlador_5min.csv`: serie completa de todos los reportes emitidos con marca de tiempo, `mensaje_id` y delta en segundos.
- `evidencia_rf04_controlador_5min.log`: bitácora de consola de cambios de fase y estado.
- `evidencia_rf04_controlador_5min.json`: métricas resumidas en formato estructurado.
