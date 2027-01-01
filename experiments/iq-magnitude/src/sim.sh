#!/bin/sh
set -eu
if command -v verilator >/dev/null; then V=verilator; else V=verilator-cli; fi
mkdir -p output
"$V" --cc --exe --build -j 4 --top-module both rtl/iq_mag.sv rtl/both.sv rtl/exhaustive.cpp
./obj_dir/Vboth > output/exhaustive.txt
cat output/exhaustive.txt
