
import socket
import json
import threading
from datetime import datetime
from getpass import getpass

from conexion_mysql import obtener_conexion

from operaciones_mysql import (
    registrar_producto as db_registrar_producto,
    consultar_productos as db_consultar_productos,
    registrar_venta as db_registrar_venta,
    consultar_ventas as db_consultar_ventas
)

# Configuracion del servidor
HOST = "0.0.0.0"
PUERTO = 5000
PUERTO_UDP = 5001

# Almacenamiento temporal
productos = []
ventas = []

# Control de clientes UDP
clientes_udp = set()
bloqueo_udp = threading.Lock()

# Bloqueo para proteger los datos compartidos
bloqueo = threading.Lock()

# Crear socket UDP
socket_udp = socket.socket(
    socket.AF_INET,
    socket.SOCK_DGRAM
)

socket_udp.setsockopt(
    socket.SOL_SOCKET,
    socket.SO_REUSEADDR,
    1
)

socket_udp.bind((HOST, PUERTO_UDP))


# ==========================================
# FUNCION PARA ENVIAR ALERTAS UDP
# ==========================================

def enviar_alerta_udp(producto, motivo):

    alerta = {
        "tipo": "alerta_stock",
        "mensaje": motivo,
        "producto": producto["nombre"],
        "id_producto": producto["id"],
        "existencias": producto["existencias"],
        "stock_minimo": producto["stock_minimo"]
    }

    mensaje = json.dumps(
        alerta,
        ensure_ascii=False
    ).encode("utf-8")

    # Obtener clientes suscritos
    with bloqueo_udp:
        destinatarios = list(clientes_udp)

    if not destinatarios:
        print("No hay clientes UDP suscritos")
        return

    # Enviar alerta a cada cliente
    for direccion in destinatarios:

        try:
            socket_udp.sendto(mensaje, direccion)

            print(
                f"Alerta UDP enviada a {direccion}: "
                f"{producto['nombre']}"
            )

        except OSError as error:
            print(f"Error enviando alerta: {error}")


# ==========================================
# SERVICIO DE SUSCRIPCIONES UDP
# ==========================================

def escuchar_notificaciones_udp():

    print(
        f"Servicio de notificaciones UDP activo "
        f"en {HOST}:{PUERTO_UDP}"
    )

    while True:

        try:
            datos, direccion = socket_udp.recvfrom(4096)

        except OSError:
            break

        try:
            solicitud = json.loads(datos.decode("utf-8"))

            if not isinstance(solicitud, dict):
                raise ValueError("Solicitud invalida")

            if solicitud.get("tipo") == "suscribir":

                with bloqueo_udp:
                    clientes_udp.add(direccion)

                respuesta = {
                    "estado": "ok",
                    "mensaje": "Suscripcion realizada correctamente"
                }

                print(f"Cliente UDP suscrito: {direccion}")

            else:

                respuesta = {
                    "estado": "error",
                    "mensaje": "Operacion no reconocida"
                }

        except (json.JSONDecodeError, UnicodeDecodeError, ValueError):

            respuesta = {
                "estado": "error",
                "mensaje": "Solicitud invalida"
            }

        try:
            socket_udp.sendto(
                json.dumps(
                    respuesta,
                    ensure_ascii=False
                ).encode("utf-8"),
                direccion
            )

        except OSError as error:
            print(f"Error enviando confirmacion UDP: {error}")


# ==========================================
# FUNCION PARA PROCESAR SOLICITUDES TCP
# ==========================================

def procesar_solicitud(solicitud):

    if not isinstance(solicitud, dict):
        return {
            "estado": "error",
            "mensaje": "La solicitud debe ser un objeto JSON"
        }

    tipo = solicitud.get("tipo")

    # --------------------------------------
    # REGISTRAR PRODUCTO
    # --------------------------------------

    if tipo == "registrar_producto":

        nombre = solicitud.get("nombre")
        precio = solicitud.get("precio")
        existencias = solicitud.get("existencias")
        stock_minimo = solicitud.get("stock_minimo", 5)

        # Validar nombre
        if not isinstance(nombre, str) or not nombre.strip():
            return {
                "estado": "error",
                "mensaje": "El nombre del producto no es valido"
            }

        # Validar precio
        if (
            isinstance(precio, bool)
            or not isinstance(precio, (int, float))
            or precio <= 0
        ):
            return {
                "estado": "error",
                "mensaje": "El precio debe ser mayor que cero"
            }

        # Validar existencias
        if type(existencias) is not int or existencias < 0:
            return {
                "estado": "error",
                "mensaje": "Las existencias deben ser un entero no negativo"
            }

        # Validar stock minimo
        if type(stock_minimo) is not int or stock_minimo < 0:
            return {
                "estado": "error",
                "mensaje": "El stock minimo no puede ser negativo"
            }

        # Registrar producto directamente en MySQL
        resultado = db_registrar_producto(
            nombre.strip(),
            precio,
            existencias,
            stock_minimo,
            PASSWORD_MYSQL
        )

        if resultado["estado"] != "ok":
            return resultado

        # Preparar informacion para enviar al cliente
        producto = {
            "id": resultado["id"],
            "nombre": nombre.strip(),
            "precio": float(precio),
            "existencias": existencias,
            "stock_minimo": stock_minimo
        }

        # Comprobar si necesita generar una alerta
        if existencias <= stock_minimo:
            enviar_alerta_udp(
                producto,
                "Producto registrado con stock bajo"
            )

        return {
            "estado": "ok",
            "mensaje": "Producto registrado correctamente",
            "producto": producto
        }


    # --------------------------------------
    # CONSULTAR PRODUCTOS
    # --------------------------------------


    elif tipo == "consultar_productos":

        productos_db = db_consultar_productos(PASSWORD_MYSQL)

        return {
            "estado": "ok",
            "mensaje": "Inventario consultado correctamente",
            "total": len(productos_db),
            "productos": productos_db
        }

    # --------------------------------------
    # REGISTRAR VENTA
    # --------------------------------------


    elif tipo == "registrar_venta":

        id_producto = solicitud.get("id_producto")
        cantidad = solicitud.get("cantidad")

        # Registrar venta en MySQL
        resultado = db_registrar_venta(
            id_producto,
            cantidad,
            PASSWORD_MYSQL
        )

        if resultado["estado"] != "ok":
            return resultado

        # Preparar informacion del producto para UDP
        producto = {
            "id": id_producto,
            "nombre": resultado["venta"]["producto"],
            "existencias": resultado["existencias_actuales"],
            "stock_minimo": resultado["stock_minimo"]
        }

        # Comprobar si necesita generar alerta
        if producto["existencias"] <= producto["stock_minimo"]:

            enviar_alerta_udp(
                producto,
                "El producto alcanzo el stock minimo"
            )

        return resultado


    # --------------------------------------
    # CONSULTAR HISTORIAL DE VENTAS
    # --------------------------------------


    elif tipo == "consultar_ventas":

        resultado = db_consultar_ventas(PASSWORD_MYSQL)

        if resultado["estado"] != "ok":
            return resultado

        ventas_db = resultado["ventas"]

        return {
            "estado": "ok",
            "mensaje": "Historial consultado correctamente",
            "total": len(ventas_db),
            "ventas": ventas_db
        }

    # --------------------------------------
    # OPERACION NO RECONOCIDA
    # --------------------------------------

    else:

        return {
            "estado": "error",
            "mensaje": "Operacion no reconocida"
        }


# ==========================================
# ATENDER CLIENTES TCP
# ==========================================

def atender_cliente(conexion, direccion):

    print(f"\nConexion establecida desde: {direccion}")

    try:

        with conexion:

            with conexion.makefile("rwb") as canal:

                linea = canal.readline()

                if not linea:
                    return

                try:

                    solicitud = json.loads(
                        linea.decode("utf-8")
                    )

                    if not isinstance(solicitud, dict):
                        raise ValueError(
                            "La solicitud debe ser un objeto JSON"
                        )

                    print("Solicitud recibida:", solicitud)

                    # Proteger los datos compartidos
                    with bloqueo:
                        respuesta = procesar_solicitud(solicitud)

                except (
                    json.JSONDecodeError,
                    UnicodeDecodeError,
                    ValueError
                ):

                    respuesta = {
                        "estado": "error",
                        "mensaje": "Solicitud JSON invalida"
                    }

                # Convertir respuesta a JSON
                mensaje = json.dumps(
                    respuesta,
                    ensure_ascii=False
                )

                # Enviar respuesta
                canal.write(
                    (mensaje + "\n").encode("utf-8")
                )

                canal.flush()

                print("Respuesta enviada:", respuesta)

    except OSError as error:

        print(f"Error de conexion con {direccion}: {error}")


# ==========================================
# INICIAR SERVIDOR PRINCIPAL TCP
# ==========================================
# Solicitar contraseña de MySQL al iniciar el servidor
PASSWORD_MYSQL = getpass("Contrasena de MySQL: ")

# Comprobar conexion con la base de datos
conexion_prueba = obtener_conexion(PASSWORD_MYSQL)

if conexion_prueba is None:
    raise SystemExit("No se pudo iniciar el servidor: MySQL no esta disponible")

conexion_prueba.close()

print("Conexion con MySQL verificada correctamente")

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

print(f"Servidor TCP escuchando en {HOST}:{PUERTO}")

# Iniciar servicio UDP en un hilo independiente
hilo_udp = threading.Thread(
    target=escuchar_notificaciones_udp,
    daemon=True
)

hilo_udp.start()


# ==========================================
# CICLO PRINCIPAL DEL SERVIDOR
# ==========================================

try:

    while True:

        # Aceptar conexion
        conexion, direccion = servidor.accept()

        # Crear hilo para atender al cliente
        hilo = threading.Thread(
            target=atender_cliente,
            args=(conexion, direccion),
            daemon=True
        )

        hilo.start()

        print("Nuevo hilo iniciado para el cliente")


except KeyboardInterrupt:

    print("\nCerrando servidor...")


finally:

    servidor.close()
    socket_udp.close()

    print("Servidor detenido")
