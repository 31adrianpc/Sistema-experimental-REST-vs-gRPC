#!/bin/sh
# Punto de entrada del contenedor de k6 (tarea 4.1.9).
#
# Recibe la corrida por variables de entorno y lanza script.js con la salida en bruto y el
# resumen en /runs:
#
#   docker compose -f deploy/docker-compose.<versión>.yml run --rm \
#     -e RUN_ID=<id_corrida> -e VUS=<N> -e DURATION_S=<duración_s> k6
#
# Salida, en /runs, el directorio de corridas montado en el contenedor:
#   k6_<corrida>.csv.gz          salida CSV nativa de k6, comprimida, una fila por muestra
#   k6_resumen_<corrida>.json    resumen del final, con las solicitudes enviadas
#
# k6 trunca sus archivos de salida si ya existen; por eso este punto de entrada se niega a
# arrancar si alguno de los dos existe. Es una comprobación previa, no atómica: basta porque
# las corridas no se lanzan en paralelo.

set -eu

fail() {
  echo "k6/run.sh: $*" >&2
  exit 2
}

[ -n "${RUN_ID:-}" ] || fail "falta RUN_ID"
[ -n "${VUS:-}" ] || fail "falta VUS"
[ -n "${DURATION_S:-}" ] || fail "falta DURATION_S"

# El id de corrida forma parte del nombre de archivo: la misma regla que el lector de cgroups
# y el exportador de Prometheus.
printf '%s' "$RUN_ID" | grep -Eqx '[A-Za-z0-9][A-Za-z0-9._-]*' \
  || fail "id de corrida no válido: $RUN_ID"
printf '%s' "$VUS" | grep -Eqx '[1-9][0-9]*' || fail "VUS debe ser un entero positivo: $VUS"
printf '%s' "$DURATION_S" | grep -Eqx '[1-9][0-9]*' \
  || fail "DURATION_S debe ser un entero positivo de segundos: $DURATION_S"

raw="/runs/k6_${RUN_ID}.csv.gz"
summary="/runs/k6_resumen_${RUN_ID}.json"
for f in "$raw" "$summary"; do
  [ ! -e "$f" ] || fail "ya existe: $f"
done

# --quiet: sin la barra de progreso, que se redibuja durante toda la corrida; el resumen del
# final se imprime igual. --no-usage-report: k6 enviaría a Grafana un informe de uso al
# arrancar. --include-system-env-vars=false: al script solo le llegan VUS y DURATION_S.
# Salida CSV con la marca de cada muestra en nanosegundos (unix_nano): el instante de fin de
# la solicitud. El sufijo .gz hace que k6 la comprima.
exec k6 run \
  --quiet \
  --no-usage-report \
  --include-system-env-vars=false \
  -e "VUS=${VUS}" \
  -e "DURATION_S=${DURATION_S}" \
  --out "csv=fileName=${raw},timeFormat=unix_nano" \
  --summary-export "${summary}" \
  /opt/measurement/k6/script.js
