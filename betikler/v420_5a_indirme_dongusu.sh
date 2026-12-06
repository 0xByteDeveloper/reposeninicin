#!/bin/bash
# V420-5a: Orijinal dosya indirme denemesi — 6. tur (V418-5a'nın devamı).
# Uzun aralıklı, tek isteklik denemeler (429 hız limitine karşı ~10 dk arayla).
# Hedef: 2023-12-26 GF tam set parça 1a (349.413.248 B, MD5 4c39218f...).
DIZIN=/home/z/my-project/work/orijinal
mkdir -p "$DIZIN"
URL="https://ia801605.us.archive.org/15/items/metin2-clients/BR/Metin2_Brasil_v23"
LOG="$DIZIN/indirme_denemeleri.log"
echo "=== V420 6. tur döngü başladı $(date) ===" >> "$LOG"
for i in $(seq 1 12); do
  sleep 570   # ~9.5 dk bekleme
  echo "--- v420 deneme $i $(date) ---" >> "$LOG"
  kod=$(curl -s -o "$DIZIN/Metin2_SetupFull_20231226-1a.bin.part" \
        -w "%{http_code}" --max-time 1800 \
        "$URL/Metin2_SetupFull_20231226-1a.bin" 2>>"$LOG")
  boyut=$(stat -c%s "$DIZIN/Metin2_SetupFull_20231226-1a.bin.part" 2>/dev/null || echo 0)
  echo "v420 deneme $i: HTTP $kod · $boyut bayt" >> "$LOG"
  if [ "$kod" = "200" ] && [ "$boyut" = "349413248" ]; then
    echo "BASARI — parça 1a indi, MD5 doğrulanıyor" >> "$LOG"
    md5sum "$DIZIN/Metin2_SetupFull_20231226-1a.bin.part" >> "$LOG"
    mv "$DIZIN/Metin2_SetupFull_20231226-1a.bin.part" \
       "$DIZIN/Metin2_SetupFull_20231226-1a.bin"
    echo "PARÇA 1A TAMAM — kalan parçalar için operatöre haber" >> "$LOG"
    break
  fi
  # 200 değilse parça dosyasını at
  if [ "$kod" != "200" ]; then
    rm -f "$DIZIN/Metin2_SetupFull_20231226-1a.bin.part"
  fi
done
echo "=== V420 6. tur döngü bitti $(date) ===" >> "$LOG"
