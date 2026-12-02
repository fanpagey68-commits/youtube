#!/bin/bash
# usage: run_batch.sh slug1 slug2 ...
cd /home/claude/factory
for s in "$@"; do
  mkdir -p /home/claude/out/$s
  echo "START $s $(date +%T)"
  python3 -I build.py stories/$s.json /home/claude/out/$s 2>&1 | tail -2
  echo "END $s $(date +%T)"
done
echo ALLDONE
