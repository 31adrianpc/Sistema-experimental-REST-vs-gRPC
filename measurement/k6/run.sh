#!/bin/sh
# Punto de entrada del contenedor de k6 (tareas 4.1.9 y 4.1.12).
#
# Recibe la corrida por variables de entorno y lanza script.js con la salida en bruto en
# /runs/<corrida>/. Lo lanza el registro de ejecución (measurement/harness.py), con la entrada
# estándar conectada:
#
#   docker compose -f deploy/docker-compose.<versión>.yml run --rm -T --name <nombre> \
#     -e RUN_ID=<id_corrida> -e VUS=<N> -e DURATION_S=<duración_s> k6
#
# Salida, en /runs/<corrida>/, el directorio de la corrida, que debe existir:
#   k6_<corrida>.csv.gz          salida CSV nativa de k6, comprimida, una fila por muestra
#
# Sin resumen del final: las solicitudes enviadas se cuentan en las filas http_reqs de la
# salida en bruto (measurement/convert_k6.py).
#
# Retención por la entrada estándar (tarea 4.1.12). El lector de cgroups necesita el id del
# contenedor de k6 al arrancar, y debe leer su cgroup desde antes de la primera solicitud hasta
# después de la última. Por eso el contenedor espera en dos puntos, sin pausas fijas:
#   1. Tras validar sus variables escribe «k6/run.sh: preparado» y espera la línea «carga». Si
#      la entrada se cierra sin ella, sale con código 3 sin enviar ninguna solicitud.
#   2. Cuando k6 termina escribe «k6/run.sh: fin rc=<código>» y espera a que se cierre la
#      entrada; entonces sale con el código de k6. El registro la cierra después de detener al
#      lector, de modo que el cgroup de k6 existe en todas sus pasadas.
# Si el registro muere, la tubería se cierra y el contenedor termina solo.
#
# k6 trunca su archivo de salida si ya existe; por eso este punto de entrada se niega a
# arrancar si existe. Es una comprobación previa, no atómica: basta porque las corridas no se
# lanzan en paralelo.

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

dir="/runs/${RUN_ID}"
[ -d "$dir" ] || fail "no existe el directorio de la corrida: $dir"
raw="${dir}/k6_${RUN_ID}.csv.gz"
[ ! -e "$raw" ] || fail "ya existe: $raw"

# El shell es el proceso 1 del contenedor, y el kernel no le entrega las señales que no atrapa.
# Mientras espera la orden, SIGTERM (docker stop), SIGINT y SIGHUP lo terminan sin carga.
trap 'exit 143' TERM INT HUP

echo "k6/run.sh: preparado"
if ! read -r order || [ "$order" != "carga" ]; then
  echo "k6/run.sh: la entrada se cerró sin la orden de carga" >&2
  exit 3
fi

# --summary-mode=disabled y --no-thresholds: sin resumen del final ni umbrales. Con
# cualquiera de los dos, k6 conserva en memoria cada valor de sus métricas de tipo Trend para
# calcular percentiles, unos 220 B por solicitud, y la memoria crece durante toda la corrida.
# Con los dos desactivados no lo hace. El script no define umbrales: --no-thresholds no cambia
# nada más. --quiet: sin la barra de progreso, que se redibuja durante toda la corrida.
# --no-usage-report: k6 enviaría a Grafana un informe de uso al arrancar.
# --include-system-env-vars=false: al script solo le llegan VUS y DURATION_S. Salida CSV con la
# marca de cada muestra en nanosegundos (unix_nano): el instante de fin de la solicitud. El
# sufijo .gz hace que k6 la comprima. k6 corre como hijo, ya no con exec, para que este punto de
# entrada pueda esperar después de la carga; su entrada estándar es /dev/null, y la del
# contenedor queda para la retención.
k6 run \
  --quiet \
  --summary-mode=disabled \
  --no-thresholds \
  --no-usage-report \
  --include-system-env-vars=false \
  -e "VUS=${VUS}" \
  -e "DURATION_S=${DURATION_S}" \
  --out "csv=fileName=${raw},timeFormat=unix_nano" \
  /opt/measurement/k6/script.js </dev/null &
pid=$!

# Durante la carga, SIGTERM, SIGINT y SIGHUP se reenvían a k6, que para de forma ordenada y
# cierra su salida. Una señal atrapada interrumpe wait; se vuelve a esperar hasta que k6
# termine, y la última espera da su código de salida.
trap 'kill -TERM "$pid" 2>/dev/null || true' TERM INT HUP
rc=0
while :; do
  wait "$pid" && rc=0 || rc=$?
  kill -0 "$pid" 2>/dev/null || break
done
trap 'exit "$rc"' TERM INT HUP

echo "k6/run.sh: fin rc=${rc}"
cat >/dev/null || true
exit "$rc"
