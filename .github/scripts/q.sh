#!/usr/bin/env bash
# q.sh <label> <cmd...> | q.sh seal <file> <paths...> | q.sh open <file>
set -uo pipefail
LOG=${LOG:-${RUNNER_TEMP:-/tmp}/log.txt}
case "$1" in
  seal) out=$2; shift 2; tar -cf - "$@" | openssl enc -aes-256-cbc -pbkdf2 -salt -pass env:PAT -out "$out"; exit ;;
  open) openssl enc -d -aes-256-cbc -pbkdf2 -pass env:PAT -in "$2" | tar -xf -; exit ;;
esac
label=$1; shift
t0=$SECONDS
echo "=== $label" >> "$LOG"
"$@" >> "$LOG" 2>&1
rc=$?
if [ $rc -eq 0 ]; then echo "$label: ok ($((SECONDS - t0))s)"; else echo "=== $label: exit $rc" >> "$LOG"; echo "$label: failed"; fi
exit $rc
