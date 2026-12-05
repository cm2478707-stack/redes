
import socket
import json

HOST = "127.0.0.1"
PUERTO = 5001

try:

    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as cliente:

        cliente.settimeout(5)

        # Solicitar suscripcion
        solicitud = {
            "tipo": "suscribir"
        }

        cliente.sendto(
            json.dumps(solicitud).encode("utf-8"),
            (HOST, PUERTO)
        )

        # Esperar confirmacion
        datos, direccion = cliente.recvfrom(4096)

        respuesta = json.loads(datos.decode("utf-8"))

        print("Respuesta del servidor:")
        print(respuesta)

        if respuesta.get("estado") != "ok":
            raise RuntimeError("No se pudo realizar la suscripcion")

        print("\nEsperando alertas de inventario...")

        # Esperar notificaciones
        cliente.settimeout(None)

        while True:

            datos, direccion = cliente.recvfrom(4096)

            alerta = json.loads(datos.decode("utf-8"))

            print("\n===== ALERTA DE INVENTARIO =====")
            print(f"Producto: {alerta['producto']}")
            print(f"Existencias: {alerta['existencias']}")
            print(f"Stock minimo: {alerta['stock_minimo']}")
            print(f"Mensaje: {alerta['mensaje']}")
            print("================================")

except KeyboardInterrupt:
    print("\nCliente de alertas desconectado")

except (OSError, json.JSONDecodeError) as error:
    print(f"Error: {error}")
