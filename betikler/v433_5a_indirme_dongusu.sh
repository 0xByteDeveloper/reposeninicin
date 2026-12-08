#!/bin/bash
# V433-5: Orijinal dosya indirme — 19. tur.
# 18. tur 6/6 deneme (V432): üç şema da 429 — desen aynen korunur: hepsi HTTP 429 (169B nginx sayfası). Ek tarama
# (V432 canlı): archive.org ana site + web.archive.org bu IP'den 000
# (bağlantı reddi); GF CDN (dlcl-cache3/4.gfsrv.net) DNS çözülüyor ama
# bağlantı askıda; download.gameforge.com ayakta (200) ancak 2023-12-26
# desenleri 404; GitHub (token'lı kod+repo+release taraması) ayna YOK
# (Metin2BE-Client 42.080 düğüm → 1 exe: PackMakerLite — kaynak ağacı).
# Desen korunur (ia801605, ~9,5 dk, 9 deneme, md5) + her denemede
# dönüşümlü yedek düğüm ve http şeması da denenir.
DIZIN=/home/z/my-project/work/orijinal
URL1="https://ia801605.us.archive.org/15/items/metin2-clients/BR/Metin2_Brasil_v23"
LOG="$DIZIN/indirme_denemeleri.log"
HEDEF="Metin2_SetupFull_20231226-1a.bin"
BEKLENEN=349413248
DUGUMLER=(ia601506 ia801607 ia601605 ia801507)
BOSS=$(df -k /home/z | awk 'NR==2{print $4}')
if [ "$BOSS" -lt 1500000 ]; then
  echo "=== V433 19. tur İPTAL: disk $BOSS KB boş (<1.5 GB) $(date) ===" >> "$LOG"
  exit 1
fi
# 17. tur (varsa) bitene dek bekle — desen çakışması olmasın
for i in $(seq 1 40); do
  pgrep -f "v431_5a_indirme_dongusu" >/dev/null 2>&1 || break
  sleep 30
done
echo "=== V433 19. tur döngü başladı $(date) ===" >> "$LOG"
for i in $(seq 1 9); do
  sleep 570
  J=$(( (i - 1) % 4 ))
  DUGUM="${DUGUMLER[$J]}"
  echo "--- v433 deneme $i $(date) ---" >> "$LOG"
  kod=$(curl -s -o "$DIZIN/Metin2_SetupFull_20231226-1a.bin.part" \
        -w "%{http_code}" --max-time 1800 \
        "$URL1/$HEDEF" 2>>"$LOG")
  boyut=$(stat -c%s "$DIZIN/$HEDEF.part" 2>/dev/null || echo 0)
  echo "v433 deneme $i (birincil ia801605): HTTP $kod · $boyut bayt" >> "$LOG"
  if [ "$kod" = "200" ] && [ "$boyut" = "$BEKLENEN" ]; then
    echo "BASARI — parça 1a indi (birincil)" >> "$LOG"
    md5sum "$DIZIN/$HEDEF.part" >> "$LOG"
    mv "$DIZIN/$HEDEF.part" "$DIZIN/$HEDEF"
    break
  fi
  # yedek düğüm (https) — dönüşümlü
  kod2=$(curl -s -o "$DIZIN/$HEDEF.part" -w "%{http_code}" --max-time 1800 \
        "https://$DUGUM.us.archive.org/15/items/metin2-clients/BR/Metin2_Brasil_v23/$HEDEF" 2>>"$LOG")
  boyut=$(stat -c%s "$DIZIN/$HEDEF.part" 2>/dev/null || echo 0)
  echo "v433 deneme $i (yedek $DUGUM): HTTP $kod2 · $boyut bayt" >> "$LOG"
  if [ "$kod2" = "200" ] && [ "$boyut" = "$BEKLENEN" ]; then
    echo "BASARI — parça 1a indi (yedek $DUGUM)" >> "$LOG"
    md5sum "$DIZIN/$HEDEF.part" >> "$LOG"
    mv "$DIZIN/$HEDEF.part" "$DIZIN/$HEDEF"
    break
  fi
  # http şeması (ia801605) — ayrı hız-limiti kovası olabilir
  kod3=$(curl -s -o "$DIZIN/$HEDEF.part" -w "%{http_code}" --max-time 1800 \
        "http://ia801605.us.archive.org/15/items/metin2-clients/BR/Metin2_Brasil_v23/$HEDEF" 2>>"$LOG")
  boyut=$(stat -c%s "$DIZIN/$HEDEF.part" 2>/dev/null || echo 0)
  echo "v433 deneme $i (http ia801605): HTTP $kod3 · $boyut bayt" >> "$LOG"
  if [ "$kod3" = "200" ] && [ "$boyut" = "$BEKLENEN" ]; then
    echo "BASARI — parça 1a indi (http)" >> "$LOG"
    md5sum "$DIZIN/$HEDEF.part" >> "$LOG"
    mv "$DIZIN/$HEDEF.part" "$DIZIN/$HEDEF"
    break
  fi
done
echo "=== V433 19. tur döngü bitti $(date) ===" >> "$LOG"
