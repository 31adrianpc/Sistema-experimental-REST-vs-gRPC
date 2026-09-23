# Plan de trabajo — Resultado 2 (implementación del sistema experimental)

Este archivo existe para que los mensajes de commit puedan referenciar identificadores de
tarea y para dar contexto sobre el orden de construcción. No es el cronograma completo del
proyecto; solo cubre R2.

## Enfoque

Desarrollo iterativo e incremental. **La versión REST se construye y se verifica
funcionalmente antes de iniciar la versión gRPC**, de modo que al desarrollar la segunda
versión solo se modifique la capa de comunicación y no la lógica de negocio.

## Paquetes de trabajo

| ID | Paquete | Horas | Ventana | Estado |
|---|---|---|---|---|
| WP 2.1 | Implementar versión REST | 14 | 24 – 30 ago 2026 | Cerrado |
| WP 2.2 | Verificar funcionalidad REST | 8 | 31 ago – 6 sep 2026 | Cerrado |
| WP 2.3 | Implementar versión gRPC | 9 | 7 – 13 sep 2026 | En curso |
| WP 2.4 | Verificar funcionalidad gRPC | 5.5 | 14 – 20 sep 2026 | Pendiente |

Los desgloses de WP 2.2, WP 2.3 y WP 2.4 y la actividad V2.1 reproducen literalmente los
identificadores y los nombres de tarea del Anexo A del documento de tesis, que es la fuente
autorizada. No llevan columna de horas: el reparto por tarea no consta en ninguna fuente del
repositorio, que solo registra el total de cada paquete.

## Desglose de WP 2.1 (cerrado)

| ID | Tarea | Horas | Estado |
|---|---|---|---|
| 2.1.1 | Configurar el proyecto Maven multimódulo y la estructura de módulos | 2 | Cerrada |
| 2.1.2 | Implementar la lógica scatter-gather en el orquestador REST | 7 | Cerrada |
| 2.1.3 | Implementar los tres servicios worker REST | 3 | Cerrada |
| 2.1.4 | Configurar Docker Compose para la versión REST | 2 | Cerrada |

## Desglose de WP 2.2 (cerrado)

| ID | Tarea | Estado |
|---|---|---|
| 2.2.1 | Revisar uso de JUnit y Mockito (documentación y ejemplos) | Cerrada |
| 2.2.2 | Diseñar e implementar casos de prueba funcionales (REST) | Cerrada |
| 2.2.3 | Ejecutar pruebas y corregir errores detectados (REST) | — |

## Desglose de WP 2.3 (en curso)

| ID | Tarea | Estado |
|---|---|---|
| 2.3.1 | Revisar librerías de integración Spring Boot + gRPC y seleccionar la más adecuada | Cerrada, sin commit propio |
| 2.3.2 | Definir archivo .proto y configurar generación de código | Pendiente |
| 2.3.3 | Adaptar orquestador a gRPC reutilizando lógica de negocio | Pendiente |
| 2.3.4 | Adaptar servicios worker a gRPC | Pendiente |
| 2.3.5 | Configurar Docker Compose para versión gRPC | Pendiente |

**La tarea 2.3.1 está cerrada sin commit propio; no es una tarea omitida.** La selección de
la librería de integración se resolvió en la entrada 1 de `decisiones-pendientes.md`, que
documenta la opción por el soporte oficial de gRPC de Spring Boot en lugar de la librería de
terceros prevista originalmente. El cambio está reflejado en la sección D.6.2 del Anexo D.
De esta tarea queda pendiente solo la confirmación empírica al compilar, que se hará en la
tarea 2.3.2.

## Desglose de WP 2.4 (pendiente)

| ID | Tarea | Estado |
|---|---|---|
| 2.4.1 | Ejecutar pruebas funcionales sobre versión gRPC | Pendiente |
| 2.4.2 | Verificar equivalencia funcional entre versiones REST y gRPC | Pendiente |
| 2.4.3 | Corregir errores detectados en versión gRPC | Pendiente |

## Actividad de verificación del curso

V2.1 es una actividad de verificación del curso y no pertenece a ningún paquete de trabajo.

| ID | Actividad | Estado |
|---|---|---|
| V2.1 | Revisar reporte de pruebas funcionales y verificar que el repositorio es reproducible y refleja la versión final | Pendiente |

## Criterios de cierre

- **WP 2.1:** los cuatro servicios levantan con `docker compose up` y el orquestador
  responde correctamente a una solicitud manual.
- **WP 2.2:** pruebas funcionales con **tasa de error 0 %**. En esta etapa cualquier error
  es un defecto de implementación, no una condición de carga; el umbral de tolerancia
  distinto (< 1 %) aplica únicamente a las corridas de carga de R6.
- **WP 2.3:** los cuatro servicios gRPC levantan con `docker compose up` y el orquestador
  responde correctamente a una solicitud manual.
- **WP 2.4:** la suite completa pasa contra el despliegue gRPC, con **tasa de error 0 %**, y
  el sistema reproduce campo por campo el conjunto de referencia generado en WP 2.2.

## Convención de commits

Commits pequeños y frecuentes. El commit que cierra una tarea lleva su identificador al
inicio del mensaje:

```
2.1.1 Configura el proyecto Maven multimódulo y el módulo domain
```
