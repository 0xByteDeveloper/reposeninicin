#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V404-1d: YÜRÜYÜŞ KUYRUĞU HARİTASI + çatlak-aday elemesinin resmileştirilmesi.
Sonuç: dispatch-kuyruğu talimat düzeyinde çözüldü; son-iki-slot (V402 teorem
kapsamı) dışındaki TÜM slotlar dispatch'e bağlı; tohum kanalı v404a ile elendi.
Çıktı: work/v380/v404_catlak_elemesi.json"""
import json
import struct

WORK = '/home/z/my-project/work'

# ---- slot kuyruğu bayt değerleri (dosyadan) ----
PACKED = open(f'{WORK}/binaries/metin2-mobware-v3.dll', 'rb').read()
BASE = 0x10000000


def rva2off(rva):
    if 0x550000 <= rva < 0x550000 + 0x6b0400:
        return 0x400 + (rva - 0x550000)
    return None


kuyruk = [
    # (insn, adres, boyut, eip) — v403a img2 + REGRING zaman çizelgesi
    (128_066_270, 0x10615b8f, 1, 0x10561da7, False),
    (128_066_293, 0x10615b8b, 4, 0x106b870e, False),
    (128_066_319, 0x10615b87, 4, 0x10b75026, False),
    (128_066_351, 0x10615b83, 4, 0x1078d650, False),
    (128_066_384, 0x10615b82, 1, 0x10bc3f87, False),
    (128_066_407, 0x10615b7e, 4, 0x1069f446, False),
    (128_066_430, 0x10615b7d, 1, 0x105811aa, False),
    (128_066_454, 0x10615b79, 4, 0x105811f3, False),
    (128_066_500, 0x10615b75, 4, 0x105eb924, False),
    (128_066_531, 0x10615b74, 1, 0x106130b8, False),
    (128_066_561, 0x10615b70, 4, 0x10be9ebb, False),
    (128_066_594, 0x10615b6c, 4, 0x1069fd1b, False),
    (128_066_624, 0x10615b6b, 1, 0x106b6780, True),   # son dispatch'ten SONRA
    (128_066_646, 0x10615b67, 4, 0x106b67b9, True),   # son dispatch'ten SONRA
]

print("=== YÜRÜYÜŞ KUYRUĞU — SLOT TABLOSU (dosya değerleriyle) ===")
kayit = []
for (n, va, sz, eip, sonrasi) in kuyruk:
    off = rva2off(va - BASE)
    deger = PACKED[off] if sz == 1 else struct.unpack_from('<I', PACKED, off)[0]
    bagim = 'serbest (dispatch YOK sonra)' if sonrasi else 'dispatch-bağlı'
    print(f"  #{n:,} [0x{va:08x}] sz={sz} = 0x{deger:08x} eip=0x{eip:08x} — {bagim}")
    kayit.append(dict(insn=n, adres=hex(va), boyut=sz, deger=hex(deger),
                      eip=hex(eip), dispatch_sonrasi=sonrasi))

sonuc = {
    'gorev': 'V404-1 çatlak-yerelleştirme',
    'tohum_kanali': {
        'hukum': 'KATI — elendi',
        'kanit': 'v404a öngörü-koşusu: PATCH [0x106d4d51]=0x49c181da (Δ=+1) → '
                 'tohum 0x10615fe1 (keylog BİREBİR) → ilk dispatch iniş '
                 '0x10bb2287+0x3aa36ad3=0x4b5e8d5a → FETCH-UNMAPPED @#128,056,268 '
                 '(adres+talimat-no öngörüyle BİREBİR); offline cetvel 13/13 Δ imaj-dışı',
        'digest_bolgesi': '[0x10b87ebf, 0x10b88142) — 643 bayt byte-yürüyüşü; '
                          'herhangi bir değişim akümülatörü → tohumu kaydırır → crash',
    },
    'kuyruk_yapisi': {
        'son_icerik_dispatch': '#128,066,614 → 0x106b6767 (V402 tabanı-handler)',
        'sonrasi_serbest_slotlar': ['[0x10615b6b] (bayt, 0x27)',
                                    '[0x10615b67] (dword, 0x33bfb47d)'],
        'hukum': 'serbest slotlar = V402 teorem kapsamı TAM: bayt 0/256 tasarım; '
                 'dword tek-çözüm 0xdb0b1de0 → hedef 0xb33e0ddf eşlenmemiş',
    },
    'elemeler': [
        {'kanal': '[0x106d4d51] tohum-girdi (4B)', 'etki': 'tohum kayması → 1. iniş imaj-dışı',
         'kanit': 'v404a öngörü-doğrulama BİREBİR + 13/13 offline'},
        {'kanal': 'digest [0x10b87ebf,0x10b88142) (643B)', 'etki': 'akümülatör → tohum kayması',
         'kanit': 'tohum kanalı katı (v404a türevi)'},
        {'kanal': 'akış dword pozisyonları', 'etki': 'dispatch kayması → crash',
         'kanit': 'V402 43/43 bağlaşım + v402a öngörü-koşu'},
        {'kanal': 'son dword slot [0x10615b67]', 'etki': 'anahtar+iniş bağlaşık',
         'kanit': 'V402 teorem: tek çözüm eşlenmemiş hedef'},
        {'kanal': 'son bayt slot [0x10615b6b]', 'etki': 'iniş imaj-içi ama anahtar tasarım ulaşmaz',
         'kanit': 'V402: 0/256'},
        {'kanal': 'kuyruk ortası slotları (dispatch-bağlı)', 'etki': 'tek-yama crash riski; '
         'tasarım-evreni çoklu-yama', 'kanit': 'V401 v401f + E-tablolar özel-CRC → dürüst sınır'},
    ],
    'hukum': 'ÇATLAK YALNIZ kuyruk slot-zincirinde çoklu-bayt değişiklik olarak yaşayabilir; '
             'tohum kanalı tamamen elendi. Tam atıf orijinal dosya gerektirir '
             '(UC id=40993; elitepvpers 5149223; metin2hub 3096; 4metin.ro t804; '
             'SING: elitepvpers 5248669 RODNIA).',
    'kuyruk_slotlari': kayit,
}
json.dump(sonuc, open(f'{WORK}/v380/v404_catlak_elemesi.json', 'w'),
          indent=1, ensure_ascii=False)
print("\n→ work/v380/v404_catlak_elemesi.json yazıldı")
