#!/bin/bash
# V424-5: Orijinal dosya indirme — 10. tur (V423 9. turun ardından).
# 429 sürüyor; desen korunur: ~9,5 dk aralık, 9 deneme, parça 1a hedefi.
DIZIN=/home/z/my-project/work/orijinal
URL="https://ia801605.us.archive.org/15/items/metin2-clients/BR/Metin2_Brasil_v23"
LOG="$DIZIN/indirme_denemeleri.log"
while pgrep -f "v423_5a_indirme_dongusu.sh" > /dev/null 2>&1; do
  sleep 60
done
echo "=== V424 10. tur döngü başladı $(date) ===" >> "$LOG"
for i in $(seq 1 9); do
  sleep 570
  echo "--- v424 deneme $i $(date) ---" >> "$LOG"
  kod=$(curl -s -o "$DIZIN/Metin2_SetupFull_20231226-1a.bin.part" \
        -w "%{http_code}" --max-time 1800 \
        "$URL/Metin2_SetupFull_20231226-1a.bin" 2>>"$LOG")
  boyut=$(stat -c%s "$DIZIN/Metin2_SetupFull_20231226-1a.bin.part" 2>/dev/null || echo 0)
  echo "v424 deneme $i: HTTP $kod · $boyut bayt" >> "$LOG"
  if [ "$kod" = "200" ] && [ "$boyut" = "349413248" ]; then
    echo "BASARI — parça 1a indi" >> "$LOG"
    md5sum "$DIZIN/Metin2_SetupFull_20231226-1a.bin.part" >> "$LOG"
    mv "$DIZIN/Metin2_SetupFull_20231226-1a.bin.part" "$DIZIN/Metin2_SetupFull_20231226-1a.bin"
    break
  fi
  if [ "$kod" != "200" ]; then rm -f "$DIZIN/Metin2_SetupFull_20231226-1a.bin.part"; fi
done
echo "=== V424 10. tur döngü bitti $(date) ===" >> "$LOG"
