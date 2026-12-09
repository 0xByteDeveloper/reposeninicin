#!/bin/bash
# V460-B: kampanya restart — s0 (ckpt'ten 427. birimden) + s1 (sıfırdan).
# V458 disiplini: çekirdek sabitleme (taskset 0/1) — temiz hız ölçümü.
# Kurtarılan zincir pozitif kontrollü (TEK hit k=0x8128c102 · c1/c2=0).
cd /home/z/my-project
LOG0=work/v393/log/v460_kampanya_sing_s0.log
LOG1=work/v393/log/v460_kampanya_sing_s1.log
echo "=== V460 restart $(date) — s0 ckpt $(wc -l < work/v393/v418_2c_ckpt_s0.jsonl) birim · s1 sıfırdan ===" >> $LOG0
nohup taskset -c 0 /home/z/.venv/bin/python3 -u scripts/v418_2c_sing_ucbayt.py tara 0 >> $LOG0 2>&1 &
echo "s0 PID: $!"
echo "=== V460 restart $(date) — s1 sıfırdan (ckpt kayıp: 6 birim ≈ 3,1ksn — kabul) ===" >> $LOG1
nohup taskset -c 1 /home/z/.venv/bin/python3 -u scripts/v418_2c_sing_ucbayt.py tara 1 >> $LOG1 2>&1 &
echo "s1 PID: $!"
