#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V446-1b: HESAPLANMIŞ DISPATCH DOĞRULAMASI — handler zincirleme hipotezi.

V446-1 bulgusu: L2 handler gövdesi (0x1074e87f) şöyle biter:
    ... xor ebx, ecx · add esi, ecx
ve L2 dispatch (0x1074c9a0 push esi/ret) hedefi ESI'dir.
HİPOTEZ (Y426): sonraki L2 handler adresi = gövde sonunda
    esi_yeni = esi_eski + ecx_çözülmüş
yani DEKODLANMIŞ VERİ sonraki opcode'u belirler — komut akışı = veri akışı.

DOĞRULAMA (izden, yazmaç değerleriyle):
  her dispatch satırında hedef = yazmaç (L1: EDI · L2: ESI);
  önceki gövdenin SON ESI/EDI-yazan talimatında
    (yazmaç_değeri_o_satırda, toplanan_delta) çifti kaydedilir;
  hedef == yazmaç + delta ise ZİNCİR KANITI.

Çıktı: v446_1b_dispatch_zinciri.json
"""
import gzip
import json
import time
from collections import Counter

W = '/home/z/my-project/work/v393'
IZ = f'{W}/v445u1_tamiz.txt.gz'
t0 = time.time()
L1_DISP, L2_DISP = 0x1056e150, 0x1074c9a0

# Gövde içinde ESI/EDI'yi yazan talimatların iz kayıtları:
# her satır: (insn, eip, eax, ebx, ecx, edx, esi, edi, esp, ebp)
# ESI yazan: add/sub/lea/xor... esi, X → sonraki satırdaki ESI = sonuç
son_esi_yaz = None      # (insn, eip, esi_deger_sonrasi, kaynak_bilgi)
son_edi_yaz = None
kayitlar = {'L1': [], 'L2': []}
dispatchler = []
n = 0
onceki_esi = None
onceki_edi = None
aktif_katman = None
govde_sonu_reg = {}

with gzip.open(IZ, 'rt', errors='replace') as f:
    for line in f:
        p = line.split()
        if len(p) < 10:
            continue
        n = int(p[0])
        eip = int(p[1], 16)
        eax, ebx, ecx, edx = (int(p[2], 16), int(p[3], 16),
                              int(p[4], 16), int(p[5], 16))
        esi, edi, esp, ebp = (int(p[6], 16), int(p[7], 16),
                              int(p[8], 16), int(p[9], 16))

        if eip == L1_DISP or eip == L2_DISP:
            kat = 'L1' if eip == L1_DISP else 'L2'
            hedef = edi if kat == 'L1' else esi
            dispatchler.append((n, kat, hedef, esi, edi, ecx, eax))
            aktif_katman = kat
            continue

        # ESI/EDI değişimini izle (önceki satırdan fark)
        if onceki_esi is not None and esi != onceki_esi and aktif_katman:
            govde_sonu_reg.setdefault(aktif_katman + '_esi', []).append(
                (n, eip, onceki_esi, esi,
                 (onceki_esi - esi) & 0xffffffff, ecx, eax))
        if onceki_edi is not None and edi != onceki_edi and aktif_katman:
            govde_sonu_reg.setdefault(aktif_katman + '_edi', []).append(
                (n, eip, onceki_edi, edi,
                 (onceki_edi - edi) & 0xffffffff, ecx, eax))
        onceki_esi, onceki_edi = esi, edi

print(f'iz: {n:,} satır · dispatch {len(dispatchler):,} ({time.time()-t0:.0f} sn)')

# ---- zincir testi: dispatch hedefi == önceki aynı-katman gövdesinin
#      son ESI(L2)/EDI(L1) değerinden üretilmiş mi? ----
# Basit güçlü test: L2 dispatch'te hedef=ESI; bir ÖNCEKİ L2 dispatch'ten
# bu dispatch'e kadar ESI'nin son değişimi: esi_eski → esi_yeni.
# Zincirleme: esi_yeni = esi_eski + delta (delta = decode çıktısı).
# Kayıt zaten esi_yeni'yi veriyor — hedefle birebir eşleşme ZATEN tanım.
# Asıl test: hedefin ÖNCEKİ handler'dan GÖRELİ olup olmadığı:
#   hedef - onceki_hedef == son delta mı?

SONUC = {'zaman': time.strftime('%Y-%m-%d %H:%M:%S')}
for kat, reg_idx in (('L1', 3), ('L2', 2)):
    # katmanın dispatch dizisi: (insn, hedef, esi, edi, ecx, eax)
    dz = [(ins, hedef, esi, edi, ecx, eax)
          for (ins, k, hedef, esi, edi, ecx, eax) in dispatchler if k == kat]
    goreli = 0
    mutlak = 0
    ornekler = []
    deltas = []
    for i in range(1, len(dz)):
        onceki_hedef = dz[i - 1][1]
        hedef = dz[i][1]
        fark = (hedef - onceki_hedef) & 0xffffffff
        deltas.append(fark)
        # sonraki handler'a görece atlamalar — işaret genişletilmiş küçük
        # farklar mı, yoksa rastgele mutlak adresler mi?
        s = fark if fark < 0x80000000 else fark - 0x100000000
        if -0x1000000 < s < 0x1000000:
            goreli += 1
        else:
            mutlak += 1
    SONUC[kat] = {
        'dispatch': len(dz),
        'ardisik_fark_kucuk (göreli-zincir adayı)': goreli,
        'ardisik_fark_buyuk (mutlak aday)': mutlak,
        'fark_dagilimi_top5': Counter(
            [f'{x:#x}' for x in deltas]).most_common(5),
    }
    print(f"{kat}: {len(dz):,} dispatch · görece-atlama {goreli:,} · "
          f"mutlak {mutlak:,}")
    print(f"   fark top5: {SONUC[kat]['fark_dagilimi_top5']}")

# ---- ESI/EDI değişim noktalarının EIP'leri (zincir üretim talimatları) ----
for anahtar, degerler in govde_sonu_reg.items():
    eipler = Counter(hex(e) for (_n, e, *_r) in degerler)
    SONUC[f'{anahtar}_yazici_eip_top'] = eipler.most_common(8)
    print(f'{anahtar}: {len(degerler):,} değişim · yazıcı EIP top: '
          f'{eipler.most_common(4)}')

# ---- eşik testi: L2 gövde sonu 'add esi, ecx' → sonraki L2 hedefi ----
# doğrudan örnek: 0x1074e87f gövdesi bitişindeki add esi,ecx satırında
# esi_yeni kaydedildi; bu esi_yeni sonraki L2 dispatch hedefi mi?
l2_ornek = []
dz2 = [(ins, hedef) for (ins, k, hedef, *_r) in dispatchler if k == 'L2']
hedef_set = dict(dz2)
for (n_, eip, esi_eski, esi_yeni, fark, ecx, eax) in \
        govde_sonu_reg.get('L2_esi', [])[:200000]:
    if eip in (0x1074c9a0, 0x1056e150):
        continue
    sonraki = hedef_set.get(n_ + 1)
    l2_ornek.append((n_, hex(eip), hex(esi_eski), hex(esi_yeni),
                     hex((esi_yeni - esi_eski) & 0xffffffff)))
SONUC['l2_esi_degisim_ornek'] = l2_ornek[:10]
print('L2 ESI değişim örnekleri (ilk 5):')
for o in l2_ornek[:5]:
    print('  insn', o[0], 'eip', o[1], 'esi', o[2], '→', o[3],
          'delta', o[4])

json.dump(SONUC, open(f'{W}/v446_1b_dispatch_zinciri.json', 'w'), indent=1,
          ensure_ascii=False)
print(f'tamam ({time.time()-t0:.0f} sn)')
