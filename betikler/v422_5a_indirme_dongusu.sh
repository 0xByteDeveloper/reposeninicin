#!/bin/bash
# V422-5: Orijinal dosya indirme — 8. tur (V421 7. tur devamı, ~10 dk aralık)
DIZIN=/home/z/my-project/work/orijinal
URL="https://ia801605.us.archive.org/15/items/metin2-clients/BR/Metin2_Brasil_v23"
LOG="$DIZIN/indirme_denemeleri.log"
echo "=== V422 8. tur döngü başladı $(date) ===" >> "$LOG"
for i in $(seq 1 9); do
  sleep 570
  echo "--- v422 deneme $i $(date) ---" >> "$LOG"
  kod=$(curl -s -o "$DIZIN/Metin2_SetupFull_20231226-1a.bin.part" \
        -w "%{http_code}" --max-time 1800 \
        "$URL/Metin2_SetupFull_20231226-1a.bin" 2>>"$LOG")
  boyut=$(stat -c%s "$DIZIN/Metin2_SetupFull_20231226-1a.bin.part" 2>/dev/null || echo 0)
  echo "v422 deneme $i: HTTP $kod · $boyut bayt" >> "$LOG"
  if [ "$kod" = "200" ] && [ "$boyut" = "349413248" ]; then
    echo "BASARI — parça 1a indi" >> "$LOG"
    md5sum "$DIZIN/Metin2_SetupFull_20231226-1a.bin.part" >> "$LOG"
    mv "$DIZIN/Metin2_SetupFull_20231226-1a.bin.part" "$DIZIN/Metin2_SetupFull_20231226-1a.bin"
    break
  fi
  if [ "$kod" != "200" ]; then rm -f "$DIZIN/Metin2_SetupFull_20231226-1a.bin.part"; fi
done
echo "=== V422 8. tur döngü bitti $(date) ===" >> "$LOG"
