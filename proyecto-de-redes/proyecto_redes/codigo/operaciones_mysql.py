
from mysql.connector import Error
from conexion_mysql import obtener_conexion
from decimal import Decimal, ROUND_HALF_UP


# =====================================
# REGISTRAR PRODUCTO
# =====================================

def registrar_producto(nombre, precio, existencias, stock_minimo, password):

    conexion = None
    cursor = None

    try:

        conexion = obtener_conexion(password)

        if conexion is None:
            return {
                "estado": "error",
                "mensaje": "No se pudo conectar con MySQL"
            }

        cursor = conexion.cursor()

        consulta = """
            INSERT INTO productos
            (nombre, precio, existencias, stock_minimo)
            VALUES (%s, %s, %s, %s)
        """

        valores = (nombre, precio, existencias, stock_minimo)

        cursor.execute(consulta, valores)

        conexion.commit()

        return {
            "estado": "ok",
            "mensaje": "Producto registrado en MySQL",
            "id": cursor.lastrowid
        }

    except Error as error:

        if conexion and conexion.is_connected():
            conexion.rollback()

        return {
            "estado": "error",
            "mensaje": str(error)
        }

    finally:

        if cursor:
            cursor.close()

        if conexion and conexion.is_connected():
            conexion.close()


# =====================================
# CONSULTAR PRODUCTOS
# =====================================

def consultar_productos(password):

    conexion = None
    cursor = None

    try:

        conexion = obtener_conexion(password)

        if conexion is None:
            return []

        cursor = conexion.cursor(dictionary=True)

        consulta = """
            SELECT
                id_producto,
                nombre,
                precio,
                existencias,
                stock_minimo
            FROM productos
            ORDER BY id_producto
        """

        cursor.execute(consulta)

        productos = cursor.fetchall()

        # Preparar los datos para utilizarlos con JSON
        for producto in productos:
            producto["precio"] = float(producto["precio"])

        return productos

    except Error as error:

        print(f"Error al consultar productos: {error}")
        return []

    finally:

        if cursor:
            cursor.close()

        if conexion and conexion.is_connected():
            conexion.close()


def registrar_venta(id_producto, cantidad, password):

    conexion = None
    cursor = None

    try:

        if type(id_producto) is not int or id_producto <= 0:
            return {
                "estado": "error",
                "mensaje": "Identificador de producto invalido"
            }

        if type(cantidad) is not int or cantidad <= 0:
            return {
                "estado": "error",
                "mensaje": "La cantidad debe ser mayor que cero"
            }

        conexion = obtener_conexion(password)

        if conexion is None:
            return {
                "estado": "error",
                "mensaje": "No se pudo conectar con MySQL"
            }

        # Iniciar transaccion
        conexion.start_transaction()

        cursor = conexion.cursor(dictionary=True)

        # Buscar y bloquear el producto
        cursor.execute("""
            SELECT id_producto, nombre, precio,
                   existencias, stock_minimo
            FROM productos
            WHERE id_producto = %s
            FOR UPDATE
        """, (id_producto,))

        producto = cursor.fetchone()

        if producto is None:

            conexion.rollback()

            return {
                "estado": "error",
                "mensaje": "El producto no existe"
            }

        # Comprobar existencias
        if producto["existencias"] < cantidad:

            conexion.rollback()

            return {
                "estado": "error",
                "mensaje": "No hay suficientes existencias"
            }

        # Calcular total con precision decimal
        precio = producto["precio"]

        subtotal = (
            precio * Decimal(cantidad)
        ).quantize(
            Decimal("0.01"),
            rounding=ROUND_HALF_UP
        )

        # Crear registro de venta
        cursor.execute("""
            INSERT INTO ventas (total)
            VALUES (%s)
        """, (subtotal,))

        id_venta = cursor.lastrowid

        # Registrar detalle de venta
        cursor.execute("""
            INSERT INTO detalle_venta (
                id_venta,
                id_producto,
                cantidad,
                precio_unitario,
                subtotal
            )
            VALUES (%s, %s, %s, %s, %s)
        """, (
            id_venta,
            id_producto,
            cantidad,
            precio,
            subtotal
        ))

        # Descontar existencias
        cursor.execute("""
            UPDATE productos
            SET existencias = existencias - %s
            WHERE id_producto = %s
            AND existencias >= %s
        """, (
            cantidad,
            id_producto,
            cantidad
        ))

        if cursor.rowcount != 1:

            conexion.rollback()

            return {
                "estado": "error",
                "mensaje": "No fue posible actualizar las existencias"
            }

        # Obtener fecha de la venta

        # Obtener fecha de la venta
        cursor.execute("""
            SELECT fecha_venta
            FROM ventas
            WHERE id_venta = %s
        """, (id_venta,))

        fecha = cursor.fetchone()["fecha_venta"].isoformat(
            timespec="seconds"
        )

        # Confirmar todas las operaciones
        conexion.commit()

        existencias_actuales = (
            producto["existencias"] - cantidad
        )

        return {
            "estado": "ok",
            "mensaje": "Venta registrada correctamente",
            "venta": {
                "id": id_venta,
                "fecha": fecha,
                "id_producto": id_producto,
                "producto": producto["nombre"],
                "cantidad": cantidad,
                "precio_unitario": float(precio),
                "total": float(subtotal)
            },
            "existencias_actuales": existencias_actuales,
            "stock_minimo": producto["stock_minimo"]
        }

    except Error as error:

        if conexion and conexion.is_connected():
            conexion.rollback()

        return {
            "estado": "error",
            "mensaje": f"Error en la base de datos: {error}"
        }

    finally:

        if cursor:
            cursor.close()

        if conexion and conexion.is_connected():
            conexion.close()


# =====================================
# CONSULTAR HISTORIAL DE VENTAS
# =====================================

def consultar_ventas(password):

    conexion = None
    cursor = None

    try:

        conexion = obtener_conexion(password)

        if conexion is None:
            return {
                "estado": "error",
                "mensaje": "No se pudo conectar con MySQL"
            }

        cursor = conexion.cursor(dictionary=True)

        consulta = """
            SELECT
                v.id_venta,
                v.fecha_venta,
                v.total,
                dv.id_producto,
                p.nombre AS producto,
                dv.cantidad,
                dv.precio_unitario,
                dv.subtotal

            FROM ventas v

            INNER JOIN detalle_venta dv
                ON v.id_venta = dv.id_venta

            INNER JOIN productos p
                ON dv.id_producto = p.id_producto

            ORDER BY v.id_venta, dv.id_detalle
        """

        cursor.execute(consulta)

        ventas = cursor.fetchall()

        # Preparar los datos para JSON
        for venta in ventas:

            venta["fecha_venta"] = venta["fecha_venta"].isoformat(
                sep=" ",
                timespec="seconds"
            )

            venta["total"] = float(venta["total"])

            venta["precio_unitario"] = float(
                venta["precio_unitario"]
            )

            venta["subtotal"] = float(
                venta["subtotal"]
            )

        return {
            "estado": "ok",
            "ventas": ventas
        }

    except Error as error:

        return {
            "estado": "error",
            "mensaje": str(error)
        }

    finally:

        if cursor:
            cursor.close()

        if conexion and conexion.is_connected():
            conexion.close()
