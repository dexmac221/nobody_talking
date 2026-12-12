#!/bin/bash
# 05/12/2026 (lui: «aggiungi anche i due blocchi R dopo»): finiti i quattro A, due blocchi R sullo stesso codice e giorno.
cd ~/bench || exit 1
while [ "$(for p in $(pgrep -x python3); do tr '\0' ' ' < /proc/$p/cmdline; echo; done | grep -c 'guida\.py')" -gt 0 ]; do sleep 30; done
echo "--- CONTROLLO R $(date '+%F %T') (05/12, dopo gli A: R6 e R7 sullo stesso codice)" >> guida.log
BANCO_PIANO=R6,R7 BANCO_FATTI=fatti_archi.json python3 guida.py >> guida.log 2>&1 < /dev/null
