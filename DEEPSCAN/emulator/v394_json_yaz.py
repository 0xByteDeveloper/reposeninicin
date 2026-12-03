#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V394 kritik bulguların makine-okunur özeti (raporla birebir)."""
import json

W = '/home/z/my-project/work/v380'

kritik = {
    'surum': 'V394',
    'tarih': '2026-12-04',
    'onceki': 'V393',
    'ozet': (
        'MOB geri-saglamasi S1-S4 gecti (tek bulgu: V393 metnindeki 165 gurultu '
        'sayimi 164\'e duzeltildi — V392 GetDC duzeltmesinin yansimasi, veri '
        'zaten tutarli). TotalGuided.md + Algo.md teslim edildi. SING bolumu '
        '4 gorevle acildi: (1) 1.283/1.283 mutasyon sitesi delta-boru atama '
        'tablosu (D1-D6 yapisal dogrulama pilleri); (2) 0x10aa bolgesinin '
        'tam karakterizasyonu (T1-T9); (3) VMP394 motoru ucuncu ornek olarak '
        'aile sinavini gecti (358.399 girisli 6-bayt gosterge tablosu + '
        'Y17==Y66 kok KDF formulu); (4) SING farm = dinamik-ulasilir '
        'yazar-handler ailesi (46 canli talimat; MOB dersinin varyanti).'),
    'gorev0_geri_saglama': json.load(open(f'{W}/v394_0a_geri_saglama.json'))['HUKUM'],
    'gorev1_mutasyon_tablosu': {
        'kaynak': 'work/v380/v394_sing_mutasyon_tablosu.json',
        'atama': '1283/1283 (%100)',
        'dolu_boru': 1280, 'saf_anahtar_karisimi': 3, 'rot_cl_joker': 0,
        'alfabe_ozdeslik_dispatch': True,
        'alfabe': ['add', 'bswap', 'dec', 'inc', 'neg', 'not', 'rol', 'ror',
                   'sub', 'xor'],
        'xor_tekil': '1221/1249', 'dispatch_xor_cakisma': 0,
        'mob_aile_payi_yuzde': 57,
        'supurme': {'aday': 5611, 'dispatch': 2106, 'mutasyon': 1283,
                    'kirildi': 2222},
    },
    'gorev2_0x10aa': {
        'kaynak': 'work/v380/v394_sing_10aa_cozum.json',
        'kimlik': 'sifreli akis yigini (entropi 7.865; SBOX/isaretci tablosu degil)',
        'handler_ailesi': 'cekirdek anlamsal yorumlayici (44 EIP; delta-boru '
                          'katmanindan AYRI — bolgede 0 envanter sitesi)',
        'tukesim': '.UzA2 1754/1776 sayfa bayt-bayt bir kez; '
                   '0x10aa1000 sayfasi +25.436 ekstra okuma',
        'gecis_yapisi': '482 giris; 78 mukemmel 5-alt-fazli cevrim '
                        '(12854+2628+2128+2613+13711 = 33934 insn)',
        'mob_cevrim_benzerligi': '%101.3 (gozlem-duzeyi, kanit degil)',
        'k_zinciri': 'kucuk deltalarin tamami 4\'un kati (0x28/0xc/0x24/0x18/0x34) '
                     '— dword-girisli tablo programi',
        'statik_cozme_denemeleri': 'KDF(2SEED)+tek-bayt-XOR+MOB-blob = 0 isabet '
                                   '(hash-as-key turevli)',
        'kosu_sonu': 'savrulma -> PE baslik sifirlari (0x100001d7) -> '
                     '0x15900000 imaj-disi (Y157 sinifi)',
    },
    'gorev3_vmp394_aile': {
        'kaynak': 'work/v380/v394_vmp394_aile.json',
        'ucuncu_ornek': 'VMProtect.exe 3.9.4 ORJ (64-bit, .qWo 17.763.840 bayt)',
        'imza_profili_qwo': {'S1': 0.6, 'S2': 12.8, 'S3': 39.8, 'S4': 168.4,
                             'S5': 170.8},
        'not': 'motor kendini korurken dispatch-yogun sanallastirma kullanmiyor '
               '(profil tek-fonksiyon referanslarina yakin)',
        'aile_tasarim_imzasi': '.qWo+0x3f000-0x23a000 (2.028KB) = ~358.399 '
                               'girisli 6-bayt {RVA,u16} gosterge tablosu '
                               '(%96.6 .text-RVA) — MOB 0x105cd000 karsiligi',
        'kok_kdf_formulu': 'Y17 (motor EncryptString) == Y66 (loader isim-KDF): '
                           'enc[i]=pt[i]^uint8(rotl32(key,i)+i)',
        'isim_kdf_taramasi': 'motor bolumlerinde aile SEED\'leriyle gercek isim 0 '
                             '(motor ikilisi loader isim-KDF kullanmiyor)',
        'hukum': 'aile genelleme sinavi TASARIM SUREKILLIGI duzeyinde gecti',
    },
    'gorev4_sing_farm': {
        'kaynak': 'work/v380/v394_sing_farm.json',
        'sayfa_ekstra': 4185,
        'yurutulen_talimat': 46,
        'tekil_eip': 23,
        'pencere': '#141,193,137-141,195,269 (0x10aa fazinin icinde)',
        'düzeltme': 'V393-oneri-4 "dogal akis ciftlige girmiyor" varsayimi '
                    'duzeltildi: giriyor (yalniz fail-path son fazinda)',
        'handler_sinifi': 'yazar-handler ailesi: anahtar-evrimi (xor ebx,ecx) + '
                          'akim-geri-yazma (mov [esi],ecx) + 16-bit D-ailesi',
        'dinamik_ulasim': 'statik yuruyusculerde jmp-reg kirigi 790; '
                          'farm statik-envanter disi (dinamik dispatch kanali)',
        'mob_dersi': 'her iki ornek farm=KOD (anahtar deposu degil); '
                     'MOB=kod-fetch, SING=yazar-yurutme varyanti',
        'ok_yolu_notu': 'OK-yolunda farm rolu bu kopyada veri-disi '
                        '(orijinal .UzA0 gereksinimi)',
    },
    'teslimatlar': ['TotalGuided.md', 'Algo.md', 'DURUM_RAPORU_V394.md',
                    'v394_kritik_bulgular.json', 'Yontemler.md (Y176-Y179)'],
    'yontem_katalogu': 'Y179 (Y176 tam-boru atama pilleri, Y177 cok-kanalli '
                       'faz karakterizasyonu, Y178 ucuncu-ornek aile sinavi, '
                       'Y179 dinamik-ulasilabilirlik sinifi)',
    'v395_onerisi': [
        'SING delta-deger uretimi (1.283 tablo + anahtar-evrimi girdisi)',
        '0x10aa fazinin img-ring\'li yeniden kosusu (deger-duzeyi, opsiyonel)',
        'VMP394 gosterge tablosu cozumlemesi (358K giris hedef dagilimi)',
        '790 jmp-reg kiriginin dinamik-hedef cozumu (farm envantere katilimi)',
    ],
}
json.dump(kritik, open('/home/z/my-project/download/v394_kritik_bulgular.json', 'w'),
          ensure_ascii=False, indent=1)
print('yazildi: download/v394_kritik_bulgular.json')
