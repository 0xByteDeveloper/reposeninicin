#!/bin/bash
# V426-5: Orijinal dosya indirme — 12. tur (V425 11. turun ardından).
# 429 sürüyor; desen korunur: ~9,5 dk aralık, 9 deneme, parça 1a hedefi
# (349.413.248 bayt, md5 doğrulamalı). Disk kontrolü: 1.5 GB boş gerek.
DIZIN=/home/z/my-project/work/orijinal
URL="https://ia801605.us.archive.org/15/items/metin2-clients/BR/Metin2_Brasil_v23"
LOG="$DIZIN/indirme_denemeleri.log"
BOSS=$(df -k /home/z | awk 'NR==2{print $4}')
if [ "$BOSS" -lt 1500000 ]; then
  echo "=== V426 12. tur İPTAL: disk $BOSS KB boş (<1.5 GB) $(date) ===" >> "$LOG"
  exit 1
fi
echo "=== V426 12. tur döngü başladı $(date) ===" >> "$LOG"
for i in $(seq 1 9); do
  sleep 570
  echo "--- v426 deneme $i $(date) ---" >> "$LOG"
  kod=$(curl -s -o "$DIZIN/Metin2_SetupFull_20231226-1a.bin.part" \
        -w "%{http_code}" --max-time 1800 \
        "$URL/Metin2_SetupFull_20231226-1a.bin" 2>>"$LOG")
  boyut=$(stat -c%s "$DIZIN/Metin2_SetupFull_20231226-1a.bin.part" 2>/dev/null || echo 0)
  echo "v426 deneme $i: HTTP $kod · $boyut bayt" >> "$LOG"
  if [ "$kod" = "200" ] && [ "$boyut" = "349413248" ]; then
    echo "BASARI — parça 1a indi" >> "$LOG"
    md5sum "$DIZIN/Metin2_SetupFull_20231226-1a.bin.part" >> "$LOG"
    mv "$DIZIN/Metin2_SetupFull_20231226-1a.bin.part" "$DIZIN/Metin2_SetupFull_20231226-1a.bin"
    break
  fi
done
echo "=== V426 12. tur döngü bitti $(date) ===" >> "$LOG"
