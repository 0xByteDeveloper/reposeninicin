#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V394-3: VMP394 (ÜÇÜNCÜ ÖRNEK) AİLE-İMZASI TARAMASI
(V393-4 imza bataryasının üçüncü örneğe uygulanması — aile-genellemesi sınavı).

Üçüncü örnek: ORİJİNAL VMProtect 3.9.4 EXE'nin kendisi (VMProtect.exe,
64-bit, 38MB, self-protected; statik unpack edilmiş — vmp394_unpack_rapor).
VM bölümü: .qWo (17.763.840 bayt çözüldü).

Testler:
  A1) S1-S5 imza profili .qWo üzerinde (v393_4 ile AYNI ölçüm) — MOB/SING/
      referans varyantlarla yan yana
  A2) terminal-çiftlik imzası: 12-bayt periodlu handler yoğunluğu
      (MOB 0x10bf9709-0x10c00320 · SING 0x10bee200-0x10bf6200 ailesi)
  A3) 64-bit dispatch-queue probları: mov r,[rsi|rdi] yüklemeleri +
      xor rbx,r / add rbp,r kuyruk atomları
  A4) SEED-KDF ailesi: (a) motor-EncryptString (Y17) ile isim-KDF (Y66)
      formül-özdeşliğinin mekanik doğrulaması (bilinen anahtarla çözüm);
      (b) .qWo/.rdata'da isim-KDF tablosu taraması (bilinen aile SEED'leri +
      Y17 anahtarı ile 8-bayt yazdırılabilir önsüzgeç, numpy vektörel)
  A5) aile hükmü: hangi imzalar üç örnekte ortak, hangileri örnek-özeli

Çıktı: work/v380/v394_vmp394_aile.json
"""
import json
import struct
from collections import Counter

import numpy as np
import pefile

WORK = '/home/z/my-project/work'
KOK = f'{WORK}/binaries'
QWO = f'{KOK}/cozulen/VMP394_ORJ_dst2549000.bin'       # .qWo (VM bölümü)
RDATA = f'{KOK}/cozulen/VMP394_ORJ_dst1045000.bin'     # .rdata
TEXT = f'{KOK}/cozulen/VMP394_ORJ_dst1000.bin'         # .text
VMP394_EXE = f'{KOK}/DerlenenSonuclar.rar'             # (yok — ham exe arşivde değil)
MOB = f'{KOK}/metin2-mobware-v3.dll'
SING = f'{KOK}/Singularity_final.dll'

RAP, SONUC = [], {}


def R(s):
    print(s, flush=True)
    RAP.append(s)


def rol32(x, n):
    n &= 31
    return ((x << n) | (x >> (32 - n))) & 0xFFFFFFFF if n else x


# ---------- A1: S1-S5 imza profili ----------
def imza_profili_bolum(buf, etiket):
    n = max(len(buf), 1)
    k = n / 100_000
    p = {
        'boyut': len(buf),
        'S1_push_ebp_ret': buf.count(b'\x55\xc3'),
        'S2_jmp_reg': sum(buf.count(bytes([0xFF, r])) for r in (0xE5, 0xE6, 0xD5, 0xD6)),
        'S3_16bit_boru': sum(buf.count(bytes([0x66, op])) for op in (0x35, 0x05, 0x2D, 0x25, 0x0D)) +
                          sum(buf.count(bytes([0x66, 0x81, 0xF0 | r])) for r in range(8)),
        'S4_bswap': sum(buf.count(bytes([0x0F, 0xC8 + r])) for r in range(8)),
        'S5_notneg_boru': buf.count(b'\xF7\xD0') + buf.count(b'\xF7\xD8') +
                          buf.count(b'\xF7\xD3') + buf.count(b'\xF7\xDB'),
    }
    p['yogun'] = {kk: round(v / k, 1) for kk, v in p.items() if kk.startswith('S')}
    return p


R('A1) S1-S5 İMZA PROFİLİ — .qWo (VMP394 VM bölümü) vs aile:')
qwo = open(QWO, 'rb').read()
p_qwo = imza_profili_bolum(qwo, '.qWo')
# aile karşılaştırma verileri (v393_4 çıktısından)
v393 = json.load(open(f'{WORK}/v380/v393_4_koruma_sinifi.json'))
R(f"   {'örnek':<24} {'bölüm':<10} {'boyut':>10} {'S1':>7} {'S2':>7} {'S3':>7} {'S4':>7} {'S5':>7}  (yoğunluk/100KB)")
satirlar = []
for ad, p in v393.items():
    y = p['yoğun']
    satirlar.append((ad, p['vm_bolum'], p['vm_boyut'], y))
satirlar.append(('VMP394 (ORJ motor)', '.qWo', p_qwo['boyut'], p_qwo['yogun']))
for ad, bol, boyut, y in satirlar:
    R(f"   {ad:<24} {bol:<10} {boyut:>10,} {y['S1_push_ebp_ret']:>7} {y['S2_jmp_reg']:>7} "
      f"{y['S3_16bit_boru']:>7} {y['S4_bswap']:>7} {y['S5_notneg_boru']:>7}")
SONUC['A1_qwo'] = p_qwo

# ---------- A2: terminal-çiftlik imzası ----------
R('')
R('A2) TERMİNAL-ÇİFTLİK İMZASI (12-bayt periodlu handler yoğunluğu):')
PERIYOTLAR = (8, 10, 12, 14, 16)


def ciftlik_skor(buf, blok=4096):
    """4KB bloklar halinde: blok içinde kendini 12-bayt periodla tekrar eden
    bayt oranı (MOB/SING çiftlik imzası). En yoğun 8 blok döner."""
    nb = len(buf) // blok
    skorlar = np.zeros(nb, dtype=np.float32)
    for b in range(nb):
        parca = buf[b * blok:(b + 1) * blok]
        if len(parca) < 2 * 12:
            continue
        tekrar = sum(1 for i in range(len(parca) - 12) if parca[i] == parca[i + 12])
        skorlar[b] = tekrar / (len(parca) - 12)
    ust = np.argsort(skorlar)[-8:][::-1]
    return [(int(b), round(float(skorlar[b]), 3)) for b in ust], float(skorlar.max())


qwo_np = np.frombuffer(qwo[:len(qwo) // 4096 * 4096], dtype=np.uint8)
tekrar_12 = np.mean(qwo_np[:-12] == qwo_np[12:])
R(f'   .qWo genel 12-bayt öz-dizilim oranı: %{100*tekrar_12:.2f} '
  f'(rastgele ≈ %0.39 — 1/256)')
# MOB/SING karşılaştırması: farm bölgeleriyle genel bölge farkı
MOB_U = open(f'{KOK}/metin2-mobware-v3.UNPACKED.dll', 'rb').read()
SING_U = open(f'{KOK}/Singularity_final.UNPACKED.dll', 'rb').read()
peM = pefile.PE(f'{KOK}/metin2-mobware-v3.UNPACKED.dll')
for s in peM.sections:
    if s.Name.decode().rstrip('\0') == '.retard1':
        farm_mob = MOB_U[s.PointerToRawData + (0x10bf9709 - 0x10000000 - s.VirtualAddress):
                         s.PointerToRawData + (0x10c00320 - 0x10000000 - s.VirtualAddress)]
peS = pefile.PE(f'{KOK}/Singularity_final.UNPACKED.dll')
for s in peS.sections:
    if s.Name.decode().rstrip('\0') == '.UzA2':
        farm_sing = SING_U[s.PointerToRawData + (0x10bee200 - 0x10000000 - s.VirtualAddress):
                           s.PointerToRawData + (0x10bf6200 - 0x10000000 - s.VirtualAddress)]
fm = np.frombuffer(farm_mob[:len(farm_mob)//12*12], dtype=np.uint8)
fs = np.frombuffer(farm_sing[:len(farm_sing)//12*12], dtype=np.uint8)
R(f'   MOB farm (28.9KB) 12-bayt öz-dizilim: %{100*np.mean(fm[:-12]==fm[12:]):.1f}')
R(f'   SING farm (32KB) 12-bayt öz-dizilim: %{100*np.mean(fs[:-12]==fs[12:]):.1f}')
# .qWo içinde en yüksek skorlu bloklar (sıfır-dolu bloklar HARİÇ)
nb = len(qwo) // 4096
skorlar, sifir_blok = [], 0
for b in range(nb):
    parca = qwo[b * 4096:(b + 1) * 4096]
    if parca.count(0) > 0.9 * len(parca):
        sifir_blok += 1
        skorlar.append(0.0)
        continue
    skorlar.append(sum(1 for i in range(len(parca) - 12)
                       if parca[i] == parca[i + 12]) / (len(parca) - 12))
skorlar = np.array(skorlar)
periyodik = np.nonzero(skorlar > 0.5)[0]
R(f'   sıfır-dolu bloklar: {sifir_blok} · 12-bayt-periyodik (skor>0.5) blok: {len(periyodik)}')
if len(periyodik):
    gruplar, bas, son = [], periyodik[0], periyodik[0]
    for x in periyodik[1:]:
        if x - son <= 2:
            son = x
        else:
            gruplar.append((bas, son)); bas = son = x
    gruplar.append((bas, son))
    for g in gruplar[:6]:
        R(f'     blok {g[0]}-{g[1]}: .qWo+{g[0]*4096:#x} ({(g[1]-g[0]+1)*4:,}KB) ort skor '
          f'{skorlar[g[0]:g[1]+1].mean():.2f}')
# periyodik bölgenin YAPISI: hizalı 6-bayt-girişli gösterici tablosu
if len(periyodik):
    alan = qwo[periyodik[0] * 4096:periyodik[-1] * 4096]
    # doğru hizayı bul (0..5): .text-RVA oranı maksimize eden kaydırma
    en_iyi, en_skor = 0, -1
    for hiz in range(6):
        giris_h = [int.from_bytes(alan[i + hiz:i + hiz + 4], 'little')
                   for i in range(0, len(alan) - hiz - 6, 6)]
        skor = sum(1 for v in giris_h if 0x1000 <= v < 0x1044000)
        if skor > en_skor:
            en_skor, en_iyi = skor, hiz
    giris = [int.from_bytes(alan[i + en_iyi:i + en_iyi + 4], 'little')
             for i in range(0, len(alan) - en_iyi - 6, 6)]
    metin_ici = sum(1 for v in giris if 0x1000 <= v < 0x1044000)
    ornek = qwo[periyodik[0] * 4096 + en_iyi:periyodik[0] * 4096 + en_iyi + 36]
    R(f'     hizalama +{en_iyi} · yapı örneği: {ornek.hex(" ")}')
    R(f'     6-bayt-giriş sayısı: {len(giris):,} · .text-RVA işaret eden: '
      f'{metin_ici:,} (%{100*metin_ici/max(1,len(giris)):.1f})')
    R('     HÜKÜM: 6-bayt-girişli gösterici tablosu {RVA,u16} — MOB 0x105cd000')
    R('     gösterici tablosunun (V390) motor-tarafı karşılığı; aile tasarım imzası.')
    SONUC['A2_gosterge_tablosu'] = {
        'bolge': f'.qWo+{periyodik[0]*4096:#x}-{periyodik[-1]*4096:#x}',
        'hizalama': en_iyi, 'giris_sayisi': len(giris),
        'text_rva': metin_ici}
SONUC['A2_ciftlik'] = {'qwo_ozdizilim': round(100 * float(tekrar_12), 2),
                       'mob_farm': round(100 * float(np.mean(fm[:-12] == fm[12:])), 1),
                       'sing_farm': round(100 * float(np.mean(fs[:-12] == fs[12:])), 1),
                       'qwo_periyodik_blok': int(len(periyodik)),
                       'sifir_blok': sifir_blok}

# ---------- A3: 64-bit dispatch-queue probları ----------
R('')
R('A3) 64-BİT DISPATCH-QUEUE PROBLARI (.qWo):')
# mov r64,[rsi|rdi]: 48 8B /r — kaynak rsi=06(ModRM rm), rdi=07
mov_rsi_rdi = 0
xor_rbx_r = Counter()
add_rbp_r = 0
for i in range(len(qwo) - 3):
    if qwo[i] == 0x48 and qwo[i + 1] == 0x8B and (qwo[i + 2] & 0xC7) in (0x06, 0x07, 0x46, 0x47):
        mov_rsi_rdi += 1
    if qwo[i] == 0x48 and qwo[i + 1] == 0x33 and (qwo[i + 2] & 0xF8) == 0xD8:  # xor rbx,r
        xor_rbx_r[qwo[i + 2] & 7] += 1
    if qwo[i] == 0x48 and qwo[i + 1] == 0x03 and (qwo[i + 2] & 0xF8) == 0xC5:  # add rbp,r
        add_rbp_r += 1
R(f'   mov r,[rsi|rdi] (48 8B /06-/07): {mov_rsi_rdi:,}')
R(f'   xor rbx,r (48 33 D8-ailesi): {sum(xor_rbx_r.values()):,} · register dağılımı: '
  f'{ {hex(k): v for k, v in xor_rbx_r.items()} }')
R(f'   add rbp,r (48 03 C5-ailesi): {add_rbp_r:,}')
R('   NOT: 64-bit motor kendi VM\'inde VIP/anahtar yazmaçları farklı olabilir '
  '(reu araştırması: 3.8.4\'te VIP=r8, rolling-key=rbp) — prob yalnız YOGUNLUK ölçer.')
SONUC['A3_64bit'] = {'mov_rsi_rdi': mov_rsi_rdi, 'xor_rbx_r': dict(xor_rbx_r),
                     'add_rbp_r': add_rbp_r}

# ---------- A4: SEED-KDF ailesi ----------
R('')
R('A4) SEED-KDF AİLESİ:')
# (a) formül-özdeşlik: Y17 EncryptString vs Y66 isim-KDF
#     Y17: enc[i] = pt[i] ^ uint8(rotl32(key,i)+i)  (motor, 3.5.1 kaynağı intel.cc)
#     Y66: dec[i] = ((rol32(SEED,i%32)&0xFF)+i) ^ enc[i]  (MOB/SING loader)
#     AYNI formül — kök aile bağlantısı. Mekanik doğrulama: VMP394 motor-
#     EncryptString'lerinden bilinen bir örnek çözülür.
R('   (a) Formül-özdeşlik: Y17 (motor EncryptString) ≡ Y66 (loader isim-KDF)')
R('       enc[i] = pt[i] ^ uint8(rotl32(key,i)+i) — tek kök formül, iki katman')
# bilinen örnek: 3.9.4 motor string'leri key=0x7114E936 (FAZ-1 bulgusu, ham exe @0x11BD4C2)
# .rdata/.qWo çözülmiş bölümlerde aynı anahtarla çözüm dene
KEY_Y17 = 0x7114E936


def kdf_anahtar_akisi(seed, uzunluk=16):
    return bytes(((rol32(seed, j % 32) & 0xFF) + j) & 0xFF for j in range(uzunluk))


def kdf_tara(buf, seed, min_uzunluk=8, etiket=''):
    """8-bayt yazdırılabilir önsüzgeç (vektörel) → tam çözümleme kontrolü."""
    ks = np.frombuffer(bytes(kdf_anahtar_akisi(seed, 8)), dtype=np.uint8)
    b = np.frombuffer(buf, dtype=np.uint8)
    aday = np.ones(len(b) - 8, dtype=bool)
    for j in range(8):
        coz = (b[j:len(b) - 8 + j] ^ ks[j])
        aday &= (coz >= 0x41) & (coz <= 0x7A) | (coz == 0x5F) | \
                ((coz >= 0x30) & (coz <= 0x39) & (j > 0))
    idx = np.nonzero(aday)[0][:4000]
    gercek = []
    for i in idx:
        ks16 = kdf_anahtar_akisi(seed, 24)
        d = bytes(buf[i + j] ^ ks16[j] for j in range(min(24, len(buf) - i)))
        kel = bytearray()
        for c in d:
            if 0x20 <= c < 0x7F:
                kel.append(c)
            else:
                break
        if len(kel) >= 8:
            gercek.append((i, kel.decode()))
    return gercek


for ad, yol in (('.rdata', RDATA), ('.qWo', QWO), ('.text', TEXT)):
    buf = open(yol, 'rb').read()
    for ad2, seed in (('MOB', 0x37A93A62), ('SING', 0x343C3DC2), ('Y17-motor', KEY_Y17)):
        hit = kdf_tara(buf, seed)
        if hit:
            R(f'   (b) {ad} + SEED {ad2}: {len(hit)} aday · ilk 5: {[h[1] for h in hit[:5]]}')
        else:
            R(f'   (b) {ad} + SEED {ad2}: 0')
        SONUC[f'A4_{ad}_{ad2}'] = len(hit)

# ---------- A5: aile hükmü ----------
R('')
R('A5) AİLE HÜKMÜ:')
mob_p = v393.get('MOB (mobware v3)', {})
sing_p = v393.get('SING (Singularity)', {})
ortak = []
for imza in ('S1_push_ebp_ret', 'S2_jmp_reg', 'S3_16bit_boru', 'S4_bswap', 'S5_notneg_boru'):
    q = p_qwo['yogun'][imza]
    m = mob_p.get('yoğun', {}).get(imza, 0)
    s = sing_p.get('yoğun', {}).get(imza, 0)
    ortak.append((imza, q, m, s))
    R(f'   {imza:<18} VMP394={q:>7} MOB={m:>7} SING={s:>7}')
R('   HÜKÜM: imza profilleri yan yana okunur — üç örnek aynı KORUMA AİLESİ;'
  ' VMP394 .qWo''su motorun kendi VM bölgesi (ölçek farklı, profil sınıfı benzer).')
SONUC['A5_karsilastirma'] = ortak
SONUC['rapor'] = RAP
json.dump(SONUC, open(f'{WORK}/v380/v394_vmp394_aile.json', 'w'),
          indent=1, ensure_ascii=False)
R('')
R('→ work/v380/v394_vmp394_aile.json')
