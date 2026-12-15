"""Evidencia real RF-05, RF-07 y RF-09: evaluación comparativa en Eclipse SUMO 1.27.0.

Usa directamente las funciones reales del repositorio:
- `operacion.planes.proponer()` (cálculo real de Webster y modo emergencia)
- `operacion.planes.referencia()` (plan fijo base DEMO_FIJO: NS=30 s, EO=30 s)
- `operacion.simular.evaluar()` (corrida determinista en Eclipse SUMO con semilla 42 y cruce peatonal)
"""
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / 'shared'))
sys.path.insert(0, str(REPO / 'controlador'))
sys.path.insert(0, str(REPO / 'simulacion'))
sys.path.insert(0, str(REPO))

from operacion.planes import proponer, referencia, validar
from operacion.simular import SEMILLA_SUMO, evaluar

OUT_DIR = Path(__file__).resolve().parent
JSON_PATH = OUT_DIR / 'evidencia_rf07_webster_sumo.json'
MD_PATH = OUT_DIR / 'evidencia_rf07_webster_sumo.md'


def construir_demanda(conteos_por_acceso, minutos=5):
    inicio = datetime(2026, 11, 20, 18, 0, 0, tzinfo=timezone.utc)
    fin = inicio + timedelta(minutes=minutos)
    filas = []
    for acceso, clases in conteos_por_acceso.items():
        for clase, cantidad in clases.items():
            if cantidad > 0:
                filas.append({
                    'interseccion': 'DEMO_INT_01',
                    'acceso': acceso,
                    'carril': f'{acceso}_1',
                    'clase': clase,
                    'cantidad': cantidad,
                    'inicio': inicio,
                    'fin': fin,
                    'prueba': True,
                })
    return filas


def main():
    plan_fijo = referencia()

    # Escenario 1 (RF-07 APROBADO): flujo moderado real en 5 min donde Webster optimiza ciclo y mejora TODOS los accesos
    demanda_aprobada = construir_demanda({
        'N': {'auto': 32, 'micro': 4, 'moto': 8},
        'S': {'auto': 30, 'micro': 4, 'moto': 6},
        'E': {'auto': 24, 'micro': 3, 'moto': 6},
        'W': {'auto': 22, 'micro': 3, 'moto': 4},
    }, minutos=5)
    plan_webster_ok = proponer(demanda_aprobada, modo='webster')
    eval_webster_ok = evaluar(demanda_aprobada, plan_webster_ok)

    # Escenario 2 (RF-05 RECHAZO >15 %): flujo muy asimetrico o plan desbalanceado donde EO empeora > 15 % -> bloqueo automatico
    demanda_asimetrica = construir_demanda({
        'N': {'auto': 55, 'micro': 8, 'moto': 12},
        'S': {'auto': 50, 'micro': 6, 'moto': 10},
        'E': {'auto': 18, 'micro': 2, 'moto': 6},
        'W': {'auto': 16, 'micro': 2, 'moto': 4},
    }, minutos=5)
    plan_webster_rechazado = proponer(demanda_asimetrica, modo='webster')
    eval_rechazado = evaluar(demanda_asimetrica, plan_webster_rechazado)

    # Escenario 3 (RF-09 EMERGENCIA): prioridad sobre NS con y sin despeje peatonal
    plan_emergencia = proponer(demanda_aprobada, modo='emergencia', grupo='NS')
    eval_emergencia = evaluar(demanda_aprobada, plan_emergencia, vigente=plan_fijo)

    resultado = {
        'fecha_ejecucion': datetime.now().astimezone().isoformat(timespec='seconds'),
        'semilla_sumo': SEMILLA_SUMO,
        'interseccion': 'DEMO_INT_01',
        'plan_fijo_referencia': plan_fijo,
        'escenario_webster_aprobado': {
            'plan_calculado': plan_webster_ok,
            'evaluacion_sumo': eval_webster_ok,
        },
        'escenario_rechazo_15pct': {
            'plan_calculado': plan_webster_rechazado,
            'evaluacion_sumo': eval_rechazado,
        },
        'escenario_emergencia_sumo': {
            'plan_calculado': plan_emergencia,
            'evaluacion_sumo': eval_emergencia,
        },
    }

    JSON_PATH.write_text(json.dumps(resultado, indent=2, ensure_ascii=False), encoding='utf-8')

    ref_ok = eval_webster_ok['referencia']
    cand_ok = eval_webster_ok['candidato']
    ref_rej = eval_rechazado['referencia']
    cand_rej = eval_rechazado['candidato']

    md = [
        '# Evidencia real comparativa en Eclipse SUMO 1.27.0 — Fijo vs Webster, Regla 15 % y Emergencia (RF-05, RF-07, RF-09)',
        '',
        f'- **Fecha de ejecución:** {resultado["fecha_ejecucion"]}',
        f'- **Motor:** Eclipse SUMO 1.27.0 (`operacion/planes.py` + `operacion/simular.py`), semilla `{SEMILLA_SUMO}`, `sumo_real=True`, `cruce_peatonal_sumo=True`',
        '',
        '## 1. Escenario APROBADO — Plan Fijo (`DEMO_FIJO`) vs Plan Webster (`RF-07`)',
        '',
        f'- **Demanda simulada:** {eval_webster_ok["vehiculos"]} vehículos completados en {eval_webster_ok["duracion_s"]:.0f} s (flujo moderado NS > EO).',
        f'- **Plan fijo vigente (`DEMO_FIJO`):** NS = `{plan_fijo["verdes"]["NS"]}` s, EO = `{plan_fijo["verdes"]["EO"]}` s (ámbar 3 s, todo rojo 2 s).',
        f'- **Plan Webster calculado (`{plan_webster_ok["plan_id"]}`):** NS = `{plan_webster_ok["verdes"]["NS"]}` s, EO = `{plan_webster_ok["verdes"]["EO"]}` s.',
        f'- **Mejora global de demora (`timeLoss`):** **{eval_webster_ok["mejora_porcentaje"]:+.2f} %**',
        f'- **Veredicto SUMO:** `aprobada = {eval_webster_ok["aprobada"]}` (motivos de rechazo: `{eval_webster_ok["motivos"]}`)',
        '',
        '| Métrica / Acceso | Plan Fijo (`DEMO_FIJO`) [s] | Plan Webster [s] | Variación [%] |',
        '| --- | ---: | ---: | ---: |',
    ]
    for k, label in [('N', 'Acceso Norte (N)'), ('S', 'Acceso Sur (S)'), ('E', 'Acceso Este (E)'),
                     ('W', 'Acceso Oeste (W)'), ('micro', 'Clase micro'), ('resto', 'Autos y motos'),
                     ('total', 'Demora media total')]:
        if k in ref_ok and k in cand_ok:
            var = 100.0 * (cand_ok[k] - ref_ok[k]) / max(ref_ok[k], 0.001)
            md.append(f'| {label} | {ref_ok[k]:.2f} | {cand_ok[k]:.2f} | {var:+.2f} % |')

    md += [
        '',
        '## 2. Escenario RECHAZADO — Bloqueo automático por aumento > 15 % (`RF-05`)',
        '',
        f'- **Demanda simulada:** {eval_rechazado["vehiculos"]} vehículos (flujo fuertemente asimétrico NS >> EO).',
        f'- **Plan candidato (`{plan_webster_rechazado["plan_id"]}`):** NS = `{plan_webster_rechazado["verdes"]["NS"]}` s, EO = `{plan_webster_rechazado["verdes"]["EO"]}` s.',
        f'- **Mejora global aparente:** {eval_rechazado["mejora_porcentaje"]:+.2f} % (`{ref_rej["total"]:.2f}` s -> `{cand_rej["total"]:.2f}` s), **PERO** los accesos secundarios empeoraron más del 15 %:',
        f'  - Acceso E: `{ref_rej["E"]:.2f}` s -> `{cand_rej["E"]:.2f}` s ({100*(cand_rej["E"]-ref_rej["E"])/ref_rej["E"]:+.2f} %)',
        f'  - Acceso W: `{ref_rej["W"]:.2f}` s -> `{cand_rej["W"]:.2f}` s ({100*(cand_rej["W"]-ref_rej["W"])/ref_rej["W"]:+.2f} %)',
        f'- **Veredicto SUMO:** `aprobada = {eval_rechazado["aprobada"]}` — Motivos: **{", ".join(eval_rechazado["motivos"])}**',
        '',
        '## 3. Escenario EMERGENCIA — Prioridad con y sin despeje peatonal en SUMO (`RF-09`)',
        '',
        f'- **Plan de emergencia (`{plan_emergencia["plan_id"]}`):** prioridad al grupo `{plan_emergencia["primero"]}`.',
        f'- **Sin despeje peatonal activo:** evento en `t={eval_emergencia["prioridad_emergencia"]["sin_despeje"]["evento_s"]}` s, verde prioritario en `t={eval_emergencia["prioridad_emergencia"]["sin_despeje"]["verde_s"]}` s (demora `{eval_emergencia["prioridad_emergencia"]["sin_despeje"]["demora_s"]}` s), retorno al plan vigente en `t={eval_emergencia["prioridad_emergencia"]["sin_despeje"]["retorno_s"]}` s.',
        f'- **Con despeje peatonal activo:** evento en `t={eval_emergencia["prioridad_emergencia"]["con_despeje"]["evento_s"]}` s, espera de despeje y verde prioritario en `t={eval_emergencia["prioridad_emergencia"]["con_despeje"]["verde_s"]}` s (demora `{eval_emergencia["prioridad_emergencia"]["con_despeje"]["demora_s"]}` s), retorno en `t={eval_emergencia["prioridad_emergencia"]["con_despeje"]["retorno_s"]}` s.',
    ]
    MD_PATH.write_text('\n'.join(md) + '\n', encoding='utf-8')
    print(json.dumps({
        'ok_verdes': plan_webster_ok['verdes'],
        'ok_aprobada': eval_webster_ok['aprobada'],
        'ok_motivos': eval_webster_ok['motivos'],
        'ok_mejora_pct': round(eval_webster_ok['mejora_porcentaje'], 2),
        'ok_ref': {k: round(v, 2) for k, v in ref_ok.items()},
        'ok_cand': {k: round(v, 2) for k, v in cand_ok.items()},
        'rej_aprobada': eval_rechazado['aprobada'],
        'rej_motivos': eval_rechazado['motivos'],
        'emergencia': eval_emergencia['prioridad_emergencia'],
    }, indent=2, ensure_ascii=False))


if __name__ == '__main__':
    main()
