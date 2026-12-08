#!/bin/bash
# V435-0: SING kampanyasının yeniden başlatılması (shard-0, checkpoint'ten
# devam). Sandbox geri-dönüşümü süreçleri öldürdü; v414s3 bağımlılıkları
# yerinde ve sha-doğrulandı (c7b759c8… — v433_0 kaydıyla birebir).
# Checkpoint: 213/1303 birim · hit 0 · beklenti ~3 (model 3b).
cd /home/z/my-project
LOG=work/v393/log/v435_kampanya_sing_s0.log
echo "=== V435 kampanya restart $(date) — ckpt $(wc -l < work/v393/v418_2c_ckpt_s0.jsonl) birim ===" >> $LOG
nohup /home/z/.venv/bin/python3 -u scripts/v418_2c_sing_ucbayt.py tara 0 >> $LOG 2>&1 &
echo "kampanya PID: $!"
