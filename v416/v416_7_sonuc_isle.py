#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V416-7: 3-bayt tarama sonucunu raporlara işle + teslimat JSON'larını
download/'a kopyala. Tarama bittikten sonra çalışır.

Durumlar:
  (a) 4b (kesin tarama) bitti → tam sonuç işlenir
  (b) 4b hâlâ koşuyor → 'sürüyor' metni + 4c (kısıtlı) ön sinyali işlenir
"""
import json
import shutil
import subprocess

W = '/home/z/my-project/work/v393'
D = '/home/z/my-project/download'


def surec_canli(desen):
    r = subprocess.run(['pgrep', '-f', desen], capture_output=True, text=True)
    return r.returncode == 0


bitti = not surec_canli('v416_4b_ucbayt_tarama')
kc = None
try:
    kc = json.load(open(f'{W}/v416_4c_kisitli_sonuc.json'))
    print(f"kısıtlı (4c): {len(kc.get('hit', []))} hit · {kc.get('istat')}")
except Exception:
    print('4c sonucu henüz yok')

kc_metin = ''
if kc is not None:
    kch = len(kc.get('hit', []))
    kci = kc.get('istat', {})
    kc_metin = (f" Kısıtlı tarama (4c — gözlenen-site budaı, süper-set "
                f"DEĞİL, ön sinyal): **{kch} hit** · "
                f"{kci.get('lane_adim', 0):,} şerit-adım.")

if bitti:
    u = json.load(open(f'{W}/v416_4b_ucbayt_sonuc.json'))
    hit = u.get('hit', [])
    ist = u.get('istat', {})
    sure = u.get('sure_sn', 0)
    dogrulanan = [h for h in hit if h.get('dogrulandi')]
    print(f"4b: {len(hit)} hit ({len(dogrulanan)} doğrulanmış) · {ist} · "
          f"{sure} sn")
    if len(hit) == 0:
        ozet = ("**SONUÇ: 0 hit** (" + f"{ist.get('lane_adim', 0):,}" +
                " şerit-adım · " + f"{sure:.0f}" + " sn). Şans-gürültüsü "
                "ailesi (kısıtsız uzayda ~626 beklenen çözüm) iniş-modeli "
                "kısıtıyla TAMAMEN elendi → **Δk=0x8a231d78 ≥4-bayt veya "
                "yapısal** — ≤3-bayt sınıfı kanıtla kapandı (pozitif "
                "kontrollü tarayıcı; kısıt süper-set arama: geçerli "
                "restorasyon yaması tarayıcı kapsamının alt kümesi)."
                + kc_metin)
        tablo = ("C(100,3)×255³ (≈2,7×10¹²) iniş-budasıyla · **0 hit** · "
                 f"{ist.get('lane_adim', 0):,} şerit-adım · {sure:.0f} sn")
        tg = ("- **Sonuç: 0 hit** — iniş-modeli kısıtı şans ailesini (~626 "
              "beklenen) tamamen elendi; Δk ≥4-bayt/yapısal. ≤3-bayt sınıfı "
              "kapandı (pozitif kontrollü; kısıt süper-set arama)." + kc_metin)
        v417 = ("3-bayt sınıfı KAPANDI (0 hit, iniş-modeli kısıtıyla; "
                "kısıtsız beklenti ~626 şans-çözümü elendi) — Δk ≥4-bayt "
                "veya yapısal hükmü kesinleşti. Orijinal dosya geldiğinde "
                "≥4-bayt sınıfı doğrudan sınanır (motor hazır).")
    elif len(dogrulanan) > 0:
        ozet = (f"**SONUÇ: {len(dogrulanan)} SKALAR-DOĞRULANMIŞ hit!** " +
                str([{'yol': h['yol'], 'degerler': h['degerler']}
                     for h in dogrulanan[:5]]) +
                " — Δk=0x8a231d78'lik 3-bayt restorasyon yaması/ları "
                "BULUNDU (skalar motorla uçtan-uca doğrulandı)." + kc_metin)
        tablo = (f"{len(hit)} aday → {len(dogrulanan)} skalar-doğrulanmış · "
                 f"{ist.get('lane_adim', 0):,} şerit-adım · {sure:.0f} sn")
        tg = (f"- **Sonuç: {len(dogrulanan)} doğrulanmış hit** — 3-bayt "
              "restorasyon yaması bulundu (skalar uçtan-uca doğrulamalı).")
        v417 = ("Bulunan 3-bayt yama(lar)ın orijinal dosyayla çapraz "
                "doğrulaması + kalan aday ailesinin daraltılması.")
    else:
        ozet = (f"**SONUÇ: {len(hit)} aday (skalar doğrulama durumu "
                "JSON'da)**." + kc_metin)
        tablo = (f"{len(hit)} aday · {ist.get('lane_adim', 0):,} şerit-adım "
                 f"· {sure:.0f} sn")
        tg = f"- Sonuç: {len(hit)} aday (doğrulama durumu JSON'da)."
        v417 = "Adayların skalar doğrulaması ve sınıflandırması."
else:
    print('4b HÂLÂ KOŞUYOR — bekleyen metin işlenecek')
    ozet = ("**SONUÇ: kesin tarama (4b) koşuyor** — sınıf-B/C genişleme "
            "maliyeti beklenenden yüksek (survivor×j2×1020 değer çarpımı); "
            "tarama arka planda sürüyor, sonuç V416-ek/V417'de işlenecek."
            + kc_metin)
    tablo = ("KOŞUYOR (sınıf-B/C genişlemesi saat ölçeğinde) · kısıtlı "
             "tarama (4c): " +
             (f"{len(kc.get('hit', []))} hit" if kc else 'bekleniyor'))
    tg = ("- **Kesin tarama (4b) sürüyor** — sınıf-B/C genişleme maliyeti "
          "beklenenden yüksek." + (kc_metin if kc else ''))
    v417 = ("3-bayt kesin taramasının (4b) tamamlanması — class-B "
            "yakın-komşu j2 genişlemeleri için survivor-chunk iyileştirmesi "
            "(~58 şerit-adım tahmini); kısıtlı tarama (4c) ön sinyali "
            "işlendikten sonra kesin kapanış.")

# ---- rapor yer tutucuları ----
p = f'{D}/DURUM_RAPORU_V416.md'
t = open(p).read()
assert '[3-BAYT-SONUÇ]' in t, 'ÖZET yer tutucusu yok!'
t = t.replace('**SONUÇ: [3-BAYT-SONUÇ]**', ozet)
t = t.replace('| 3-bayt tam tarama | [3-BAYT-SONUÇ-TABLO] |',
              f'| 3-bayt tam tarama | {tablo} |')
t = t.replace('5. **3-bayt sınıfı kalanı (MOB):** [3-BAYT-V417]',
              f'5. **3-bayt sınıfı (MOB) — durum:** {v417}')
open(p, 'w').write(t)
print('DURUM_RAPORU_V416.md yer tutucuları dolduruldu')

p2 = f'{D}/TotalGuided.md'
t2 = open(p2).read()
assert '[TG-3BAYT-SONUÇ]' in t2, 'TG yer tutucusu yok!'
t2 = t2.replace('- **[TG-3BAYT-SONUÇ]**', f'- {tg}')
open(p2, 'w').write(t2)
print('TotalGuided.md yer tutucu dolduruldu')

# ---- teslimat JSON'ları download/'a ----
for f in ('v416_kritik_bulgular.json', 'v416_gorev_ciktilari.json',
          'v416_tamamlanma_analizi.json'):
    shutil.copy2(f'{W}/{f}', f'{D}/{f}')
    print(f'→ download/{f}')
print('TAMAM')
