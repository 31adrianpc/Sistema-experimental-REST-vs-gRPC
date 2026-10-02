# Verificación V2.1 — reproducibilidad y evidencia de equivalencia

Medio de verificación de la actividad V2.1: el repositorio es reproducible desde cero y refleja
la versión final. Fuente citable del capítulo R2 para tres afirmaciones:

1. Un tercero que clone el repositorio construye, despliega y verifica las dos versiones
   siguiendo `proceso-de-verificacion.md`, sin nada más que lo documentado.
2. Las dos versiones ejecutaron el mismo contenido compilado de `domain`.
3. Cada versión se compila solo contra su propio protocolo, y todas las dependencias entre
   módulos apuntan hacia `domain`.

Cada resultado va junto al comando que lo genera. Todas las salidas son de ejecuciones
reales, del 30 sep y el 1 oct 2026.

---

## 1. Reproducibilidad desde un clon limpio

### 1.1 Condiciones

| | |
|---|---|
| Origen | `git clone https://github.com/31adrianpc/Sistema-experimental-REST-vs-gRPC.git`, en un directorio temporal |
| Revisión clonada | `44fcda4`, la última publicada. Difiere de `1061a27`, la de las corridas oficiales, solo en documentación |
| Docker | Engine 29.8.1, Compose v5.5.1 |
| JDK del host | OpenJDK 21.0.12 |
| Maven del host | 3.8.7 para la suite de la sección 1.2; 3.9.16, por Maven Wrapper, en la sección 1.3 |

Para no apoyarse en nada de la copia de trabajo ni del host, se añadieron dos condiciones
más estrictas que el proceso. Las imágenes se construyeron con `--no-cache`, sin reutilizar
ninguna capa. Y la suite se ejecutó con un repositorio Maven local vacío
(`-Dmaven.repo.local=<directorio vacío>`), de modo que todas las dependencias se descargaron
de Maven Central.

**Limitación.** La caché de Maven que BuildKit monta dentro de las builds
(`--mount=type=cache`, D-094) es compartida en el host, y `--no-cache` no la vacía. Aun así,
la salida de las builds muestra que Maven descargó dependencias de Maven Central durante la
construcción: la caché no contenía todo lo necesario, y la construcción no se apoyó solo en
ella.

### 1.2 Resultado

Pasos de `proceso-de-verificacion.md`, primero con REST y después con gRPC, bajando el
despliegue REST antes de levantar el gRPC:

```
docker compose -f deploy/docker-compose.rest.yml build --no-cache
docker compose -f deploy/docker-compose.rest.yml up -d
mvn -B -Pe2e verify -Dmaven.repo.local=<vacío>
docker compose -f deploy/docker-compose.rest.yml down
docker compose -f deploy/docker-compose.grpc.yml build --no-cache
docker compose -f deploy/docker-compose.grpc.yml up -d
mvn -B -Pe2e verify -De2e.compose=../deploy/docker-compose.grpc.yml -Dmaven.repo.local=<vacío>
```

| | REST | gRPC |
|---|---|---|
| Construcción de las cuatro imágenes | 54 s | 71 s |
| Suite | **BUILD SUCCESS** | **BUILD SUCCESS** |
| Pruebas unitarias de `domain` | 45, 0 fallos | 45, 0 fallos |
| Extremo a extremo | 8: 7 ejecutadas, 1 omitida, 0 fallos | 8: 7 ejecutadas, 1 omitida, 0 fallos |
| Solicitudes emitidas / verificadas / inesperadas | 97 / 15 / 0 | 98 / 15 / 0 |
| Caso 4, corte por timeout | 10 010 ms | 10 021 ms |
| Paralelismo, tres workers congelados | 10 020 ms | 10 027 ms |

La solicitud de más en gRPC es un sondeo de disponibilidad: su número depende de los tiempos
de restauración, y no forma parte de la verificación. Las 15 verificadas son las mismas.

**No hubo que improvisar ningún paso.** Lo que el proceso no documentaba eran sus
requisitos: Docker con Compose v2 y BuildKit, JDK 21 y Maven en el host, los puertos 8080 a
8083 libres y acceso a Maven Central y Docker Hub. Desde V2.1 están en
`proceso-de-verificacion.md` y en el `README.md`.

### 1.3 Maven Wrapper (entrada 29)

El repositorio incluye desde V2.1 un Maven Wrapper fijado a Maven 3.9.16, la misma versión
de las imágenes de construcción, con la suma SHA-256 de la distribución declarada. Se probó
en el clon con un directorio de usuario de Maven vacío (`MAVEN_USER_HOME`), como lo haría un
tercero:

| Comando | Resultado |
|---|---|
| `./mvnw -v` | Descarga y verifica Maven 3.9.16 |
| `./mvnw -B -Prest clean install` | BUILD SUCCESS, 45 pruebas unitarias |
| `./mvnw -B -Pgrpc clean install` | BUILD SUCCESS, 45 pruebas unitarias; genera el código desde el `.proto` en el host |
| `./mvnw -B -Pe2e verify -De2e.compose=../deploy/docker-compose.grpc.yml` | BUILD SUCCESS contra el despliegue gRPC |
| `./mvnw -v` con la suma alterada a propósito | Se niega a ejecutarse: «Failed to validate Maven distribution SHA-256» |

`./mvnw -Pgrpc` era lo que el host, con Maven 3.8.7, no podía hacer.

---

## 2. El mismo contenido compilado de `domain` en las dos versiones

### 2.1 Por qué no sirve la suma del jar

Cada imagen compila `domain` por su cuenta: la etapa Maven de cada `Dockerfile` ejecuta
`mvn -pl <módulo> -am`, que incluye `domain` (D-093). Hay, por tanto, ocho compilaciones de
`domain`, una por imagen. El formato zip guarda en cada entrada la fecha de compilación, y
ningún POM fija `project.build.outputTimestamp`, de modo que **los ocho jars tienen sumas
SHA-256 distintas aunque su contenido sea idéntico**. Comparar el jar entero solo compararía
fechas.

Lo que hay que comparar es el contenido: las clases compiladas y los metadatos de Maven, entrada
por entrada. La entrada 17 de `decisiones-pendientes.md` registra que, antes de la campaña de
R6, se fijará `project.build.outputTimestamp` para que una sola suma del jar baste.

### 2.2 Comando

Para una imagen, desde un directorio vacío:

```
docker create --name extraer scattergather-rest-catalog-service
docker cp extraer:/app/app.jar app.jar
docker rm extraer
unzip -q app.jar 'BOOT-INF/lib/domain-*.jar'
unzip -q BOOT-INF/lib/domain-1.0.0-SNAPSHOT.jar -d contenido
(cd contenido && find . -type f | LC_ALL=C sort | xargs sha256sum) | sha256sum
```

La última línea calcula la suma de cada entrada, las ordena por nombre con un orden
independiente del idioma del sistema y resume la lista en una sola suma.

### 2.3 Resultado

Dieciséis copias del jar: las ocho de las imágenes de las corridas oficiales sobre `1061a27` y
las ocho de las imágenes construidas desde el clon limpio de la sección 1.

| Imágenes | Jars examinados | Sumas del jar distintas | Suma del contenido |
|---|---|---|---|
| Corridas oficiales, `1061a27` | 8: cuatro REST y cuatro gRPC | 8 | `d6eee7fe42364c94845676b9cf5bc4fd2017344bf7514d54fa12f8b330fc4142` |
| Clon limpio, `44fcda4` | 8: cuatro REST y cuatro gRPC | 8 | `d6eee7fe42364c94845676b9cf5bc4fd2017344bf7514d54fa12f8b330fc4142` |

**Las dieciséis tienen el mismo contenido.** Las 22 entradas del jar, con su suma:

```
2132c0d2b27e2eed7c6cbb5f2b98f53be1a69b1ea20c583f7347552c371af7f1  ./META-INF/MANIFEST.MF
39a115dc78d9b88c45d43fe5c0ea9b1bbe3b8877b7e0cabedb45a639de5c51fa  ./META-INF/maven/pe.edu.pucp.scattergather/domain/pom.properties
9b1f89e9a29cd6f040ae350601a6227dfa453bf3939a65e9ea6fe5a950e36c63  ./META-INF/maven/pe.edu.pucp.scattergather/domain/pom.xml
1e16bd5a33fdc8237ce2dea55c7b00a1b622db7de4c25f15bc26241de1582fca  ./pe/edu/pucp/scattergather/domain/client/CatalogClient.class
c15d68ac577bc24d2d4dd5dd667c1de4c36af12c3f2fb25dd62dd74f4a4791aa  ./pe/edu/pucp/scattergather/domain/client/InventoryClient.class
4eb34a5568fdf9d6bb7a7b641f14cd66e781519337e380ac7bfa43a34a01ee31  ./pe/edu/pucp/scattergather/domain/client/PricingClient.class
dea408529b2b24b7b802ef1244d05fac5d15d1f32ae4cb87ac0ce0f9587d60c8  ./pe/edu/pucp/scattergather/domain/client/package-info.class
d92ec5ebcd0e22b64299e683b06e5976851cd42839e4074755a811c00afb7190  ./pe/edu/pucp/scattergather/domain/dto/CatalogInfoDTO.class
995be745753949ede55f00f64f34199aba82c4eaa04172c47358fbbbc85fff5c  ./pe/edu/pucp/scattergather/domain/dto/InventoryInfoDTO.class
a848de612a6eba15d12e5ff2a15908afa136d51f83fd5bbdde87cf26f1fbdd64  ./pe/edu/pucp/scattergather/domain/dto/PricingInfoDTO.class
44942f2f4303aff72addd595536731c1915c67c4b3dad609f63661a5daea953c  ./pe/edu/pucp/scattergather/domain/dto/ProductRequestDTO.class
4e1a22e3ff64a971673c63c319c190ff43f24a5074c135cd6bfdf9815ae8de94  ./pe/edu/pucp/scattergather/domain/dto/ProductSummaryDTO.class
5cdef977d617558b7af309901bdf12517f2bceb021cdf6d53a6414fecdaed81a  ./pe/edu/pucp/scattergather/domain/dto/package-info.class
c1481677ef0a9c3805469c07f9788971d7cacce43aea60d503a109430cff867a  ./pe/edu/pucp/scattergather/domain/generator/CatalogInfoGenerator.class
774f860e58dd90b7c848b0695c0ffc177fbe019cb6823319102c94660929cabb  ./pe/edu/pucp/scattergather/domain/generator/InventoryInfoGenerator.class
3bfe6b6534959448ab72b431d74f4bdaa5898bbd61ffcaa5fc516e10864fb38b  ./pe/edu/pucp/scattergather/domain/generator/PayloadSizePolicy.class
91e5a1e5881961d0717c0d904317d152dda4eeb1214253525835a7ba22970336  ./pe/edu/pucp/scattergather/domain/generator/PricingInfoGenerator.class
e2b8f3ad6a5bb2672c6b7c14029919c016ef29a7430cdcadb5951098a233d114  ./pe/edu/pucp/scattergather/domain/generator/package-info.class
fba0792c2827e15ce68e437044cd93a8d590473784908d2105bfeb974ce8acf9  ./pe/edu/pucp/scattergather/domain/orchestration/OrchestrationException.class
ee310caa47536f7701813418c9c353a2750ada06f315dddb2af8fafa01a869fc  ./pe/edu/pucp/scattergather/domain/orchestration/ProductSummaryAssembler.class
34efcd1c6493251f08d58d1d49fd4325c97a660b66216fab153984c9c8554949  ./pe/edu/pucp/scattergather/domain/orchestration/ScatterGatherOrchestrator.class
994139a372eed1747866932b7d30b69cf9dfb7ebfcc3ff7a78d2b904b9c8e81d  ./pe/edu/pucp/scattergather/domain/orchestration/package-info.class
```

---

## 3. Dependencias entre módulos

### 3.1 Comando

```
./mvnw -B -q -Prest,grpc,e2e dependency:tree -Dincludes=pe.edu.pucp.scattergather -DoutputFile=<archivo> -DappendOutput=true
```

`-Dincludes` limita el árbol a los módulos del proyecto. Se activan los tres perfiles para que
el reactor contenga todos los módulos.

### 3.2 Resultado

```
pe.edu.pucp.scattergather:tesis-rest-vs-grpc:pom:1.0.0-SNAPSHOT
pe.edu.pucp.scattergather:domain:jar:1.0.0-SNAPSHOT
pe.edu.pucp.scattergather:orchestrator-rest:jar:1.0.0-SNAPSHOT
\- pe.edu.pucp.scattergather:domain:jar:1.0.0-SNAPSHOT:compile
pe.edu.pucp.scattergather:catalog-rest:jar:1.0.0-SNAPSHOT
\- pe.edu.pucp.scattergather:domain:jar:1.0.0-SNAPSHOT:compile
pe.edu.pucp.scattergather:inventory-rest:jar:1.0.0-SNAPSHOT
\- pe.edu.pucp.scattergather:domain:jar:1.0.0-SNAPSHOT:compile
pe.edu.pucp.scattergather:pricing-rest:jar:1.0.0-SNAPSHOT
\- pe.edu.pucp.scattergather:domain:jar:1.0.0-SNAPSHOT:compile
pe.edu.pucp.scattergather:proto-grpc:jar:1.0.0-SNAPSHOT
\- pe.edu.pucp.scattergather:domain:jar:1.0.0-SNAPSHOT:compile
pe.edu.pucp.scattergather:orchestrator-grpc:jar:1.0.0-SNAPSHOT
+- pe.edu.pucp.scattergather:domain:jar:1.0.0-SNAPSHOT:compile
\- pe.edu.pucp.scattergather:proto-grpc:jar:1.0.0-SNAPSHOT:compile
pe.edu.pucp.scattergather:catalog-grpc:jar:1.0.0-SNAPSHOT
+- pe.edu.pucp.scattergather:domain:jar:1.0.0-SNAPSHOT:compile
\- pe.edu.pucp.scattergather:proto-grpc:jar:1.0.0-SNAPSHOT:compile
pe.edu.pucp.scattergather:inventory-grpc:jar:1.0.0-SNAPSHOT
+- pe.edu.pucp.scattergather:domain:jar:1.0.0-SNAPSHOT:compile
\- pe.edu.pucp.scattergather:proto-grpc:jar:1.0.0-SNAPSHOT:compile
pe.edu.pucp.scattergather:pricing-grpc:jar:1.0.0-SNAPSHOT
+- pe.edu.pucp.scattergather:domain:jar:1.0.0-SNAPSHOT:compile
\- pe.edu.pucp.scattergather:proto-grpc:jar:1.0.0-SNAPSHOT:compile
pe.edu.pucp.scattergather:e2e:jar:1.0.0-SNAPSHOT
\- pe.edu.pucp.scattergather:domain:jar:1.0.0-SNAPSHOT:test
```

Leído como grafo, cada módulo con los módulos del proyecto de los que depende:

```
domain                      no depende de ningún módulo
proto-grpc               →  domain
orchestrator-rest        →  domain
catalog-rest             →  domain
inventory-rest           →  domain
pricing-rest             →  domain
orchestrator-grpc        →  domain, proto-grpc
catalog-grpc             →  domain, proto-grpc
inventory-grpc           →  domain, proto-grpc
pricing-grpc             →  domain, proto-grpc
e2e                      →  domain, solo en pruebas
```

Los módulos gRPC dependen de `domain` directamente y también a través de `proto-grpc`; el
árbol de Maven muestra la flecha directa y omite la repetida. **Todas las flechas apuntan hacia
`domain`, y `domain` no depende de ningún otro módulo**: ninguna versión puede modificar la
lógica compartida, y `domain` no conoce a ninguna de las dos.

---

## 4. Dependencias efectivas de cada versión

### 4.1 Comando

```
./mvnw -B -Prest,grpc package -DskipTests dependency:list -DincludeScope=runtime -Dsort=true
```

`-DincludeScope=runtime` lista lo que llega al classpath de ejecución. `package` en la misma
invocación permite resolver los módulos del propio reactor sin instalarlos.

### 4.2 Resultado resumido

| Módulo | Artefactos | gRPC, Protobuf o Netty | Tomcat, Spring Web o Jackson |
|---|---|---|---|
| `domain` | **0** | — | — |
| `orchestrator-rest`, `catalog-rest`, `inventory-rest`, `pricing-rest` | 40, el mismo conjunto en los cuatro | **ninguno** | sí: es su protocolo |
| `catalog-grpc`, `inventory-grpc`, `pricing-grpc` | 62, el mismo conjunto en los tres | sí: es su protocolo | **ninguno** |
| `orchestrator-grpc` | 78 | sí | sí, por diseño |
| `proto-grpc` | 15 | sí | ninguno |

- **La versión REST no tiene gRPC en su classpath.** Ninguno de sus cuatro módulos incluye
  artefactos de `io.grpc`, `com.google.protobuf`, `io.netty` ni `org.springframework.grpc`.
- **Los workers gRPC no tienen la pila web en el suyo.** Ninguno incluye Tomcat, Spring Web ni
  Jackson.
- **El orquestador gRPC sí incluye Tomcat, Spring Web y Jackson, y debe incluirlos.** Su
  interfaz externa es HTTP/REST, igual que en la versión REST (Anexo D, D.3.4). La clase
  `RestClient` llega a su classpath dentro de `spring-web`, pero no se usa: el código del
  módulo no contiene ningún cliente HTTP, y la comunicación con los workers va solo por los
  canales gRPC.

### 4.3 Contraste con lo que empaquetan las imágenes

Las listas de Maven se compararon con el contenido de `BOOT-INF/lib/` de cada imagen del clon
limpio. Coinciden, con dos diferencias sistemáticas que no dependen de la versión: Spring
Boot no empaqueta los *starters*, que son jars sin clases, y añade
`spring-boot-jarmode-tools`.

### 4.4 Listas completas

Los cuatro módulos REST (idénticas):

```
ch.qos.logback:logback-classic:jar:1.5.38:compile
ch.qos.logback:logback-core:jar:1.5.38:compile
com.fasterxml.jackson.core:jackson-annotations:jar:2.21:compile
commons-logging:commons-logging:jar:1.3.6:compile
io.micrometer:micrometer-commons:jar:1.17.1:compile
io.micrometer:micrometer-observation:jar:1.17.1:compile
jakarta.annotation:jakarta.annotation-api:jar:3.0.0:compile
org.apache.logging.log4j:log4j-api:jar:2.25.5:compile
org.apache.logging.log4j:log4j-to-slf4j:jar:2.25.5:compile
org.apache.tomcat.embed:tomcat-embed-core:jar:11.0.24:compile
org.apache.tomcat.embed:tomcat-embed-el:jar:11.0.24:compile
org.apache.tomcat.embed:tomcat-embed-websocket:jar:11.0.24:compile
org.jspecify:jspecify:jar:1.0.1:compile
org.slf4j:jul-to-slf4j:jar:2.0.18:compile
org.slf4j:slf4j-api:jar:2.0.18:compile
org.springframework.boot:spring-boot-autoconfigure:jar:4.1.1:compile
org.springframework.boot:spring-boot-http-converter:jar:4.1.1:compile
org.springframework.boot:spring-boot-jackson:jar:4.1.1:compile
org.springframework.boot:spring-boot-servlet:jar:4.1.1:compile
org.springframework.boot:spring-boot-starter-jackson:jar:4.1.1:compile
org.springframework.boot:spring-boot-starter-logging:jar:4.1.1:compile
org.springframework.boot:spring-boot-starter-tomcat-runtime:jar:4.1.1:compile
org.springframework.boot:spring-boot-starter-tomcat:jar:4.1.1:compile
org.springframework.boot:spring-boot-starter-web:jar:4.1.1:compile
org.springframework.boot:spring-boot-starter:jar:4.1.1:compile
org.springframework.boot:spring-boot-tomcat:jar:4.1.1:compile
org.springframework.boot:spring-boot-web-server:jar:4.1.1:compile
org.springframework.boot:spring-boot-webmvc:jar:4.1.1:compile
org.springframework.boot:spring-boot:jar:4.1.1:compile
org.springframework:spring-aop:jar:7.0.9:compile
org.springframework:spring-beans:jar:7.0.9:compile
org.springframework:spring-context:jar:7.0.9:compile
org.springframework:spring-core:jar:7.0.9:compile
org.springframework:spring-expression:jar:7.0.9:compile
org.springframework:spring-web:jar:7.0.9:compile
org.springframework:spring-webmvc:jar:7.0.9:compile
org.yaml:snakeyaml:jar:2.6:compile
pe.edu.pucp.scattergather:domain:jar:1.0.0-SNAPSHOT:compile
tools.jackson.core:jackson-core:jar:3.1.5:compile
tools.jackson.core:jackson-databind:jar:3.1.5:compile
```

Los tres workers gRPC (idénticas):

```
ch.qos.logback:logback-classic:jar:1.5.38:compile
ch.qos.logback:logback-core:jar:1.5.38:compile
com.google.android:annotations:jar:4.1.1.4:runtime
com.google.api.grpc:proto-google-common-protos:jar:2.64.1:compile
com.google.code.findbugs:jsr305:jar:3.0.2:compile
com.google.code.gson:gson:jar:2.13.2:runtime
com.google.errorprone:error_prone_annotations:jar:2.50.0:compile
com.google.guava:failureaccess:jar:1.0.3:compile
com.google.guava:guava:jar:33.6.0-android:compile
com.google.guava:listenablefuture:jar:9999.0-empty-to-avoid-conflict-with-guava:compile
com.google.j2objc:j2objc-annotations:jar:3.1:compile
com.google.protobuf:protobuf-java-util:jar:4.35.1:runtime
com.google.protobuf:protobuf-java:jar:4.35.1:compile
commons-logging:commons-logging:jar:1.3.6:compile
io.grpc:grpc-api:jar:1.83.1:compile
io.grpc:grpc-context:jar:1.83.1:runtime
io.grpc:grpc-core:jar:1.83.1:compile
io.grpc:grpc-netty:jar:1.83.1:compile
io.grpc:grpc-protobuf-lite:jar:1.83.1:runtime
io.grpc:grpc-protobuf:jar:1.83.1:compile
io.grpc:grpc-services:jar:1.83.1:compile
io.grpc:grpc-stub:jar:1.83.1:compile
io.grpc:grpc-util:jar:1.83.1:runtime
io.micrometer:micrometer-commons:jar:1.17.1:compile
io.micrometer:micrometer-observation:jar:1.17.1:compile
io.netty:netty-buffer:jar:4.2.17.Final:compile
io.netty:netty-codec-base:jar:4.2.17.Final:compile
io.netty:netty-codec-compression:jar:4.2.17.Final:compile
io.netty:netty-codec-http2:jar:4.2.17.Final:compile
io.netty:netty-codec-http:jar:4.2.17.Final:compile
io.netty:netty-codec-socks:jar:4.2.17.Final:runtime
io.netty:netty-common:jar:4.2.17.Final:compile
io.netty:netty-handler-proxy:jar:4.2.17.Final:runtime
io.netty:netty-handler:jar:4.2.17.Final:compile
io.netty:netty-resolver:jar:4.2.17.Final:compile
io.netty:netty-transport-classes-epoll:jar:4.2.17.Final:runtime
io.netty:netty-transport-native-epoll:jar:linux-x86_64:4.2.17.Final:runtime
io.netty:netty-transport-native-unix-common:jar:4.2.17.Final:compile
io.netty:netty-transport:jar:4.2.17.Final:compile
io.perfmark:perfmark-api:jar:0.27.0:runtime
jakarta.annotation:jakarta.annotation-api:jar:3.0.0:compile
org.apache.logging.log4j:log4j-api:jar:2.25.5:compile
org.apache.logging.log4j:log4j-to-slf4j:jar:2.25.5:compile
org.codehaus.mojo:animal-sniffer-annotations:jar:1.27:compile
org.jspecify:jspecify:jar:1.0.1:compile
org.slf4j:jul-to-slf4j:jar:2.0.18:compile
org.slf4j:slf4j-api:jar:2.0.18:compile
org.springframework.boot:spring-boot-autoconfigure:jar:4.1.1:compile
org.springframework.boot:spring-boot-grpc-server:jar:4.1.1:compile
org.springframework.boot:spring-boot-starter-grpc-server:jar:4.1.1:compile
org.springframework.boot:spring-boot-starter-logging:jar:4.1.1:compile
org.springframework.boot:spring-boot-starter:jar:4.1.1:compile
org.springframework.boot:spring-boot:jar:4.1.1:compile
org.springframework.grpc:spring-grpc-core:jar:1.1.1:compile
org.springframework:spring-aop:jar:7.0.9:compile
org.springframework:spring-beans:jar:7.0.9:compile
org.springframework:spring-context:jar:7.0.9:compile
org.springframework:spring-core:jar:7.0.9:compile
org.springframework:spring-expression:jar:7.0.9:compile
org.yaml:snakeyaml:jar:2.6:compile
pe.edu.pucp.scattergather:domain:jar:1.0.0-SNAPSHOT:compile
pe.edu.pucp.scattergather:proto-grpc:jar:1.0.0-SNAPSHOT:compile
```

`orchestrator-grpc`:

```
ch.qos.logback:logback-classic:jar:1.5.38:compile
ch.qos.logback:logback-core:jar:1.5.38:compile
com.fasterxml.jackson.core:jackson-annotations:jar:2.21:compile
com.google.android:annotations:jar:4.1.1.4:runtime
com.google.api.grpc:proto-google-common-protos:jar:2.64.1:compile
com.google.code.findbugs:jsr305:jar:3.0.2:compile
com.google.code.gson:gson:jar:2.13.2:runtime
com.google.errorprone:error_prone_annotations:jar:2.50.0:compile
com.google.guava:failureaccess:jar:1.0.3:compile
com.google.guava:guava:jar:33.6.0-android:compile
com.google.guava:listenablefuture:jar:9999.0-empty-to-avoid-conflict-with-guava:compile
com.google.j2objc:j2objc-annotations:jar:3.1:compile
com.google.protobuf:protobuf-java:jar:4.35.1:compile
commons-logging:commons-logging:jar:1.3.6:compile
io.grpc:grpc-api:jar:1.83.1:compile
io.grpc:grpc-context:jar:1.83.1:runtime
io.grpc:grpc-core:jar:1.83.1:compile
io.grpc:grpc-netty:jar:1.83.1:compile
io.grpc:grpc-protobuf-lite:jar:1.83.1:runtime
io.grpc:grpc-protobuf:jar:1.83.1:compile
io.grpc:grpc-stub:jar:1.83.1:compile
io.grpc:grpc-util:jar:1.83.1:runtime
io.micrometer:micrometer-commons:jar:1.17.1:compile
io.micrometer:micrometer-observation:jar:1.17.1:compile
io.netty:netty-buffer:jar:4.2.17.Final:compile
io.netty:netty-codec-base:jar:4.2.17.Final:compile
io.netty:netty-codec-compression:jar:4.2.17.Final:compile
io.netty:netty-codec-http2:jar:4.2.17.Final:compile
io.netty:netty-codec-http:jar:4.2.17.Final:compile
io.netty:netty-codec-socks:jar:4.2.17.Final:runtime
io.netty:netty-common:jar:4.2.17.Final:compile
io.netty:netty-handler-proxy:jar:4.2.17.Final:runtime
io.netty:netty-handler:jar:4.2.17.Final:compile
io.netty:netty-resolver:jar:4.2.17.Final:compile
io.netty:netty-transport-classes-epoll:jar:4.2.17.Final:runtime
io.netty:netty-transport-native-epoll:jar:linux-x86_64:4.2.17.Final:runtime
io.netty:netty-transport-native-unix-common:jar:4.2.17.Final:compile
io.netty:netty-transport:jar:4.2.17.Final:compile
io.perfmark:perfmark-api:jar:0.27.0:runtime
jakarta.annotation:jakarta.annotation-api:jar:3.0.0:compile
org.apache.logging.log4j:log4j-api:jar:2.25.5:compile
org.apache.logging.log4j:log4j-to-slf4j:jar:2.25.5:compile
org.apache.tomcat.embed:tomcat-embed-core:jar:11.0.24:compile
org.apache.tomcat.embed:tomcat-embed-el:jar:11.0.24:compile
org.apache.tomcat.embed:tomcat-embed-websocket:jar:11.0.24:compile
org.codehaus.mojo:animal-sniffer-annotations:jar:1.27:compile
org.jspecify:jspecify:jar:1.0.1:compile
org.slf4j:jul-to-slf4j:jar:2.0.18:compile
org.slf4j:slf4j-api:jar:2.0.18:compile
org.springframework.boot:spring-boot-autoconfigure:jar:4.1.1:compile
org.springframework.boot:spring-boot-grpc-client:jar:4.1.1:compile
org.springframework.boot:spring-boot-http-converter:jar:4.1.1:compile
org.springframework.boot:spring-boot-jackson:jar:4.1.1:compile
org.springframework.boot:spring-boot-servlet:jar:4.1.1:compile
org.springframework.boot:spring-boot-starter-grpc-client:jar:4.1.1:compile
org.springframework.boot:spring-boot-starter-jackson:jar:4.1.1:compile
org.springframework.boot:spring-boot-starter-logging:jar:4.1.1:compile
org.springframework.boot:spring-boot-starter-tomcat-runtime:jar:4.1.1:compile
org.springframework.boot:spring-boot-starter-tomcat:jar:4.1.1:compile
org.springframework.boot:spring-boot-starter-web:jar:4.1.1:compile
org.springframework.boot:spring-boot-starter:jar:4.1.1:compile
org.springframework.boot:spring-boot-tomcat:jar:4.1.1:compile
org.springframework.boot:spring-boot-web-server:jar:4.1.1:compile
org.springframework.boot:spring-boot-webmvc:jar:4.1.1:compile
org.springframework.boot:spring-boot:jar:4.1.1:compile
org.springframework.grpc:spring-grpc-core:jar:1.1.1:compile
org.springframework:spring-aop:jar:7.0.9:compile
org.springframework:spring-beans:jar:7.0.9:compile
org.springframework:spring-context:jar:7.0.9:compile
org.springframework:spring-core:jar:7.0.9:compile
org.springframework:spring-expression:jar:7.0.9:compile
org.springframework:spring-web:jar:7.0.9:compile
org.springframework:spring-webmvc:jar:7.0.9:compile
org.yaml:snakeyaml:jar:2.6:compile
pe.edu.pucp.scattergather:domain:jar:1.0.0-SNAPSHOT:compile
pe.edu.pucp.scattergather:proto-grpc:jar:1.0.0-SNAPSHOT:compile
tools.jackson.core:jackson-core:jar:3.1.5:compile
tools.jackson.core:jackson-databind:jar:3.1.5:compile
```

`proto-grpc`:

```
com.google.api.grpc:proto-google-common-protos:jar:2.64.1:compile
com.google.code.findbugs:jsr305:jar:3.0.2:compile
com.google.errorprone:error_prone_annotations:jar:2.50.0:compile
com.google.guava:failureaccess:jar:1.0.3:compile
com.google.guava:guava:jar:33.6.0-android:compile
com.google.guava:listenablefuture:jar:9999.0-empty-to-avoid-conflict-with-guava:compile
com.google.j2objc:j2objc-annotations:jar:3.1:compile
com.google.protobuf:protobuf-java:jar:4.35.1:compile
io.grpc:grpc-api:jar:1.83.1:compile
io.grpc:grpc-protobuf-lite:jar:1.83.1:runtime
io.grpc:grpc-protobuf:jar:1.83.1:compile
io.grpc:grpc-stub:jar:1.83.1:compile
org.codehaus.mojo:animal-sniffer-annotations:jar:1.27:compile
org.jspecify:jspecify:jar:1.0.1:compile
pe.edu.pucp.scattergather:domain:jar:1.0.0-SNAPSHOT:compile
```
