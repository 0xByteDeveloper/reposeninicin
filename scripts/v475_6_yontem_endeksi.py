#!/usr/bin/env python3
# v475_6_yontem_endeksi.py — 445 Y-yöntemin tam katalogu (Yontemler.md →
# knowledge/yontem_endeksi.yaml). Denetim boşluğunu kapatır: her Y
# numarası başlık+kategori+kanıt V-raporu+durum ('aracta'/'belge'/'arşiv')
# ile indekslenir; durum kod-göremlenmesiyle (grep) doğrulanır.
import re, os, json, sys
sys.path.insert(0, '/home/z/my-project')

KOK = '/home/z/my-project'
yont = open(os.path.join(KOK, 'download/Yontemler.md'),
            encoding='utf-8', errors='replace').read()

# 1) tanımları çözümle — başlık satırı: '### Y<no> — BAŞLIK...' ya da
# '## YÖNTEM Y<no> — BAŞLIK...' (V-raporu başlıkta ya da satır içinde)
tanımlar = {}
for m in re.finditer(
        r'^#{2,4}\s+(?:YÖNTEM\s+)?Y(\d{1,3})\s*[—\-–]\s*(.+)$', yont, re.M):
    no = int(m.group(1))
    baslik = m.group(2).strip()
    # başlıktaki V-raporu atıfları (sondaki [...]/(...) bloğu dahil)
    vler = re.findall(r'V\d{3}(?:[-—][0-9a-z]+)?', baslik)
    # başlıktan kanıt bloğunu temizle (yalnız KÖŞELİ/PARANTEZLİ son blok —
    # baştaki V-raporu adlı başlıkları (Y170 'V373_PATCH: ...') YUTMA)
    temiz = re.sub(r'\s*[\[\(]\s*V\d{3}[^)\]]*[\)\]]\s*$', '', baslik).strip()
    temiz = re.sub(r'\s*\[\s*\]|\s*\(\s*\)', '', temiz).strip(' []()—-')
    kanit = ' '.join(vler[:3])
    if no not in tanımlar and temiz:
        tanımlar[no] = (temiz[:120], kanit[:60])

print(f"tanımlı Y: {len(tanımlar)} (Y{min(tanımlar)}..Y{max(tanımlar)})")

# 2) durum tespiti — depo taraması (aracta: vmp394+tests · belge: doc+knowledge)
depolar = {}
for ad, kok, desen in (('vmp394', 'vmp394', '*.py'), ('tests', 'tests', '*.py'),
                       ('doc', 'doc', '*.md'), ('knowledge', 'knowledge', '*.yaml')):
    metin = ''
    for k, _, fs in os.walk(os.path.join(KOK, kok)):
        if '__pycache__' in k:
            continue
        for f in fs:
            if f == 'yontem_endeksi.yaml':      # öz-atıf kirliliği YASAK
                continue
            if f.endswith(desen[1:]):
                metin += open(os.path.join(k, f), encoding='utf-8',
                              errors='replace').read()
    depolar[ad] = metin

durumlar = {}
for no in sorted(tanımlar):
    y_ref = f'Y{no}'
    aracta = (re.search(r'\b' + y_ref + r'\b', depolar['vmp394'])
              or re.search(r'\b' + y_ref + r'\b', depolar['tests']))
    belge = (re.search(r'\b' + y_ref + r'\b', depolar['doc'])
             or re.search(r'\b' + y_ref + r'\b', depolar['knowledge']))
    durumlar[no] = 'aracta' if aracta else ('belge' if belge else 'arşiv')

# 3) kategori çıkarımı — tanımın üzerindeki en yakın büyük başlık
kategoriler = {}
son_baslik = ''
for satir in yont.splitlines():
    if satir.startswith('#'):
        m = re.match(r'^#{1,2}\s+(.+)$', satir)
        if m and 'YÖNTEM Y' not in satir:
            son_baslik = m.group(1)[:48]
    m = re.match(r'^#{2,4}\s+(?:YÖNTEM\s+)?Y(\d{1,3})\s*[—\-–]', satir)
    if m:
        kategoriler.setdefault(int(m.group(1)), son_baslik)

# 4) YAML yaz (mini-yayıncı — kb.py uyumlu sade biçim)
satirlar = [
    '# yontem_endeksi.yaml — YÖNTEM KATALOĞU (tam) · V475-6 üretimi',
    '# Kaynak: download/Yontemler.md (445 tanımlı Y) · durum alanı kod',
    '# gözlemiyle doğrulanır (vmp394+tests=aracta · doc+knowledge=belge ·',
    '# geri kalan=arşiv — Yontemler.md gövdesi depoda yaşamaya devam eder).',
    '# Test: tests/test_yontem.py (sayı + bütünlük + durum tutarlılığı).',
    'yontem_sayisi: %d' % len(tanımlar),
    'uretim: V475',
    'yontemler:',
]
for no in sorted(tanımlar):
    baslik, kanit = tanımlar[no]
    kat = kategoriler.get(no, '')
    b = baslik.replace('"', "'")
    satirlar.append(
        f'  Y{no}:\n    baslik: "{b}"\n    kanit: "{kanit}"\n'
        f'    kategori: "{kat}"\n    durum: {durumlar[no]}')
acik = '  aracta: %d\n  belge: %d\n  arşiv: %d' % (
    sum(1 for d in durumlar.values() if d == 'aracta'),
    sum(1 for d in durumlar.values() if d == 'belge'),
    sum(1 for d in durumlar.values() if d == 'arşiv'))
satirlar.append('ozet:\n' + acik)

yol = os.path.join(KOK, 'knowledge/yontem_endeksi.yaml')
with open(yol, 'w', encoding='utf-8') as f:
    f.write('\n'.join(satirlar) + '\n')
print("yazıldı:", yol)
print("özet:", acik.replace('\n', ' · '))
