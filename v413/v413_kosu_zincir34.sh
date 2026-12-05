#!/bin/bash
# K2 bitince K3, K3 bitince K4 — sıralı koşu zinciri
cd /home/z/my-project
while pgrep -f "v373_diff.py" > /dev/null; do sleep 15; done
echo "K2 bitti — K3 başlıyor $(date +%H:%M:%S)"
sleep 5
bash scripts/v413_kosu_k3.sh
sleep 5
bash scripts/v413_kosu_k4.sh
echo "ZİNCİR TAMAM $(date +%H:%M:%S)"
