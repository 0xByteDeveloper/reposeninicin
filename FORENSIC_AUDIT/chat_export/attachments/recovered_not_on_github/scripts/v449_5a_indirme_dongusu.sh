#!/bin/bash
# V449-5a: Orijinal dosya indirme — 28. tur.
# 27 tur / 429 deseni değişmedi (6 Aralık'tan beri IP-düzeyi sınır).
# V449 varyantı: iki uç nokta dönüşümlü (download/ yönlendirme + direct
# ia801607.us.archive.org düğümü) + sekme aralığı 570sn.
DIZIN=/home/z/my-project/work/orijinal
LOG="$DIZIN/indirme_denemeleri.log"
HEDEF="Metin2_SetupFull_20231226-1a.bin"
BEKLENEN=349413248
BOSS=$(df -k /home/z | awk 'NR==2{print $4}')
if [ "$BOSS" -lt 1500000 ]; then
  echo "=== V449 28. tur İPTAL: disk $BOSS KB boş (<1.5 GB) $(date) ===" >> "$LOG"
  exit 1
fi
echo "=== V449 28. tur döngü başladı $(date) ===" >> "$LOG"
for i in $(seq 1 9); do
  sleep 570
  echo "--- v449 deneme $i $(date) ---" >> "$LOG"
  if [ $((i % 2)) -eq 1 ]; then
    URL="https://archive.org/download/metin2-clients/BR/Metin2_Brasil_v23/$HEDEF"
    MOD="download-uçnoktası"
  else
    URL="https://ia801607.us.archive.org/17/items/metin2-clients/BR/Metin2_Brasil_v23/$HEDEF"
    MOD="direct-ia801607"
  fi
  kod0=$(curl -sL -o "$DIZIN/$HEDEF.part" -w "%{http_code}" --max-time 1800 "$URL" 2>>"$LOG")
  boyut=$(stat -c%s "$DIZIN/$HEDEF.part" 2>/dev/null || echo 0)
  echo "v449 deneme $i ($MOD): HTTP $kod0 · $boyut bayt" >> "$LOG"
  if [ "$kod0" = "200" ] && [ "$boyut" = "$BEKLENEN" ]; then
    echo "BASARI — parça 1a indi ($MOD)" >> "$LOG"
    md5sum "$DIZIN/$HEDEF.part" >> "$LOG"
    mv "$DIZIN/$HEDEF.part" "$DIZIN/$HEDEF"
    break
  fi
done
echo "=== V449 28. tur döngü bitti $(date) ===" >> "$LOG"
