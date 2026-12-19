#!/bin/bash
# V456-2: Orijinal dosya indirme — 29. tur.
# Egress haritası (bu tur ölçüldü — YENİ BİLGİ):
#   archive.org ana etki alanı: TCP RED (bağlantı reddi)
#   ia601607/ia801607/ia801500.us.archive.org: ERİŞİLİR ama HER istek 429
#   (1KB Range + dizin indeksi dahi 429 → boyut-değil, örüntü-tabanlı kıstım)
#   ia701607/ia901607: DNS yok (düğüm mevcut değil)
#   example.com/github.com/disk.yandex.com.tr: 200/302 — çıkış sağlıklı
# Strateji: 3 erişilebilir düğüm dönüşümlü · 900sn aralık · --continue-at -
# (pencere açılırsa KALDIĞI BYTE'TAN sürer) · 6 deneme/tur.
DIZIN=/home/z/my-project/work/orijinal
LOG="$DIZIN/indirme_denemeleri.log"
HEDEF="Metin2_SetupFull_20231226-1a.bin"
BEKLENEN=349413248
YOL1="https://ia801607.us.archive.org/17/items/metin2-clients/BR/Metin2_Brasil_v23/$HEDEF"
YOL2="https://ia601607.us.archive.org/17/items/metin2-clients/BR/Metin2_Brasil_v23/$HEDEF"
YOL3="https://ia801500.us.archive.org/17/items/metin2-clients/BR/Metin2_Brasil_v23/$HEDEF"
BOSS=$(df -k /home/z | awk 'NR==2{print $4}')
if [ "$BOSS" -lt 1500000 ]; then
  echo "=== V456 29. tur İPTAL: disk $BOSS KB boş (<1.5 GB) $(date) ===" >> "$LOG"
  exit 1
fi
echo "=== V456 29. tur döngü başladı $(date) — 3 düğüm dönüşümlü, 900sn aralık ===" >> "$LOG"
for i in $(seq 1 6); do
  sleep 900
  case $((i % 3)) in
    1) URL="$YOL1"; MOD="ia801607";;
    2) URL="$YOL2"; MOD="ia601607";;
    0) URL="$YOL3"; MOD="ia801500";;
  esac
  echo "--- v456 deneme $i ($MOD) $(date) ---" >> "$LOG"
  kod0=$(curl -sL -o "$DIZIN/$HEDEF.part" -C - -w "%{http_code}" --max-time 1800 "$URL" 2>>"$LOG")
  boyut=$(stat -c%s "$DIZIN/$HEDEF.part" 2>/dev/null || echo 0)
  echo "v456 deneme $i ($MOD): HTTP $kod0 · $boyut bayt" >> "$LOG"
  if [ "$kod0" = "200" ] || [ "$kod0" = "206" ]; then
    if [ "$boyut" = "$BEKLENEN" ]; then
      echo "BASARI — parça 1a TAM indi ($MOD) $(date)" >> "$LOG"
      md5sum "$DIZIN/$HEDEF.part" >> "$LOG"
      mv "$DIZIN/$HEDEF.part" "$DIZIN/$HEDEF"
      break
    fi
  fi
done
echo "=== V456 29. tur döngü bitti $(date) ===" >> "$LOG"
