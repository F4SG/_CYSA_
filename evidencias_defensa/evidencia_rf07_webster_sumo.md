# Evidencia real comparativa en Eclipse SUMO 1.27.0 — Fijo vs Webster, Regla 15 % y Emergencia (RF-05, RF-07, RF-09)

- **Fecha de ejecución:** 2026-12-14T21:29:38-04:00
- **Motor:** Eclipse SUMO 1.27.0 (`operacion/planes.py` + `operacion/simular.py`), semilla `42`, `sumo_real=True`, `cruce_peatonal_sumo=True`

## 1. Escenario APROBADO — Plan Fijo (`DEMO_FIJO`) vs Plan Webster (`RF-07`)

- **Demanda simulada:** 146 vehículos completados en 1200 s (flujo moderado NS > EO).
- **Plan fijo vigente (`DEMO_FIJO`):** NS = `30` s, EO = `30` s (ámbar 3 s, todo rojo 2 s).
- **Plan Webster calculado (`OP_b55c13a5acd61b36`):** NS = `17.23` s, EO = `12.77` s.
- **Mejora global de demora (`timeLoss`):** **+14.63 %**
- **Veredicto SUMO:** `aprobada = True` (motivos de rechazo: `[]`)

| Métrica / Acceso | Plan Fijo (`DEMO_FIJO`) [s] | Plan Webster [s] | Variación [%] |
| --- | ---: | ---: | ---: |
| Acceso Norte (N) | 17.62 | 14.17 | -19.60 % |
| Acceso Sur (S) | 15.72 | 15.29 | -2.74 % |
| Acceso Este (E) | 18.83 | 14.07 | -25.26 % |
| Acceso Oeste (W) | 17.06 | 15.59 | -8.59 % |
| Clase micro | 11.11 | 13.45 | +20.99 % |
| Autos y motos | 17.91 | 14.87 | -16.97 % |
| Demora media total | 17.26 | 14.74 | -14.63 % |

## 2. Escenario RECHAZADO — Bloqueo automático por aumento > 15 % (`RF-05`)

- **Demanda simulada:** 189 vehículos (flujo fuertemente asimétrico NS >> EO).
- **Plan candidato (`OP_a2fccca11a6bfc8b`):** NS = `33.961` s, EO = `11.085` s.
- **Mejora global aparente:** +43.52 % (`26.79` s -> `15.13` s), **PERO** los accesos secundarios empeoraron más del 15 %:
  - Acceso E: `19.81` s -> `25.70` s (+29.71 %)
  - Acceso W: `18.52` s -> `26.57` s (+43.50 %)
- **Veredicto SUMO:** `aprobada = False` — Motivos: **Aumento superior al 15 % en E, Aumento superior al 15 % en W**

## 3. Escenario EMERGENCIA — Prioridad con y sin despeje peatonal en SUMO (`RF-09`)

- **Plan de emergencia (`OP_271d09b26167a24e`):** prioridad al grupo `NS`.
- **Sin despeje peatonal activo:** evento en `t=29.5` s, verde prioritario en `t=34.5` s (demora `5.0` s), retorno al plan vigente en `t=56.73` s.
- **Con despeje peatonal activo:** evento en `t=76.0` s, espera de despeje y verde prioritario en `t=83.667` s (demora `7.667` s), retorno en `t=105.897` s.
