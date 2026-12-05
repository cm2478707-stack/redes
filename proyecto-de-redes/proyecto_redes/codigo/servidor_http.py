
import json
from getpass import getpass
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from conexion_mysql import obtener_conexion
from operaciones_mysql import (
    consultar_productos,
    consultar_ventas
)

# Configuracion HTTP
HOST = "0.0.0.0"
PUERTO_HTTP = 8000

PASSWORD_MYSQL = None


# ==========================================
# PAGINA PRINCIPAL
# ==========================================

PAGINA_HTML = """
<!DOCTYPE html>
<html lang="es">

<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">

    <title>Tienda de Tecnologia</title>

    <style>
        body {
            font-family: Arial, sans-serif;
            background: #f2f4f7;
            margin: 0;
            padding: 40px;
        }

        .contenedor {
            max-width: 900px;
            margin: auto;
            background: white;
            padding: 30px;
            border-radius: 10px;
        }

        h1 {
            color: #243447;
        }

        button {
            background: #2563eb;
            color: white;
            border: none;
            padding: 12px 18px;
            margin: 8px 5px 15px 0;
            border-radius: 5px;
            cursor: pointer;
        }

        button:hover {
            background: #1d4ed8;
        }

        pre {
            background: #172033;
            color: #d1fae5;
            padding: 20px;
            border-radius: 8px;
            overflow-x: auto;
            white-space: pre-wrap;
        }
    </style>

</head>

<body>

    <div class="contenedor">

        <h1>Tienda de Tecnologia</h1>

        <p>Panel de consulta del inventario y ventas.</p>

        <button onclick="consultar('/api/productos')">
            Consultar inventario
        </button>

        <button onclick="consultar('/api/ventas')">
            Consultar ventas
        </button>

        <h3>Resultados</h3>

        <pre id="resultado">Selecciona una consulta.</pre>

    </div>

    <script>

        async function consultar(ruta) {

            const resultado = document.getElementById("resultado");

            resultado.textContent = "Consultando informacion...";

            try {

                const respuesta = await fetch(ruta);

                const datos = await respuesta.json();

                if (!respuesta.ok) {
                    throw new Error(datos.mensaje || "Error en la solicitud");
                }

                resultado.textContent = JSON.stringify(
                    datos,
                    null,
                    4
                );

            } catch (error) {

                resultado.textContent = "Error: " + error.message;

            }

        }

    </script>

</body>

</html>
"""


# ==========================================
# MANEJADOR DE SOLICITUDES HTTP
# ==========================================

class ManejadorHTTP(BaseHTTPRequestHandler):

    def enviar_respuesta(self, codigo, contenido, tipo):

        datos = contenido.encode("utf-8")

        self.send_response(codigo)

        self.send_header(
            "Content-Type",
            tipo
        )

        self.send_header(
            "Content-Length",
            str(len(datos))
        )

        self.send_header(
            "Cache-Control",
            "no-store"
        )

        self.end_headers()

        self.wfile.write(datos)


    def enviar_json(self, codigo, informacion):

        contenido = json.dumps(
            informacion,
            ensure_ascii=False,
            indent=4
        )

        self.enviar_respuesta(
            codigo,
            contenido,
            "application/json; charset=utf-8"
        )


    # ==================================
    # PROCESAR SOLICITUDES GET
    # ==================================

    def do_GET(self):

        ruta = self.path.split("?")[0]

        print(f"Solicitud HTTP GET: {ruta}")

        try:

            # Pagina principal
            if ruta == "/":

                self.enviar_respuesta(
                    200,
                    PAGINA_HTML,
                    "text/html; charset=utf-8"
                )

            # Consultar inventario
            elif ruta == "/api/productos":

                productos = consultar_productos(
                    PASSWORD_MYSQL
                )

                respuesta = {
                    "estado": "ok",
                    "mensaje": "Inventario consultado correctamente",
                    "total": len(productos),
                    "productos": productos
                }

                self.enviar_json(200, respuesta)

            # Consultar historial de ventas
            elif ruta == "/api/ventas":

                resultado = consultar_ventas(
                    PASSWORD_MYSQL
                )

                if resultado["estado"] != "ok":

                    self.enviar_json(
                        500,
                        resultado
                    )

                else:

                    respuesta = {
                        "estado": "ok",
                        "mensaje": "Ventas consultadas correctamente",
                        "total": len(resultado["ventas"]),
                        "ventas": resultado["ventas"]
                    }

                    self.enviar_json(200, respuesta)

            # Ruta inexistente
            else:

                self.enviar_json(
                    404,
                    {
                        "estado": "error",
                        "mensaje": "Recurso no encontrado"
                    }
                )

        except Exception as error:

            print(f"Error HTTP: {error}")

            self.enviar_json(
                500,
                {
                    "estado": "error",
                    "mensaje": "Error interno del servidor"
                }
            )


# ==========================================
# INICIAR SERVIDOR HTTP
# ==========================================

if __name__ == "__main__":

    print("Iniciando servicio HTTP...")

    # Solicitar contrasena de MySQL
    PASSWORD_MYSQL = getpass(
        "Contrasena de MySQL: "
    )

    # Comprobar conexion con MySQL
    conexion = obtener_conexion(PASSWORD_MYSQL)

    if conexion is None:

        raise SystemExit(
            "No se pudo conectar con MySQL"
        )

    conexion.close()

    print("Conexion con MySQL verificada")

    # Crear servidor HTTP
    servidor = ThreadingHTTPServer(
        (HOST, PUERTO_HTTP),
        ManejadorHTTP
    )

    print("\nServidor HTTP iniciado")
    print(f"Direccion: http://{HOST}:{PUERTO_HTTP}")

    try:

        servidor.serve_forever()

    except KeyboardInterrupt:

        print("\nCerrando servidor HTTP...")

    finally:

        servidor.server_close()

        print("Servidor HTTP detenido")
