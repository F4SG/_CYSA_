-- Se ejecuta una vez, dentro de la transacción de inicio y con origen de lista cerrada.
-- En la base compartida se importan el banco y los registros atribuibles al proyecto.
SET NOCOUNT ON;

SELECT c.Id,c.InterseccionId,c.Version,c.VerdeMinSegundos,c.VerdeMaxSegundos,c.AmbarSegundos,
       c.TodoRojoSegundos,c.ExtensionPrioridadSegundos,c.ResponsableTecnico,c.AprobadaUtc,c.Estado,c.Prueba
INTO #configuraciones_cysa
FROM {origen}.dbo.ConfigTecnica c
JOIN {origen}.dbo.Interseccion i ON i.Id=c.InterseccionId
WHERE {proyecto}=1
   OR EXISTS (SELECT 1 FROM control_planes p
              WHERE TRY_CONVERT(int,JSON_VALUE(p.documento,'$.configuracion_id'))=c.Id)
   OR (i.Nombre=N'DEMO_INT_01' AND i.Prueba=1 AND c.Prueba=1
       AND c.ResponsableTecnico=N'Configuración base de laboratorio')
   OR EXISTS (SELECT 1 FROM {origen}.dbo.Bitacora b
              JOIN {origen}.dbo.Usuario u ON u.Id=b.UsuarioId
              WHERE b.ObjetoTipo=N'ConfigTecnica' AND b.ObjetoId=CONVERT(nvarchar(32),c.Id)
                AND b.MfaVerificado=1 AND
                (TRY_CONVERT(uniqueidentifier,u.IdentificadorIdp) IS NOT NULL
                 OR b.Motivo=N'Configuración registrada mediante la API de Proyecto'));

SET IDENTITY_INSERT proyecto_intersecciones ON;
INSERT INTO proyecto_intersecciones(id,nombre,estadoOperativo,prueba)
SELECT Id,Nombre,EstadoOperativo,Prueba FROM {origen}.dbo.Interseccion i
WHERE {proyecto}=1 OR (i.Nombre=N'DEMO_INT_01' AND i.Prueba=1)
   OR EXISTS (SELECT 1 FROM #configuraciones_cysa c WHERE c.InterseccionId=i.Id);
SET IDENTITY_INSERT proyecto_intersecciones OFF;

SET IDENTITY_INSERT proyecto_configuraciones ON;
INSERT INTO proyecto_configuraciones(id,interseccionId,version,verdeMinSegundos,verdeMaxSegundos,ambarSegundos,
 todoRojoSegundos,extensionPrioridadSegundos,responsableTecnico,aprobadaUtc,estado,prueba)
SELECT Id,InterseccionId,Version,VerdeMinSegundos,VerdeMaxSegundos,AmbarSegundos,
 TodoRojoSegundos,ExtensionPrioridadSegundos,ResponsableTecnico,
 CONVERT(datetime2,SWITCHOFFSET(AprobadaUtc,'+00:00')),Estado,Prueba
FROM #configuraciones_cysa;
SET IDENTITY_INSERT proyecto_configuraciones OFF;

SET IDENTITY_INSERT proyecto_bitacora ON;
INSERT INTO proyecto_bitacora(id,usuarioId,operacion,fechaUtc,motivo,objetoTipo,objetoId,
 valorAnterior,valorPosterior,mfaVerificado,prueba)
SELECT b.Id,COALESCE(NULLIF(u.IdentificadorIdp,N''),CONVERT(nvarchar(20),b.UsuarioId)),b.Operacion,
 CONVERT(datetime2,SWITCHOFFSET(b.FechaUtc,'+00:00')),b.Motivo,b.ObjetoTipo,b.ObjetoId,
 b.ValorAnterior,b.ValorPosterior,b.MfaVerificado,b.Prueba
FROM {origen}.dbo.Bitacora b JOIN {origen}.dbo.Usuario u ON u.Id=b.UsuarioId
WHERE {proyecto}=1 OR (b.ObjetoTipo=N'ConfigTecnica'
 AND (TRY_CONVERT(uniqueidentifier,u.IdentificadorIdp) IS NOT NULL
      OR b.Motivo=N'Configuración registrada mediante la API de Proyecto'));
SET IDENTITY_INSERT proyecto_bitacora OFF;

SET IDENTITY_INSERT proyecto_versiones_modelo ON;
INSERT INTO proyecto_versiones_modelo(id,tipo,identificador,descripcion,estado,activadaUtc,prueba)
SELECT Id,Tipo,Identificador,Descripcion,Estado,
 CONVERT(datetime2,SWITCHOFFSET(ActivadaUtc,'+00:00')),Prueba
FROM {origen}.dbo.VersionModelo WHERE {proyecto}=1;
SET IDENTITY_INSERT proyecto_versiones_modelo OFF;
DROP TABLE #configuraciones_cysa;
