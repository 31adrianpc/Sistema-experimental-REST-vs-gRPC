# Proceso de construcción y verificación

Regla de proceso del sistema experimental. Vale por igual para las dos versiones.

---

## La regla

> **Las imágenes se construyen con las pruebas omitidas. La suite completa se ejecuta
> después, contra el sistema ya desplegado. Una construcción solo se considera apta cuando
> esa suite pasó.**

Que una imagen se construya no dice nada sobre si el sistema funciona. Lo único que autoriza
a usar una construcción —para una corrida de carga, para una demostración o para dar por
cerrado un paquete de trabajo— es que la suite completa haya pasado contra los contenedores
en marcha.

---

## Requisitos

Comprobados en la actividad V2.1, construyendo y verificando las dos versiones desde un clon
limpio del repositorio:

- **Docker** con **Compose v2** y **BuildKit**, que los `Dockerfile` necesitan para la caché de
  Maven (`RUN --mount=type=cache`). Las versiones recientes de Docker lo traen activado.
- **JDK 21** en el host, para ejecutar la suite.
- **Maven: no hace falta instalarlo.** El repositorio incluye Maven Wrapper, `./mvnw`, fijado a
  Maven 3.9.16, la misma versión de las imágenes de construcción, con la suma SHA-256 de la
  distribución declarada en `.mvn/wrapper/maven-wrapper.properties`. La primera ejecución lo
  descarga y lo verifica. Con un Maven propio, la versión gRPC exige 3.9.6 o posterior
  (entrada 29 de `decisiones-pendientes.md`).
- Los puertos **8080 a 8083** del host libres.
- Acceso a **Maven Central** y a **Docker Hub**, para las dependencias y las imágenes base.

---

## Los tres pasos

Los comandos se muestran para la versión REST. Para la gRPC basta con cambiar el archivo por
`deploy/docker-compose.grpc.yml`.

### 1. Construir las imágenes, sin pruebas

```
docker compose -f deploy/docker-compose.rest.yml build
```

La etapa Maven de cada `Dockerfile` ejecuta `mvn package -DskipTests`. Es deliberado: las
pruebas de extremo a extremo necesitan el sistema desplegado, que durante la construcción de
la imagen todavía no existe. Intentar ejecutarlas ahí sería imposible, y ejecutar solo las
unitarias dentro de cada imagen las repetiría cuatro veces sin añadir información.

### 2. Desplegar

```
docker compose -f deploy/docker-compose.rest.yml up -d
```

**Solo un despliegue puede estar levantado a la vez.** Los dos archivos de Compose publican los
puertos 8080 a 8083 del host. Antes de desplegar una versión hay que bajar la otra; en este
ejemplo, la gRPC:

```
docker compose -f deploy/docker-compose.grpc.yml down
```

Si se olvida, el `up -d` falla al publicar el primer puerto ocupado y no arranca ningún
contenedor: no hay forma de verificar por error una versión creyendo que se verifica la otra.

### 3. Ejecutar la suite completa

```
./mvnw -B -Pe2e verify
```

Abarca las pruebas unitarias del módulo `domain` y las de extremo a extremo contra el
despliegue. **Este es el paso que decide si la construcción es apta.**

---

## Por qué el módulo `e2e` va en un perfil

El reactor por defecto contiene solo `domain`. Los módulos de cada versión se activan con su
perfil, `-Prest` o `-Pgrpc`, y cada `Dockerfile` activa el de su versión (entrada 28 de
`decisiones-pendientes.md`). `e2e` tampoco forma parte del reactor por defecto; se activa con
`-Pe2e`. Dos motivos:

- Los `Dockerfile` copian al contenedor de construcción solo `pom.xml`, `domain`,
  `orchestrator-metrics` y el árbol de su versión. Un módulo más en la lista por defecto haría
  fallar la construcción de las imágenes.
- Es la forma estructural de esta misma regla. Un `./mvnw clean install` con el perfil de una
  versión compila y prueba esa versión sin tocar Docker; la verificación contra el
  despliegue es un paso aparte, que se pide de forma explícita. Para la versión gRPC esto
  requiere Maven 3.9.6 o posterior, que el wrapper garantiza.

`e2e` solo depende de `domain`, de modo que `-Pe2e` no necesita activar el perfil de ninguna
versión: la suite es la misma para las dos.

Las pruebas de `e2e` se llaman `*IT` y las ejecuta failsafe en la fase `verify`. Surefire no
las recoge, de modo que un `mvn test` nunca intenta golpear un sistema que puede no estar
levantado.

---

## Qué pasa si el sistema no está desplegado

Las pruebas **no lo levantan**. Fallan indicando cómo arrancarlo.

Es deliberado: el sistema que se verifica debe ser exactamente el que después se somete a
carga, levantado con el mismo archivo de Compose. Una librería que gestionara el ciclo de
vida de los contenedores por su cuenta —Testcontainers o equivalente— levantaría un
despliegue propio, con su configuración y sus tiempos, y la verificación dejaría de
referirse al sistema medido. Por eso no se usa ninguna.

Tampoco basta con que algo responda en el puerto 8080. Antes de ejecutar ninguna prueba, la
suite comprueba que el orquestador en marcha pertenece al despliegue del archivo de Compose con
el que se invocó, y si no, falla diciendo qué despliegue encontró y cuál esperaba. Los dos
despliegues publican el mismo puerto, de modo que sin esta comprobación la suite podría
verificar la versión equivocada sin advertirlo.

---

## Verificación de la versión gRPC

La suite de `e2e` es neutral respecto al protocolo. La interfaz externa del sistema es
HTTP/REST en las dos versiones, conforme a la sección D.3.4 del Anexo D, de modo que las
mismas pruebas verifican la versión gRPC apuntándolas a su despliegue:

```
./mvnw -B -Pe2e verify -De2e.compose=../deploy/docker-compose.grpc.yml
```

Los nombres de servicio son los del Anexo D y coinciden en ambos archivos de Compose, de modo
que los casos que detienen o congelan un worker funcionan sin cambios. El orquestador escucha en
el mismo puerto, de modo que tampoco hace falta cambiar la URL base.

Antes, el despliegue REST tiene que estar bajado y el gRPC levantado:

```
docker compose -f deploy/docker-compose.rest.yml down
```

```
docker compose -f deploy/docker-compose.grpc.yml up -d --build
```

El caso que detiene un worker no recorre el mismo camino en las dos versiones: en la corrida
sobre `1061a27`, la solicitud falló en unos 30 ms en gRPC y esperó el timeout de 10 s en REST, y
la prueba completa duró 2,8 s y 12,5 s. Las dos terminan en el 502 que la prueba exige, y la
espera de disponibilidad de la suite cubre la recuperación en ambas. El detalle está en la
entrada 30 de `decisiones-pendientes.md`, escenario C.

**El conjunto de respuestas de referencia no se regenera nunca desde la versión gRPC.** Se
generó desde la versión REST, que se construye y verifica primero según el orden de trabajo
de R2, y la versión gRPC tiene que reproducirlo campo por campo. Reproducirlo es la evidencia
de equivalencia funcional exigida antes de comparar rendimiento: si las dos versiones
difirieran en los datos, comparar sus tiempos no significaría nada.

La regeneración, que solo debe ocurrir si cambia deliberadamente la lógica de generación,
requiere pedirla de forma explícita:

```
./mvnw -B -Pe2e verify -De2e.regenerate=true
```

---

## Efectos colaterales de la suite

Tres pruebas degradan el despliegue a propósito. Los casos 3 y 4 degradan el mismo worker,
`catalog-service`: el primero lo detiene y el segundo lo congela con `docker pause`. La
prueba de paralelismo congela los tres workers a la vez. Las tres restauran el despliegue al
terminar, incluso si fallan a mitad.

Si una ejecución se interrumpe de forma abrupta, puede quedar algún contenedor detenido o
congelado. Se restaura con los comandos siguientes, cambiando el archivo por
`deploy/docker-compose.grpc.yml` si la suite corría contra la versión gRPC:

```
docker compose -f deploy/docker-compose.rest.yml unpause catalog-service inventory-service pricing-service
```

```
docker compose -f deploy/docker-compose.rest.yml start catalog-service inventory-service pricing-service
```

Por este motivo la suite **no debe ejecutarse contra un despliegue que esté sirviendo una
corrida de carga**.
