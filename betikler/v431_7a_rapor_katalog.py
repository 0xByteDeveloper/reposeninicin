#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V431 kritik bulgular JSON'u — teslimat."""
import json

W = '/home/z/my-project/work/v393'

BULGULAR = {
 'tur': 'V431',
 'b121_uc_eksen': {
  'denklem_konum_farki': 0,
  'crc_fark': 0,
  'zincir_fark': 0,
  'yasa': '121/121',
  'denklem': '41/41',
  'zincir': '6/6 boşluk',
  'commit': 102194764,
  'govde_hizi': '16.0000 talimat/bayt (389.744/24.359)',
 },
 'b122_uc_eksen_bonus': {
  'yuruyus_basi': 102234258,
  'taban': '0x106b3d0c',
  'boyut': 67,
  'statik_crc': '0xf75a5a4e',
  'commit': 102235335,
  'denklem_konum_farki': 0,
  'crc_fark': 0,
  'zincir_fark': 0,
  'yasa': '122/122',
  'denklem': '42/42',
  'zincir': '7/7 boşluk',
  'not': 'bir tur erken — bütçe 102,26M commiti de kapsadı',
 },
 'b123_ongoru': {
  'yuruyus_basi_zincir': 102274829,
  'not': 'V432 testi — b122 commit 102.235.335 + 39.494',
 },
 'capalar': {
  'yazma': True, 'okuma': True, 'rdtsc': True, 'keylog': True,
  'ham_iz_tamband': {'uyum': 850000, 'toplam': 850000, 'birebir': True,
   'not': 'BEŞİNCİ ikili-katman çapa — [101,0M,101,85M] tam band, '
          'şimdiye kadarki en geniş'},
  'iz': '1.260.000 satır Δ≠1=0',
 },
 'uretici_uretim_zinciri': {
  'tur': 'V431-2 komut-seviyesi çözüm (GAP-4)',
  'kelebek': {'ecx_pre': '0xf9ff69d5', 'eax_final': '0xf9a30010',
              'rva': '0x5c69c5', 'uyum': True, 'ornek_sayisi': '5/5'},
  'zincir': [
   'f=[EDI]=0x4c996111 (mov ecx,[edi] @0x105ed510 · imleç 0x106f0d55)',
   'g=f^EBX (xor ecx,ebx @0x105ed518 — ROLLING KEY)',
   'h=g+0x43cb2bf6 (add ecx,imm @0x1073c2da)',
   'rol1 @0x1073c2e2 · inc @0x1055c361 · not @0x1055c362 · '
   'ror1 @0x1055c364 → tohum 0xfffaec0a',
   'EBX^=tohum (xor ebx,ecx @0x105d63b7) · ESI+=tohum (@0x105d63bc)',
   'çok-adımlı fetch zinciri (jmp esi @0x10b42f37 · mov ecx,[edi] '
   '@0x10b6bda5) → +0x0605aa20 (imge içinde YOK → baytkod)',
   '[EBP]=0x0600962a (mov [ebp+4],ecx @0x10b6bd91 · döküm '
   '@#101.795.986 ✓)',
   'mov ecx,[ebp] @0x106a0e5e · mov eax,[ebp+4] @0x106a0e66',
   'not ecx @0x106a0e6a · not eax @0x106db7ca → RVA=0x5c69c5 ✓'],
  'tohum_duzeltmesi': 'V430-2 sabit iddiası YANLIŞ — tohum HESAPLANIYOR '
                      '(ror1(not(inc(rol1(g+C))))); komut-seviyesi '
                      'doğrulama dersi (Y388)',
  'rolling_key_birlesimi': 'üretici dword borusu = SING iç-çevrim yapısı '
                           '(fetch→xor EBX→dönüşüm→EBX-rulo→imleç+4; '
                           'malzemeleştirici [ESP+EAX] ortak) — tek VM '
                           'ailesi',
  'kalan': '0x0605aa20 üretimi (fetch zinciri) + EAX_mid kolu — V432',
 },
 'sing_isci_govde': {
  'evrensel_yapi': {
   'dword_borusu': 'ECX = 0x4fea55aa − (f ^ EBX) [A1] · '
                   'ECX = ror(−(f ^ EBX),17)−1 ^ 0x271E77E2 [X2]',
   'bayt_borusu': 'AL = ((raw^BL −1)^0x48)−1 · BL-rulo: BL ^= AL',
   'ebx_rolling_key': 'v1/v2 "aile sabiti C" yanılsaması = EBX durumu',
   'malzemelestirici': 'bayt başına bir işaretçi dword (ESI+4) → [ESP+AL]',
   'dispatch': 'EDI += ECX (imge-aralığı) · terminal 634/634',
   'ebx_kapanis': 'EBX ^= ECX_final (add öncesi) — 634/634',
  },
  'dogrulama': {
   'dword_kapali_form': '1228/1228 (A1 756 · X2 472)',
   'bayt_al_formulu': '746/746', 'bl_rulo': '720/721',
   'esi_art4': '757 (bayt borusu 746)',
   'aile': '132 imza → 120 kanuni aile · 74 uçtan-uca %100 (437 gövde)',
  },
 },
 'kampanya': {
  'sing_3bayt': 'shard-0 211+/1303 devam · hit 0 · beklenti ~3',
 },
 'crack': 'YOK',
}
json.dump(BULGULAR, open(f'{W}/v431_kritik_bulgular.json', 'w'), indent=1,
          ensure_ascii=False)
import shutil
shutil.copy(f'{W}/v431_kritik_bulgular.json',
            '/home/z/my-project/download/v431_kritik_bulgular.json')
print('→ v431_kritik_bulgular.json (work + download)')
