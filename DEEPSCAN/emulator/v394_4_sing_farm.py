#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V394-4: SING TERMİNAL-ÇİFTLİĞİNİN STATİK KARŞILIĞI
(MOB'un farm kapanış dersinin SING'e taşınması).

MOB dersi (V393-3): farm'ın 21 runtime okuması ANAHTAR DEĞİLDİ — kod-fetch.
SING taşıma sorusu: v392c doğal akışı SING çiftliğine (0x10bee200-0x10bf6200)
giriyor mu, giriyorsa ne yapıyor, farm'ın statik envanterdeki karşılığı ne?

F1) farm sayfa-okuma muhasebesi (taban süpürme + ekstra)
F2) farm yürütme izi (EIP-ring) — hangi handler'lar, kaç talimat
F3) farm handler anlamsal kataloğu (tam gövdeler — yazar/anahtar-evrimi idiomları)
F4) dinamik-dispatch bağlantısı: V394-1 süpürmesinin 'jmp esi/edi' ile kırılan
    adayları farm'a mı düşüyor (statik yürüyüşçünün izleyemediği kanal)
F5) MOB dersi hükmü: farm = anahtar malzemesi mi, kod mu, yazar-handler ailesi mi

Çıktı: work/v380/v394_sing_farm.json
"""
import json, re, struct
from collections import Counter
import capstone
import pefile

WORK = '/home/z/my-project/work'
BASE = 0x10000000
SING_DOSYA = f'{WORK}/binaries/Singularity_final.UNPACKED.dll'
SING_B = open(SING_DOSYA, 'rb').read()

_pe = pefile.PE(SING_DOSYA)
SEC = {}
for s in _pe.sections:
    SEC[s.Name.decode().rstrip('\0')] = (s.VirtualAddress, s.Misc_VirtualSize,
                                         s.PointerToRawData, s.SizeOfRawData)


def va2off(va):
    rva = va - BASE
    for nm, (v0, vs, ptr, rs) in SEC.items():
        if v0 <= rva < v0 + max(vs, rs):
            return ptr + (rva - v0)
    return None


FARM_LO, FARM_HI = 0x10bee200, 0x10bf6200
RAP, SONUC = [], {}


def R(s):
    print(s, flush=True)
    RAP.append(s)


md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)

# ---------- F1: sayfa-okuma muhasebesi ----------
R('F1) FARM SAYFA-OKUMA MUHASEBESİ (v392c):')
sp = {int(k, 16): v for k, v in json.load(open(f'{WORK}/v379/v392c_sayfa_okuma.json')).items()}
farm_sayfalar = [p for p in sorted(sp) if FARM_LO & ~0xFFF <= p < (FARM_HI + 0xFFF) & ~0xFFF]
ekstra_top = 0
for p in farm_sayfalar:
    e = sp[p] - 4096
    ekstra_top += max(0, e)
    R(f'   {p:#x}: {sp[p]:,} okuma (taban 4.096 + {e:+,} ekstra)')
R(f"   toplam ekstra veri-okuma: {ekstra_top:,} (0x10bee000/0x10bef000 sayfalarında "
  f"yoğun) — taban süpürme dışında farm verisi OKUNUYOR (MOB'da ekstra 0 idi)")
SONUC['F1'] = {'sayfalar': {hex(p): sp[p] for p in farm_sayfalar},
               'ekstra_toplam': ekstra_top}

# ---------- F2: yürütme izi ----------
R('')
R('F2) FARM YÜRÜTME İZİ (v392c EIP-ring):')
KAYIT = re.compile(r'^#(\d+) 0x([0-9a-f]+): (.*)$')
farm_insns = []
for line in open(f'{WORK}/v379/v392c_olay_ring.txt'):
    m = KAYIT.match(line.strip())
    if m and FARM_LO <= int(m.group(2), 16) < FARM_HI:
        farm_insns.append((int(m.group(1)), int(m.group(2), 16), m.group(3)))
R(f"   farm içinde yürütülen talimat: {len(farm_insns)} · insn aralığı: "
  f"{farm_insns[0][0]:,} - {farm_insns[-1][0]:,}" if farm_insns else "   yürütme YOK")
tekil_eip = sorted(set(e for _, e, _ in farm_insns))
R(f'   tekil EIP: {len(tekil_eip)} → {[hex(e) for e in tekil_eip[:12]]}')
# farm'a giriş anındaki bağlam (önceki ring kayıtları)
if farm_insns:
    ilkg = farm_insns[0][0]
    R(f'   ilk farm talimatı #{ilkg:,} — 0x10aa tablo-yürüyüşü penceresi içinde '
      f'(140.36M-141.31M): {140_360_237 <= ilkg <= 141_309_496}')
SONUC['F2'] = {'talimat': len(farm_insns), 'tekil_eip': [hex(e) for e in tekil_eip],
               'ilk': farm_insns[0][0] if farm_insns else None,
               'son': farm_insns[-1][0] if farm_insns else None}

# ---------- F3: handler anlamsal kataloğu ----------
R('')
R("F3) FARM HANDLER KATALOĞU (yürütülen EIP'lerden tam gövdeler):")
katalog = {}
for eip in tekil_eip[:14]:
    off = va2off(eip)
    if off is None:
        continue
    satirlar = []
    for i in md.disasm(SING_B[off:off + 90], eip):
        satirlar.append(f'{i.mnemonic} {i.op_str}')
        if len(satirlar) >= 12:
            break
    katalog[hex(eip)] = satirlar
    R(f'   --- {eip:#x} ---')
    for s_ in satirlar[:10]:
        R(f'      {s_}')
# idiom sayımı (yürütülen gövdelerde)
idiom = Counter()
for satirlar in katalog.values():
    for t in satirlar:
        if t.startswith('xor ebx,'):
            idiom['anahtar-evrimi xor ebx,R'] += 1
        elif t.startswith('mov dword ptr [esi') or t.startswith('mov dword ptr [edi'):
            idiom['akım-geri-yazma mov [esi|edi],R'] += 1
        elif 'dword ptr [esi]' in t and t.startswith('mov e'):
            idiom['akım-yükleme mov R,[esi|edi]'] += 1
        elif t.startswith('sub esi') or t.startswith('add esi') or t.startswith('sub edi') \
                or t.startswith('add edi') or t.startswith('inc esi') or t.startswith('dec esi'):
            idiom['akım-ilerleme'] += 1
        elif t.startswith('mov e') and '[ebp]' in t:
            idiom['VM-yığın [ebp]'] += 1
        elif t.startswith('cmp b') or t.startswith('test s') or t.startswith('xor c') \
                or t.startswith('cmp s'):
            idiom['16-bit D-ailesi karşılaştırma'] += 1
R(f'   idiom dağılımı: {dict(idiom)}')
SONUC['F3'] = {'katalog': katalog, 'idiom': dict(idiom)}

# ---------- F4: dinamik-dispatch bağlantısı ----------
R('')
R('F4) DİNAMİK-DISPATCH BAĞLANTISI (V394-1 kırılma sınıfları → farm):')
v394_1 = json.load(open(f'{WORK}/v380/v394_sing_mutasyon_tablosu.json'))['istatistik']
kir = v394_1['kirilma_nedenleri']
jmp_reg = kir.get('jmp-esi', 0) + kir.get('jmp-edi', 0) + kir.get('jmp-ebx', 0) + \
    kir.get('jmp-ebp', 0)
R(f'   statik yürüyüşçüde jmp-reg ile kırılan aday: {jmp_reg} '
  f'(jmp-esi {kir.get("jmp-esi",0)} · jmp-edi {kir.get("jmp-edi",0)} · '
  f'jmp-ebp {kir.get("jmp-ebp",0)} · jmp-ebx {kir.get("jmp-ebx",0)})')
R('   → farm handler''ları statik doğrusal yürüyüşle ULAŞILAMAZ sınıfta; '
  "yalnız dinamik dispatch (jmp esi/edi) girer. v392c'nin 46 talimatı bu "
  "kanalın CANLI kanıtı.")
# farm handler'ının kendi jmp zinciri: 0x10bee246 → 0x105387ef → ?
def zincir(va, derinlik=6):
    gorunen = []
    for _ in range(derinlik):
        off = va2off(va)
        if off is None:
            gorunen.append(f'{va:#x} (dosya-dışı)')
            break
        for i in md.disasm(SING_B[off:off + 32], va):
            gorunen.append(f'{i.address:#x}: {i.mnemonic} {i.op_str}')
            if i.mnemonic == 'jmp' and re.match(r'^0x[0-9a-f]+$', i.op_str):
                va = int(i.op_str, 16)
                break
            break
    return gorunen
R('   farm handler''ı jmp-zinciri (0x10bee246''dan):')
for s_ in zincir(0x10bee246):
    R(f'      {s_}')
SONUC['F4'] = {'jmp_reg_kirilan': jmp_reg, 'kirilma': kir,
               'ornek_zincir': zincir(0x10bee246)}

# ---------- F5: MOB dersi hükmü ----------
R('')
R('F5) MOB DERSİ HÜKMÜ:')
R("   MOB: farm okumaları = kod-fetch, anahtar DEĞİL (21/21 statik-eşit).")
R("   SING: farm AYNI DEĞİL — (1) sayfa-okuma ekstraları var (+4.1K); (2) farm")
R("   handler'ları YÜRÜTÜLDÜ (46 talimat, fail-path son fazı); (3) gövdeler")
R("   anahtar-evrimi (xor ebx,ecx) + akım-geri-yazma (mov [esi],ecx) + 16-bit")
R("   D-ailesi içeriyor — farm = DİNAMİK-ULAŞILIR YAZAR-HANDLER AİLESİ.")
R("   Ortak aile noktası: her iki örnekte de farm 'anahtar deposu' değil,")
R("   KOD (handler) bölgesi — MOB'da kod-fetch, SING'de yazar-handler yürütme.")
R("   Sınır notu: 46 talimat yalnız fail-path'te görüldü; OK-yolunda farm'ın")
R("   rolü bu kopyada gözlenemez (orijinal .UzA0 gereksinimi — V392 hükmü).")
SONUC['F5'] = {'hukum': 'farm = dinamik-ulaşılır yazar-handler ailesi (kod, anahtar deposu değil); '
                        'fail-path''te 46 talimat yürütüldü; OK-yolu rolü bu kopyada veri-dışı',
               'mob_ders': "kod-fetch (anahtar değil) — SING'de yazar-yürütme varyantı"}
SONUC['rapor'] = RAP
json.dump(SONUC, open(f'{WORK}/v380/v394_sing_farm.json', 'w'),
          indent=1, ensure_ascii=False)
R('')
R('→ work/v380/v394_sing_farm.json')
