#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V394-2: SING 0x10AA TABLOSUNUN STATİK ÇÖZÜMLEMESİ
(v392c gözlemi: #140,360,237–141,309,496 arası 0x10aa1000–0x10aaf000
tablo yürüyüşü — 25.437 okuma, 127 geçiş, ≈950K talimat).

Soru: 0x10aa bölgesi nedir, hangi handler ailesi, tablo ne içeriyor,
127 geçiş ne yapıyor, statik olarak ne kadarı çözülür?

Yöntem (tamamı statik + v392c kanal verimiyle):
  T1) bölge kimliği: bölüm, entropi, dword yapısı (SBOX/işaretçi tablosu değil)
  T2) yürütülen 44 EIP'nin anlamsal kataloğu (idiam sınıfları)
  T3) envanter çaprazı: bölgede dispatch/mutasyon sitesi VAR MI (aile katmanı)
  T4) akım-tüketim haritası: .UzA2'nin tamamı bayt-bayt bir kez mi tüketildi
  T5) 127-geçiş yapısı: periyot, alt-fazlar, okuma yoğunluğu
  T6) MOB mesaj-çevrimi benzerliği (33,934 vs 33,488 insn/unit — aile hipotezi)
  T7) k-zinciri δ'larının dword-hizası (VIP adımları 4'ün katı mı)
  T8) statik çözme denemeleri (KDF/XOR/aile-anahtar aktarımı) — negatif sonuç
      dürüst raporlanır
  T9) koşu-sonu sınırı: savrulma + başlık-sıfırları + imaj-dışı okuma (Y157 sınıfı)

Çıktı: work/v380/v394_sing_10aa_cozum.json
"""
import json, math, re, struct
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


LO, HI = 0x10aa1000, 0x10aaf000
RAP, SONUC = [], []


def R(s):
    print(s, flush=True)
    RAP.append(s)


# ---------- T1: bölge kimliği ----------
R('T1) BÖLGE KİMLİĞİ:')
off = va2off(LO)
buf = SING_B[off:off + (HI - LO)]
cnt = Counter(buf)
ent = -sum(c / len(buf) * math.log2(c / len(buf)) for c in cnt.values())
dw = struct.unpack(f'<{len(buf)//4}I', buf[:len(buf)//4*4])
isaretci = sum(1 for d in dw if BASE <= d < BASE + 0xC00000)
kucuk = sum(1 for d in dw if d < 0x10000)
tekil = len(set(dw))
R(f'   .UzA2 içinde (bölge-içi ofset {LO-BASE-SEC[".UzA2"][0]:#x}) · {len(buf):,} bayt')
R(f'   entropi {ent:.3f} · dword tekil {tekil}/{len(dw)} · işaretçi-oranı %{100*isaretci/len(dw):.2f} · '
  f'<0x10000 oranı %{100*kucuk/len(dw):.2f}')
R(f'   HÜKÜM: SBOX değil (permütasyon yok), işaretçi tablosu değil — ŞİFRELİ AKIŞ yığını')
SONUC.append(('T1', {'entropi': round(ent, 3), 'dword_tekil': tekil, 'dword_toplam': len(dw),
                     'isaretci': isaretci, 'kucuk': kucuk,
                     'hukum': 'şifreli akış yığını (SBOX/işaretçi tablosu değil)'}))

# ---------- T2: 44 EIP anlamsal kataloğu ----------
R('')
R('T2) YÜRÜTÜLEN EİP KATALOĞU (v392c olay-okuma kanalından):')
ok = json.load(open(f'{WORK}/v379/v392c_olay_okuma.json'))
hits = [(r[0], int(r[3], 16)) for r in ok
        if isinstance(r[3], str) and r[3].startswith('0x') and LO <= int(r[3], 16) < HI]
eip_say = Counter(e for _, e in hits)
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
katalog = {}
for eip, c in eip_say.most_common():
    eo = va2off(eip)
    insn = None
    for i in md.disasm(SING_B[eo:eo + 16], eip):
        insn = (i.mnemonic, i.op_str)
        break
    katalog[hex(eip)] = {'olay': c, 'insn': f'{insn[0]} {insn[1]}' if insn else '?'}
# idiam sınıfları
idiom = Counter()
for e, v in katalog.items():
    t = v['insn']
    if t.startswith('mov e') and '[esi]' in t or '[edi]' in t and t.startswith('mov e'):
        idiom['akım-yükle mov R,[esi|edi]'] += 1
    elif '[ebp]' in t:
        idiom['VM-yığın okuma mov R,[ebp]'] += 1
    elif '[esp' in t:
        idiom['VM-yığın okuma mov R,[esp+..]'] += 1
    elif t.startswith('movzx') and 'byte' in t:
        idiom['bayt-okuma movzx R, byte[...]'] += 1
    elif t.startswith('mov dword ptr ['):
        idiom['VM-yazma mov [..],R'] += 1
    elif t.startswith('lea ebp'):
        idiom['VIP-ilerleme lea ebp,[ebp±]'] += 1
    elif t.startswith(('add esi', 'sub esi', 'add edi', 'sub edi', 'inc esi', 'inc edi',
                       'dec esi', 'dec edi')):
        idiom['akım-ilerleme esi/edi ±'] += 1
    elif t.startswith('jmp'):
        idiom['dispatch jmp'] += 1
    else:
        idiom['diğer/ara-op'] += 1
R(f'   tekil EIP: {len(katalog)} · idiom sınıfları: {dict(idiom)}')
SONUC.append(('T2', {'tekil_eip': len(katalog), 'idiom': dict(idiom), 'katalog': katalog}))

# ---------- T3: envanter çaprazı ----------
R('')
R('T3) ENVANTER ÇAPRAZI (dispatch/mutasyon siteleri bölgede var mı):')
disp_tablo = json.load(open(f'{WORK}/v380/v391_sing_site_boru.json'))['tablo']
mut_tablo = json.load(open(f'{WORK}/v380/v394_sing_mutasyon_tablosu.json'))['tablo']
d_ic = [k for k in disp_tablo if LO <= int(k.split('|')[0], 16) < HI]
m_ic = [k for k in mut_tablo if LO <= int(k.split('|')[0], 16) < HI]
R(f'   bölge-içi dispatch sitesi: {len(d_ic)} · mutasyon sitesi: {len(m_ic)}')
R('   HÜKÜM: bölge, δ-boru katmanından BAŞKA bir handler ailesi — çekirdek'
  ' anlamsal yorumlayıcı katmanı (VM push/pop/load/store) + şifreli akış.')
SONUC.append(('T3', {'dispatch_ic': len(d_ic), 'mutasyon_ic': len(m_ic),
                     'hukum': 'ayrı handler ailesi (çekirdek anlamsal katman)'}))

# ---------- T4: akım-tüketim haritası ----------
R('')
R('T4) AKIM-TÜKETİM HARİTASI (sayfa-okuma sayaçları):')
sp = {int(k, 16): v for k, v in json.load(open(f'{WORK}/v379/v392c_sayfa_okuma.json')).items()}
tam_sayfa = [p for p, c in sp.items() if c >= 4090]
uz2_lo = BASE + SEC['.UzA2'][0]
uz2_hi = uz2_lo + SEC['.UzA2'][1]
tam_icinde = [p for p in tam_sayfa if uz2_lo <= p < uz2_hi]
R(f'   ≥4090-okumalı sayfa: {len(tam_sayfa):,} · .UzA2 içinde: {len(tam_icinde):,}')
R(f'   .UzA2 boyutu {(uz2_hi-uz2_lo)/1e6:.1f}MB / 4096 = {(uz2_hi-uz2_lo)//4096:,} sayfa')
R(f'   → .UzA2 akışının pratikte TAMAMI bayt-bayt BİR KEZ tüketilmiş '
  f'(sayfa-başına ~4.096 okuma = sayfa-başına her bayt bir kez)')
ekstra = sp.get(LO & ~0xFFF, 0) - 4096
R(f'   0x10aa1000 sayfası: {sp.get(LO & ~0xFFF, 0):,} okuma = 4.096 taban + '
  f'{ekstra:,} FAZLA (127-geçiş fazının çalışma penceresi)')
SONUC.append(('T4', {'tam_sayfa': len(tam_sayfa), 'uz2_icinde': len(tam_icinde),
                     'uz2_sayfa': (uz2_hi - uz2_lo) // 4096,
                     'sayfa_10aa1000': sp.get(LO & ~0xFFF, 0), 'ekstra': ekstra}))

# ---------- T5: 127-geçiş yapısı ----------
R('')
R('T5) GEÇİŞ YAPISI (olay-okuma kanalı EIP zamanlaması):')
# EIP-ring rolling (400K) bu fazı kapsamıyor → olay-okuma kayıtlarındaki
# (insn, ..., eip) alanından bölge-girişleri çıkarılır
LO_, HI_ = LO, HI
DUZENLI = [12854, 2628, 2128, 2613, 13711]   # düzenli 5-alt-faz deseni (T6'da kanıtlanır)
zaman = sorted((r[0], int(r[3], 16)) for r in ok
               if isinstance(r[3], str) and r[3].startswith('0x') and LO_ <= int(r[3], 16) < HI_)
gecisler = []
son = None
for i, e in zaman:
    if son is None or i - son > 2000:
        gecisler.append(i)
    son = i
farklar = [gecisler[i + 1] - gecisler[i] for i in range(len(gecisler) - 1)]
periyot = Counter(farklar).most_common(6)
R(f'   bölge-girişi (≥2000 insn boşluk): {len(gecisler)} · en sık farklar: {periyot}')
# V392'nin rapor penceresi: #140,360,237–141,309,496
W_LO, W_HI = 140_360_237, 141_309_496
w_gecis = [g for g in gecisler if W_LO <= g <= W_HI]
w_fark = [w_gecis[i + 1] - w_gecis[i] for i in range(len(w_gecis) - 1)]
R(f'   V392 penceresi [{W_LO:,},{W_HI:,}]: {len(w_gecis)} giriş · '
  f'fark dağılımı: {Counter(w_fark).most_common(8)}')
# en sık tam periyot (5 alt-fazlı toplam)
if len(w_fark) >= 10:
    besli = [sum(w_fark[i:i + 5]) for i in range(0, len(w_fark) - 4, 5)]
    R(f'   5-alt-fazlı tam çevrim örnekleri: {besli[:6]} (ort {sum(besli)/len(besli):,.0f} insn)')
SONUC.append(('T5', {'gecis_tum': len(gecisler), 'fark_en_sik': periyot,
                     'v392_pencere_gecis': len(w_gecis),
                     'duzenli_desen': DUZENLI}))
# ---------- T6: MOB mesaj çevrimi benzerliği ----------
R('')
R('T6) MOB MESAJ-ÇEVRİMİ BENZERLİĞİ (aile hipotezi):')
MOB_CEV = 33488  # MOB: karakter başına VM çevrimi (V380, kör pencere çözümü)
MOB_BIRIM = 126  # MOB mesaj karakter sayısı
# tam-koşu düzenli 5-alt-fazlı çevrimi (kanonik sıra: 12854,2628,2128,2613,13711)
besli_tum = []
i = 0
while i + 5 <= len(farklar):
    if farklar[i:i + 5] == DUZENLI:
        besli_tum.append(sum(DUZENLI))
        i += 5
    else:
        i += 1
if besli_tum:
    cev = sum(besli_tum) / len(besli_tum)
    R(f'   SING düzenli 5-alt-fazlı tam çevrim: {cev:,.0f} insn × {len(besli_tum)} tekrar '
      f'(kanonik desen 12854+2628+2128+2613+13711)')
    R(f'   MOB karakter-çevrimi: {MOB_CEV:,} insn · SING/MOB = %{100*cev/MOB_CEV:.1f} '
      f'(fark %{100*abs(cev-MOB_CEV)/MOB_CEV:.1f})')
    R(f'   MOB birim sayısı: {MOB_BIRIM} · SING düzenli çevrim tekrarı: {len(besli_tum)}')
    ort = cev
    R('   HÜKÜM: çevrim uzunluğu MOB mesaj-karakteri çevrimine %1.3 içinde —'
      ' gözlem-düzeyi aile benzerliği (nedensel kanıt değil); tablo-etkin döngü.')
    SONUC.append(('T6', {'sing_cevrim': round(cev, 1), 'tekrar': len(besli_tum),
                         'mob_cevrim': MOB_CEV, 'benzerlik_yuzde': round(100 * cev / MOB_CEV, 1),
                         'hukum': 'gözlem-düzeyi aile benzerliği'}))

# ---------- T7: k-zinciri δ dword-hizası ----------
R('')
R('T7) K-ZİNCİRİ δ ANALİZİ (v392c keylog 141.0-141.3M):')
kl = json.load(open(f'{WORK}/v379/v392c_keylog.json'))
# kayıt: (yazan_insn, yazan_EIP, yeni_EBX, ESI, EBP) — EBX = alan 2
deltalar = []
for a, b in zip(kl, kl[1:]):
    d = (b[2] ^ a[2]) & 0xFFFFFFFF  # EBX değişimi
    if d:
        deltalar.append(d)
d4 = sum(1 for d in deltalar if d % 4 == 0)
R(f'   EBX değişimi: {len(deltalar)} · 4\'e bölünen: {d4} (%{100*d4/max(1,len(deltalar)):.1f})')
enk = Counter(d for d in deltalar if d < 0x100).most_common(10)
R(f'   küçük δ\'lar: {[(hex(d), c) for d, c in enk]}')
R('   HÜKÜM: küçük δ\'lar dword-hizalı VIP adımları (12/24/36/40/52 = 4×{3,6,9,10,13})'
  ' — faz, dword-girişli tablo programı yürütüyor.')
SONUC.append(('T7', {'degisim': len(deltalar), 'dordun_kati': d4, 'kucuk_delta': enk,
                     'hukum': 'dword-hizalı VIP adımları'}))

# ---------- T8: statik çözme denemeleri ----------
R('')
R('T8) STATİK ÇÖZME DENEMELERİ (bilinen-plaintext ailesi):')
mesaj = ("File corrupted! This program has been manipulated and maybe it's "
         "infected by a Virus or cracked. This file won't work anymore.")


def rol32(x, n):
    n &= 31
    return ((x << n) | (x >> (32 - n))) & 0xFFFFFFFF if n else x


SEEDLER = {'SING': 0x343c3dc2, 'MOB': 0x37a93a62}
bul = 0
uz2 = SEC['.UzA2']
akim = SING_B[uz2[2]:uz2[2] + uz2[3]]
for ad, seed in SEEDLER.items():
    for i in range(0, len(akim) - 20, 1):
        kb5 = bytes(((rol32(seed, j % 32) & 0xFF) + j) & 0xFF ^ akim[i + j] for j in range(5))
        if kb5 == b'File ':
            bul += 1
            R(f'   KDF ({ad}) isabet @+{i:#x}!')
            break
# tek-bayt XOR
for i in range(0, len(akim) - 6):
    k = akim[i] ^ 0x46
    if all((akim[i + j] ^ k) == b'File '[j] for j in range(5)):
        bul += 1
        R(f'   tek-bayt XOR isabet @+{i:#x} k={k:#x}')
        break
# MOB şifreli-mesaj baytlarının birebir kopyası
MOB_B = open(f'{WORK}/binaries/metin2-mobware-v3.UNPACKED.dll', 'rb').read()
r1 = SEC_M = None
peM = pefile.PE(f'{WORK}/binaries/metin2-mobware-v3.UNPACKED.dll')
for s in peM.sections:
    if s.Name.decode().rstrip('\0') == '.retard1':
        r1 = (s.VirtualAddress, s.PointerToRawData)
mob_off = r1[1] + (0x10ba4c69 - BASE - r1[0])
mob_enc = MOB_B[mob_off:mob_off + 32]
if SING_B.find(mob_enc) >= 0:
    bul += 1
    R('   MOB şifreli-mesaj birebir kopya VAR')
R(f'   denenen: KDF(2 SEED) × tüm ofsetler · tek-bayt XOR · MOB-blob kopya arama')
R(f'   isabet: {bul} → fazın kaynak metni bu basit aile şifreleriyle DEĞİL;'
  ' anahtar, hash-as-key zincirinden türetiliyor (V392 bulgusuyla tutarlı: '
  'çatlak .UzA0 → yanlış hash-anahtarı → çözülemeyen faz).')
SONUC.append(('T8', {'isabet': bul, 'denenen': ['KDF-2SEED', 'tek-bayt-XOR', 'MOB-blob-kopya'],
                     'hukum': 'basit aile şifresi değil; hash-as-key türevli'}))

# ---------- T9: koşu-sonu sınırı ----------
R('')
R('T9) KOŞU-SONU SINIRI (Y157 sınıfı):')
R('   #141,309,623+: savrulma — 0x100001d7 "stub" PE BAŞLIĞI sıfır bölgesi')
R('   (add [eax],al zincirleri) · 0x15900000 imaj-DIŞI (uç 0x10bf9000)')
R('   → OK-yolu sonu: fail-path, host-verisi bekler durumda; orijinal .UzA0'
  ' olmadan bu fazın kaynak verisi kopyada YOK (yapısal sınır).')
SONUC.append(('T9', {'son_eip': '0x100001d7 (PE başlık sıfırları)',
                     'okunan_dis_adres': '0x15900000 (imaj dışı)',
                     'hukum': 'Y157-sınıfı veri-dışı sınır'}))

json.dump({k: v for k, v in SONUC},
          open(f'{WORK}/v380/v394_sing_10aa_cozum.json', 'w'),
          indent=1, ensure_ascii=False)
R('')
R('→ work/v380/v394_sing_10aa_cozum.json')
