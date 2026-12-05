#!/bin/bash
cd /home/z/my-project
while pgrep -f "v373_diff.py" > /dev/null; do sleep 15; done
echo "k4 bitti — k5 başlıyor $(date +%H:%M:%S)"
sleep 5
bash scripts/v413_kosu_k5.sh
