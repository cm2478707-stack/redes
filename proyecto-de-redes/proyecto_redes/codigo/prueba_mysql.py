
from getpass import getpass

from operaciones_mysql import (
    registrar_producto,
    consultar_productos
)


password = getpass("Contrasena de MySQL: ")

# Producto de prueba
nombre = "SSD Kingston NV2 1TB"

# Consultar si ya existe para evitar duplicarlo
productos = consultar_productos(password)

existe = any(
    producto["nombre"] == nombre
    for producto in productos
)

if existe:

    print("El producto de prueba ya existe")

else:

    resultado = registrar_producto(
        nombre,
        1299.00,
        8,
        3,
        password
    )

    print("\nResultado del registro:")
    print(resultado)


# Consultar todos los productos
productos = consultar_productos(password)

print("\n===== INVENTARIO MYSQL =====")

for producto in productos:

    print(
        f"ID: {producto['id_producto']} | "
        f"Nombre: {producto['nombre']} | "
        f"Precio: ${producto['precio']:.2f} | "
        f"Existencias: {producto['existencias']} | "
        f"Stock minimo: {producto['stock_minimo']}"
    )
