# Imagen del lector de cgroups (tarea 4.1.11).
#
# El lector es un observador y no forma parte del sistema medido: es la misma imagen en los dos
# despliegues, y no comparte la base de los ocho servicios porque no ejecuta Java. Es un único
# programa en Python que usa solo la biblioteca estándar, de modo que la imagen no instala nada
# sobre la base.
#
# Imagen base fijada por etiqueta exacta y por digest, por el mismo motivo que las del sistema
# (entrada 22 de docs/decisiones-pendientes.md): una etiqueta puede volver a publicarse con otro
# contenido, y el digest no. Python 3.14.8 sobre Debian trixie; el digest es el del índice
# multiplataforma de la etiqueta, consultado el 16 oct 2026.
FROM python:3.14.8-slim-trixie@sha256:a2b82f3c48559aa0a8446d9af49826b6e2b2016f4cd2afabfe6013ec53729170

COPY reader.py /opt/cgroup-reader/reader.py

# El usuario, el espacio de nombres de cgroup, la CPU, la memoria y el volumen de salida no
# están aquí: los declara deploy/compose.common.yml, junto con los del sistema medido.
ENTRYPOINT ["python3", "/opt/cgroup-reader/reader.py"]
