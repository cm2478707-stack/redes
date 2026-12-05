
import mysql.connector
from mysql.connector import Error


def obtener_conexion(password):

    try:

        conexion = mysql.connector.connect(
            host="127.0.0.1",
            port=3307,
            user="tienda_app",
            password=password,
            database="tienda_tecnologia",
            connection_timeout=5
        )

        return conexion

    except Error as error:

        print(f"Error al conectar con MySQL: {error}")

        return None
