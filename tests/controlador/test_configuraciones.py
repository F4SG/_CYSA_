from datetime import datetime, timedelta, timezone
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
