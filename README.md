# Sistema experimental REST vs gRPC

Sistema experimental de un proyecto de fin de carrera (PUCP, Ingeniería Informática) que
compara REST y gRPC en la orquestación de microservicios bajo el patrón scatter-gather, con
Spring Boot. Se implementa en dos versiones funcionalmente equivalentes que solo difieren en
el protocolo de la comunicación interna entre el orquestador y sus tres workers.

## Requisitos

- Docker con Compose v2 y BuildKit.
- JDK 21. Maven no hace falta: el repositorio incluye `./mvnw`, fijado a Maven 3.9.16.
- Los puertos 8080 a 8083 libres.
- Acceso a Maven Central y a Docker Hub.

## Construir y verificar

Solo una de las dos versiones puede estar levantada a la vez, porque publican los mismos
puertos.

Versión REST:

```
docker compose -f deploy/docker-compose.rest.yml build
docker compose -f deploy/docker-compose.rest.yml up -d
./mvnw -B -Pe2e verify
docker compose -f deploy/docker-compose.rest.yml down
```

Versión gRPC:

```
docker compose -f deploy/docker-compose.grpc.yml build
docker compose -f deploy/docker-compose.grpc.yml up -d
./mvnw -B -Pe2e verify -De2e.compose=../deploy/docker-compose.grpc.yml
docker compose -f deploy/docker-compose.grpc.yml down
```

Una construcción solo es apta si la suite pasa contra el despliegue. El proceso completo, con
su porqué, está en `docs/proceso-de-verificacion.md`.

## Qué leer

| Para | Documento |
|---|---|
| El diseño aprobado | `docs/anexo-d-diseno-arquitectonico.md` |
| Construir y verificar | `docs/proceso-de-verificacion.md` |
| El resultado de la verificación | `docs/reporte-pruebas-funcionales-rest.md` y `docs/reporte-pruebas-funcionales-grpc.md` |
| La reproducibilidad y la evidencia de equivalencia | `docs/verificacion-v2.1.md` |
| Qué prueba cada prueba | `docs/inventario-de-pruebas.md` |
| Las decisiones de implementación | `docs/decisiones-tomadas.md` y `docs/decisiones-pendientes.md` |
| El plan de trabajo | `docs/plan-r2.md` |
| Las reglas del repositorio | `CLAUDE.md` |
