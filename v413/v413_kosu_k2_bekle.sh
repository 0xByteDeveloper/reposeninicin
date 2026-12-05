#!/bin/bash
# K1 bitince K2'yi otomatik başlat (RAM paylaşımı için sıralı koşu)
cd /home/z/my-project
while pgrep -f "v373_diff.py" > /dev/null; do sleep 15; done
echo "K1 bitti — K2 başlıyor $(date +%H:%M:%S)"
sleep 5
bash scripts/v413_kosu_k2.sh
