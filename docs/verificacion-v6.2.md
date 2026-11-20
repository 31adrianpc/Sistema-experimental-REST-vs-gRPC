# Verificación de la actividad V6.2 — autorrevisión del análisis estadístico y coherencia de resultados

Medio de verificación de la actividad V6.2, del 20 nov 2026. Contrasta con el repositorio las cifras
de los resultados de R6 que el documento de tesis redacta en la tarea 6.3.4: once afirmaciones del
capítulo 6 y todas las cifras de los anexos K («Reporte de ejecución de la campaña experimental») y
L («Resultados del análisis estadístico»). El documento de tesis vive fuera del repositorio; las
afirmaciones del capítulo 6 se contrastan con el texto que citó el autor, y los anexos, con sus
borradores.

Sostiene tres afirmaciones:

1. Las once afirmaciones del capítulo 6, en su texto final, coinciden con `results/r6/` y
   `dataset/r6-dataset.csv`.
2. Las cifras de los anexos K y L, en su texto final, coinciden con el repositorio.
3. Las cifras erróneas de `verificacion-6.3.md` que encontró el contraste están corregidas.

---

## 1. Condiciones

| | |
|---|---|
| Revisión | `212364b`, con el árbol limpio al empezar; `35ad876` y `f7fe0e3`, posteriores, solo corrigen `verificacion-6.3.md` (sección 4). `results/r6/` no cambia desde `f02110d` |
| Resultados | `results/r6/`: `sha256sum -c manifiesto.sha256` coincide en los 64 archivos; SHA-256 del manifiesto `1ec84429f40e9870adcd6c483396dd30d0d0163de7ec810447a7386a6e84df37` |
| Dataset | `dataset/r6-dataset.csv`, SHA-256 `7143103b3a7f7d13c2e204198fa309ad2308d9b09082fb30eaef44cfecb55c5c` |
| Entorno | R 4.6.1 y MASS 7.3-66 |
| Método | Cada cifra se recalcula desde el valor completo del CSV y se redondea con `round` de R al número de decimales del texto. Las razones son REST/gRPC; el coeficiente de variación (CV) de una combinación es `de`/`media` de H.6.4 |

El contraste se hizo primero con guiones de R de un solo uso, y se repitió con los guiones de
`docs/verificacion-v6.2/`, con los mismos resultados. Son de solo lectura, solo usan R base,
comprueban antes la SHA-256 del dataset y la de cada archivo de `results/r6/` frente a su
manifiesto, y terminan con código 1 si alguna comprobación falla:

| Guion | Contrasta |
|---|---|
| `chapter_claims.R` | Las once afirmaciones del capítulo 6 (sección 2), con sus cifras transcritas en el guion |
| `annex_l.R <anexo-l.md>` | Las Tablas L.1 a L.26, regeneradas fila a fila, y las frases del anexo L que llevan cifras |
| `annex_k.R <anexo-k.md>` | Las Tablas K.3, K.6, K.7, K.9, K.11, K.12 y K.14, las frases del anexo K que llevan cifras y sus cifras de control, frente al documento del repositorio que las registra |
| `common.R` | Las funciones comunes: comprobación de las entradas, redondeo y formato |

Desde la raíz del repositorio:

```
Rscript docs/verificacion-v6.2/chapter_claims.R
Rscript docs/verificacion-v6.2/annex_l.R <ruta del borrador del anexo L>
Rscript docs/verificacion-v6.2/annex_k.R <ruta del borrador del anexo K>
```

Sobre los borradores finales, los tres terminan con código 0: 36, 79 y 90 comprobaciones
cumplidas. Los borradores de los anexos están fuera del repositorio. Un control negativo, sobre
copias de los dos borradores con siete alteraciones deliberadas —una celda de la Tabla L.9, una F
de la Tabla L.20, una frase de L.1, una distancia de la Tabla K.6, un recuento del texto de K.5,
una duración de la Tabla K.3 y una SHA-256 de la Tabla K.14—, hizo fallar las siete comprobaciones
correspondientes.

## 2. Afirmaciones del capítulo 6

El primer contraste encontró tres afirmaciones incorrectas, b), g) y j). El autor las corrigió en
el capítulo, y reformuló la h); el segundo contraste, sobre el texto nuevo, las da por correctas.

| | Afirmación (texto final) | Valor comprobado | Fuente en `results/r6/` |
|---|---|---|---|
| a | Diferencias significativas en 52 de 54 pares; las dos no significativas, memoria con N = 10, pequeño y mediano; en los 52, favorable a gRPC | 52 de 54, las 52 favorables a gRPC; no significativas: memoria, N = 10, pequeño (1,0001) y mediano (1,0016) | `inferencia/diferencias_por_escenario.csv`, `significativa` y `favorable` |
| b | Memoria: REST usa entre un 0,5 % y un 4 % más que gRPC en los escenarios significativos | 0,49 % (N = 10, grande: 1,0049) a 3,99 % (N = 50, grande: 1,0399) | ídem, `razon` − 1 |
| c | Demanda de CPU: razón entre 1,49 y 3,17 | 1,491 (N = 10, grande) a 3,174 (N = 50, pequeño) | ídem, `razon` |
| d | Mediana, pequeño: 1,74 (N = 1) → 3,29 (N = 50); fan-out: 2,16 → 5,78; con N = 50, la mediana baja de 3,29 (pequeño) a 1,58 (grande); p99 con N = 50 pequeño: 1,19 | 1,737; 3,288; 2,160; 5,782; 1,584; 1,189 | ídem, `razon` |
| e | Con pequeño y mediano, la razón de la mediana, el throughput, la CPU y el fan-out se aleja de 1 al crecer N; con el grande, la CPU y el fan-out no son monótonos; con cada N, las cuatro están más cerca de 1 con el grande | \|log razón\| crece con N en las 8 series de pequeño y mediano y en la mediana y el throughput con el grande; CPU con el grande: 1,923; 1,491; 1,564; fan-out: 1,790; 1,647; 1,714; el grande es el más cercano a 1 en las 12 parejas de variable y N | ídem, `razon` |
| f | El protocolo explica entre el 1,9 % y el 23,5 % de la variación, el máximo en la CPU; todos los efectos significativos al 5 % salvo ABC en la memoria; AB y AC significativos en las seis variables | A: 1,87 % (p99) a 23,48 % (CPU); único no significativo: ABC de la memoria, p = 0,083; AB y AC, significativos en las 6 | `inferencia/anova.csv`, `porcentaje` y `significativo` |
| g | CV de las réplicas en gRPC con payload grande y N = 10 o 50: hasta el 28 % en el tiempo del fan-out, frente a un máximo del 1,3 % en la misma variable en la versión REST | gRPC, fan-out, N = 50, grande: 27,59 %; REST, fan-out: máximo 1,31 % | `descriptivo/respuesta_por_combinacion.csv`, `de`/`media` |
| h | Sensibilidad: el fan-out con N = 50 grande pasa de 1,71 a 2,00; el mayor cambio de un porcentaje es de 3,1 puntos; solo cambia la significancia de ABC en la memoria | 1,714 → 2,003; 3,123 puntos (concurrencia, mediana de R); única significancia que cambia: ABC de la memoria, p de 0,083 a 0,013 | `sensibilidad/diferencias_por_escenario.csv`, `sensibilidad/comparacion_anova.csv` |
| i | Escala: CV de alrededor del 1 %; medias que varían de uno a dos órdenes de magnitud; memoria, un 7 %; Box-Cox: ningún valor simple en el IC en cuatro variables | mediana del CV por variable: 0,58 % a 1,35 %; máximo/mínimo de las medias: 13,0 (CPU) a 249 (fan-out), de 1,1 a 2,4 órdenes; memoria: 7,3 %; sin valor simple de {−1; −0,5; 0; 0,5; 1; 2} en el IC: mediana, p99, CPU y fan-out | `descriptivo/respuesta_por_combinacion.csv`, `escala/boxcox.csv` |
| j | El mayor crecimiento de la memoria del sistema, en gRPC con N = 1 y payload pequeño, es del 1,44 % por minuto (mediana de las réplicas) | `pct_mediana` = 1,444, la mayor de los 18 escenarios | `memoria/pendientes.csv`, componente `sistema` |
| k | 35 corridas marcadas; 59 campos; 22,5 GiB de datos crudos; sesiones de unas 4 h frente a 3,75 h estimadas | 35 corridas con `cribado_marcada` = `si`; 59 columnas; 22,5 GiB y duraciones de 4 h 02 min 43 s, 4 h 03 min 02 s y 4 h 02 min 15 s frente a 3,75 h, de `plan-r6.md`, porque no están en `results/r6/` ni en el dataset | `dataset/r6-dataset.csv`; `plan-r6.md` |

**El primer contraste.** Las tres afirmaciones incorrectas decían:
- b) «entre un 0,7 % y un 4 %». El 0,7 % es la razón de N = 1 y payload pequeño (1,0066); la
  menor de los escenarios significativos es la de N = 10 y payload grande, 1,0049, con IC
  [1,0001; 1,0097].
- g) «en REST, el CV es menor del 1,5 % en todas las variables salvo el p99». El CV de la demanda
  de CPU de REST llega al 1,54 %.
- j) «1,45 %/min». La cifra de `results/r6/` es 1,444: la mediana de los porcentajes por minuto de
  cada corrida. El 1,45 es la mediana de las pendientes entre la mediana de la memoria (1,4496),
  el cálculo de V6.1 (`plan-r6.md`), que no escribe el análisis.

La h) decía «ningún porcentaje cambia más de 3,1 puntos»; con 3,123 puntos, solo es cierto al
redondear, y se reformuló.

**Lo que no se verifica.** El criterio de «2,5 % en 60 s» de H.5.2, con el que el capítulo compara
la deriva, no está en el repositorio. A título informativo: la deriva por corrida del sistema llega
al 1,53 % por minuto, y la de un servicio, en un escenario estacionario, al 2,05 % por minuto de
mediana y al 2,25 % por corrida (inventory, gRPC, N = 1, pequeño), todas por debajo del 2,5 %.

## 3. Anexos K y L

**Anexo L.** Las 26 tablas de datos, L.1 a L.26, se regeneraron fila a fila desde `results/r6/`,
con el redondeo de cada tabla, y coinciden: 0 filas distintas. Las cifras del texto coinciden
también: el ν usado, de 8 a 17, y el ν = 16,996 del throughput con N = 1 y payload mediano; los
máximos del CV; los dos efectos principales no significativos; la diferencia relativa máxima de
1,1·10⁻¹⁴ frente a `lm`; y los cambios de la sensibilidad. Las cifras de L.7 coinciden con
`results/r6/procedencia.csv`, con el manifiesto y con `verificacion-6.3.md`.

**Anexo K.**
- Las 70 marcas de la Tabla K.6 se recalcularon desde el dataset, con la mediana de cada escenario
  ± 3 MAD escaladas (`mad` de R, constante 1,4826): las mismas 35 corridas, con la misma variable,
  el mismo lado y la misma distancia redondeada a dos decimales. También el recuento por variable
  (16, 15, 15, 11, 10 y 3), los lados (42 por encima y 28 por debajo), los 14 escenarios con alguna
  marca y las 2,6 marcas esperadas con datos normales.
- Los grupos de columnas de la Tabla K.9 suman las 59 del dataset, en su orden; ninguna celda vacía
  ni NA.
- La Tabla K.11 coincide con `memoria/pendientes.csv`, y las cifras de deriva del texto, con el
  mismo archivo.
- Las cifras de control coinciden con `plan-r6.md` y con `verificacion-6.1.1.md`,
  `verificacion-6.2.1.md`, `verificacion-6.2.2.md` y `verificacion-6.2.3.md`; las duraciones de la
  Tabla K.3, con las horas de `plan-r6.md`. Las revisiones de la Tabla K.12 existen con ese
  contenido, y las SHA-256 de la Tabla K.14 coinciden con las de los archivos versionados o con las
  registradas en esas verificaciones.

**Correcciones de los borradores**, hechas en el documento de tesis:
- L.1: «a más de 0,07 a 0,14 del máximo» pasa a «0,07 a 0,16». La frase cubre las cinco variables
  salvo la memoria, y los semianchos del intervalo de λ van de 0,073 (fan-out) a 0,156
  (throughput). Los «±0,07 a ±0,14» del cambio de regla, en cuatro variables, eran correctos.
- L.2: el CV de REST «no pasa del 1,5 %» pasa a «no llega al 1,6 %» (máximo 1,54 %, la demanda de
  CPU).
- L.6: «cambia como mucho 3,1 puntos» pasa a «el mayor cambio del porcentaje de un efecto es de
  3,1 puntos» (3,123), y «de 2,5 puntos o menos», a «no llega a 2,6 puntos» (2,503, fan-out).
- K.7: la deriva de gRPC con N = 1 y payload pequeño se repartía entre los tres workers con «unos
  9,1 MiB/min cada uno (2,0 % por minuto)»; por worker son 9,19, 9,11 y 9,05 MiB/min y 2,031 %,
  2,053 % y 2,044 % por minuto, y el de inventory redondea a 2,1 %. Solo la media de los tres da 9,1
  y 2,0. Pasa a «de 9,05 a 9,19 MiB/min cada uno (de un 2,03 % a un 2,05 % por minuto)». La
  encontró `annex_k.R`; el primer contraste la había comprobado contra la media;
- K.11: los mínimos de gRPC con N = 50 y payload grande, −0,00175 MiB/min y −8,97·10⁻⁵ % por
  minuto, se dan con más decimales que el resto de la columna para conservar el signo, y una nota
  bajo la tabla lo dice.

## 4. Correcciones de `verificacion-6.3.md`

El contraste encontró tres cifras erróneas en `verificacion-6.3.md`, corregidas en dos commits:
- `35ad876`, §3.2: el mismo rango de L.1, «0,07–0,14», pasa a «0,07–0,16»;
- `35ad876`, §6: la F de la interacción AC de la memoria es 9,8048 en `inferencia/anova.csv`, y
  pasa de 9,81 a 9,80;
- `f7fe0e3`, §8: la misma deriva por worker de K.7, «unos 9,1 MiB/min cada uno (2,0 % por
  minuto)», pasa a «de 9,05 a 9,19 MiB/min cada uno (de un 2,03 % a un 2,05 % por minuto)».

Con los dos commits anteriores con el identificador 6.3.3, `503493e` y `212364b`, son cuatro los
commits de corrección de cifras de esa verificación (`plan-r6.md`).

## 5. Resultado

Las once afirmaciones del capítulo 6 y las cifras de los anexos K y L, en su texto final, coinciden
con `results/r6/`, `dataset/r6-dataset.csv` y los documentos de verificación del repositorio,
salvo el criterio de H.5.2, que el repositorio no contiene.
