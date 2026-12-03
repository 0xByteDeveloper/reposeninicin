#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V391-2: EIPS-LOG ÇAPALI İKİNCİ SEGMENT — EL-SIKIŞMA HASH'İNİN TAM ÇÖZÜMÜ.
Bulgu: 0x105824db-0x1060b34f döngüsü = SBOX-tabanlı CRC benzeri hash:
    hash_0 = 0
    hash_{n+1} = ((hash_n >> 8) ^ SBOX[(bayt_n ^ hash_n) & 0xFF]) ^ SBOX[0]
  SBOX = 0x10572628'de 256 dword'luk bire-bir permütasyon.
  0x6426319e sabiti = SBOX[0].
Doğrulama: v378m eips-log (1.653 kayıt @0x105824ee, tam yazmaçlar) —
ardışık kayıt çiftlerinde EDX/ECX/EAX evrimi birebir yeniden üretilir mi?
Ayrıca: hash'i hesaplayan bayt akışının kimliği (ECX göstericileri) +
son hash değerlerinin V379 el-sıkışma sözleşmesiyle karşılaştırması.
"""
import json, struct
import pefile

# --- SBOX ---
MOB = '/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll'
data = open(MOB, 'rb').read()
pe = pefile.PE(MOB)
BASE = 0x10000000
rva = 0x10572628 - BASE
for s in pe.sections:
    if s.VirtualAddress <= rva < s.VirtualAddress + s.Misc_VirtualSize:
        off = s.PointerToRawData + (rva - s.VirtualAddress)
        break
SBOX = [struct.unpack_from('<I', data, off + 4 * i)[0] for i in range(256)]
S0 = SBOX[0]
print(f'SBOX[0] = {S0:#x}  (döngüdeki sabit 0x6426319e ile '
      f"{'EŞLEŞİYOR' if S0 == 0x6426319e else 'FARKLI!'})")

# --- eips log ---
eips = json.load(open('/home/z/my-project/work/v378/v378m_eips_log.json'))
kayitlar = [r for r in eips if r[1] == 0x105824ee]
print(f'eips kayıtları @0x105824ee: {len(kayitlar)}')

# alanlar: [insn, eip, EAX, EBX, ECX, EDX, ESI, EDI, EBP, ESP]
ok_esi, ok_edx, ok_eax, ok_ecx, toplam = 0, 0, 0, 0, 0
hatalar = []
for i in range(len(kayitlar) - 1):
    a, b = kayitlar[i], kayitlar[i + 1]
    if b[0] - a[0] > 60:      # aynı döngü değil (yeni çağrı) — atla
        continue
    toplam += 1
    # ESI evrimi: SBOX[a.ESI & 0xff] → bir sonraki kayıtta index olarak kullanılır
    # EDX evrimi: hash' = (a.EDX >> 8) ^ SBOX[a.ESI & 0xff] ^ S0 == b.EDX
    hash_tahmin = ((a[5] >> 8) ^ SBOX[a[6] & 0xFF] ^ S0) & 0xFFFFFFFF
    if hash_tahmin == b[5]:
        ok_edx += 1
    elif len(hatalar) < 5:
        hatalar.append(('EDX', i, hex(a[5]), hex(hash_tahmin), hex(b[5])))
    # EAX: sayaç azalır
    if (a[2] - 1) & 0xFFFFFFFF == b[2]:
        ok_eax += 1
    # ECX: gösterici artar
    if (a[4] + 1) & 0xFFFFFFFF == b[4]:
        ok_ecx += 1

print(f'\n=== BİREBİR DOĞRULAMA ({toplam} ardışık çift) ===')
print(f'  EDX (hash evrimi): {ok_edx}/{toplam}  {ok_edx/toplam:.1%}')
print(f'  EAX (sayaç):       {ok_eax}/{toplam}')
print(f'  ECX (gösterici):   {ok_ecx}/{toplam}')
if hatalar:
    print('  ilk hatalar:', hatalar)

# --- döngü ÇAĞRILARININ anatomisi: kesintiler nerede, başlangıç/bitiş ---
print('\n=== ÇAĞRI OTURUMLARI (aralık >60 insn = yeni oturum) ===')
oturumlar = []
basla = kayitlar[0]
for i in range(1, len(kayitlar)):
    if kayitlar[i][0] - kayitlar[i - 1][0] > 60:
        oturumlar.append((basla, kayitlar[i - 1]))
        basla = kayitlar[i]
oturumlar.append((basla, kayitlar[-1]))
print(f'oturum sayısı: {len(oturumlar)}')
for k, (a, b) in enumerate(oturumlar):
    uzunluk = sum(1 for r in kayitlar if a[0] <= r[0] <= b[0])
    print(f'  oturum {k}: insn {a[0]:,}→{b[0]:,} · {uzunluk} iterasyon · '
          f'başlangıç EAX(sayaç)={a[2]} · başlangıç hash(EDX)={a[5]:#x} · '
          f'ECX(gösterici)={a[4]:#x} · ilk index ESI={a[6]:#x}')

# --- oturum başlangıcındaki hash=0 mı? (xor edx,edx ile sıfırlanıyor) ---
print('\n=== HASH ÇIKIŞLARI (oturum sonu EDX) ===')
for k, (a, b) in enumerate(oturumlar):
    print(f'  oturum {k}: son hash = {b[5]:#x} · son sayaç = {b[2]}')

# --- V379 sözleşmesiyle karşılaştırma ---
print('\n=== V379 EL-SIKIŞMA SÖZLEŞMESİ ===')
sozlesme = {'EAX': 0, 'EBX': 0x8ab6b572, 'ECX': 0xf36f0eea, 'EDX': 0x28381adf,
            'ESI': 0x10615b63, 'EDI': 0x2f7104, 'EBP': 0x042bb869, 'ESP': 0x2f705c}
print(f'  beklenen değerler: {sozlesme}')
# eips kayıtlarında bu değerler geçiyor mu?
for ad, deger in sozlesme.items():
    alan = {'EAX': 2, 'EBX': 3, 'ECX': 4, 'EDX': 5, 'ESI': 6, 'EDI': 7, 'EBP': 8, 'ESP': 9}[ad]
    n = sum(1 for r in kayitlar if r[alan] == deger)
    if n:
        print(f'  {ad}={deger:#x}: eips-logda {n} kez geçiyor')

json.dump({'sbox_adres': '0x10572628', 'sbox0': hex(S0),
           'algoritma': 'hash_{n+1} = ((hash_n >> 8) ^ SBOX[(bayt ^ hash_n) & 0xFF]) ^ SBOX[0]',
           'dogrulama': {'cift': toplam, 'edx_birebir': ok_edx,
                         'eax_birebir': ok_eax, 'ecx_birebir': ok_ecx},
           'oturumlar': [{'insn_bas': a[0], 'insn_son': b[0], 'iterasyon':
                          sum(1 for r in kayitlar if a[0] <= r[0] <= b[0]),
                          'hash_son': hex(b[5])} for a, b in oturumlar]},
          open('/home/z/my-project/work/v380/v391_elsikisma_hash.json', 'w'), indent=1)
print('\n→ work/v380/v391_elsikisma_hash.json')
