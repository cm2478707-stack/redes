
import socket

HOST = "0.0.0.0"
PUERTO = 5002

servidor = socket.socket(
    socket.AF_INET,
    socket.SOCK_STREAM
)

servidor.setsockopt(
    socket.SOL_SOCKET,
    socket.SO_REUSEADDR,
    1
)

servidor.bind((HOST, PUERTO))
servidor.listen(5)

print(f"Servidor de prueba escuchando en el puerto {PUERTO}")

try:

    while True:

        conexion, direccion = servidor.accept()

        with conexion:

            print(f"Conexion recibida desde: {direccion}")

            conexion.sendall(
                b"Conexion permitida correctamente"
            )

except KeyboardInterrupt:

    print("\nServidor de prueba detenido")

finally:

    servidor.close()
