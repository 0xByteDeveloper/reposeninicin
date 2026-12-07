#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V430-3 NİHAİ: SING İÇ-ÇEVRİM HANDLER SEMANTİĞİ — dışsallaştırılmış model v2.
V429-3h modelinin genişletilmesi + düzeltmesi:
  DÜZELTME (Y381): V429-3a 'çapraz değişmez' totolojikti (yanlış sütun:
  r[6]=ESP; add anında ESP ve EBX değişmez → EBX^0==EBX). Gerçek kanıt
  V430-3c: EBX@add ^ ECX_final = gövde-içi rulo-öncesi EBX — 680/680.
  YENİ (41-talimat basit gövde tam çözümü — talimat seviyesi):
    1. işaretçi dword fetch [ESI], ESI+=4
    2. bayt fetch [EBP]+1 → raw
    3. xor al,bl → x = raw ^ BL
    4. baharat: dec → xor 0x48 → neg → not  ⟹ AL = ((x−1)^0x48)−1
    5. BL-roll: BL ^= AL
    6. malzemeleştirici: [ESP+AL] = işaretçi dword
    7. dword fetch [EBP]+4 → f
    8. dword borusu: not → add 0x4fea55aa → neg → dec → neg
       ⟹ ECX_final = 0x4fea55aa − f   (A1 kapalı formu — talimat kanıtlı)
    9. EBX-roll: EBX ^= ECX_final (add'den ÖNCE)
   10. dispatch: add edi,ecx (EDI=yeni handler) → push edi → ret
  İNDEKS DÜZELTMESİ: r[4]=ESI (işaretçi-akışı) · r[5]=EDI (dispatch
  imleci) · r[6]=ESP — V429-3a'nın 'ESI' dağılımları EDI'ydü.
"""
import json

W = '/home/z/my-project/work/v393'
M32 = 0xFFFFFFFF
K_SABIT = 0x4fea55aa
X2_XOR = 0x271E77E2


def _ror(v, n):
    n &= 31
    return ((v >> n) | (v << (32 - n))) & M32


class SingIcCevrimHandler:
    """Basit gövde (41-talimat sınıfı) tam semantiği — talimat-seviyesi kanıtlı."""

    def __init__(self, ebx, esi, ebp, edi, esp):
        self.ebx = ebx & M32
        self.esi = esi & M32          # işaretçi-akışı imleci (r[4])
        self.ebp = ebp & M32          # baytkod imleci (r[7])
        self.edi = edi & M32          # dispatch imleci (r[5])
        self.esp = esp & M32
        self.vm_yigin = {}

    @property
    def bl(self):
        return self.ebx & 0xFF

    def isaretci_fetch(self, dword):
        self.esi = (self.esi + 4) & M32
        return dword

    def bayt_borusu(self, raw):
        x = raw ^ self.bl
        al = (((x - 1) & 0xFF) ^ 0x48)
        al = (al - 1) & 0xFF
        self.ebx = (self.ebx & M32 ^ 0) & M32
        bl_yeni = self.bl ^ al
        self.ebx = (self.ebx & 0xFFFFFF00) | bl_yeni
        return al

    def malzemelestir(self, al, isaretci_dword):
        self.vm_yigin[(self.esp + al) & M32] = isaretci_dword

    def dword_borusu_A1(self, f):
        return (K_SABIT - f) & M32

    def dword_borusu_X2(self, f):
        t = (-f) & M32
        t = _ror(t, 17)
        t = (t - 1) & M32
        return t ^ X2_XOR

    def ebx_roll(self, ecx_final):
        self.ebx ^= ecx_final

    def dispatch(self, ecx_final):
        self.edi = (self.edi + ecx_final) & M32
        return self.edi


def dogrulama():
    """41-gövde örneği (#139765677-717) ile talimat-seviyesi öz-doğrulama."""
    m = SingIcCevrimHandler(ebx=0xef831dd4, esi=0x10526456,
                            ebp=0x105cf6de, edi=0x10b93c5c, esp=0x2f6dec)
    # 1) bayt borusu: raw=0x92, BL=0xd4 → AL=0x0c, BL_yeni=0xd8
    al = m.bayt_borusu(0x92)
    ok1 = (al == 0x0c) and (m.bl == 0xd8)
    # 2) malzemeleştirici: [esp+0x0c] = 0xbfcc647c
    m.malzemelestir(al, 0xbfcc647c)
    ok2 = m.vm_yigin.get(0x2f6dec + 0x0c) == 0xbfcc647c
    # 3) dword borusu A1: f=0x504f79a4 → ECX_final=0xff9adc06
    ecx = m.dword_borusu_A1(0x504f79a4)
    ok3 = ecx == 0xff9adc06
    # 4) EBX roll: 0xef831dd8 ^ 0xff9adc06 = 0x1019c1de
    m.ebx_roll(ecx)
    ok4 = m.ebx == 0x1019c1de
    # 5) dispatch: EDI 0x10b93c5c + 0xff9adc06 = 0x10541862
    hedef = m.dispatch(ecx)
    ok5 = hedef == 0x10541862
    return {'bayt_borusu': ok1, 'malzemelestirici': ok2,
            'dword_A1': ok3, 'ebx_roll': ok4, 'dispatch': ok5}


if __name__ == '__main__':
    d = dogrulama()
    print('İÇ-ÇEVRİM HANDLER MODELİ v2 — öz-doğrulama (41-gövde örneği):')
    for k, v in d.items():
        print(f'  {"✓" if v else "✗"} {k}')
    print(f'\nTOPLAM: {sum(d.values())}/{len(d)}')
    # X2 pencere değerleri (V429-3 kanıtlı)
    m2 = SingIcCevrimHandler(0, 0, 0, 0, 0)
    print('X2 doğrulama: 0xb1424e98 →', hex(m2.dword_borusu_X2(0xb1424e98)),
          '(beklenen 0xffaa50bf)',
          '✓' if m2.dword_borusu_X2(0xb1424e98) == 0xffaa50bf else '✗')
    # ölçekli kanıt özetleri
    try:
        ebx_rulo = json.load(open(f'{W}/v430_3c_ebx_rulo_duzeltme.json'))
        print(f"\nEBX-rulo ölçekli: {ebx_rulo['ebx_rulo_kaniti']['uyum']}/"
              f"{ebx_rulo['ebx_rulo_kaniti']['toplam']} (%"
              f"{ebx_rulo['ebx_rulo_kaniti']['oransal']})")
        env = json.load(open(f'{W}/v430_3a_iccevrim_envanter.json'))
        print(f"iç-çevrim envanteri: {env['toplam_govde']} gövde · "
              f"{env['ozgun_imza']} özgün imza")
    except FileNotFoundError as e:
        print('özet dosyası:', e)
