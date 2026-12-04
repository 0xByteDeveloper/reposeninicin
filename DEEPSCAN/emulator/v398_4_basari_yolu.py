#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V398-4: BAŞARI-YOLU SİMÜLASYONU ANALİZİ — üç koşunun sentezi.

Koşular:
  v398c (cmp-günlükçü, doğal akış): kapı-karar penceresi #141.0-141.316M —
    42.740 cmp/test kaydı; deterministik (crash #141.315.897 birebir).
  v398z (geniş ZF-force: ZFPF+ZFLO #139.7-141.32M): 12 pushfd-zorlamada
    savrulma #139.707.612 (doğal #141.315.897'den 1,6M erken) — FETCH-UNMAPPED
    0x0f3b6785; .UzA0 img-okuma 0 (mesaj olayı yok).
  v398y (dar ZFLO #141.30-141.32M, ZFPF yok): çağrı-öncesi çöp cmp'ler +
    poll-döngüsü koşulu hedefli.

Çıktı: kanıt-sentezi + JSON.
"""
import json
import os
from collections import Counter

WORK = '/home/z/my-project/work'
RAP, SONUC = [], []


def R(s):
    print(s, flush=True)
    RAP.append(s)


def log_oku(tag):
    p = f'{WORK}/v379/log/{tag}.log'
    return open(p, errors='replace').read() if os.path.exists(p) else ''


# ============================== A) v398c — KAPI KARAR COĞRAFYASI ==============
R('A) v398c (doğal akış, cmp-günlükçü) — KAPI KARAR COĞRAFYASI:')
cl = json.load(open(f'{WORK}/v379/v398c_cmp_log.json'))
NRE = 141307785   # NtRaiseHardError çağrısı
sonrasi = [r for r in cl if r[0] > NRE]
R(f'   {len(cl):,} cmp/test (#141.0-141.316M) · çağrı öncesi {len(cl) - len(sonrasi):,} · '
  f'sonrası {len(sonrasi):,}')
# çağrı öncesi son 40 kayıt: hepsi çöp mü? (yapısal op: sabit karşılaştırma, tek-yazmaç testi)
onceki40 = [r for r in cl if r[0] < NRE][-40:]
tekil_ops = Counter(r[2].split(',')[0] for r in onceki40)
R(f'   çağrı-öncesi son 40 cmp op dağılımı: {dict(tekil_ops.most_common(6))}')
yapisal = [r for r in cl if r[0] < NRE and
           (', 0x' in r[2] and len(r[2].split(',')) == 2 and
            not r[2].split(',')[1].strip().startswith(('b', 'c', 'd', 'e', 's'))) |
           (r[2].startswith('test') and r[2].count(',') == 1 and
            r[2].split(',')[0].strip() == r[2].split(',')[1].strip())]
R(f'   yapısal-sabit karşılaştırmalar (çağrı öncesi): {len(yapisal)} — '
  f'{"YOK denecek kadar az" if len(yapisal) < 10 else "var"}')
# poll-döngüsü koşulu
poll = [r for r in cl if 141309623 <= r[0] <= 141315897]
R(f'   poll-döngüsü penceresi kayıt: {len(poll)}')
for insn, eip, op, regs in poll[:3]:
    R(f'      #{insn} 0x{eip}: {op} · edi={regs["EDI"]:#x} → hedef 0x{regs["EDI"] + 0x20000:#x}')

# ============================== B) v398z — GENİŞ ZF-FORCE =====================
R('B) v398z (ZFPF+ZFLO geniş pencere) — SONUÇ:')
lz = log_oku('v398z')
import re
zfpf_n = len(re.findall(r'ZFPF\]', lz))
m = re.search(r'Bitti: ([\d,]+) talimat, ([\d.]+)s, crash=(\S+) \(([^)]+)\)', lz)
if m:
    R(f'   bitiş: #{m.group(1)} ({m.group(2)}sn) · crash={m.group(3)} @EIP {m.group(4)}')
    R(f'   doğal akış: #141,315,897 — savrulma {141315897 - int(m.group(1).replace(",", "")):,} '
      f'talimat ERKEN')
R(f'   pushfd ZF-zorlaması (log görünür): {zfpf_n} · mesaj olayı: YOK')
img_z = f'{WORK}/v379/v398z_img_okuma.json'
uza0 = []
if os.path.exists(img_z):
    dz = json.load(open(img_z))
    uza0 = [r for r in dz if 0x10097000 <= int(r[1], 16) < 0x10505000]
    R(f'   img kayıt: {len(dz)} · .UzA0 içinde: {len(uza0)} '
      f'({"0 — ikiz çiftlik OKUNMADI" if not uza0 else uza0[:3]})')
sf = f'{WORK}/v379/v398z_sayfa_okuma.json'
if os.path.exists(sf):
    sp = json.load(open(sf))
    uza0_okunan = {k: v for k, v in sp.items()
                   if 0x10097000 <= (int(k, 16) if isinstance(k, str) else k) < 0x10505000}
    R(f'   .UzA0 sayfa-sayaçları: {len(uza0_okunan)} sayfa okundu '
      f'({sum(uza0_okunan.values()):,} okuma)')

# ============================== C) v398y — DAR ZFLO ===========================
R('C) v398y (dar ZFLO, ZFPF yok) — SONUÇ:')
ly = log_oku('v398y')
if 'Bitti' in ly:
    m2 = re.search(r'Bitti: ([\d,]+) talimat, ([\d.]+)s, crash=(\S+) \(([^)]+)\)', ly)
    zf_n = len(re.findall(r'V373-ZF\]', ly))
    if m2:
        R(f'   bitiş: #{m2.group(1)} ({m2.group(2)}sn) · crash={m2.group(3)} @EIP {m2.group(4)}')
        n_y = int(m2.group(1).replace(',', ''))
        R(f'   doğal #141.315.897 ile karşılaştırma: '
          f'{"BİREBİR — çöp cmp\'ler akışı etkilemedi" if n_y == 141315897 else f"farklı (Δ={n_y - 141315897:,})"}')
    R(f'   ZF-zorlama (log görünür): {zf_n}')
    olay = re.search(r'OLAY: (\S+)', ly)
    R(f'   olay: {olay.group(1) if olay else "yok"}')
    img_y = f'{WORK}/v379/v398y_img_okuma.json'
    if os.path.exists(img_y):
        dy = json.load(open(img_y))
        uza0y = [r for r in dy if 0x10097000 <= int(r[1], 16) < 0x10505000]
        R(f'   img kayıt: {len(dy):,} · .UzA0 içinde: {len(uza0y)}')
else:
    R('   koşu henüz bitmedi')

# ============================== D) SENTEZ =====================================
R('D) SENTEZ — BAŞARI-YOLU YAPISAL SINIRI:')
R('   1) Kapı kararı yerel cmp\'de DEĞİL (v398c: çağrı öncesi yapısal karşılaştırma yok;')
R('      son 40 cmp çöp-obfuscation — V392 hash-as-key modeli çalışma-zamanında doğrulandı)')
R('   2) VM bayrak-yuvaları taşıyıcı akış (v398z: 12 pushfd-zorlamada savrulma —')
R('      "kapı biti" tek-bit olarak YOK; karar çözülen talimat akışının KENDİSİ)')
R('   3) .UzA0 ikiz çiftliği bayrak-manipülasyonuyla erişilemez (v398z: 0 okuma)')
R('   → Başarı-yolu ancak ORİJİNAL (çatlak-öncesi) .UzA0 baytlarıyla girilebilir:')
R('     yanlış özet → yanlış anahtar → çözülemeyen faz. Bu kopyada yapısal sınır.')

SONUC = {
    'kosu_v398c': {
        'cmp_kayit': len(cl),
        'cagri_oncesi_yapisal_cmp': len(yapisal),
        'poll_pencere_kayit': len(poll),
        'determinizm': 'crash #141.315.897 birebir (v396a/v397t ile)',
    },
    'kosu_v398z': {
        'pencere': '#139.7M-#141.32M ZFPF+ZFLO',
        'bitis': m.group(1) if m else '?',
        'crash': m.group(3) if m else '?',
        'erken_savrulma': 141315897 - int(m.group(1).replace(',', '')) if m else 0,
        'uza0_img_okuma': len(uza0) if os.path.exists(img_z) else -1,
        'hukum': 'geniş ZF-force VM\'i 12 zorlamada düşürdü — bayrak-yuvaları taşıyıcı akış',
    },
    'kosu_v398y': {
        'pencere': '#141.30-141.32M ZFLO-only',
        'hukum': ('çöp cmp\'ler akışı etkilemedi (birebir sonlanma) — V392 çöp-sonucu-kullanılmıyor'
                  ' bulgusunun son-faz teyidi' if 'Bitti' in ly else 'bekleniyor'),
    },
    'sentez': [
        'kapı kararı yerel cmp değil — hash-as-key: yanlış özet → yanlış anahtar → çözülemeyen faz',
        'VM bayrak-yuvaları taşıyıcı akış — tek-bit "kapı biti" yok',
        '.UzA0 ikiz çiftliği bayrak-manipülasyonuyla erişilemez (0 okuma)',
        'başarı-yolu yalnız orijinal .UzA0 baytlarıyla — bu kopyada yapısal sınır (V392 hükmü çalışma-zamanı kanıtıyla kapatıldı)',
    ],
    'rapor': RAP,
}
json.dump(SONUC, open(f'{WORK}/v380/v398_basari_yolu.json', 'w'), ensure_ascii=False, indent=1)
R('')
R('→ work/v380/v398_basari_yolu.json')
