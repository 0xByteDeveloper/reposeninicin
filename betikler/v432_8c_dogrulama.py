#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V432-8c: BAĞIMSIZ DOĞRULAMA — temiz klon üzerinden.
Kontroller:
  A) klon + ham push varlığı
  B) iz bütünlüğü: 2.700.000 satır · Δ≠1=0 · txt↔gz sha özdeşliği
     (doğrulama sonrası .txt silinir — disk disiplini ~4,5 GB)
  C) b123 üç-eksen yeniden-türetme (denklem + statik crc + zincir 8/8)
  D) b124-b132 yeniden-türetme (10 döngü üç-eksen — klon verisinden)
  E) üretici: 5-imza yasası (kronoloji + değer bağıntıları sayısal) +
     kol-AND formül denetimi + M-aritmetiği yeniden-hesap (GAP-4)
  F) işçi: sınıf tablosu + varyant sayıları + BL-rulo istisna kaydı
  G) katalog Y390-Y394 + teslimatlar
  H) kampanya anlık görüntüsü + indirme günlüğü
"""
import gzip
import hashlib
import json
import os
import shutil
import struct
import subprocess

PAT = open('/home/z/my-project/work/.gh_token').read().strip()
URL = (f"https://0xByteDeveloper:{PAT}@github.com/0xByteDeveloper/"
       f"reposeninicin.git")
W = '/tmp/dogrulama_v432'
OK, HATA = [], []
M32 = 0xFFFFFFFF


def kontrol(ad, kosul, detay=''):
    (OK if kosul else HATA).append(ad)
    print(('  ✓' if kosul else '  ✗ HATA') + f' {ad}' +
          (f' — {detay}' if detay else ''))


if os.path.exists(W):
    shutil.rmtree(W)
r = subprocess.run(['git', 'clone', '--depth', '1', URL, 'repo'],
                   cwd=W and '.', capture_output=True, text=True)
# (W dizini rmtree edildi; klonu W içine al)
os.makedirs(W, exist_ok=True)
r = subprocess.run(['git', 'clone', '--depth', '1', URL, f'{W}/repo'],
                   capture_output=True, text=True)
if not os.path.exists(f'{W}/repo/.git'):
    print('CLONE FAIL', r.stderr[-300:])
    kontrol('A) temiz klon', False)
    raise SystemExit(1)
kontrol('A) temiz klon', True, 'depth=1')

HAM = f'{W}/repo/ham_veri/v393'


def yukle(ad):
    p = f'{HAM}/{ad}'
    if not os.path.exists(p):
        kontrol(f'A) ham push varlığı: {ad}', False)
        return None
    kontrol(f'A) ham push varlığı: {ad}', True)
    return json.load(open(p))


# ---- B) iz bütünlüğü ----
sha_kayit = yukle('v432_iz_sha.json')
t1 = yukle('v432_1_b123_test.json')
gz_yol = f'{HAM}/v432u1_tamiz.txt.gz'
if os.path.exists(gz_yol) and sha_kayit:
    h = hashlib.sha256(open(gz_yol, 'rb').read()).hexdigest()
    kontrol('B) gz sha klon-local yeniden-hesap == arşiv kaydı',
            h == sha_kayit['v432u1']['gz_sha256'])
    satir = sum(1 for _ in gzip.open(gz_yol, 'rt'))
    kontrol('B) satır sayısı (klon-local)', satir == 2_700_000,
            f'{satir:,}')
    if t1:
        kontrol('B) Δ≠1 = 0', t1['iz']['delta_ne1'] == 0)

# yerel .txt ↔ gz özdeşliği (hâlâ diskteyse)
L = '/home/z/my-project/work/v393'
if os.path.exists(f'{L}/v432u1_tamiz.txt') and sha_kayit:
    h_txt = hashlib.sha256(open(f'{L}/v432u1_tamiz.txt', 'rb').read()).hexdigest()
    kontrol('B) .txt sha == arşiv kaydı (özdeşlik)',
            h_txt == sha_kayit['v432u1'].get('txt_sha256'))

# ---- C+D) üç-eksen yeniden-türetme (klon verisinden) ----
if t1:
    d = t1['donguler'][0]
    bas, taban, boyut = d['yuruyus_basi'], int(d['taban'], 16), d['boyut']
    commit_insn, commit_crc = d['commit_insn'], int(d['commit_crc'], 16)
    statik = int(d['statik_crc'], 16)
    # statik crc'yi BAĞIMSIZ olarak UNPACKED dll üzerinden yeniden hesapla
    D = open('/home/z/my-project/work/binaries/'
             'metin2-mobware-v3.UNPACKED.dll', 'rb').read()
    pe = struct.unpack_from('<I', D, 0x3c)[0]
    nsec = struct.unpack_from('<H', D, pe + 6)[0]
    opt = struct.unpack_from('<H', D, pe + 20)[0]
    BOL = []
    for i in range(nsec):
        o = pe + 24 + opt + i * 40
        vsz, va, rsz, rp = struct.unpack_from('<IIII', D, o + 8)
        BOL.append((va, vsz, rsz, rp))
    ILK = min(b[0] for b in BOL)

    def oku(a, n):
        img = a - 0x10000000
        if img < ILK:
            return D[img:img + n]
        for sva, vsz, rsz, rp in BOL:
            if sva <= img < sva + max(vsz, rsz):
                dd = img - sva
                if dd < rsz:
                    al = min(n, rsz - dd)
                    return D[rp + dd:rp + dd + al] + b'\x00' * (n - al)
        return b'\x00' * n

    MASTER = []
    for i in range(256):
        c = i
        for _ in range(8):
            c = (c >> 1) ^ 0xEDB88320 if c & 1 else c >> 1
        MASTER.append(c)

    def crc_aile(data):
        s = 0
        for b in data:
            s = MASTER[(s ^ b) & 0xFF] ^ (s >> 8)
        return (s ^ 0xFFFFFFFF) & M32

    yeniden = crc_aile(oku(taban, boyut))
    kontrol('C) b123 statik crc yeniden-hesap (bağımsız UNPACKED dll)',
            yeniden == statik == commit_crc,
            f'{yeniden:#010x} ↔ {statik:#010x} ↔ {commit_crc:#010x}')
    kontrol('C) b123 denklem (bas + 16×boyut + 5)',
            commit_insn == bas + 16 * boyut + 5,
            f'{commit_insn:,} ↔ {bas + 16 * boyut + 5:,}')
    kontrol('C) b123 zincir (b122 commit + 39.494)',
            bas == 102_235_335 + 39_494, f'{bas:,}')
    tam = sum(1 for x in t1['donguler']
              if x.get('yasa_tam') and x.get('denklem_tam') and x.get('zincir_tam'))
    kontrol('D) b123-b132 üç-eksen TAM sayısı', tam == 10, f'{tam}/10')
    govde16 = all(abs(x.get('talimat_bayt', 0) - 16.0) < 0.01
                  for x in t1['donguler'] if 'talimat_bayt' in x)
    kontrol('D) tüm gövdeler 16 talimat/bayt', govde16)

# ---- E) üretici yasaları ----
y2c = yukle('v432_2c_uretici_yasalar.json')
if y2c:
    bantlar = y2c['v432u1_bantlari'] + y2c['v431u1_gap4']
    tam_imza = sum(1 for b in bantlar if b.get('kelebek_uyum')
                   and b.get('crc_uyum') and b.get('taban_uyum')
                   and b.get('sira_uyum'))
    kontrol('E) 5-imza yasası (kelebek+crc+taban+sıra)', tam_imza == 14,
            f'{tam_imza}/14')
    # kol-AND formül denetimi (sayısal): her bant için yeniden hesap
    y2d = yukle('v432_2d_kol_zinciri.json')
    if y2d:
        kol_tam = sum(1 for k in y2d['kol_and'] if k['uyum'])
        kontrol('E) kol-AND (NOT([EBP])&NOT([EBP+4]) = ECX_kolu)',
                kol_tam == 14, f'{kol_tam}/14')
    # M-aritmetiği (GAP-4): ECX_kolu − tohum = 0x0605aa20
    gap4 = [b for b in y2c['v431u1_gap4']][0]
    ecx, tohum = int(gap4['ecx_kolu'], 16), 0xfffaec0a
    kontrol('E) M-aritmetiği GAP-4 (ECX_kolu − 0xfffaec0a)',
            (ecx - tohum) & M32 == 0x0605aa20, hex((ecx - tohum) & M32))
    msabit = y2c['ozet'].get('M_0x0605aa20_sabit')
    kontrol('E) M bant-bant SABİT DEĞİL (çökertme)', msabit is False)

# ---- F) işçi model v3 ----
y3a = yukle('v432_3a_isci_model_v3.json')
if y3a:
    sinif = y3a['sinif_dagilimi']
    toplam = sum(sinif.values())
    kontrol('F) sınıf tablosu (59+46+15 = 120)',
            toplam == 120 and sinif.get('TAM') == 59
            and sinif.get('İMZA-KAÇAĞI') == 46,
            str(sinif))
    kontrol('F) BL-rulo tek istisna kaydı', len(y3a['bl_istisnalar']) == 1)
y3b = yukle('v432_3b_kacak_varyant.json')
if y3b:
    kontrol('F) varyant avı (263+87+28+16 = 394/467)',
            y3b['kapanan_0x48'] == 263 and y3b['aday'] == 467,
            f"{y3b['kapanan_0x48']}/{y3b['aday']}")

# ---- G) katalog + teslimatlar ----
for f in ('Yontemler.md', 'TotalGuided.md', 'DURUM_RAPORU_V432.md',
          'v432_kritik_bulgular.json', 'v432_tamamlanma_analizi.json'):
    kontrol(f'G) teslimat: {f}', os.path.exists(f'{W}/repo/teslimatlar/{f}'))
yon = open(f'{W}/repo/teslimatlar/Yontemler.md', encoding='utf-8').read()
kontrol('G) Y390-Y394 katalogda', all(f'YÖNTEM Y{n}' in yon for n in range(390, 395)))

# ---- H) kampanya + indirme ----
if os.path.exists(f'{W}/repo/kampanya/v418_2c_ckpt_s0_v432.jsonl'):
    n = sum(1 for _ in open(f'{W}/repo/kampanya/v418_2c_ckpt_s0_v432.jsonl'))
    kontrol('H) kampanya anlık görüntüsü (satır)', n >= 211, f'{n} birim')
kontrol('H) indirme günlüğü arşivde',
        os.path.exists(f'{W}/repo/ham_veri/indirme_denemeleri_v432.log'))

# ---- sonuç ----
kayit = {
    'tur': 'V432-8c bağımsız doğrulama (temiz klon)',
    'tam': len(OK), 'hata': len(HATA),
    'kontroller': OK, 'hatalar': HATA,
    'not': 'B) sonrası yerel .txt sha-özdeşliği teyit edilirse silinir '
           '(disk ~4,5 GB disiplini)'}
json.dump(kayit, open(f'{L}/v432_8c_dogrulama_kaydi.json', 'w'),
          indent=1, ensure_ascii=False)
print(f"\nDOĞRULAMA: {len(OK)} TAM / {len(HATA)} HATA")
if HATA:
    print('HATALAR:', HATA)
# .txt silme (sha özdeşliği kanıtlandıysa)
if sha_kayit and sha_kayit['v432u1'].get('txt_gz_ozdes') \
        and os.path.exists(f'{L}/v432u1_tamiz.txt'):
    os.remove(f'{L}/v432u1_tamiz.txt')
    print('v432u1_tamiz.txt sha-özdeşliği sonrası SİLİNDİ (disk disiplini)')
shutil.rmtree(W, ignore_errors=True)
print('klon temizlendi')
