import socket
import json
HOST = "127.0.0.1"
PUERTO = 5000
solicitud = {
    "tipo": "registrar_venta",
    "id_producto": 1,
    "cantidad": 1
}
try:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as cliente:
        cliente.settimeout(5)
        cliente.connect((HOST, PUERTO))
        print("Conectado al servidor")
        mensaje_json = json.dumps(solicitud, ensure_ascii=False)
        cliente.sendall((mensaje_json + "\n").encode("utf-8"))
        print("Solicitud enviada:")
        print(solicitud)
        with cliente.makefile("r", encoding="utf-8") as canal:
            linea = canal.readline()
            if linea:
                respuesta = json.loads(linea)
                print("\nRespuesta del servidor:")
                print(respuesta)
except ConnectionRefusedError:
    print("Error: el servidor no esta disponible")
except socket.timeout:
    print("Error: tiempo de espera agotado")
except json.JSONDecodeError:
    print("Error: respuesta JSON invalida")
except OSError as error:
    print(f"Error de comunicacion: {error}")
