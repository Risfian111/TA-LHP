#!/bin/bash
# Antrean run kebebasan mesh. Berurutan supaya RAM dan pita memori tidak berebut. Log per kasus di logs/.
cd "$(dirname "$0")/.."
j() { [ -f "results/S01_A/$1/$2/ringkasan.json" ] && return; echo "$(date +%T) mulai $1 $2"; python JALANKAN_KASUS.py $1 S01_A --level $2 "${@:3}" > logs/$1_S01_A_$2.log 2>&1; echo "$(date +%T) selesai $1 $2 kode $?"; }
rm -f results/S01_A/*/M01/ringkasan.json
j FVM M01; j FEM M01; j FVM M02; j FEM M02; j FVM M03; j FEM M03 --bidang; j FVM M04; j FVM M05; j FEM M04; j FVM M06
