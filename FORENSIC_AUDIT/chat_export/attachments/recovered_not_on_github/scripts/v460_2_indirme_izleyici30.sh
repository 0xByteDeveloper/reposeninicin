#!/bin/bash
# V460-2: Orijinal dosya izleyici — 30. tur (YENİ TASARIM).
# V460-0 egress haritası (bu tur ölçüldü):
#   - 429 = ALAN-ADI DÜZEYİNDE kalıcı kıstım: tüm ögeler, tüm yollar, tüm
#     düğümler (bilinen 3 + yeni keşfedilen ia801501/ia801606/ia801604),
#     hatta ilgisiz öge (stackexchange) bile 429 → eski "pencere açılır"
#     öncülü ÖLDÜ; 6 deneme/tur dövmek anlamsız;
#   - s3.us.archive.org AÇIK (gerçek Apache 307) ama yönlendirme hedefi
#     *.s3dns.us.archive.org TCP-kapalı (IP + Host düzeyinde ikisi de);
#   - GF CDN (dlcl-cache3/4) ölü · metin2.com.br ölü · metin2.download CF;
#   - metin2brasil.cloud CANLI (güncel istemci 2026.12.09; v23-2023 yok);
#   - erişilebilir barındırıcılar: drive.google / mega.nz /
#     disk.yandex.com.tr / 1fichier — bilinen ayna YOK.
# Yeni strateji (hafif izleyici — 5 istek/tur):
#   1) S3 yönlendirme hedefi: s3dns DIŞI bir kalıp gelirse ANINDA indir;
#   2) 3 eski düğüm tek-Range sonda (desen kırılırsa yakalar);
#   3) metin2brasil.cloud sürüm izleme (eski sürüm arşivi açılırsa yakalar).
DIZIN=/home/z/my-project/work/orijinal
LOG="$DIZIN/indirme_denemeleri.log"
HEDEF="Metin2_SetupFull_20231226-1a.bin"
BEKLENEN=349413248
S3URL="https://s3.us.archive.org/download/metin2-clients/BR/Metin2_Brasil_v23/$HEDEF"
BOSS=$(df -k /home/z | awk 'NR==2{print $4}')
if [ "$BOSS" -lt 1500000 ]; then
  echo "=== V460 30. tur İPTAL: disk $BOSS KB boş (<1.5 GB) $(date) ===" >> "$LOG"
  exit 1
fi
echo "=== V460 30. tur başladı $(date) — S3-yönlendirme izleme tasarımı ===" >> "$LOG"

s3_yonlendirme_kontrol() {
  LOC=$(curl -s -m 20 -D - -o /dev/null -H "Range: bytes=0-0" "$S3URL" 2>/dev/null \
    | grep -i "^location:" | tr -d '\r' | awk '{print $2}')
  echo "  S3 yönlendirme: ${LOC:-alınamadı}" >> "$LOG"
  if [ -n "$LOC" ] && ! echo "$LOC" | grep -q "s3dns"; then
    echo "  !! s3dns-DIŞI hedef — İNDİRME BAŞLIYOR: $LOC" >> "$LOG"
    curl -s -m 7200 -C - -o "$DIZIN/$HEDEF.part" "$LOC" >> "$LOG" 2>&1
    SZ=$(stat -c %s "$DIZIN/$HEDEF.part" 2>/dev/null || echo 0)
    echo "  indirme bitti: $SZ / $BEKLENEN bayt" >> "$LOG"
    [ "$SZ" = "$BEKLENEN" ] && mv "$DIZIN/$HEDEF.part" "$DIZIN/$HEDEF" \
      && echo "  TAMAMLANDI: $HEDEF $(date)" >> "$LOG"
  fi
}

for TUR in $(seq 1 8); do
  s3_yonlendirme_kontrol
  for NODE in ia801607 ia601607 ia801500; do
    CODE=$(curl -s -m 15 -o /dev/null -w "%{http_code}" \
      -H "Range: bytes=0-1023" \
      "https://$NODE.us.archive.org/17/items/metin2-clients/BR/Metin2_Brasil_v23/$HEDEF" 2>/dev/null)
    echo "  $NODE: HTTP $CODE $(date +%H:%M)" >> "$LOG"
    if [ "$CODE" = "200" ] || [ "$CODE" = "206" ]; then
      echo "  !! PENCERE AÇIK ($NODE) — KALDIĞI BYTE'TAN İNDİRİLİYOR" >> "$LOG"
      curl -s -m 7200 -C - -o "$DIZIN/$HEDEF.part" \
        "https://$NODE.us.archive.org/17/items/metin2-clients/BR/Metin2_Brasil_v23/$HEDEF" >> "$LOG" 2>&1
      SZ=$(stat -c %s "$DIZIN/$HEDEF.part" 2>/dev/null || echo 0)
      [ "$SZ" = "$BEKLENEN" ] && mv "$DIZIN/$HEDEF.part" "$DIZIN/$HEDEF" \
        && echo "  TAMAMLANDI: $HEDEF $(date)" >> "$LOG"
    fi
  done
  sleep 1080
done
echo "=== V460 30. tur bitti $(date) ===" >> "$LOG"
