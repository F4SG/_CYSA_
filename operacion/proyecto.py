"""Configuraciones y auditoría del panel en la base de Operación S2."""

import argparse
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Annotated, Literal
from urllib.parse import unquote

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Response
from fastapi.encoders import jsonable_encoder
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, StringConstraints, model_validator
from pydantic_core import PydanticCustomError

from app.auth import admin_access, read_access
from .api import exigir_mfa
from .sqlserver import connection, comprobar_instancia

DDL = Path(__file__).with_name('sql').joinpath('002_configuraciones.sql').read_text(encoding='utf-8')
LEGACY = {'CYSA_Proyecto', 'CYSA_WebIII_Demo'}
CONFIG = ('interseccionId', 'version', 'verdeMinSegundos', 'verdeMaxSegundos', 'ambarSegundos',
          'todoRojoSegundos', 'responsableTecnico', 'aprobadaUtc', 'estado', 'prueba')
TABLES = {
    'intersecciones': 'proyecto_intersecciones',
    'configuraciones': 'proyecto_configuraciones',
    'bitacoras': 'proyecto_bitacora',
    'versiones-modelo': 'proyecto_versiones_modelo',
}


def iniciar(db, esquema_operacion=None):
    db.execute("""
        DECLARE @resultado int;
        EXEC @resultado=sp_getapplock @Resource=N'CYSA.Proyecto', @LockMode=N'Exclusive', @LockTimeout=15000;
        IF @resultado<0 THROW 51000, 'No se pudo bloquear el esquema de Proyecto de Sistemas.', 1;
    """)
    if esquema_operacion:
        db.execute(esquema_operacion)
    db.execute(DDL)
    if db.execute('SELECT version FROM proyecto_migracion WHERE version=1').fetchone():
        return
    origen = os.environ.get('CYSA_CONFIG_SOURCE', 'auto')
    if origen not in LEGACY | {'auto', 'ninguno'}:
        raise ValueError('Origen de configuraciones inválido.')
    if os.environ.get('CYSA_SQL_DATABASE', 'CYSA_Control_S2') != 'CYSA_Control_S2':
        origen = 'ninguno'
    elif origen == 'auto':
        origen = ('CYSA_Proyecto' if db.execute("SELECT DB_ID(N'CYSA_Proyecto') AS id").fetchone()['id']
                  else 'CYSA_WebIII_Demo')
    if origen in LEGACY:
        estado = db.execute('SELECT DB_ID(?) AS id, HAS_DBACCESS(?) AS acceso', (origen, origen)).fetchone()
        if estado['id'] is not None:
            if estado['acceso'] != 1:
                raise RuntimeError(f'No se pueden leer los datos de {origen}.')
            script = Path(__file__).with_name('sql').joinpath('migrar_configuraciones.sql').read_text(encoding='utf-8')
            db.execute(script.replace('{origen}', f'[{origen}]').replace(
                '{proyecto}', '1' if origen == 'CYSA_Proyecto' else '0'))
        elif origen == 'CYSA_Proyecto':
            raise RuntimeError('La instalación espera CYSA_Proyecto. Restaura esa base antes de iniciar.')
        else:
            origen = 'ninguno'
    db.execute('INSERT INTO proyecto_migracion(version,origen) VALUES (1,?)', (origen,))


def preparar_practica():
    with connection() as db:
        iniciar(db)
        interseccion = db.execute("""SELECT TOP 1 id FROM proyecto_intersecciones
            WHERE nombre=N'DEMO_INT_01' AND prueba=1 ORDER BY id""").fetchone()
        if interseccion is None:
            interseccion = db.execute("""INSERT INTO proyecto_intersecciones(nombre,estadoOperativo,prueba)
                OUTPUT inserted.id VALUES (N'DEMO_INT_01',N'activo',1)""").fetchone()
        ident = interseccion['id']
        if db.execute('SELECT TOP 1 id FROM proyecto_configuraciones WHERE interseccionId=? AND prueba=1',
                      (ident,)).fetchone() is None:
            version = db.execute('SELECT COALESCE(MAX(version),0)+1 AS version FROM proyecto_configuraciones'
                                 ' WHERE interseccionId=?', (ident,)).fetchone()['version']
            db.execute("""INSERT INTO proyecto_configuraciones(
                interseccionId,version,verdeMinSegundos,verdeMaxSegundos,ambarSegundos,todoRojoSegundos,
                responsableTecnico,aprobadaUtc,estado,prueba)
                VALUES (?,?,10,90,3,2,N'Configuración base de laboratorio',SYSUTCDATETIME(),N'aprobada',1)""",
                       (ident, version))


class Configuracion(BaseModel):
    model_config = ConfigDict(extra='forbid')
    interseccionId: int = Field(ge=1, le=1000000, strict=True)
    version: int = Field(ge=1, le=1000000, strict=True)
    verdeMinSegundos: float = Field(ge=1, le=3600, strict=True)
    verdeMaxSegundos: float = Field(ge=1, le=3600, strict=True)
    ambarSegundos: float = Field(ge=1, le=30, strict=True)
    todoRojoSegundos: float = Field(ge=1, le=60, strict=True)
    responsableTecnico: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
    aprobadaUtc: AwareDatetime
    estado: Literal['aprobada', 'retirada']
    prueba: bool = Field(default=True, strict=True)

    @model_validator(mode='after')
    def limites(self):
        if self.verdeMaxSegundos < self.verdeMinSegundos:
            raise ValueError('El verde máximo debe ser mayor o igual al mínimo.')
        return self


TextoVersion = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]


class VersionModelo(BaseModel):
    model_config = ConfigDict(extra='forbid')
    tipo: TextoVersion
    identificador: TextoVersion
    descripcion: TextoVersion
    estado: Literal['registrado', 'activo', 'retirado']
    activadaUtc: AwareDatetime | None = None
    prueba: bool = Field(default=True, strict=True)

    @model_validator(mode='after')
    def validar_activacion(self):
        if self.estado == 'activo' and self.activadaUtc is None:
            raise PydanticCustomError('modelo_activacion_requerida', 'Indica cuándo se activó el modelo.')
        if self.activadaUtc and self.activadaUtc > datetime.now(timezone.utc):
            raise PydanticCustomError('modelo_activacion_futura', 'La fecha de activación no puede estar en el futuro.')
        return self


def admin_mfa(claims=Depends(admin_access)):
    return exigir_mfa(claims)


def motivo_cambio(valor: Annotated[str | None, Header(alias='X-CYSA-Motivo')] = None):
    motivo = unquote(valor or '').strip()
    if not 1 <= len(motivo) <= 240:
        raise HTTPException(400, 'El motivo debe tener entre 1 y 240 caracteres.')
    return motivo


def registrar_bitacora(db, tipo, id, actor, operacion, motivo, anterior, posterior):
    db.execute("""INSERT INTO proyecto_bitacora
        (usuarioId,operacion,motivo,objetoTipo,objetoId,valorAnterior,valorPosterior,mfaVerificado,prueba)
        VALUES (?,?,?,?,?,?,?,1,?)""",
               (actor, operacion, motivo, tipo, str(id),
                json.dumps(jsonable_encoder(anterior), ensure_ascii=False) if anterior else 'Sin valor anterior',
                json.dumps(jsonable_encoder(posterior), ensure_ascii=False) if posterior else 'Eliminado',
                (posterior or anterior)['prueba']))


class Configuraciones:
    def listar(self, recurso, pagina, tamano):
        tabla = TABLES[recurso]
        orden = 'DESC' if recurso == 'versiones-modelo' else 'ASC'
        with connection() as db:
            return db.execute(f'SELECT * FROM {tabla} ORDER BY id {orden} OFFSET ? ROWS FETCH NEXT ? ROWS ONLY',
                              ((pagina - 1) * tamano, tamano)).fetchall()

    def obtener(self, recurso, id):
        tabla = TABLES[recurso]
        with connection() as db:
            return db.execute(f'SELECT * FROM {tabla} WHERE id=?', (id,)).fetchone()

    def crear_version_modelo(self, entrada, actor, motivo):
        activada = entrada.activadaUtc
        if activada is not None:
            activada = activada.astimezone(timezone.utc).replace(tzinfo=None)
        with connection() as db:
            if db.execute("""SELECT TOP 1 id FROM proyecto_versiones_modelo WITH (UPDLOCK,HOLDLOCK)
                WHERE tipo=? AND identificador=? AND prueba=?""",
                          (entrada.tipo, entrada.identificador, entrada.prueba)).fetchone():
                raise HTTPException(409, 'Ya existe una versión con ese tipo e identificador en el mismo contexto.')
            fila = db.execute("""INSERT INTO proyecto_versiones_modelo
                (tipo,identificador,descripcion,estado,activadaUtc,prueba)
                OUTPUT inserted.* VALUES (?,?,?,?,?,?)""",
                              (entrada.tipo, entrada.identificador, entrada.descripcion,
                               entrada.estado, activada, entrada.prueba)).fetchone()
            registrar_bitacora(db, 'VersionModelo', fila['id'], actor, 'crear', motivo, None, fila)
            return fila

    def cambiar(self, id, entrada, actor, motivo):
        with connection() as db:
            anterior = None
            if id is not None:
                anterior = db.execute('SELECT * FROM proyecto_configuraciones WITH (UPDLOCK,HOLDLOCK) WHERE id=?',
                                      (id,)).fetchone()
                if anterior is None:
                    raise HTTPException(404, 'Configuración inexistente.')
                if db.execute("""SELECT TOP 1 id FROM control_planes
                    WHERE TRY_CONVERT(int,JSON_VALUE(documento,'$.configuracion_id'))=?""", (id,)).fetchone():
                    raise HTTPException(409, 'La configuración tiene planes asociados.')

            if entrada is None:
                db.execute('DELETE FROM proyecto_configuraciones WHERE id=?', (id,))
                operacion, posterior = 'eliminar', None
            else:
                interseccion = db.execute('SELECT prueba FROM proyecto_intersecciones WITH (HOLDLOCK) WHERE id=?',
                                          (entrada.interseccionId,)).fetchone()
                if interseccion is None:
                    raise HTTPException(400, 'Intersección inexistente.')
                if interseccion['prueba'] != entrada.prueba:
                    raise HTTPException(400, 'La configuración y su intersección deben compartir el contexto de prueba.')
                if db.execute("""SELECT id FROM proyecto_configuraciones WITH (UPDLOCK,HOLDLOCK)
                    WHERE interseccionId=? AND version=? AND id<>?""",
                              (entrada.interseccionId, entrada.version, id or 0)).fetchone():
                    raise HTTPException(409, 'La versión ya existe para esa intersección.')
                valores = entrada.model_dump()
                valores['aprobadaUtc'] = entrada.aprobadaUtc.astimezone(timezone.utc).replace(tzinfo=None)
                params = tuple(valores[campo] for campo in CONFIG)
                if id is None:
                    marcas = ','.join('?' for _ in CONFIG)
                    posterior = db.execute(f"INSERT INTO proyecto_configuraciones ({','.join(CONFIG)})"
                                           f' OUTPUT inserted.* VALUES ({marcas})', params).fetchone()
                    id, operacion = posterior['id'], 'crear'
                else:
                    campos = ','.join(f'{campo}=?' for campo in CONFIG)
                    posterior = db.execute(f'UPDATE proyecto_configuraciones SET {campos}'
                                           ' OUTPUT inserted.* WHERE id=?', (*params, id)).fetchone()
                    operacion = 'actualizar'
            registrar_bitacora(db, 'ConfigTecnica', id, actor, operacion, motivo, anterior, posterior)
            return posterior


def router(store=None):
    store = store or Configuraciones()
    r = APIRouter(prefix='/api/proyecto', tags=['Configuraciones de Proyecto de Sistemas'])

    @r.get('/{recurso}', dependencies=[Depends(read_access)])
    def listar(recurso: Literal['intersecciones', 'configuraciones', 'bitacoras', 'versiones-modelo'],
               pagina: Annotated[int, Query(ge=1, le=10000)] = 1,
               tamano: Annotated[int, Query(ge=1, le=200)] = 50):
        return store.listar(recurso, pagina, tamano)

    @r.get('/{recurso}/{id}', dependencies=[Depends(read_access)])
    def obtener(recurso: Literal['intersecciones', 'configuraciones', 'bitacoras', 'versiones-modelo'], id: int):
        fila = store.obtener(recurso, id)
        if fila is None:
            raise HTTPException(404, 'Registro inexistente.')
        return fila

    @r.post('/configuraciones', status_code=201)
    def crear(entrada: Configuracion, response: Response,
              motivo=Depends(motivo_cambio), claims=Depends(admin_mfa)):
        fila = store.cambiar(None, entrada, claims['sub'], motivo)
        response.headers['Location'] = f"/api/proyecto/configuraciones/{fila['id']}"
        return fila

    @r.post('/versiones-modelo', status_code=201)
    def crear_version_modelo(entrada: VersionModelo, response: Response,
                            motivo=Depends(motivo_cambio), claims=Depends(admin_mfa)):
        fila = store.crear_version_modelo(entrada, claims['sub'], motivo)
        response.headers['Location'] = f"/api/proyecto/versiones-modelo/{fila['id']}"
        return fila

    @r.put('/configuraciones/{id}', status_code=204)
    def editar(id: int, entrada: Configuracion, motivo=Depends(motivo_cambio), claims=Depends(admin_mfa)):
        store.cambiar(id, entrada, claims['sub'], motivo)

    @r.delete('/configuraciones/{id}', status_code=204)
    def eliminar(id: int, motivo=Depends(motivo_cambio), claims=Depends(admin_mfa)):
        store.cambiar(id, None, claims['sub'], motivo)

    return r


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('accion', choices=('practica', 'probar-conexion'))
    parser.add_argument('--instancia')
    args = parser.parse_args()
    if args.accion == 'probar-conexion':
        comprobar_instancia(args.instancia)
        print('Conexión SQL Server correcta.')
        return
    from .almacen import Almacen
    Almacen().ready()
    preparar_practica()


if __name__ == '__main__':
    main()
