#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V408-1g: SVM PROGRAMININ TAM REKONSTRÜKSİYONU — izden kesin program.

İz olaylarından (formülden bağımsız KESİN değerlerle) 76 VM adımının tablosu:
  adım_k = (bayt_slot [0-15], dword_decoded, esi_geçiş_Δ, esi_yeni,
            taşınan_değer EDX, vm_yazım_hedefi)

SVM dili (rekonstrüksiyon):
  - bayt/4 = hedef slot (0-15) — [esp+slot*4]'e EDX yazılır (taşıma)
  - dword (GECİŞ) = ESI'ye işaretli ekleme → sonraki zincir
  - dword (DEĞER) = [ebp]'ye yazılan anlık değer
  - [ebp] geri okuma (0x105f6b25/0x1059f944 ailesi) → EDX → sonraki taşımada kullanılır
"""
import json

olaylar = json.load(open('/home/z/my-project/work/v387/v408_izp_olaylar.json'))
tet = json.load(open('/home/z/my-project/work/v387/v408k2_izp_tetik.json'))

# olayları insn sırasına kore
olaylar.sort(key=lambda o: o['insn'])

def isn(x):
    return x - 0x100000000 if x >= 0x80000000 else x

# adımları kur: bayt-okuma tetiği (size=1) başına; dword'lar ve olaylar eşlenir
# basit model: olay akışında XOR-bayt + XOR-dword + ANAHTAR + ESI/VM_YAZIN sırası
adimlar = []
cur = None
for o in olaylar:
    t = o['tip']
    if t == 'XOR' and o['hedef'] == 'al':
        cur = dict(bayt_xor_ara=o['decoded'], insn_bayt=o['insn'], ebx=o['ebx_ani'])
    elif t == 'XOR' and cur is not None:
        cur['dword_xor_ara'] = o['decoded']
        cur['insn_dword'] = o['insn']
        cur['ebx_dword'] = o['ebx_ani']
        cur['xor_eip'] = o['eip']
    elif t == 'ANAHTAR_GUNCELLE' and cur is not None:
        cur.setdefault('anahtar_dx', []).append(o['ebx_once'] ^ o['ebx_sonra'])
    elif t == 'ESI_ILERLE' and cur is not None:
        cur['esi_delta'] = isn((o['esi_sonra'] - o['esi_once']) & 0xFFFFFFFF)
        cur['esi_yeni'] = o['esi_sonra']
        adimlar.append(cur)
        cur = None
    elif t == 'VM_YAZIN' and cur is not None and 'esp + eax' in o['hedef']:
        eax, ebx, ecx, edx = o['deger_siradaki']
        cur['slot'] = eax // 4 if eax % 4 == 0 else -1
        cur['tasinan_edx'] = edx
    elif t == 'VM_YAZIN' and cur is not None:
        cur.setdefault('deger_yazim', []).append(
            (o['hedef'][:24], o['deger_siradaki']))
    elif t == 'CRC_GERI_OKU' and cur is not None:
        cur['ebp_okunan_edx'] = o['okunan']

# nihai bayt: slot hesaplandı (eax/4) — xor-ara'dan dönüşüm izden;
# bayt nihai değeri vm_yazin eax'ı zaten (slot*4)
print(f"rekonstrükte adım: {len(adimlar)}")
print("\n=== SVM PROGRAMI — İLK 30 ADIM (kesin iz değerleri) ===")
print(f"{'#':>4} {'baytXOR':>8} {'slot':>4} {'edx taşınan':>11} "
      f"{'dwordXOR':>10} {'esi Δ':>11} {'ESI_yeni':>10}")
for i, a in enumerate(adimlar[:30]):
    print(f"{i:>4} 0x{a.get('bayt_xor_ara',0):>06x} {a.get('slot','?'):>4} "
          f"0x{a.get('tasinan_edx',0):>09x} 0x{a.get('dword_xor_ara',0):>08x} "
          f"{a.get('esi_delta','?'):>11} 0x{a.get('esi_yeni',0):>08x}")

# slot kullanım istatistikleri
from collections import Counter
slotlar = Counter(a['slot'] for a in adimlar if 'slot' in a)
print(f"\nslot kullanımı: {dict(sorted(slotlar.items()))}")
print(f"slot bilgisi olan adım: {sum(slotlar.values())}/{len(adimlar)}")

# ESI zinciri tutarlılığı: adım k'nin esi_yeni == adım k+1'in esi_once (izden)
# (olaylarda esi_once kayıtlı değil ama ESI_ILERLE zinciri ardışık kontrol)
esi_olay = [o for o in olaylar if o['tip'] == 'ESI_ILERLE']
zincir_ok = sum(1 for i in range(len(esi_olay)-1)
                if esi_olay[i]['esi_sonra'] == esi_olay[i+1]['esi_once'])
print(f"ESI zinciri ardışık-tutarlı: {zincir_ok}/{len(esi_olay)-1}")

# değer-yazım adımları (dword → [ebp])
deger_adim = [a for a in adimlar if a.get('deger_yazim')]
print(f"\ndeğer-yazımlı adım: {len(deger_adim)}")
for a in deger_adim[:6]:
    print(f"  #{a['insn_dword']:,} dword_xor_ara=0x{a['dword_xor_ara']:08x} → {a['deger_yazim']}")

json.dump(adimlar, open('/home/z/my-project/work/v387/v408_svm_programi.json', 'w'),
          default=lambda x: hex(x) if isinstance(x, int) else x, indent=1)
print("\n→ work/v387/v408_svm_programi.json")
