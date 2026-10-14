# Imagen de orchestrator-service, versión gRPC.
#
# Los ocho Dockerfile del sistema, cuatro por versión, son idénticos salvo el módulo que
# construyen y el puerto que exponen. Entre las dos versiones difieren además en dos
# puntos, y en ninguno más: el árbol de código que se copia, rest o grpc, y el perfil de
# Maven que se activa, -Prest o -Pgrpc. Cualquier cambio aquí debe replicarse en los otros
# siete: una diferencia de imagen base, de JDK o de arranque entre servicios o entre
# versiones introduciría una variable ajena al protocolo.
#
# Orquestador: recibe la solicitud del generador de carga y agrega las respuestas de los tres workers.

# ---------- Etapa de compilación ----------
# Se compila dentro de la imagen, a partir del código fuente, para que el artefacto no
# dependa del estado de la máquina que ejecuta la construcción.
FROM maven:3.9.16-eclipse-temurin-21 AS build

WORKDIR /build
COPY pom.xml ./
COPY domain ./domain
COPY orchestrator-metrics ./orchestrator-metrics
COPY grpc ./grpc

# orchestrator-metrics se copia en las ocho imágenes aunque solo los orquestadores dependan
# de él: está en el perfil de las dos versiones, y Maven aborta si un módulo listado no
# está presente (entrada 28 de docs/decisiones-pendientes.md).
# -pl con -am construye el módulo y sus dependencias internas, y nada más: domain; en los
# orquestadores, también orchestrator-metrics, y en la versión gRPC, el contrato de
# grpc/proto.
# La caché de BuildKit evita que cada una de las cuatro imágenes vuelva a descargar el
# árbol completo de dependencias. sharing=locked serializa el acceso, porque el
# repositorio local de Maven no admite escritura concurrente de forma segura. Afecta
# solo a la construcción: no cambia la imagen resultante ni la ejecución.
RUN --mount=type=cache,target=/root/.m2/repository,sharing=locked \
    mvn -B -Pgrpc -pl grpc/orchestrator-grpc -am clean package -DskipTests

# ---------- Etapa de ejecución ----------
# Etiqueta fijada a una versión exacta, no a 21-jre, que es flotante: el Anexo D apoya en
# los contenedores su afirmación de reproducibilidad, y una etiqueta móvil podría cambiar
# la JVM entre dos corridas del experimento.
FROM eclipse-temurin:21.0.12_8-jre

WORKDIR /app
COPY --from=build /build/grpc/orchestrator-grpc/target/orchestrator-grpc-*.jar app.jar

EXPOSE 8080

# Sin flags de tuning de JVM, deliberadamente. Los límites de recursos y los flags se
# deciden en WP 4.1; ver la entrada 5 de docs/decisiones-pendientes.md.
ENTRYPOINT ["java", "-jar", "app.jar"]
