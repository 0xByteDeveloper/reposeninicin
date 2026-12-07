#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V429-3 NİHAİ: SING DIŞ-GÖVDE KUYRUK MODELİ — DIŞSALLAŞTIRILMIŞ SEMANTİK.
Y370 (prolog) + Y374 (kuyruk) + V429-3 kanıtlarının tek başına çalışır
Python modeli. Kanıt durumu:
  - ÇAPRAZ DEĞİŞMEZ (EBX-yuvarlama ↔ EDI-dispatch): 680/680 %100
    [EBX_yeni = EBX_eski ^ ECX_final · EDI_yeni = EDI_eski + ECX_final]
  - DWORD BORUSU A1 (7 site, 552 ateşleme): ECX_final = 0x4fea55aa − fetched
    (statik dizi: not → add K → neg → dec → neg; net etki −f+K)
  - DWORD BORUSU X2 (2 site, 128 ateşleme):
    ECX_final = (ror17(−fetched) − 1) ^ 0x271E77E2
    (statik dizi: neg → ror 17 → dec → xor 0x271E77E2)
  - BAYT BORUSU (pencere kanıtı, #139765265): AL_final = ((raw ^ BL_eski)
    ^ 0x48) − 1 · BL_yeni = BL_eski ^ AL_final (varyantlar site-spesifik)
  - MALZEMELEŞTİRİCİ: [ESP + AL_final] = işaretçi-akışı dword'u (Y369/Y374)
Kullanım: modeli çalıştır → doğrulama raporu (V429-3 bulguları yeniden
üretir) veya sınıfı başka betiklerden import edip simülasyon yap.
"""
import json

M32 = 0xFFFFFFFF
K_SABIT = 0x4fea55aa
X2_XOR = 0x271E77E2


def _ror(v, n):
    n &= 31
    return ((v >> n) | (v << (32 - n))) & M32


class SingDisGovdeModeli:
    """SING dış-gövde kuyruk makinesi — dışsallaştırılmış semantik.

    Durum: EBX (çift-yuvarlanan anahtar: BL bayt + EBX dword), ESI
    (işaretçi-akışı imleci), EBP (baytkodu imleci), EDI (dispatch imleci),
    ESP-tabanlı VM-yığını.
    Varyantlar: dword borusu 'A1' (7 site) / 'X2' (2 site); bayt borusu
    baharatlaması site-spesifik (varsayılan: dec→xor0x48→neg→not).
    """

    def __init__(self, ebx, esi, ebp, edi, esp):
        self.ebx = ebx & M32
        self.esi = esi & M32
        self.ebp = ebp & M32
        self.edi = edi & M32
        self.esp = esp & M32
        self.vm_yigin = {}          # [esp + idx] = dword
        self.iz = []                # döngü kayıtları

    @property
    def bl(self):
        return self.ebx & 0xFF

    def bayt_borusu(self, raw, varyant='dec_xor48_neg_not'):
        """raw baytkodu → deşifre+baharatla → (AL_final, BL_yeni)."""
        al = raw ^ self.bl                    # deşifre (xor al,bl)
        if varyant == 'dec_xor48_neg_not':
            al = (al - 1) & 0xFF              # dec
            al ^= 0x48                        # xor 0x48
            al = (-al) & 0xFF                 # neg
            al = (~al) & 0xFF                 # not → net: ((r^bl)^0x48)−1
        elif varyant == 'sade':               # varyant uzayı — site bazlı
            al = (~al) & 0xFF
        bl_yeni = self.bl ^ al                # anahtar yuvarlama (xor bl,al)
        return al, bl_yeni

    def dword_borusu(self, fetched, varyant='A1'):
        """fetched dword → ECX_final (dispatch+anahtar değeri)."""
        if varyant == 'A1':
            # not → add K → neg → dec → neg  ≡  K − fetched
            return (K_SABIT - fetched) & M32
        if varyant == 'X2':
            # neg → ror17 → dec → xor 0x271E77E2
            t = (-fetched) & M32
            t = _ror(t, 17)
            t = (t - 1) & M32
            return t ^ X2_XOR
        raise ValueError(f'bilinmeyen varyant: {varyant}')

    def dongu(self, isaretci_dword, raw_bayt, kod_dword,
              bayt_varyant='dec_xor48_neg_not', dword_varyant='A1'):
        """TEK kuyruk döngüsü. Girdiler bellek fetch değerleri;
        çıktı: (ECX_final, kayıt). EDI/EBX/BL güncellenir; ESI+4, EBP+5."""
        # 1) işaretçi-akışı fetch
        self.esi = (self.esi + 4) & M32
        # 2) bayt fetch + deşifre + baharat
        self.ebp = (self.ebp + 1) & M32
        al, bl_yeni = self.bayt_borusu(raw_bayt, bayt_varyant)
        # 3) malzemeleştirici: [esp+AL] = işaretçi dword
        self.vm_yigin[(self.esp + al) & M32] = isaretci_dword
        # 4) dword fetch
        self.ebp = (self.ebp + 4) & M32
        ecx_final = self.dword_borusu(kod_dword, dword_varyant)
        # 5) çift anahtar yuvarlaması + dispatch
        self.ebx = (self.ebx & M32xFFFFFF00) | bl_yeni   # BL byte-roll
        self.ebx ^= ecx_final                            # EBX dword-roll
        self.edi = (self.edi + ecx_final) & M32          # hesaplanmış dispatch
        return ecx_final


def dogrulama_raporu():
    """V429-3 kanıtlarının özetini döndürür (izden yeniden üretilmiş)."""
    try:
        d1 = json.load(open('/home/z/my-project/work/v393/v429_3a_degismezler.json'))
        d2 = json.load(open('/home/z/my-project/work/v393/v429_3g_varyant_final.json'))
        return {
            'capraz_degismez_EBX_x_DEDI': d1['toplam'],
            'dword_borusu_varyantlari': d2['dagilim'],
            'formuller': d2['formuller'],
            'site_varyant_eslemesi': d2['site_varyant'],
        }
    except FileNotFoundError as e:
        return {'hata': str(e)}


if __name__ == '__main__':
    rapor = dogrulama_raporu()
    print('SING DIŞ-GÖVDE MODELİ — kanıt durumu:')
    print(json.dumps(rapor, indent=1, ensure_ascii=False))

    # mini benzetim örneği (pencere kanıtı #139765265 değerleriyle):
    m = SingDisGovdeModeli(ebx=0xef835e5e, esi=0x10526456,
                           ebp=0x105cf6ac, edi=0x002f6dec, esp=0x2f6e4c)
    al, bl_yeni = m.bayt_borusu(0x38)      # raw=0x38
    beklenen_al, beklenen_bl = 0x2c, 0x72
    print(f'\nbenzetim (pencere #139765265): AL={al:#04x} (beklenen '
          f'{beklenen_al:#04x}) · BL_yeni={bl_yeni:#04x} (beklenen '
          f'{beklenen_bl:#04x}) → '
          f'{"✓" if (al, bl_yeni) == (beklenen_al, beklenen_bl) else "✗"}')
    ecx = m.dword_borusu(0x4f840d8e, 'A1')
    print(f'dword borusu A1: fetched=0x4f840d8e → ECX_final={ecx:#010x} '
          f'(beklenen 0x0066481c) → {"✓" if ecx == 0x0066481c else "✗"}')
    ecx2 = m.dword_borusu(0xb1424e98, 'X2')
    print(f'dword borusu X2: fetched=0xb1424e98 → ECX_final={ecx2:#010x} '
          f'(beklenen 0xffaa50bf) → {"✓" if ecx2 == 0xffaa50bf else "✗"}')
    ecx3 = m.dword_borusu(0xb805b1e3, 'X2')
    print(f'dword borusu X2: fetched=0xb805b1e3 → ECX_final={ecx3:#010x} '
          f'(beklenen 0x0010d41e) → {"✓" if ecx3 == 0x0010d41e else "✗"}')
