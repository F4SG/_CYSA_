using System.Text.Json;

namespace Cysa.Launcher;

internal sealed partial class Instance
{
    string SqlSettingsPath => Path.Combine(Root, "sql-server.json");
    string LegacySqlSettings => Path.Combine(Root, "webiii-sql.json");

    string LegacyConfigSource =>
        File.Exists(Path.Combine(Root,"proyecto-datos-aislados")) ? "CYSA_Proyecto" :
        File.Exists(LegacySqlSettings) || Directory.Exists(Path.Combine(Root,"webiii-services"))
            ? "CYSA_WebIII_Demo" : "ninguno";

    public string SqlServerActual()
    {
        var path = File.Exists(SqlSettingsPath) ? SqlSettingsPath : LegacySqlSettings;
        if (!File.Exists(path)) return "localhost";
        try
        {
            var options = JsonSerializer.Deserialize<SqlServerOptions>(File.ReadAllText(path));
            return SqlServerOptions.Validar(options?.Instancia ?? "");
        }
        catch (JsonException)
        {
            throw new InvalidOperationException("El archivo de configuración de SQL Server no es válido.");
        }
    }

    public async Task ProbarSqlServer(string instancia)
    {
        SqlServerOptions.Validar(instancia);
        if (!File.Exists(Venv))
            throw new InvalidOperationException("Primero pulsa Configurar esta PC.");
        var environment = OperationEnvironment();
        await EnsureOperationRequirements(environment);
        await Run(Venv, ["-m", "operacion.proyecto", "probar-conexion", "--instancia", instancia],
            environment: environment, timeoutMinutes: 1);
    }

    public async Task GuardarSqlServer(string instancia)
    {
        var options = new SqlServerOptions(SqlServerOptions.Validar(instancia));
        if (OwnsRunningService("Operacion S2") || OwnsRunningService("Controlador S2") || !IsFree(Ports.Operation))
            throw new InvalidOperationException("Detén el sistema antes de cambiar de instancia SQL Server.");
        var temporary = SqlSettingsPath + ".tmp";
        await File.WriteAllTextAsync(temporary, JsonSerializer.Serialize(options));
        File.Move(temporary, SqlSettingsPath, true);
        Write("Instancia SQL Server de Proyecto de Sistemas guardada. Pulsa Iniciar sistema para usarla.");
    }
}
