#!/bin/bash
# Все замеры для ЛР №2. Запуск из папки lab2:  bash run_all.sh
set -e
cd "$(dirname "$0")"
LOG=run_all.log
: > "$LOG"

DOT_SIZES="1000000 1000001"
TRANS_SETS="1000x1000 1001x1000"

echo "== 1. Эталон T_seq (последовательные версии) ==" | tee -a "$LOG"
for d in $TRANS_SETS; do
  python3 trans_matvec.py $d --repeat 50 | tee -a "$LOG"
done
for m in $DOT_SIZES; do
  python3 dot_product.py $m --repeat 50 | tee -a "$LOG"
done

echo "== 2. Замеры 2/4 процесса, по 3 запуска ==" | tee -a "$LOG"
rm -f data/*/timings.csv
for d in $TRANS_SETS; do
  for p in 2 4; do
    for k in 1 2 3; do
      mpiexec -n $p python3 trans_matvec.py $d --repeat 20 >> "$LOG"
    done
    echo "готово: trans $d, p=$p"
  done
done
for m in $DOT_SIZES; do
  for p in 2 4; do
    for k in 1 2 3; do
      mpiexec -n $p python3 dot_product.py $m --repeat 20 >> "$LOG"
    done
    echo "готово: dot $m, p=$p"
  done
done

echo "== 3. Проверка произвольного M (не делится на число процессов) ==" | tee -a "$LOG"
for cfg in "3 1000x1000" "4 1001x1000" "3 dot_1000001" "4 dot_1000001"; do
  set -- $cfg
  echo "-n $1 $2:" | tee -a "$LOG"
  if [[ $2 == dot_* ]]; then
    mpiexec -n $1 python3 dot_product.py ${2#dot_} | grep -E "Сверка|ИТОГО" | tee -a "$LOG"
  else
    mpiexec -n $1 python3 trans_matvec.py $2 | grep -E "Сверка|ИТОГО" | tee -a "$LOG"
  fi
done

echo "== 4. Таблица и графики ==" | tee -a "$LOG"
python3 plot.py
