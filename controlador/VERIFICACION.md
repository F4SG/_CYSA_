# VerificaciÃ³n del banco S2 â€” 20 de noviembre de 2026

Pruebas realizadas en Windows, sobre servicios locales aislados del entorno de
trabajo y la base **SQL Server `CYSA_Control_S2_Pruebas`**. No se borrÃ³ ni migrÃ³ la
almacenamiento de monitoreo ni las bases de origen.

| ComprobaciÃ³n | Resultado |
| --- | --- |
| RegresiÃ³n Python, incluyendo SUMO real y transacciones SQL Server | 310 pruebas aprobadas |
| SesiÃ³n OIDC: renovaciÃ³n concurrente, error y cierre de sesiÃ³n | 3 pruebas aprobadas |
| Sintaxis de JavaScript y de los dos scripts PowerShell | Correcta |
| API local y panel S2 | HTTP 200; salud informa SQL Server y conexiÃ³n MQTT |
| Flujo sin placa | Plan calculado y validado, autorizado, enviado y confirmado |
| Arduino conectado | COM3, plan `OP_c9f2134dfcfb49928977784a6d0d0bfb` aplicado |
| Demanda de la prueba fÃ­sica | 80 mensajes MQTT, 240 vehÃ­culos sintÃ©ticos |
| ComparaciÃ³n SUMO de ese caso | ReducciÃ³n de demora global de 23,18 % |
| AutorizaciÃ³n | Keycloak real, Authorization Code + PKCE y OTP; `amr=otp` y `auth_time` firmados |
| Permisos | Sin sesiÃ³n: 401; operador no genera: 403; administrador no decide: 403 |
| Reintento de autorizaciÃ³n | Misma decisiÃ³n y UUID, sin duplicar el envÃ­o |
| Persistencia | Nueva conexiÃ³n SQL consulta la decisiÃ³n, el recibo y la auditorÃ­a |
| Cambio de plan fÃ­sico | EsperÃ³ Ã¡mbar y todo rojo; recibiÃ³ confirmaciÃ³n sin falla MMU reportada |

La prueba fÃ­sica utilizÃ³ el protocolo serial del firmware existente, con su
watchdog activo. No se flasheÃ³ la placa ni se modificaron pines, voltajes o
cableado. Al detener el controlador se deja actuar al watchdog del MMU. La
confirmaciÃ³n serial no certifica visualmente el montaje de cada LED.

La suite tambiÃ©n cubre firmas alteradas, Ã³rdenes vencidas, espera del primer
latido, pÃ©rdida de centro y retorno a local seguro, la ejecuciÃ³n de escenarios simulados de emergencia.

Este informe conserva los resultados del 20 de noviembre. El piloto vigente
autoriza y despacha Webster, y evalÃºa la emergencia en SUMO.

Las emergencias son eventos definidos del banco; esta verificaciÃ³n no acredita
reconocimiento automÃ¡tico de ambulancias ni precisiÃ³n YOLO. Para ello hacen falta
videos etiquetados y mediciones especÃ­ficas. No se conectan semÃ¡foros reales.

Hay una advertencia de deprecaciÃ³n del cliente HTTP de pruebas de Starlette;
no hubo pruebas fallidas en la ejecuciÃ³n final.

Para reproducir los pasos de operaciÃ³n, consultar [INTEGRACION.md](INTEGRACION.md).
