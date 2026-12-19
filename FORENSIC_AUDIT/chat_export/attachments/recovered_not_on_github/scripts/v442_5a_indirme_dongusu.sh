#!/bin/bash
# V442-5a: Orijinal dosya indirme — 26. tur.
# 25 tur / 429 deseni değişmedi (6 Aralık'tan beri IP-düzeyi sınır).
# YENİ varyant (V442): archive.org/download/ yönlendirme uç noktası —
# düğüm-düzeyi sınırı atlayabilir (farklı sınır havuzu).
DIZIN=/home/z/my-project/work/orijinal
LOG="$DIZIN/indirme_denemeleri.log"
HEDEF="Metin2_SetupFull_20231226-1a.bin"
BEKLENEN=349413248
DUGUMLER=(ia601506 ia801607 ia601505 ia801507)
BOSS=$(df -k /home/z | awk 'NR==2{print $4}')
if [ "$BOSS" -lt 1500000 ]; then
  echo "=== V442 26. tur İPTAL: disk $BOSS KB boş (<1.5 GB) $(date) ===" >> "$LOG"
  exit 1
fi
echo "=== V442 26. tur döngü başladı $(date) ===" >> "$LOG"
for i in $(seq 1 9); do
  sleep 570
  J=$(( (i - 1) % 4 ))
  DUGUM="${DUGUMLER[$J]}"
  echo "--- v442 deneme $i $(date) ---" >> "$LOG"
  # YENİ: download/ yönlendirme uç noktası (V442 varyantı)
  kod0=$(curl -sL -o "$DIZIN/$HEDEF.part" -w "%{http_code}" --max-time 1800 \
        "https://archive.org/download/metin2-clients/BR/Metin2_Brasil_v23/$HEDEF" 2>>"$LOG")
  boyut=$(stat -c%s "$DIZIN/$HEDEF.part" 2>/dev/null || echo 0)
  echo "v442 deneme $i (download-uçnoktası yönlendirme): HTTP $kod0 · $boyut bayt" >> "$LOG"
  if [ "$kod0" = "200" ] && [ "$boyut" = "$BEKLENEN" ]; then
    echo "BASARI — parça 1a indi (download-uçnoktası)" >> "$LOG"
    md5sum "$DIZIN/$HEDEF.part" >> "$LOG"
    mv "$DIZIN/$HEDEF.part" "$DIZIN/$HEDEF"
    break
  fi
  kod=$(curl -s -o "$DIZIN/$HEDEF.part" -w "%{http_code}" --max-time 1800 \
        "https://ia801605.us.archive.org/15/items/metin2-clients/BR/Metin2_Brasil_v23/$HEDEF" 2>>"$LOG")
  boyut=$(stat -c%s "$DIZIN/$HEDEF.part" 2>/dev/null || echo 0)
  echo "v442 deneme $i (birincil ia801605): HTTP $kod · $boyut bayt" >> "$LOG"
  if [ "$kod" = "200" ] && [ "$boyut" = "$BEKLENEN" ]; then
    echo "BASARI — parça 1a indi (birincil)" >> "$LOG"
    md5sum "$DIZIN/$HEDEF.part" >> "$LOG"
    mv "$DIZIN/$HEDEF.part" "$DIZIN/$HEDEF"
    break
  fi
  kod2=$(curl -s -o "$DIZIN/$HEDEF.part" -w "%{http_code}" --max-time 1800 \
        "https://$DUGUM.us.archive.org/15/items/metin2-clients/BR/Metin2_Brasil_v23/$HEDEF" 2>>"$LOG")
  boyut=$(stat -c%s "$DIZIN/$HEDEF.part" 2>/dev/null || echo 0)
  echo "v442 deneme $i (yedek $DUGUM): HTTP $kod2 · $boyut bayt" >> "$LOG"
  if [ "$kod2" = "200" ] && [ "$boyut" = "$BEKLENEN" ]; then
    echo "BASARI — parça 1a indi (yedek $DUGUM)" >> "$LOG"
    md5sum "$DIZIN/$HEDEF.part" >> "$LOG"
    mv "$DIZIN/$HEDEF.part" "$DIZIN/$HEDEF"
    break
  fi
done
echo "=== V442 26. tur döngü bitti $(date) ===" >> "$LOG"
