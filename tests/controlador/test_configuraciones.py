from datetime import datetime, timedelta, timezone
import json
import time
from urllib.parse import quote

from fastapi.testclient import TestClient

from app.auth import principal
from operacion.servidor import create_app


class Identidad:
    def verify(self, claims, allowed):
        return None


class ConfiguracionesMemoria:
    def __init__(self):
        self.cambios = []

    def listar(self, recurso, pagina, tamano):
        return [{'id': 1, 'recurso': recurso, 'pagina': pagina, 'tamano': tamano}]

    def cambiar(self, id, entrada, actor, motivo):
        self.cambios.append((id, entrada, actor, motivo))
        return {'id': 1}


def test_configuraciones_en_operacion_requieren_rol_mfa_y_motivo(monkeypatch):
    origen = 'http://localhost:18088'
    monkeypatch.setenv('CYSA_PANEL_URL', origen)
    store = ConfiguracionesMemoria()
    app = create_app(directory=Identidad(), worker=False, configuraciones=store)
    client = TestClient(app)
    url = '/api/proyecto/configuraciones'
    preflight = client.options(url, headers={'Origin': origen, 'Access-Control-Request-Method': 'PUT',
                                             'Access-Control-Request-Headers': 'authorization,x-cysa-motivo'})
    assert preflight.is_success and preflight.headers['access-control-allow-origin'] == origen
    assert client.get(url).status_code == 401

    claims = {'sub': 'usuario', 'realm_access': {'roles': ['operador']}}
    app.dependency_overrides[principal] = lambda: claims
    assert client.get(url + '?pagina=2').json()[0]['pagina'] == 2

    body = {'interseccionId': 1, 'version': 2, 'verdeMinSegundos': 10, 'verdeMaxSegundos': 90,
            'ambarSegundos': 3, 'todoRojoSegundos': 2, 'responsableTecnico': 'Prueba',
            'aprobadaUtc': (datetime.now(timezone.utc) - timedelta(minutes=1)).isoformat(),
            'estado': 'aprobada', 'prueba': True}
    headers = {'X-CYSA-Motivo': quote('Revisión técnica')}
    assert client.post(url, json=body, headers=headers).status_code == 403
    claims['realm_access']['roles'] = ['administrador']
    assert client.post(url, json=body, headers=headers).status_code == 403
    claims.update(auth_time=time.time(), amr=['otp'])
    assert client.post(url, json=body).status_code == 400
    assert client.post(url, json={**body, 'verdeMaxSegundos': 5}, headers=headers).status_code == 422
    assert not store.cambios

    response = client.post(url, json=body, headers=headers)
    assert response.status_code == 201 and response.headers['location'] == url + '/1'
    assert client.put(url + '/1', json=body, headers=headers).status_code == 204
    assert client.delete(url + '/1', headers=headers).status_code == 204
    assert [c[0] for c in store.cambios] == [None, 1, 1]
    assert all(c[2:] == ('usuario', 'Revisión técnica') for c in store.cambios)


def test_version_modelo_se_registra_con_mfa_y_bitacora(monkeypatch):
    from operacion import proyecto

    class Catalogo:
        filas = []
        bitacora = []

        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def execute(self, sql, params):
            if sql.startswith('SELECT TOP 1 id'):
                assert 'UPDLOCK,HOLDLOCK' in sql
                self.resultado = next(
                    (fila for fila in self.filas if (fila['tipo'], fila['identificador'], fila['prueba']) == params),
                    None,
                )
            elif sql.startswith('INSERT INTO proyecto_versiones_modelo'):
                campos = ('tipo', 'identificador', 'descripcion', 'estado', 'activadaUtc', 'prueba')
                self.resultado = dict(zip(campos, params), id=len(self.filas) + 1)
                self.filas.append(self.resultado)
            elif sql.startswith('INSERT INTO proyecto_bitacora'):
                self.bitacora.append(params)
            else:
                assert 'ORDER BY id DESC' in sql
                self.resultado = self.filas[::-1]
            return self

        def fetchone(self):
            return self.resultado

        def fetchall(self):
            return self.resultado

    catalogo = Catalogo()
    monkeypatch.setattr(proyecto, 'connection', lambda: catalogo)
    app = create_app(directory=Identidad(), worker=False)
    client = TestClient(app)
    url = '/api/proyecto/versiones-modelo'
    body = {'tipo': ' deteccion ', 'identificador': 'yolo26s-v2', 'descripcion': 'Prueba en laboratorio',
            'estado': 'registrado', 'prueba': True}
    headers = {'X-CYSA-Motivo': quote('Registrar modelo de prueba')}

    assert client.post(url, json=body, headers=headers).status_code == 401
    claims = {'sub': 'usuario', 'realm_access': {'roles': ['operador']}}
    app.dependency_overrides[principal] = lambda: claims
    assert client.get(url).json() == []
    assert client.post(url, json=body, headers=headers).status_code == 403
    claims['realm_access']['roles'] = ['administrador']
    assert client.post(url, json=body, headers=headers).status_code == 403
    claims.update(auth_time=time.time(), amr=['otp'])
    assert client.post(url, json=body).status_code == 400
    assert client.post(url, json={**body, 'identificador': ' '}, headers=headers).status_code == 422
    assert client.post(url, json={**body, 'estado': 'activo'}, headers=headers).json()['detail'][0]['type'] == (
        'modelo_activacion_requerida'
    )
    futuro = (datetime.now(timezone.utc) + timedelta(days=1)).isoformat()
    assert client.post(url, json={**body, 'activadaUtc': futuro}, headers=headers).status_code == 422
    assert catalogo.filas == catalogo.bitacora == []

    response = client.post(url, json=body, headers=headers)
    assert response.status_code == 201 and response.headers['location'] == url + '/1'
    assert response.json()['tipo'] == 'deteccion'
    assert response.json()['activadaUtc'] is None
    assert client.post(url, json=body, headers=headers).status_code == 409
    assert len(catalogo.bitacora) == 1
    usuario, operacion, motivo, tipo, objeto, antes, despues, prueba = catalogo.bitacora[0]
    assert (usuario, operacion, motivo, tipo, objeto, prueba) == (
        'usuario', 'crear', 'Registrar modelo de prueba', 'VersionModelo', '1', True,
    )
    assert antes == 'Sin valor anterior' and json.loads(despues) == response.json()
    response = client.post(url, json={**body, 'prueba': False, 'estado': 'activo',
                                     'activadaUtc': '2026-01-21T10:15:00-04:00'}, headers=headers)
    assert response.status_code == 201
    assert catalogo.filas[-1]['activadaUtc'] == datetime(2026, 1, 21, 14, 15)
    assert [fila['id'] for fila in client.get(url).json()] == [2, 1]
