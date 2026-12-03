#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V390 kritik bulgular — makine-okunur özet (DURUM_RAPORU_V390.md'nin veri katmanı)."""
import json

VERI = {
    'surum': 'V390',
    'tarih': '2025-12-03',
    'ozet': {
        'uzak_zincir': {
            'site': 633, 'cozuldu': 633,
            'terminal_yakinlasma': [
                {'tip': 'push-ebp-ret', 'eip': '0x1070aab2', 'sayi': 329},
                {'tip': 'push-ebp-ret', 'eip': '0x10bc5cd8', 'sayi': 304}],
            'kuyruk_sabit_katkisi': 0,
            'ic_ice_segment': 0,
            'kesin_jcc': 633,
            'kural': 'dispatch hedefi = EBP@xor + delta (K=0 evrensel)'},
        'vip_nuks': {
            'inis_eq_ebp': '907/908',
            'istisna_11': 'mutlak-capa (lea ebp,[imm] / mov ebp,esp) — statik okunabilir',
            'kendine_capa_adresleri': ['0x1061a316', '0x10703cd5', '0x10bb2287', '0x10bd0c74'],
            'yurutulen_3_capa_statikte': True},
        'saf_vm': {
            'kanal': 'v378m (c-kanal, dogal)',
            'tekil_dispatch_olayi': 1522,
            'canka': {'insn': 128050049, 'site': '0x10bf6403|ecx|esi',
                      'k': '0xe9103b4b', 'ebp_xor': '0x10bd2aab',
                      'esi_load': '0x10b87f42'},
            'adim': 385, 'inis_birebir': 198, 'kopru_resync': 3,
            'inis_farkli_resync ile': 183,
            'gozlem_yardimsiz_seriler': [93, 36, 44, 25],
            'en_uzun_seri': 93,
            'k_zinciri_seri_ici': '93/93',
            'mutasyon_evrimi_olayi': 49,
            'kopru_kurali': 'mov ebx,esi -> k:=esi (canli kanit: esi=k=0x10b88107)',
            'mekanizmalar': ['bayt/kelime akisi (movzx/mov, tum hedef yazmaclar)',
                             '8/16-bit boru + xor bl/bh/bx anahtar evrimi',
                             'mutasyon-only siteler (anahtar evrimi VIP-siz)',
                             'mov [esi/edi],R geri-yazma overlay',
                             'akist devri: mov esi,[edi]-turevi',
                             'mutlak VIP capa: lea ebp,[$]'],
            'kalan': '#780+ name-fazi baytkod donguleri (siniflama eksigi)'},
        'tablo_105cd000': {
            'slot': 41, 'dolu': 27, 'bagli': 27,
            'anatomi': 'statik=isin-RVA (acik metin) -> runtime=sahte-modul stub',
            'isimler': ['D3D11CreateDeviceAndSwapChain', 'PathStripPathA',
                        'GlobalFree', 'GetWindowLongA', 'GetDeviceCaps',
                        'Shell_NotifyIconA', 'D3DX11CreateShaderResourceViewFromFileA',
                        'ImmAssociateContextEx', 'D3DCompile',
                        'DwmExtendFrameIntoClientArea', 'WTSSendMessageW',
                        'VirtualQuery', 'GetProcessWindowStation', 'LocalAlloc',
                        'LocalFree', 'GetModuleFileNameW', 'GetProcessAffinityMask',
                        'SetProcessAffinityMask', 'SetThreadAffinityMask', 'Sleep',
                        'ExitProcess', 'FreeLibrary', 'LoadLibraryA',
                        'GetModuleHandleA', 'GetProcAddress',
                        'GetProcessWindowStation(2.slots)', 'GetUserObjectInformationW'],
            'tuketim_ilk_sira': ['0x105cd070 GetModuleFileNameW',
                                 '0x105cd09c GetProcessWindowStation',
                                 '0x105cd0a0 GetUserObjectInformationW',
                                 '0x105cd08c LoadLibraryA', '0x105cd088 FreeLibrary'],
            'tuketim_kanallararasi_tutarli': True,
            'statik_okuyucular': ['0x10595fad', '0x105d7090', '0x1072771f',
                                  '0x1073a1eb', '0x10b6e574', '0x10bbba70']},
        'rezerv_sinif': {
            'ana_rezerv': {'bas': '0x10782736', 'son': '0x10b43a18',
                           'kb': 3845, 'blok': 961},
            'akis_adayi_blok': 949, 'handler_havuzu_blok': 8,
            'akis_adayi_entropi': 7.954,
            'kalibrasyon_entropileri': {'el_sikisma': 7.532, 'failpath': 7.865},
            'pm4_dizi_kosu': 0, 'gosterici_kosu': 0,
            'rezerv_basi_hic_site_ilk8': [
                ['0x10bba200', 86], ['0x1071a910', 83], ['0x10618ecc', 80],
                ['0x10550000', 73], ['0x10782736(ana)', 61], ['0x105ae2d0', 54],
                ['0x106f14d1', 53], ['0x1074c30d', 52]],
            'rezerv_ici_site': 2136, 'rezerv_disi_site': 224,
            'hukum': 'ana rezerv = sifreli delta-akis haznesi; handler havuzlari orta boy rezervlerde'},
        'rehber_pdf': {'dosya': 'download/MOB_Birebir_Calisma_Rehberi.pdf',
                       'sayfa': 9, 'icerik': 'V387 rehberi birebir',
                       'qa': '0 hata (2 noktalama uyarisi — kaynak sadakati)'}},
    're_durumu': {'anlayis_yuzde': 99.93, 'tam_yeniden_insa_yuzde': 99.89,
                  'yontem_sayisi': 116,
                  'kalanlar': ['name-fazi baytkod idiom katalogu',
                               'host baglami (yapisal)',
                               'SING >=4-bayt sinifi (orijinal imaj)']},
    'v391_onerisi': ['name-fazi idiom katalogu -> 385 adimin tamami motor-suz',
                     'eips-log capali ikinci saf segment (edi dahil)',
                     'SING tarafina devir (uzak-zincir + SafVM)']}

json.dump(VERI, open('/home/z/my-project/download/v390_kritik_bulgular.json', 'w'),
          indent=1, ensure_ascii=False)
print('OK -> download/v390_kritik_bulgular.json')
