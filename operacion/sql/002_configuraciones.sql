-- Datos del panel de Proyecto de Sistemas, en la misma base que Operación S2.
IF OBJECT_ID('proyecto_intersecciones','U') IS NULL
CREATE TABLE proyecto_intersecciones(
 id int IDENTITY PRIMARY KEY, nombre nvarchar(500) NOT NULL, estadoOperativo nvarchar(500) NOT NULL, prueba bit NOT NULL);
IF OBJECT_ID('proyecto_configuraciones','U') IS NULL
CREATE TABLE proyecto_configuraciones(
 id int IDENTITY PRIMARY KEY, interseccionId int NOT NULL REFERENCES proyecto_intersecciones(id),
 version int NOT NULL, verdeMinSegundos decimal(18,4) NOT NULL, verdeMaxSegundos decimal(18,4) NOT NULL,
 ambarSegundos decimal(18,4) NOT NULL, todoRojoSegundos decimal(18,4) NOT NULL,
 extensionPrioridadSegundos decimal(18,4) NOT NULL DEFAULT 0, responsableTecnico nvarchar(120) NOT NULL,
 aprobadaUtc datetime2 NOT NULL, estado nvarchar(20) NOT NULL, prueba bit NOT NULL,
 UNIQUE(interseccionId,version), CHECK(verdeMinSegundos > 0 AND verdeMaxSegundos >= verdeMinSegundos
     AND extensionPrioridadSegundos BETWEEN 0 AND 10));
IF OBJECT_ID('proyecto_bitacora','U') IS NULL
BEGIN
CREATE TABLE proyecto_bitacora(
 id bigint IDENTITY PRIMARY KEY, usuarioId nvarchar(500) NOT NULL, operacion nvarchar(500) NOT NULL,
 fechaUtc datetime2 NOT NULL DEFAULT SYSUTCDATETIME(), motivo nvarchar(1000) NOT NULL,
 objetoTipo nvarchar(120) NOT NULL, objetoId nvarchar(200) NOT NULL, valorAnterior nvarchar(max) NOT NULL,
 valorPosterior nvarchar(max) NOT NULL, mfaVerificado bit NOT NULL, prueba bit NOT NULL);
CREATE INDEX IX_proyecto_bitacora_objeto ON proyecto_bitacora(objetoTipo,objetoId,id);
END;
IF OBJECT_ID('proyecto_versiones_modelo','U') IS NULL
CREATE TABLE proyecto_versiones_modelo(
 id int IDENTITY PRIMARY KEY, tipo nvarchar(500) NOT NULL, identificador nvarchar(500) NOT NULL,
 descripcion nvarchar(500) NOT NULL, estado nvarchar(500) NOT NULL, activadaUtc datetime2 NULL, prueba bit NOT NULL);
IF OBJECT_ID('proyecto_migracion','U') IS NULL
CREATE TABLE proyecto_migracion(
 version int PRIMARY KEY, origen nvarchar(40) NOT NULL, fechaUtc datetime2 NOT NULL DEFAULT SYSUTCDATETIME());
