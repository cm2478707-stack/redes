
import socket
import json

HOST = "127.0.0.1"
PUERTO = 5001

TIMEOUT = 2
MAX_INTENTOS = 3


def enviar_paquete(cliente, paquete, simular_perdida=False):

    mensaje = json.dumps(paquete, ensure_ascii=False)

    for intento in range(1, MAX_INTENTOS + 1):

        # Simular perdida intencional
        if simular_perdida and intento == 1:

            print(
                f"\nSimulacion: paquete {paquete['secuencia']} "
                "perdido intencionalmente"
            )

        else:

            cliente.sendto(
                mensaje.encode("utf-8"),
                (HOST, PUERTO)
            )

            print(
                f"\nEnviando paquete "
                f"{paquete['secuencia']}, intento {intento}"
            )

        try:

            datos, direccion = cliente.recvfrom(4096)

            respuesta = json.loads(datos.decode("utf-8"))

            if respuesta.get("ack") == paquete["secuencia"]:

                print("Confirmacion recibida:")
                print(respuesta)

                return respuesta

        except socket.timeout:

            print("Tiempo de espera agotado")

        except (json.JSONDecodeError, UnicodeDecodeError):

            print("Respuesta invalida")

    print("No se recibio confirmacion despues de varios intentos")

    return None


# Paquetes de prueba
paquete1 = {
    "tipo": "mensaje",
    "secuencia": 1,
    "contenido": "Primer mensaje"
}

paquete2 = {
    "tipo": "mensaje",
    "secuencia": 2,
    "contenido": "Segundo mensaje"
}

paquete3 = {
    "tipo": "mensaje",
    "secuencia": 3,
    "contenido": "Tercer mensaje"
}


try:

    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as cliente:

        cliente.settimeout(TIMEOUT)

        # 1. Enviar primer paquete
        enviar_paquete(cliente, paquete1)

        # 2. Enviar tercero antes que el segundo
        enviar_paquete(cliente, paquete3)

        # 3. Simular perdida del segundo paquete
        respuesta = enviar_paquete(
            cliente,
            paquete2,
            simular_perdida=True
        )

        # Si no recibimos confirmacion, intentar nuevamente
        if respuesta is None:

            print("\nReenviando el segundo paquete...")

            enviar_paquete(cliente, paquete2)

except OSError as error:

    print(f"Error de comunicacion: {error}")
