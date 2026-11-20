# Verificación de las tareas 6.3.1 a 6.3.3 — análisis estadístico de la campaña

Medio de verificación de las tareas 6.3.1, 6.3.2 y 6.3.3 sobre el dataset final de la campaña de
R6, `dataset/r6-dataset.csv` (SHA-256 `7143103b3a7f7d13c2e204198fa309ad2308d9b09082fb30eaef44cfecb55c5c`,
162 corridas y 59 columnas), con el método del anexo H, H.6, y las decisiones registradas en
`plan-r6.md` («WP 6.3 se inicia el 19 nov 2026»).

Sostiene cuatro afirmaciones:

1. Los guiones de `analysis/` aplican el método, y sus 170 pruebas con datos sintéticos pasan sobre
   la revisión con que se ejecutó el análisis.
2. La escala de las seis variables de respuesta es el logaritmo, elegida con la regla del paso 1
   de H.6.7; Box-Cox se informa como contraste.
3. Los resultados de `results/r6/` —descriptivo, escala, pruebas visuales, H.6.5, H.6.6,
   sensibilidad y pendientes de la memoria— son los que escribe `analysis/run_all.R` sobre el
   dataset de la campaña.
4. Se reproducen byte a byte en una segunda ejecución.

Las cifras de este documento salen de `results/r6/`, redondeadas a partir del valor completo de
los CSV con `round` de R. Las razones son REST/gRPC; las diferencias, REST − gRPC.

---

## 1. Condiciones

| | |
|---|---|
| Revisión | `0396fa31387b468107d3e5c3e1083bc1bffc46a5` («6.3.2 Elige la escala por la relación entre dispersión y media»), con el árbol limpio al empezar (`results/r6/procedencia.csv`) |
| Programas | `analysis/run_all.R`, `methods.R`, `io.R` y `plots.R` |
| Entorno | R 4.6.1 (2026-06-24) y MASS 7.3-66, sin otros paquetes |
| Dataset | `dataset/r6-dataset.csv`, comprobado por SHA-256 antes de leerlo |
| Orden | `Rscript analysis/run_all.R`, desde la raíz, el 19 nov 2026; código 0 |
| Salida | `results/r6/`: 64 archivos y `manifiesto.sha256` (SHA-256 `1ec84429f40e9870adcd6c483396dd30d0d0163de7ec810447a7386a6e84df37`) |

Revisiones que intervienen:

| Commit | Contenido |
|---|---|
| `49e0f32` | 6.3.1 Añade los guiones del análisis estadístico, con la regla de escala inicial |
| `0396fa3` | 6.3.2 Elige la escala por la relación entre dispersión y media |

La primera ejecución, sobre `49e0f32`, se detuvo en la escala, como manda la regla inicial
(sección 3.1). Sus salidas, sin versionar, se borraron antes de ejecutar sobre `0396fa3`.

## 2. Pruebas de los guiones

`Rscript analysis/tests/run_tests.R` sobre `0396fa3`: **170 comprobaciones correctas, 0
fallidas**. Usan datos sintéticos de efectos conocidos y solo R base y MASS:

- intervalo de la media frente al cálculo a mano y a `t.test`;
- intervalo de observaciones no pareadas (H.6.5): ν de Jain calculada a mano (460/59), y ν, ν
  usado, t, diferencia, error estándar e intervalo frente a `unpaired_ci` de
  `measurement/analyze_series.py` (D-410) en 7 casos, con el ν entero exacto y el tope de 30;
  la tabla t[0,975] de R es la de Python;
- regla de escala del paso 1 (Tabla 15.9): los cinco candidatos y λ = 1 − b, el intervalo con 1,
  los extremos, la falta de candidato y el empate; datos con s ∝ media, s constante y
  s ∝ media², que dan logaritmo, sin transformar e inversa; b y su intervalo frente a `lm` y
  `confint`, con 16 grados de libertad;
- Box-Cox: el perfil y su intervalo frente a `MASS::boxcox`, en datos multiplicativos, aditivos e
  inversos;
- porcentaje de variación en un diseño con sumas de cuadrados conocidas;
- desviación típica de los efectos de Jain frente a los errores estándar de `lm` con contrastes de
  suma, en los 18 coeficientes y los 48 efectos;
- tipo III frente a la forma cuadrática de Wald, y los efectos del diseño desequilibrado frente a
  las medias de celda no ponderadas;
- exclusión por variable de las corridas marcadas;
- pendientes de la memoria;
- tablas con precisión completa y lectura del dataset con sus salvaguardas;
- ejecución completa sobre datasets sintéticos: los 64 archivos, el manifiesto, dos ejecuciones
  idénticas, la negativa a sobrescribir o a leer un dataset con otra SHA-256, y la detención con
  código 2 cuando la regla de escala no elige.

Las semillas del dataset sintético de extremo a extremo son 22 y 23. La 21 dejaba fuera del
intervalo de b el valor verdadero de una variable, lo que con un intervalo del 95 % ocurre en un
5 % de los casos; la cobertura del intervalo de b se comprobó por simulación (0,943 a 0,950 en
2 000 repeticiones de cuatro casos).

En el análisis, `run_all.R` compara las desviaciones típicas de Jain con los errores estándar de
`lm` en las seis variables (`inferencia/comprobacion_efectos_lm.csv`): diferencia relativa máxima
de 1,1·10⁻¹⁴, en los 18 coeficientes y en los 48 efectos.

## 3. Escala (tarea 6.3.2)

### 3.1. La regla inicial y su cambio

La regla inicial elegía λ con Box-Cox. Sobre `49e0f32` solo eligió escala para el throughput; en
la mediana y el percentil 99 de R, la demanda de CPU y el fan-out, ningún valor simple caía
dentro del intervalo de λ, y en la memoria el intervalo no quedaba acotado en [−10, 10]. El autor
cambió la regla después de ver λ y antes de ver las diferencias entre protocolos: la escala se
elige con el paso 1 de H.6.7, la relación entre la desviación estándar y la media, y Box-Cox se
informa (`plan-r6.md`).

### 3.2. Resultado

Paso 1: regresión de log(s) sobre log(media) en las 18 combinaciones, con t de 16 grados de
libertad (`escala/escala.csv`). Paso 2, como contraste: Box-Cox sobre el modelo factorial
completo, con la caída de la log-verosimilitud en λ = 0 (`escala/boxcox.csv`); el umbral del
intervalo es 1,92.

| Variable | b [IC 95 %] | Escala | λ de Box-Cox [IC 95 %] | Caída en λ = 0 | λ = 0 en el IC |
|---|---|---|---|---|---|
| Mediana de R | 1,224 [0,893; 1,555] | logaritmo | −0,600 [−0,677; −0,525] | 107,0 | no |
| Percentil 99 de R | 0,981 [0,673; 1,289] | logaritmo | −0,227 [−0,319; −0,134] | 11,2 | no |
| Throughput | 0,864 [0,312; 1,416] | logaritmo | 0,631 [0,475; 0,777] | 24,2 | no |
| Demanda de CPU | 1,378 [0,768; 1,989] | logaritmo | −0,698 [−0,836; −0,560] | 42,6 | no |
| Memoria media | 6,108 [−1,022; 13,237] | logaritmo | −5,860 [< −10; 0,194] | 1,8 | sí |
| Fan-out medio | 1,153 [0,793; 1,514] | logaritmo | −0,617 [−0,690; −0,544] | 118,5 | no |

Los seis intervalos de b incluyen 1. El de la memoria es muy ancho: sus medias solo varían un 7,3 %
entre combinaciones, de 1 901 a 2 040 MiB, y la relación entre desviación y media no se distingue.

**El intervalo estrecho de Box-Cox.** La log-verosimilitud perfilada suma la contribución de las
162 corridas, y la dispersión dentro de cada combinación es mínima frente a las diferencias entre
combinaciones: coeficientes de variación de alrededor del 1 % frente a medias que varían de unas 13
a unas 250 veces, según la variable. El perfil es por eso muy picudo, y cualquier λ a más de
0,07–0,16 del máximo cae más de 1,92 unidades. La memoria es la excepción: con un rango de medias
tan estrecho, el perfil es casi plano. Los perfiles de Box-Cox se recalcularon a mano, sin MASS,
con una rejilla de 0,001, con el mismo resultado.

Figuras, por variable, en `escala/`: la desviación estándar frente a la media, la misma relación
en ejes logarítmicos con su recta, y el perfil de Box-Cox.

### 3.3. Las cinco pruebas visuales

Sobre los residuos del modelo factorial completo en escala logarítmica, en `diagnostico/`. Se
describen sin decidir nada a partir de ellas.

**Mediana de R.**
1. Residuos frente a la estimada: REST se mantiene en ±0,02 en todo el rango. gRPC se abre en dos
   niveles: hacia 1,5 (N = 10, grande; de −0,07 a +0,17) y hacia 3,05 (N = 50, grande, con dos
   residuos en +0,235 y siete entre −0,06 y −0,08). El centro no cambia con la estimada.
2. Cuantil-cuantil: recto entre −1,5 y 1,5; colas pesadas en los dos extremos, unos 8 puntos abajo
   y 10 arriba, todos de gRPC.
3. Dispersión por combinación: las 9 de REST son estrechas. gRPC es ancha con N = 10 y grande, y
   con N = 50 y grande, en dos grupos; moderada con payload mediano (±0,04).
4. Frente a la posición: sin deriva. Los dos +0,235 están en las posiciones 71 y 143; hay
   residuos grandes de gRPC en los tres bloques.
5. Frente a la sesión: medianas en 0 en los tres bloques; la caja de gRPC del bloque 3 es algo
   más ancha.

**Percentil 99 de R.**
1. Dispersión grande en gRPC con N = 10 y grande (de −0,11 a +0,09) y con N = 50 y grande (de
   −0,14 a +0,06), y también en REST con N = 10 y pequeño (de −0,05 a +0,17).
2. Forma de S, con colas pesadas en las dos versiones; el punto más alto es de REST.
3. Esas tres combinaciones son las anchas; gRPC con N = 1 queda en ±0,05.
4. Sin deriva; el +0,17 de REST está en la posición 162.
5. Medianas en 0; el bloque 3 tiene las cajas más anchas y el extremo de REST.

**Throughput.**
1. REST en ±0,02. gRPC se abre en las estimadas de 7,65 a 7,75 (N = 10 y 50, grande; de −0,22 a
   +0,08) y moderadamente en las de 9,15 a 9,3 (payload mediano).
2. Cola izquierda pesada (−0,22 dos veces, −0,14) y derecha (+0,08), todas de gRPC.
3. gRPC con payload grande, N = 10 y 50, es la más ancha; REST es estrecha en todas.
4. Sin deriva; los dos −0,22 están en las posiciones 71 y 143, y hay un grupo de +0,08 de gRPC
   en las posiciones 28 a 37.
5. Medianas en 0; la caja de gRPC del bloque 3 es la más ancha.

**Demanda de CPU.**
1. REST en ±0,03. gRPC se abre hacia 1,0 (N = 10 y 50, grande; de −0,15 a +0,18) y algo hacia
   −0,65.
2. Colas pesadas en los dos extremos, de gRPC.
3. gRPC con N = 10 y grande (de −0,15 a +0,18) y con N = 50 y grande (de −0,09 a +0,14) son
   anchas; con payload mediano, moderadas.
4. Sin deriva; los extremos están en los tres bloques.
5. Medianas cerca de 0; la de REST en el bloque 3, ligeramente por debajo; la caja de gRPC del
   bloque 3, la más ancha.

**Memoria media.**
1. Residuos en ±0,013, sin embudo, con las estimadas en un rango estrecho (7,55 a 7,62).
2. Cuantil-cuantil casi recto, sin colas pesadas.
3. Dispersión parecida en las 18 combinaciones y en las dos versiones.
4. Sin deriva ni saltos entre bloques.
5. Cajas parecidas en las tres sesiones; la mediana de REST en el bloque 2, algo negativa.

**Fan-out medio.**
1. REST en ±0,02. gRPC tiene la mayor dispersión de todas las variables: hacia 1,1 (N = 10,
   grande; de −0,19 a +0,29) y hacia 2,85 (N = 50, grande, con dos en +0,41 y el resto entre
   −0,17 y +0,12).
2. Forma de S muy marcada, toda de gRPC.
3. gRPC con payload grande, N = 10 y 50, es extrema; con payload mediano, moderada; REST,
   estrecha.
4. Sin deriva; los dos +0,41 están en las posiciones 71 y 143.
5. Medianas en 0; el bloque 3 concentra más extremos.

**Lo común.** En las cinco variables de tiempo, throughput y CPU, la dispersión de los residuos es
desigual: gRPC con payload grande y N = 10 y 50 tiene residuos varias veces mayores que el resto,
y de ahí salen las colas del cuantil-cuantil. No se ve deriva con la posición ni con la sesión. La
memoria es homogénea.

## 4. Descriptivo (tarea 6.3.1)

`descriptivo/respuesta_por_combinacion.csv` (H.6.4: media, desviación estándar e intervalo con
t de 8 grados de libertad, 6 variables × 18 combinaciones) y
`descriptivo/complementarias_por_combinacion.csv` (media y desviación estándar de 27 variables:
percentiles 90 y 95, media de R, utilización y demanda de los siete contenedores, máximos de
memoria, ramas, N_ef y Z).

| Variable | Medias REST | Medias gRPC | CV de REST | CV de gRPC (máximo) |
|---|---|---|---|---|
| Mediana de R | 0,39–33,4 ms | 0,23–21,3 ms | ≤ 1,0 % | 14,5 % (N = 50, grande); 7,4 % (N = 10, grande) |
| Percentil 99 de R | 0,51–54,9 ms | 0,33–31,9 ms | ≤ 7,1 % | 6,6 % (N = 10, grande) |
| Throughput | 642–6 348 /s | 823–16 882 /s | ≤ 1,0 % | 11,6 % (N = 50, grande); 6,3 % (N = 10, grande) |
| Demanda de CPU | 1,01–4,27 ms/resp. | 0,33–2,74 ms/resp. | ≤ 1,5 % | 10,7 % (N = 10, grande); 9,2 % (N = 50, grande) |
| Memoria media | 1 919–2 040 MiB | 1 901–1 962 MiB | ≤ 0,7 % | 0,8 % |
| Fan-out medio | 0,25–28,9 ms | 0,12–17,4 ms | ≤ 1,3 % | 27,6 % (N = 50, grande); 15,3 % (N = 10, grande) |

## 5. Diferencias por escenario, H.6.5 (tarea 6.3.3)

`inferencia/diferencias_por_escenario.csv`. Observaciones no pareadas con el procedimiento de
Jain: diferencia de medias de los logaritmos y su error estándar, ν efectivo de Jain redondeado
hacia abajo (de 8 a 17 grados) y t de la tabla t[0,975]. El antilogaritmo de la estimación y de
los extremos es la razón de medias geométricas REST/gRPC. En throughput con N = 1 y payload
mediano, ν = 16,996 se usa como 16; `unpaired_ci` de `analyze_series.py` da el mismo ν y el mismo
intervalo con los mismos datos.

| N, payload | Mediana de R | Percentil 99 de R | Throughput | Demanda de CPU |
|---|---|---|---|---|
| 1, pequeño | 1,737 [1,726; 1,747] | 1,532 [1,511; 1,554] | 0,638 [0,635; 0,642] | 2,120 [2,091; 2,150] |
| 1, mediano | 1,663 [1,651; 1,676] | 1,467 [1,451; 1,484] | 0,652 [0,647; 0,656] | 2,046 [2,022; 2,069] |
| 1, grande | 1,299 [1,286; 1,312] | 1,231 [1,202; 1,262] | 0,780 [0,773; 0,788] | 1,923 [1,900; 1,947] |
| 10, pequeño | 2,750 [2,725; 2,775] | 2,037 [1,936; 2,145] | 0,419 [0,416; 0,423] | 2,558 [2,542; 2,574] |
| 10, mediano | 2,219 [2,184; 2,254] | 1,790 [1,749; 1,832] | 0,483 [0,476; 0,491] | 2,212 [2,168; 2,257] |
| 10, grande | 1,487 [1,408; 1,570] | 1,309 [1,243; 1,378] | 0,691 [0,657; 0,727] | 1,491 [1,374; 1,618] |
| 50, pequeño | 3,288 [3,275; 3,301] | 1,189 [1,182; 1,196] | 0,376 [0,375; 0,377] | 3,174 [3,162; 3,187] |
| 50, mediano | 2,513 [2,463; 2,564] | 1,474 [1,457; 1,491] | 0,428 [0,420; 0,437] | 2,583 [2,513; 2,655] |
| 50, grande | 1,584 [1,427; 1,757] | 1,723 [1,642; 1,809] | 0,630 [0,573; 0,694] | 1,564 [1,457; 1,678] |

| N, payload | Memoria media | Fan-out medio |
|---|---|---|
| 1, pequeño | 1,0066 [1,0002; 1,0131] | 2,160 [2,142; 2,178] |
| 1, mediano | 1,0130 [1,0085; 1,0174] | 2,158 [2,136; 2,180] |
| 1, grande | 1,0142 [1,0087; 1,0199] | 1,790 [1,769; 1,811] |
| 10, pequeño | 1,0001 [0,9943; 1,0059], no significativa | 3,939 [3,900; 3,979] |
| 10, mediano | 1,0016 [0,9966; 1,0065], no significativa | 2,891 [2,809; 2,975] |
| 10, grande | 1,0049 [1,0001; 1,0097] | 1,647 [1,471; 1,844] |
| 50, pequeño | 1,0227 [1,0170; 1,0283] | 5,782 [5,750; 5,814] |
| 50, mediano | 1,0252 [1,0186; 1,0318] | 3,175 [3,055; 3,299] |
| 50, grande | 1,0399 [1,0321; 1,0478] | 1,714 [1,414; 2,077] |

52 de los 54 pares de escenario y variable son significativos, y en los 52 la versión favorable,
según la clase de utilidad de H.2.2, es gRPC. Los dos no significativos son de la memoria, con
N = 10 y payload pequeño y mediano.

## 6. Análisis de varianza, H.6.6 (tarea 6.3.3)

`inferencia/anova.csv` y `inferencia/efectos.csv`. Modelo factorial completo en escala
logarítmica, con A la versión, B la concurrencia y C el payload; 144 grados de libertad del error.
Porcentaje de la variación total que explica cada efecto:

| Término | Mediana | Percentil 99 | Throughput | Demanda | Memoria | Fan-out |
|---|---|---|---|---|---|---|
| A | 5,74 | 1,87 | 10,55 | 23,48 | 15,17 | 8,74 |
| B | 66,52 | 82,82 | 32,59 | 0,02 | 56,39 | 68,84 |
| C | 26,36 | 14,92 | 54,30 | 72,31 | 3,72 | 19,57 |
| AB | 0,38 | 0,07 | 0,79 | 0,18 | 9,39 | 0,32 |
| AC | 0,65 | 0,03 | 0,88 | 1,46 | 1,24 | 0,95 |
| BC | 0,22 | 0,04 | 0,66 | 1,88 | 4,44 | 1,09 |
| ABC | 0,07 | 0,22 | 0,11 | 0,49 | 0,53 | 0,30 |
| Error | 0,06 | 0,04 | 0,13 | 0,18 | 9,12 | 0,17 |

Prueba F al 5 %: todos los efectos son significativos con p < 10⁻¹⁰, salvo tres:

| Variable | Término | F | p | Al 5 % |
|---|---|---|---|---|
| Memoria media | ABC | 2,105 | 0,083 | no significativo |
| Demanda de CPU | B | 8,26 | 4,0·10⁻⁴ | significativo |
| Memoria media | AC | 9,80 | 1,0·10⁻⁴ | significativo |

Efecto de la versión, nivel REST, en escala logarítmica, con su IC 95 % y t de 144 grados de
libertad (el de gRPC es el opuesto); exp(2α) es la razón REST/gRPC de las medias geométricas no
ponderadas de los 9 escenarios:

| Variable | α_REST [IC 95 %] | exp(2α) |
|---|---|---|
| Mediana de R | +0,3388 [+0,3330; +0,3446] | 1,97 |
| Percentil 99 de R | +0,2048 [+0,2002; +0,2095] | 1,51 |
| Throughput | −0,2988 [−0,3041; −0,2934] | 0,55 |
| Demanda de CPU | +0,3781 [+0,3725; +0,3836] | 2,13 |
| Memoria media | +0,0070 [+0,0061; +0,0079] | 1,014 |
| Fan-out medio | +0,4723 [+0,4614; +0,4832] | 2,57 |

Los 48 efectos de cada variable, con su desviación típica de Jain e intervalo, están en
`inferencia/efectos.csv`. De los efectos principales B y C, todos son significativos salvo la
concurrencia N = 1 en la demanda de CPU (+0,0022 [−0,0057; +0,0100]) y N = 10 en el fan-out
(+0,0077 [−0,0077; +0,0232]). Efectos significativos por término:

| Variable | A | B | C | AB | AC | BC | ABC |
|---|---|---|---|---|---|---|---|
| Mediana de R | 2/2 | 3/3 | 3/3 | 6/6 | 6/6 | 7/9 | 12/18 |
| Percentil 99 de R | 2/2 | 3/3 | 3/3 | 6/6 | 6/6 | 7/9 | 16/18 |
| Throughput | 2/2 | 3/3 | 3/3 | 6/6 | 6/6 | 9/9 | 12/18 |
| Demanda de CPU | 2/2 | 2/3 | 3/3 | 6/6 | 6/6 | 9/9 | 16/18 |
| Memoria media | 2/2 | 3/3 | 3/3 | 6/6 | 4/6 | 7/9 | 2/18 |
| Fan-out medio | 2/2 | 2/3 | 3/3 | 6/6 | 6/6 | 8/9 | 12/18 |

## 7. Sensibilidad, H.6.8

`sensibilidad/`. H.6.5 y H.6.6 sin las corridas marcadas, por variable, en la misma escala, con
sumas de cuadrados de tipo III. En el diseño desequilibrado el porcentaje de variación se calcula
con esas sumas, que no suman 100.

Corridas excluidas (`exclusiones.csv`): 15 en la mediana de R, 10 en el percentil 99, 16 en el
throughput, 11 en la demanda de CPU, 3 en la memoria y 15 en el fan-out.

**Diferencias por escenario** (`comparacion_diferencias.csv`): en los 54 pares no cambia ningún
signo, ninguna significancia ni ninguna versión favorable. Las razones que más cambian son las de
N = 50 y payload grande, la celda que pierde tres réplicas de gRPC:

| Variable | Razón con todas | Razón sin las marcadas | Cambio |
|---|---|---|---|
| Fan-out medio | 1,714 | 2,003 | +16,9 % |
| Mediana de R | 1,584 | 1,714 | +8,2 % |
| Throughput | 0,630 | 0,587 | −6,8 % |

El resto cambia un 2,2 % o menos.

**Análisis de varianza** (`comparacion_anova.csv`): el porcentaje de un efecto cambia como mucho
3,1 puntos (mediana de R, concurrencia: de 66,5 a 63,4); en las demás variables, 2,5 puntos o
menos. La única significancia que cambia es la interacción ABC de la memoria: de p = 0,083 a
p = 0,013, y del 0,53 % al 0,75 %; sin las 3 corridas marcadas, es significativa al 5 %.

## 8. Pendientes de la memoria

`memoria/pendientes.csv`: mediana, mínimo y máximo de las 9 réplicas, en MiB/min y en porcentaje
por minuto de la media de cada corrida, del sistema y de cada servicio. Sistema:

| Escenario | MiB/min | %/min |
|---|---|---|
| REST, 1, pequeño | 1,82 [0,70; 6,79] | 0,094 [0,037; 0,352] |
| REST, 1, mediano | 6,83 [0,44; 8,29] | 0,356 [0,023; 0,430] |
| REST, 1, grande | 0,44 [0,31; 1,65] | 0,023 [0,016; 0,086] |
| REST, 10, pequeño | 0,84 [0,68; 1,04] | 0,044 [0,036; 0,054] |
| REST, 10, mediano | 0,96 [0,85; 2,35] | 0,050 [0,044; 0,122] |
| REST, 10, grande | 0,87 [0,63; 1,20] | 0,045 [0,033; 0,062] |
| REST, 50, pequeño | 1,30 [0,83; 1,60] | 0,066 [0,041; 0,081] |
| REST, 50, mediano | 1,33 [0,06; 1,97] | 0,067 [0,003; 0,099] |
| REST, 50, grande: no estacionaria (H.5.2) | 17,29 [15,81; 18,00] | 0,844 [0,778; 0,878] |
| gRPC, 1, pequeño | 27,62 [26,08; 28,88] | 1,444 [1,369; 1,531] |
| gRPC, 1, mediano | 2,34 [1,40; 4,07] | 0,123 [0,073; 0,215] |
| gRPC, 1, grande | 0,90 [0,47; 7,01] | 0,048 [0,025; 0,369] |
| gRPC, 10, pequeño | 0,84 [0,79; 1,35] | 0,044 [0,041; 0,070] |
| gRPC, 10, mediano | 1,27 [0,95; 2,44] | 0,066 [0,050; 0,127] |
| gRPC, 10, grande | 0,92 [0,75; 3,08] | 0,048 [0,038; 0,160] |
| gRPC, 50, pequeño | 0,98 [0,37; 1,35] | 0,050 [0,019; 0,070] |
| gRPC, 50, mediano | 1,81 [1,59; 4,40] | 0,094 [0,082; 0,225] |
| gRPC, 50, grande | 3,85 [0,00; 5,21] | 0,193 [0,000; 0,268] |

Por servicio, en los tres escenarios de mayor deriva:
- REST, N = 50, grande: el orquestador, 16,1 MiB/min (2,6 % por minuto);
- gRPC, N = 1, pequeño: los tres workers por igual, de 9,05 a 9,19 MiB/min cada uno (de un 2,03 %
  a un 2,05 % por minuto); el orquestador, 0,27;
- REST, N = 1, mediano: pricing, 6,5 MiB/min (1,4 % por minuto).

En los demás escenarios, la mediana por servicio no pasa del 0,46 % por minuto, y la corrida más
alta llega al 1,17 %. REST con N = 50 y payload grande se informa como no estacionaria; la deriva
de los demás se declara como limitación y no cambia el análisis (`plan-r6.md`).

## 9. Reproducibilidad

- `sha256sum -c manifiesto.sha256`, desde `results/r6/`: los 64 archivos coinciden.
- Una segunda ejecución sobre la misma revisión y el mismo dataset, en un directorio aparte, da
  los mismos 63 archivos byte a byte, figuras incluidas. Solo difiere `procedencia.csv`, en
  `arbol_limpio_al_empezar`: `no`, porque `results/r6/` ya existía sin versionar.

## 10. Cómo volver a ejecutarlo

Desde la raíz del repositorio, con el árbol limpio en la revisión de la sección 1:

```
Rscript analysis/tests/run_tests.R
Rscript analysis/run_all.R --dataset=dataset/r6-dataset.csv \
    --sha256=7143103b3a7f7d13c2e204198fa309ad2308d9b09082fb30eaef44cfecb55c5c --salida=<directorio>
cd <directorio> && sha256sum -c <ruta del repositorio>/results/r6/manifiesto.sha256
```

El directorio de salida no debe existir o debe estar vacío. Todos los archivos deben coincidir,
salvo `procedencia.csv` si el árbol no está limpio.

## 11. Índice de las salidas

| Archivo de `results/r6/` | Contenido |
|---|---|
| `procedencia.csv` | Dataset, su SHA-256, la revisión, el árbol limpio y las versiones de R y MASS |
| `descriptivo/respuesta_por_combinacion.csv` | H.6.4 |
| `descriptivo/complementarias_por_combinacion.csv` | Las 27 descriptivas complementarias |
| `escala/escala.csv` | Paso 1 de H.6.7: b, su intervalo y la escala elegida |
| `escala/boxcox.csv` | Paso 2: Box-Cox, con la caída de la log-verosimilitud en el λ elegido |
| `escala/*.png` | Desviación frente a media, en ejes lineales y logarítmicos, y perfil de Box-Cox |
| `diagnostico/*.png` | Las cinco pruebas visuales de cada variable |
| `inferencia/diferencias_por_escenario.csv` | H.6.5 |
| `inferencia/anova.csv`, `inferencia/efectos.csv` | H.6.6 |
| `inferencia/comprobacion_efectos_lm.csv` | Jain frente a `lm` |
| `sensibilidad/*.csv` | H.6.8: exclusiones, H.6.5 y H.6.6 de tipo III, efectos y comparaciones |
| `memoria/pendientes.csv` | Pendientes de la memoria |
| `manifiesto.sha256` | SHA-256 de todo lo anterior |
