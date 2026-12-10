#!/usr/bin/env python3
# v475_5_icine_bakma.py — "İçine bak" kampanyası (V475)
# Üç hedefin DECODE bölümlerinde içerik analizi:
#   (a) lisans penceresi izleri (lisans/license/hwid/serial/key/auth...)
#   (b) ImGui menü/form içerikleri (Dear ImGui işaretleri + menü etiketleri)
#   (c) SendAttackPacket / paket gönderimi izleri
#   (d) pointer/pattern-scan altyapısı (joker desen dizeleri, imza tarama)
#   (e) oyun bağlantıları (metin2, istemci modülleri)
import sys, os, re, json, struct
from collections import Counter
sys.path.insert(0, '/home/z/my-project')
from vmp394.pe32 import PE32
from vmp394.asama_lzma import lzma_asamasi
from vmp394 import kb as kb_modul

KOK = '/home/z/my-project'
HEDEFLER = {
    'MOB (metin2-mobware-v3.dll)':
        os.path.join(KOK, 'work/binaries/metin2-mobware-v3.dll'),
    'SING (Singularity_final.dll)':
        os.path.join(KOK, 'work/binaries/Singularity_final.dll'),
    'SING2 (Singularity.vmp.dll)':
        os.path.join(KOK, 'work/binaries/Singularity.vmp.dll'),
}

LISANS_DESEN = re.compile(
    rb'(?i)(lisans|license|hwid|serial|activat|registr|expire|trial|'
    rb'authenticat|sifre|password|'
    rb'login|token|subscribe|key\s*invalid|wrong\s*key|'
    rb'enter\s*key|paste\s*key|demo\s*expired|days\s*left)')
IMGUI_DESEN = re.compile(
    rb'(?i)(imgui|dear\s*imgui|ImGui|\.ini.*imgui|imgui\.ini)')
ATTACK_DESEN = re.compile(
    rb'(?i)(sendattackpacket|attackpacket|sendattack|attackstream|'
    rb'sendpacket|packet\s*send|attacksync|attack\s*request)')
# joker-desen dizeleri: "48 8B ?? " biçimi (ASCII pattern imzaları)
PATTERN_DESEN = re.compile(
    rb'(?:[0-9A-Fa-f]{2}[\s\?]){6,}[0-9A-Fa-f\?]{2}')
OYUN_DESEN = re.compile(
    rb'(?i)(metin2|metin\s*ii|yang|mobware|singularity|hack|cheat|'
    rb'wallhack|aimbot|speedhack|fishbot|farmbot|combo|onehit|'
    rb'vacuum|teleport|injector|bypass|anti.?cheat)')


def dizeleri_bul(veri, desen, tampon=48, limit=40):
    bulundu = []
    for m in desen.finditer(veri):
        s = max(0, m.start() - 4)
        e = min(len(veri), m.end() + tampon)
        # NUL-sonlu okunabilir bağlam
        parc = veri[s:e]
        metin = parc.decode('utf-8', errors='replace')
        metin = re.sub(r'[^\x20-\x7e]+', ' ', metin).strip()
        bulundu.append(metin[:90])
        if len(bulundu) >= limit:
            break
    return bulundu


def utf16_dizeleri(veri, desen):
    """UTF-16LE dizeleri de tara (Windows API'leri geniş-karakter)."""
    try:
        genis = veri.decode('utf-16-le', errors='ignore')
    except Exception:
        return []
    return [m.group(0)[:70] for m in desen.finditer(genis.encode(
        'utf-8', errors='ignore'))][:15]


sonuc = {}
for ad, yol in HEDEFLER.items():
    veri = open(yol, 'rb').read()
    pe = PE32(veri)
    kb = kb_modul.kb_yukle()
    akislar, _det, _k = lzma_asamasi(pe, kb)
    tum = b''.join(akislar.values())
    ham = b''.join(veri[blg.ham:blg.ham + blg.rsz] for blg in pe.bolumler
                   if blg.rsz and blg.va not in akislar)
    kapsam = tum + ham
    r = {
        'boyut_decode': len(tum),
        'lisans': sorted(set(dizeleri_bul(kapsam, LISANS_DESEN)))[:25],
        'imgui': sorted(set(dizeleri_bul(kapsam, IMGUI_DESEN)))[:15],
        'attack': sorted(set(dizeleri_bul(kapsam, ATTACK_DESEN)))[:15],
        'oyun_menü': sorted(set(dizeleri_bul(kapsam, OYUN_DESEN)))[:40],
        'pattern_aday': len(PATTERN_DESEN.findall(kapsam)),
    }
    sonuc[ad] = r
    print(f"\n{'='*74}\n{ad} — decode {len(tum):,} B + ham {len(ham):,} B")
    print(f"  LİSANS izleri ({len(r['lisans'])}):")
    for s in r['lisans'][:12]:
        print(f"    · {s}")
    print(f"  IMGUI izleri ({len(r['imgui'])}):")
    for s in r['imgui'][:8]:
        print(f"    · {s}")
    print(f"  ATTACK/paket izleri ({len(r['attack'])}):")
    for s in r['attack'][:8]:
        print(f"    · {s}")
    print(f"  OYUN/menü dizeleri ({len(r['oyun_menü'])}):")
    for s in r['oyun_menü'][:25]:
        print(f"    · {s}")
    print(f"  pattern-scan dizeleri (joker desen adayı): {r['pattern_aday']}")

json.dump(sonuc, open(os.path.join(KOK, 'out/v475/icine_bakma.json'), 'w',
                      encoding='utf-8'), ensure_ascii=False, indent=1)
print("\nJSON → out/v475/icine_bakma.json")
