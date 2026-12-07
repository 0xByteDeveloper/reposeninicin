#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V424-8c: bağımsız doğrulama — temiz klon + 96M iz split bütünlüğü +
kaynak-taraflı tamlık (Y336) + içerik spotları.
Beklenen HEAD: fd3488d (ham push)."""
import hashlib
import json
import os
import shutil
import subprocess
import sys

PAT = open('/home/z/my-project/work/.gh_token').read().strip()
URL = (f"https://0xByteDeveloper:{PAT}@github.com/0xByteDeveloper/"
       f"reposeninicin.git")
W = '/tmp/dogrulama_v424'
OK, HATA = [], []
BEKLENEN_HEAD = sys.argv[1] if len(sys.argv) > 1 else 'fd3488d'


def kontrol(ad, kosul, detay=''):
    (OK if kosul else HATA).append(ad)
    print(('  ✓' if kosul else '  ✗ HATA') + f' {ad}' + (f' — {detay}' if detay else ''))


if os.path.exists(W):
    shutil.rmtree(W)
os.makedirs(W)
r = subprocess.run(['git', 'clone', URL, 'repo'], cwd=W,
                   capture_output=True, text=True)
if not os.path.exists(f'{W}/repo/.git'):
    print('KLON HATA:', r.stderr[-300:])
    sys.exit(1)
R = f'{W}/repo'
head = subprocess.run(['git', 'rev-parse', 'HEAD'], capture_output=True,
                      text=True, cwd=R).stdout.strip()
print('KLON OK, HEAD:', head[:7])
print(subprocess.run(['git', 'log', '--oneline', '-4'],
                     capture_output=True, text=True, cwd=R).stdout)
kontrol(f'HEAD = {BEKLENEN_HEAD[:7]} (ham/kapanış push)', head.startswith(BEKLENEN_HEAD))

# 1) 96M iz split: 8 parça + sha + birleşik akış
print('1) 96M iz split (8 parça):')
DUMP = json.load(open(f'{R}/ham_veri/v393/DUMP_NOTU_v424u1.json'))
beklenen = {p['parca']: p for p in DUMP['parcalar']}
for i in range(1, 9):
    yol = f'{R}/ham_veri/v393/v424u1_tamiz.p{i}.txt.gz'
    if not os.path.exists(yol):
        kontrol(f'p{i} var', False)
        continue
    sha = hashlib.sha256(open(yol, 'rb').read()).hexdigest()
    boyut = os.path.getsize(yol)
    b = beklenen.get(i, {})
    kontrol(f'p{i} sha+boyut', sha == b.get('sha256') and
            boyut == b.get('gz_bayt'), f'{sha[:12]} · {boyut/1e6:.1f} MB')
akis = subprocess.run(
    f"cat {R}/ham_veri/v393/v424u1_tamiz.p*.txt.gz | gunzip | sha256sum; "
    f"cat {R}/ham_veri/v393/v424u1_tamiz.p*.txt.gz | gunzip | wc -l; "
    f"cat {R}/ham_veri/v393/v424u1_tamiz.p*.txt.gz | gunzip | tail -1",
    shell=True, capture_output=True, text=True)
sat = akis.stdout.splitlines()
akis_sha = sat[0].split()[0] if sat else ''
akis_satir = int(sat[1].split()[0]) if len(sat) > 1 else -1
son = sat[2].split()[0] if len(sat) > 2 else ''
kontrol('birleşik sha256 = be5f6c55…e0605b2',
        akis_sha == 'be5f6c558236ecf928eb6ceaabc8d899d5347a0deeae7949c5c7e3391e0605b2')
kontrol('birleşik satır = 61.547.846', akis_satir == 61_547_846,
        f'{akis_satir:,}')
kontrol('son satır h.insn = 97.099.999', son == '97099999', son)

# 2) koşu günlükleri (TAM yazma — Y356 saha kanıtı)
print('2) koşu günlükleri:')
for ad in ('v424u1_ozet', 'v424u1_olay_yazma', 'v424u1_olay_okuma',
           'v424u1_son_yazma', 'v424u1_son_okuma', 'v424u1_keylog',
           'v424u1_blob_sira', 'v424u1_sayfa_okuma', 'v424u1_sayfa_yazma',
           'v424u1_api_insn', 'v424u1_rdtsc'):
    yol = f'{R}/ham_veri/v393/kosu_v424u1/{ad}.json'
    gz = yol + '.gz'
    if os.path.exists(gz):
        import gzip as g
        d = json.load(g.open(gz, 'rb'))
    elif os.path.exists(yol):
        d = json.load(open(yol))
    else:
        kontrol(f'{ad} var', False)
        continue
    if ad == 'v424u1_olay_yazma':
        kontrol(f'{ad} — İLK kayıttan TAM (Y356)',
                isinstance(d, list) and d and d[0][0] == 1,
                f'{len(d):,} kayıt; ilk insn={d[0][0] if d else None}')
    else:
        kontrol(f'{ad} var', True)

# 3) kaynak-taraflı tamlık (Y336)
print('3) kaynak tamlık:')
kaynaklar = [
    ('DURUM_RAPORU_V424.md', 'DURUM_RAPORU_V424.md'),
    ('v424_kritik_bulgular.json', 'v424_kritik_bulgular.json'),
    ('v424_tamamlanma_analizi.json', 'v424_tamamlanma_analizi.json'),
    ('Yontemler.md', 'Yontemler.md'),
    ('TotalGuided.md', 'TotalGuided.md'),
    ('v393_ciktilar/v424_1b_zemin_testi.json', 'analiz/zemin'),
    ('v393_ciktilar/v424_1c_oncul_statik.json', 'analiz/öncül'),
    ('v393_ciktilar/v424_1d_b111_ongoru.json', 'analiz/b111'),
    ('v393_ciktilar/v424_2b_mob_16m32m.json', 'analiz/2b'),
    ('v393_ciktilar/v424_4a_sing_rdtsc_analiz.json', 'analiz/4a'),
    ('log/v424u1.log', 'log/koşu'),
    ('log/v424_1b.log', 'log/zemin'),
    ('log/v424_2b.log', 'log/2b'),
    ('kampanya/v417_2a_sing_tekbayt.json', 'kampanya/canlı'),
    ('ag/indirme_denemeleri.log', 'ağ'),
]
for rel, etiket in kaynaklar:
    kontrol(f'{etiket} ({rel})', os.path.exists(f'{R}/{rel}'))
bet = [f for f in os.listdir(f'{R}/betikler') if f.startswith('v424_')]
kontrol('betikler/v424_* ≥ 9', len(bet) >= 9, f'{len(bet)} adet')

# 4) içerik spotları
print('4) içerik spotları:')
z = json.load(open(f'{R}/v393_ciktilar/v424_1b_zemin_testi.json'))
kontrol('zemin: 72/72 hepsi eşleşti',
        z['zemin_testi']['hepsi_eslesti'] and
        z['zemin_testi']['izden_eslesen'] == 72)
kontrol('zemin: k0=28 (öncül faz 28 commit)',
        z['zemin_testi']['hizalama_indisi'] == 28)
kontrol('zemin: b101 @#95.061.984 (Y346 öngörüsü)',
        95_061_984 in [c[0] for c in z['iz']['commit_listesi']])
kontrol('zemin: determinizm 32M rc=0',
        z['determinizm_32m']['cmp_rc'] == 0)
kontrol('zemin: rdtsc 30/30 birebir', z['rdtsc']['birebir'] is True)
c1 = json.load(open(f'{R}/v393_ciktilar/v424_1c_oncul_statik.json'))
kontrol('öncül: 28/28 statik', c1['ozet']['statik_eslesti'] == 28)
d1 = json.load(open(f'{R}/v393_ciktilar/v424_1d_b111_ongoru.json'))
kontrol('b111 öngörü: @#97.338.939 crc 0x87dc6c02',
        d1['b111']['ongoru_commit_insn'] == 97_338_939 and
        d1['b111']['ongoru_crc'] == '0x87dc6c02')
b2 = json.load(open(f'{R}/v393_ciktilar/v424_2b_mob_16m32m.json'))
top2 = sum(b2['toplam'].values())
kontrol('2b: 15.999.999 birebir + faz1 eş 32M izi',
        top2 == 15_999_999 and b2['faz1_son']['insn'] == 31_999_999 and
        b2['sapma_sayi'] == 0, f'{top2:,}')
a4 = json.load(open(f'{R}/v393_ciktilar/v424_4a_sing_rdtsc_analiz.json'))
kontrol('4a: 4 blok sınıflandı', len(a4['sonuc']) == 4)
t = json.load(open(f'{R}/v424_tamamlanma_analizi.json'))
kontrol('tamamlanma: MOB 87,4 · SING 76,5 · GENEL 83,0',
        t['mob']['v424'] == 87.4 and t['sing']['v424'] == 76.5 and
        t['genel']['v424'] == 83.0)
y = open(f'{R}/Yontemler.md', encoding='utf-8').read()
kontrol('Yontemler: Y352-Y356 mevcut',
        all(f'YÖNTEM Y{i}' in y for i in range(352, 357)))
rp = open(f'{R}/DURUM_RAPORU_V424.md', encoding='utf-8').read()
for ifade in ('72/72', '35.552.153', '97.338.939', '0x87dc6c02',
              '15.999.999/15.999.999', '210.031', '110/110'):
    kontrol(f'rapor içerir: {ifade}', ifade in rp)

print(f"\nDOĞRULAMA: {len(OK)} OK · {len(HATA)} HATA")
if HATA:
    print('HATALAR:', HATA)
    sys.exit(1)
json.dump({'head': head, 'ok': len(OK), 'hata': len(HATA), 'liste': OK},
          open('/home/z/my-project/work/v393/log/v424_8c_dogrulama.json', 'w'),
          indent=1)
print('→ v424_8c_dogrulama.json')
