# Plan de trabajo — Resultado 2 (implementación del sistema experimental)

Este archivo existe para que los mensajes de commit puedan referenciar identificadores de
tarea y para dar contexto sobre el orden de construcción. No es el cronograma completo del
proyecto; solo cubre R2.

## Enfoque

Desarrollo iterativo e incremental. **La versión REST se construye y se verifica
funcionalmente antes de iniciar la versión gRPC**, de modo que al desarrollar la segunda
versión solo se modifique la capa de comunicación y no la lógica de negocio.

## Paquetes de trabajo

| ID | Paquete | Horas | Ventana |
|---|---|---|---|
| WP 2.1 | Implementar versión REST | 14 | 24 – 30 ago 2026 |
| WP 2.2 | Verificar funcionalidad REST | 8 | 31 ago – 6 sep 2026 |
| WP 2.3 | Implementar versión gRPC | 9 | 7 – 13 sep 2026 |
| WP 2.4 | Verificar funcionalidad gRPC | 5.5 | 14 – 20 sep 2026 |

La selección de la librería de integración gRPC se completó previamente y está documentada
en el Anexo D (con la salvedad registrada en `decisiones-pendientes.md`).

## Desglose de WP 2.1 (en curso)

| ID | Tarea | Horas |
|---|---|---|
| 2.1.1 | Configurar el proyecto Maven multimódulo y la estructura de módulos | 2 |
| 2.1.2 | Implementar la lógica scatter-gather en el orquestador REST | 7 |
| 2.1.3 | Implementar los tres servicios worker REST | 3 |
| 2.1.4 | Configurar Docker Compose para la versión REST | 2 |

## Criterios de cierre

- **WP 2.1:** los cuatro servicios levantan con `docker compose up` y el orquestador
  responde correctamente a una solicitud manual.
- **WP 2.2:** pruebas funcionales con **tasa de error 0 %**. En esta etapa cualquier error
  es un defecto de implementación, no una condición de carga; el umbral de tolerancia
  distinto (< 1 %) aplica únicamente a las corridas de carga de R6.

## Convención de commits

Commits pequeños y frecuentes. El commit que cierra una tarea lleva su identificador al
inicio del mensaje:

```
2.1.1 Configura el proyecto Maven multimódulo y el módulo domain
```
