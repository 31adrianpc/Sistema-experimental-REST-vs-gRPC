#!/usr/bin/env python3
"""Construcción de las imágenes con la etiqueta de revisión (tarea 4.1.12).

Construye las imágenes de los cuatro servicios y del lector de cgroups de una o de las dos
versiones, con la etiqueta pe.edu.pucp.scattergather.revision igual al hash completo de HEAD
(deploy/compose.common.yml). Se niega a construir si el árbol de trabajo no está limpio, contando
los archivos sin seguimiento, que podrían entrar al contexto de construcción. El registro de
ejecución se niega a correr con imágenes cuya etiqueta no sea la revisión actual.

Después de cualquier commit, aunque solo toque documentación, hay que volver a construir: la
etiqueta es un metadato de la imagen, no una capa, de modo que la caché de construcción sirve
entera y tarda segundos.

Uso:
    python3 measurement/build_images.py [rest] [grpc]

Sin argumentos, construye las dos versiones. Sale con 0 si todas las imágenes quedaron con la
etiqueta de HEAD; con 1 si la construcción falla; y con 2 si el árbol no está limpio.

Usa solo la biblioteca estándar de Python.
"""

import os
import subprocess
import sys
from pathlib import Path

import provenance
from run_record import SERVICES, VERSIONS

REPO = Path(__file__).resolve().parent.parent
COMPOSE_FILES = {"rest": "deploy/docker-compose.rest.yml",
                 "grpc": "deploy/docker-compose.grpc.yml"}
BUILT = SERVICES + (provenance.READER_SERVICE,)


def main(argv):
    versions = argv or list(VERSIONS)
    unknown = [v for v in versions if v not in VERSIONS]
    if unknown:
        print(f"build_images: versión desconocida: {', '.join(unknown)}", file=sys.stderr)
        return 2
    changes = provenance.git_changes(REPO)
    if changes:
        print("build_images: el árbol de trabajo no está limpio; no se construye:",
              file=sys.stderr)
        for line in changes:
            print(f"  {line}", file=sys.stderr)
        return 2
    head = provenance.git_head(REPO)
    env = dict(os.environ, SCATTERGATHER_REVISION=head)
    for version in versions:
        print(f"build_images: {version}, revisión {head}", flush=True)
        result = subprocess.run(["docker", "compose", "-f", str(REPO / COMPOSE_FILES[version]),
                                 "build", *BUILT], cwd=REPO, env=env)
        if result.returncode != 0:
            print(f"build_images: falló la construcción de {version}", file=sys.stderr)
            return 1
        for service in BUILT:
            name = provenance.image_name(version, service)
            image = provenance.inspect_image(name)
            label = None if image is None else (image["Config"].get("Labels") or {}).get(
                provenance.REVISION_LABEL)
            if label != head:
                print(f"build_images: {name} quedó con la etiqueta {label!r}", file=sys.stderr)
                return 1
            print(f"build_images: {name} {image['Id']}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
