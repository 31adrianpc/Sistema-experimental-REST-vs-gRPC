#!/usr/bin/env bash
# Tarea 6.2.1, bloque 3: razón de compresión de pigz -6 por tipo de archivo, sobre las 18
# corridas de la muestra del bloque 1 (3 para k6_*.csv.gz). No escribe ningún archivo.
set -euo pipefail
export LC_ALL=C
S="r6-p0001 r6-p0002 r6-p0003 r6-p0004 r6-p0005 r6-p0008 r6-p0009 r6-p0010 r6-p0011 r6-p0014 r6-p0015 r6-p0019 r6-p0023 r6-p0024 r6-p0028 r6-p0029 r6-p0039 r6-p0045"
ratio() { local orig comp; orig=$(cat "$@" | wc -c); comp=$(cat "$@" | pigz -6 -p 20 | wc -c); echo "$orig $comp $(echo "scale=4; $comp/$orig" | bc)"; }
for t in solicitudes contenedores orquestador metadatos registro incidencias; do
  files=(); for p in $S; do files+=( ${p}-*/${t}_* ); done
  echo "$t ${#files[@]} $(ratio "${files[@]}")"
done
k=( r6-p0001-*/k6_*.csv.gz r6-p0014-*/k6_*.csv.gz r6-p0028-*/k6_*.csv.gz )
echo "k6.csv.gz ${#k[@]} $(ratio "${k[@]}")"
