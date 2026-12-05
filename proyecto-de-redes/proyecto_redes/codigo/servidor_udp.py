
import socket
import json

HOST = "127.0.0.1"
PUERTO = 5001

# Estado de cada cliente
clientes = {}

servidor = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
servidor.bind((HOST, PUERTO))

print(f"Servidor UDP escuchando en {HOST}:{PUERTO}")


def procesar_paquete(paquete):

    print(
        f"Paquete procesado: "
        f"secuencia {paquete['secuencia']} - "
        f"{paquete['contenido']}"
    )


try:

    while True:

        datos, direccion = servidor.recvfrom(4096)

        try:

            solicitud = json.loads(datos.decode("utf-8"))

            if not isinstance(solicitud, dict):
                raise ValueError("Se esperaba un objeto JSON")

            secuencia = solicitud.get("secuencia")
            contenido = solicitud.get("contenido")

            if type(secuencia) is not int or secuencia <= 0:
                raise ValueError("Secuencia invalida")

            if not isinstance(contenido, str):
                raise ValueError("Contenido invalido")

            # Obtener estado del cliente
            estado = clientes.setdefault(
                direccion,
                {
                    "esperada": 1,
                    "pendientes": {}
                }
            )

            esperada = estado["esperada"]

            # Caso 1: Paquete duplicado
            if secuencia < esperada:

                respuesta = {
                    "estado": "duplicado",
                    "ack": secuencia,
                    "siguiente_esperado": esperada
                }

                print(f"Paquete duplicado: {secuencia}")

            # Caso 2: Paquete fuera de orden
            elif secuencia > esperada:

                if secuencia not in estado["pendientes"]:

                    estado["pendientes"][secuencia] = solicitud

                    print(
                        f"Paquete {secuencia} fuera de orden. "
                        f"Esperando paquete {esperada}"
                    )

                respuesta = {
                    "estado": "fuera_de_orden_almacenado",
                    "ack": secuencia,
                    "siguiente_esperado": esperada
                }

            # Caso 3: Paquete esperado
            else:

                procesados = []

                procesar_paquete(solicitud)
                procesados.append(secuencia)

                estado["esperada"] += 1

                # Revisar si hay paquetes pendientes
                while estado["esperada"] in estado["pendientes"]:

                    pendiente = estado["pendientes"].pop(
                        estado["esperada"]
                    )

                    procesar_paquete(pendiente)

                    procesados.append(estado["esperada"])

                    estado["esperada"] += 1

                respuesta = {
                    "estado": "procesado",
                    "ack": secuencia,
                    "siguiente_esperado": estado["esperada"],
                    "paquetes_procesados": procesados
                }

            # Enviar confirmacion
            mensaje = json.dumps(respuesta, ensure_ascii=False)

            servidor.sendto(
                mensaje.encode("utf-8"),
                direccion
            )

        except (json.JSONDecodeError, UnicodeDecodeError, ValueError):

            respuesta = {
                "estado": "error",
                "mensaje": "Paquete invalido"
            }

            servidor.sendto(
                json.dumps(respuesta).encode("utf-8"),
                direccion
            )

except KeyboardInterrupt:

    print("\nCerrando servidor UDP...")

finally:

    servidor.close()
    print("Servidor detenido")
