#!/usr/bin/env bash
# Tarea 6.2.1, bloque 1.2: formato de cada línea de datos de los tres CSV de H.5.3 en las 162
# corridas. Imprime, por archivo, las líneas de datos que no cumplen la expresión de su tipo.
# Solo lectura.
set -euo pipefail
RUNS=$1
export LC_ALL=C
check() {
  local dir=$1 id; id=$(basename "$dir")
  local s c o
  s=$(tail -n +2 "$dir/solicitudes_$id.csv" | grep -cvE "^$id,[0-9]{16},[0-9]+(\.[0-9]+)?,[0-9]+\$" || true)
  c=$(tail -n +2 "$dir/contenedores_$id.csv" | grep -cvE "^$id,[0-9]{16},(orchestrator-service|catalog-service|inventory-service|pricing-service|prometheus|k6|cgroup-reader),(cpu\.stat|memory\.stat|memory\.current),[a-z0-9_.]+,[0-9]+\$" || true)
  o=$(tail -n +2 "$dir/orquestador_$id.csv" | grep -cvE "^$id,[0-9]{16},[a-z_]+,(-|[a-z]+=[a-z_]+(;[a-z]+=[a-z_]+)*),-?[0-9]+(\.[0-9]+)?\$" || true)
  echo "$id $s $c $o"
}
export -f check
ls -d "$RUNS"/r6-p* | xargs -P 8 -I{} bash -c 'check {}' | sort
