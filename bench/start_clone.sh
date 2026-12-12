#!/bin/bash
# Banco curiosità (01/12/2026), LABORATORIO the lab machine: avvia il clone di Agent 2 in una condizione.
#   COND=shadow|own|foreign|off  bash start_banco.sh
# Richiede il tunnel da the home machine (occhio di casa su 127.0.0.1:11436, ponte telecamere su 127.0.0.1:18094).
set -e
export CONDA_PREFIX=$HOME/anaconda3/envs/frida CONDA_DEFAULT_ENV=frida
export PATH="$CONDA_PREFIX/bin:$PATH"
cd ~/frida
cp ~/frida/house_banco.txt ~/frida/house.txt
export FRIDA_INVOLUNTARY_RECALL="${COND:-shadow}"
export FRIDA_INVOLUNTARY_EVERY=3
export FRIDA_INVOLUNTARY_FOREIGN_FILE=$HOME/Working/bench/brani_estranei.jsonl
export FRIDA_PUBLIC_VLM_BASE=http://localhost:11434     # occhio cloud: account di the lab machine
export FRIDA_LOG_USAGE=1
export FRIDA_DREAMING_ENABLED=0
export FRIDA_HOUSE_AGENT_INTERVAL_SECONDS=150
export FRIDA_HOUSE_AGENT_STARTUP_EVENT_ENABLED=0
export FRIDA_CYCLE_TIMEOUT_SECONDS=90
export FRIDA_CYCLE_NUM_PREDICT=8192
export FRIDA_CONTEXT_SOFT_LIMIT_TOKENS=160000
export FRIDA_CONTEXT_HARD_LIMIT_TOKENS=226000
export FRIDA_COMPACTION_MODEL=deepseek-v4.1-flash:1017-cloud
echo "banco: condizione $FRIDA_INVOLUNTARY_RECALL, $(date +%T)" >> ~/bench/registro_corse.txt
bash start.sh --ollamavisual=http://127.0.0.1:11436 --ollamamodel=ornith-1.5:9b --http_timeout=20 --tokens=32768
