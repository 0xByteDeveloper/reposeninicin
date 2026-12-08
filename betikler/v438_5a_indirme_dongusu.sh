#!/bin/bash
# V438-5a: Orijinal dosya indirme — 22. tur.
# 21. tur (V437): yalnız 1 deneme loglandı (sandbox geri-dönüşümü süreci kesti);
# 429 deseni değişmedi. Desen: ia801605 ~9,5 dk/9 deneme/md5 + dönüşümlü yedek
# düğüm + http şeması (V430'dan beri kanıtlanmış).
DIZIN=/home/z/my-project/work/orijinal
URL1="https://ia801605.us.archive.org/15/items/metin2-clients/BR/Metin2_Brasil_v23"
LOG="$DIZIN/indirme_denemeleri.log"
HEDEF="Metin2_SetupFull_20231226-1a.bin"
BEKLENEN=349413248
DUGUMLER=(ia601506 ia801607 ia601505 ia801507)
BOSS=$(df -k /home/z | awk 'NR==2{print $4}')
if [ "$BOSS" -lt 1500000 ]; then
  echo "=== V438 22. tur İPTAL: disk $BOSS KB boş (<1.5 GB) $(date) ===" >> "$LOG"
  exit 1
fi
for i in $(seq 1 40); do
  pgrep -f "v43[567]_5a_indirme_dongusu" >/dev/null 2>&1 || break
  sleep 30
done
echo "=== V438 22. tur döngü başladı $(date) ===" >> "$LOG"
for i in $(seq 1 9); do
  sleep 570
  J=$(( (i - 1) % 4 ))
  DUGUM="${DUGUMLER[$J]}"
  echo "--- v438 deneme $i $(date) ---" >> "$LOG"
  kod=$(curl -s -o "$DIZIN/Metin2_SetupFull_20231226-1a.bin.part" \
        -w "%{http_code}" --max-time 1800 \
        "$URL1/$HEDEF" 2>>"$LOG")
  boyut=$(stat -c%s "$DIZIN/$HEDEF.part" 2>/dev/null || echo 0)
  echo "v438 deneme $i (birincil ia801605): HTTP $kod · $boyut bayt" >> "$LOG"
  if [ "$kod" = "200" ] && [ "$boyut" = "$BEKLENEN" ]; then
    echo "BASARI — parça 1a indi (birincil)" >> "$LOG"
    md5sum "$DIZIN/$HEDEF.part" >> "$LOG"
    mv "$DIZIN/$HEDEF.part" "$DIZIN/$HEDEF"
    break
  fi
  kod2=$(curl -s -o "$DIZIN/$HEDEF.part" -w "%{http_code}" --max-time 1800 \
        "https://$DUGUM.us.archive.org/15/items/metin2-clients/BR/Metin2_Brasil_v23/$HEDEF" 2>>"$LOG")
  boyut=$(stat -c%s "$DIZIN/$HEDEF.part" 2>/dev/null || echo 0)
  echo "v438 deneme $i (yedek $DUGUM): HTTP $kod2 · $boyut bayt" >> "$LOG"
  if [ "$kod2" = "200" ] && [ "$boyut" = "$BEKLENEN" ]; then
    echo "BASARI — parça 1a indi (yedek $DUGUM)" >> "$LOG"
    md5sum "$DIZIN/$HEDEF.part" >> "$LOG"
    mv "$DIZIN/$HEDEF.part" "$DIZIN/$HEDEF"
    break
  fi
  kod3=$(curl -s -o "$DIZIN/$HEDEF.part" -w "%{http_code}" --max-time 1800 \
        "http://ia801605.us.archive.org/15/items/metin2-clients/BR/Metin2_Brasil_v23/$HEDEF" 2>>"$LOG")
  boyut=$(stat -c%s "$DIZIN/$HEDEF.part" 2>/dev/null || echo 0)
  echo "v438 deneme $i (http ia801605): HTTP $kod3 · $boyut bayt" >> "$LOG"
  if [ "$kod3" = "200" ] && [ "$boyut" = "$BEKLENEN" ]; then
    echo "BASARI — parça 1a indi (http)" >> "$LOG"
    md5sum "$DIZIN/$HEDEF.part" >> "$LOG"
    mv "$DIZIN/$HEDEF.part" "$DIZIN/$HEDEF"
    break
  fi
done
echo "=== V438 22. tur döngü bitti $(date) ===" >> "$LOG"
