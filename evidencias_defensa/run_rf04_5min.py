"""Evidencia real RF-04 y RF-06: corrida continua de 5 minutos del controlador emulado CYSA.

Ejecuta el bucle real `cysa_controlador.run.ejecutar()` con `controlador/config/demo_int_01.yaml`
durante 300 segundos reales (5 minutos), incluyendo un corte de latidos entre t=90 s y t=180 s
para verificar además la transición a LOCAL_SEGURO (>60 s sin latidos) y la recuperación a CENTRO.
"""
import csv
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / 'shared'))
sys.path.insert(0, str(REPO / 'controlador'))

from cysa_controlador.centro import CentroSimulado
from cysa_controlador.controlador import ControladorEmulado
from cysa_controlador.mmu import MMUSimulada
from cysa_controlador.run import cargar_config, ejecutar

OUT_DIR = Path(__file__).resolve().parent
CSV_PATH = OUT_DIR / 'evidencia_rf04_controlador_5min.csv'
LOG_PATH = OUT_DIR / 'evidencia_rf04_controlador_5min.log'
MD_PATH = OUT_DIR / 'evidencia_rf04_controlador_5min.md'
JSON_PATH = OUT_DIR / 'evidencia_rf04_controlador_5min.json'

DURACION_S = 300.0
CORTE = (90.0, 180.0)


class CentroRegistrador(CentroSimulado):
    def __init__(self, inicio_mono, corte, ctrl):
        super().__init__(inicio_mono, corte)
        self.inicio_mono = inicio_mono
        self.ctrl = ctrl
        self.ultimo_mono = None
        self.registros = []

    def publicar_estado(self, estado):
        ahora_mono = time.monotonic()
        ahora_local = datetime.now().astimezone()
        transcurrido = round(ahora_mono - self.inicio_mono, 3)
        delta = 0.0 if self.ultimo_mono is None else round(ahora_mono - self.ultimo_mono, 3)
        self.ultimo_mono = ahora_mono
        datos = estado.model_dump(mode='json')
        self.registros.append({
            'n': len(self.registros) + 1,
            'mensaje_id': datos['mensaje_id'],
            'timestamp_local': ahora_local.isoformat(timespec='milliseconds'),
            'timestamp_utc': datos['timestamp'],
            't_s': transcurrido,
            'delta_s': delta,
            'interseccion': datos['interseccion'],
            'modo': self.ctrl.modo.nombre,
            'estado_controlador': datos['estado_controlador'],
            'plan_activo': datos['plan_activo'],
            'fase_actual': datos['fase_actual'],
            'prueba': datos['prueba'],
        })
        super().publicar_estado(estado)


def main():
    config_path = REPO / 'controlador' / 'config' / 'demo_int_01.yaml'
    datos, cruce, plan_centro, plan_local = cargar_config(config_path)
    inicio_wall = datetime.now().astimezone()
    inicio_mono = time.monotonic()

    ctrl = ControladorEmulado(cruce, plan_centro, plan_local, datos.get('prueba'), inicio_mono)
    centro = CentroRegistrador(inicio_mono, CORTE, ctrl)
    mmu = MMUSimulada(cruce)
    lineas_log = [
        f'# Inicio corrida RF-04/RF-06: {inicio_wall.isoformat(timespec="seconds")}',
        f'# Configuracion: {config_path.relative_to(REPO)} | Duracion: {DURACION_S:.0f} s | Corte simulado: {CORTE[0]:.0f}s..{CORTE[1]:.0f}s',
    ]

    def registrar_linea(texto):
        lineas_log.append(texto)

    ejecutar(
        ctrl,
        mmu,
        centro,
        duracion_s=DURACION_S,
        imprimir=registrar_linea,
        solicitudes_peatonales=(60.0,),
    )

    fin_wall = datetime.now().astimezone()
    duracion_real = round(time.monotonic() - inicio_mono, 3)
    lineas_log.append(f'# Fin corrida: {fin_wall.isoformat(timespec="seconds")} | Duracion real: {duracion_real} s')

    LOG_PATH.write_text('\n'.join(lineas_log) + '\n', encoding='utf-8')

    campos = ['n', 'mensaje_id', 'timestamp_local', 'timestamp_utc', 't_s', 'delta_s',
              'interseccion', 'modo', 'estado_controlador', 'plan_activo', 'fase_actual', 'prueba']
    with CSV_PATH.open('w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=campos)
        w.writeheader()
        w.writerows(centro.registros)

    deltas = [r['delta_s'] for r in centro.registros[1:]]
    max_delta = max(deltas) if deltas else 0.0
    prom_delta = round(sum(deltas) / len(deltas), 3) if deltas else 0.0
    modos_vistos = sorted({r['modo'] for r in centro.registros})
    planes_vistos = sorted({r['plan_activo'] for r in centro.registros})
    fases_vistas = sorted({r['fase_actual'] for r in centro.registros})

    transiciones = []
    prev_key = None
    for r in centro.registros:
        key = (r['modo'], r['plan_activo'])
        if key != prev_key:
            transiciones.append(r)
            prev_key = key

    resumen = {
        'inicio_local': inicio_wall.isoformat(timespec='seconds'),
        'fin_local': fin_wall.isoformat(timespec='seconds'),
        'duracion_real_s': duracion_real,
        'total_reportes': len(centro.registros),
        'intervalo_max_s': max_delta,
        'intervalo_promedio_s': prom_delta,
        'cumple_rf04_intervalo_30s': max_delta <= 30.0 and duracion_real >= 300.0,
        'cumple_rf06_local_seguro': 'LOCAL_SEGURO' in modos_vistos and 'CENTRO' in modos_vistos,
        'modos_vistos': modos_vistos,
        'planes_vistos': planes_vistos,
        'fases_vistas': fases_vistas,
        'transiciones_modo_plan': transiciones,
    }
    JSON_PATH.write_text(json.dumps(resumen, indent=2, ensure_ascii=False), encoding='utf-8')

    md = [
        '# Evidencia real de ejecución continua de 5 minutos — Controlador CYSA (RF-04 y RF-06)',
        '',
        f'- **Fecha y hora de inicio:** {resumen["inicio_local"]}',
        f'- **Fecha y hora de fin:** {resumen["fin_local"]}',
        f'- **Duración real medida:** {duracion_real:.3f} s (5 minutos continuos)',
        '- **Módulo ejecutado:** `controlador/cysa_controlador/run.py` (`ejecutar()`) con `controlador/config/demo_int_01.yaml`',
        f'- **Total de reportes de estado publicados:** {len(centro.registros)} (validados con contrato Pydantic `Estado`)',
        f'- **Intervalo máximo entre reportes:** {max_delta:.3f} s (criterio RF-04: <= 30 s; periodo configurado: 10 s)',
        f'- **Intervalo promedio entre reportes:** {prom_delta:.3f} s',
        f'- **Cumple RF-04 (5 min continuos, <= 30 s):** {"SI" if resumen["cumple_rf04_intervalo_30s"] else "NO"}',
        f'- **Cumple RF-06 (paso a LOCAL_SEGURO >60 s sin latidos y retorno a CENTRO):** {"SI" if resumen["cumple_rf06_local_seguro"] else "NO"}',
        '',
        '## Transiciones principales de modo y plan registradas',
        '',
        '| # | t (s) | Hora local | Modo | Estado contrato | Plan activo | Fase |',
        '| ---: | ---: | --- | --- | --- | --- | --- |',
    ]
    for r in transiciones:
        md.append(
            f'| {r["n"]} | {r["t_s"]:.2f} | {r["timestamp_local"]} | {r["modo"]} | '
            f'{r["estado_controlador"]} | {r["plan_activo"]} | {r["fase_actual"]} |'
        )

    md += [
        '',
        '## Archivos generados',
        '- `evidencia_rf04_controlador_5min.csv`: serie completa de todos los reportes emitidos con marca de tiempo, `mensaje_id` y delta en segundos.',
        '- `evidencia_rf04_controlador_5min.log`: bitácora de consola de cambios de fase y estado.',
        '- `evidencia_rf04_controlador_5min.json`: métricas resumidas en formato estructurado.',
    ]
    MD_PATH.write_text('\n'.join(md) + '\n', encoding='utf-8')
    print(json.dumps(resumen, indent=2, ensure_ascii=False))


if __name__ == '__main__':
    main()
