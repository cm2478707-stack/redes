# Proyecto de redes

Red de una tienda de tecnología: simulación en Packet Tracer y servidores/clientes en Python (TCP, UDP, HTTP) con base de datos MySQL.

## Estructura

- `red/` - simulación de la red en Packet Tracer (`.pkt`)
- `codigo/` - servidores y clientes en Python, conexión y operaciones con MySQL
- `pruebas/` - capturas de las pruebas realizadas

## Uso

Requiere Python 3 y `mysql-connector-python`.

```
pip install mysql-connector-python
python codigo/servidor_tcp.py
```

La contraseña de MySQL se pide por consola al iniciar el servidor.
