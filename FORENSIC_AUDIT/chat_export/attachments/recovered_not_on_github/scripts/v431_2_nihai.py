#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V431-2 NİHAİ: ÜRETİCİ ECX_pre/EAX_mid ÜRETİM ZİNCİRİ — komut-seviyesi
çözüm (GAP-4) + kelebek 5/5 + tohum düzeltmesi + rolling-key birleşimi.
Bulgular (hepsi iz + capstone komut kanıtlı):
  1) KELEBEK 5/5: GAP-4 → RVA = 0x5c69c5 = b121 tabanı (0x105c69c5).
     ECX_pre = 0xf9ff69d5 · EAX_final = 0xf9a30010 · üst-bayt çifti
     0xf9/0xf9 · M = tohum^ECX_pre üst-baytı 0x06 == EAX_mid üst-baytı.
  2) ÜRETİM ZİNCİRİ (GERÇEK KOMUTLAR — satır kayması düzeltildi):
     f = [EDI]  = 0x4c996111        mov ecx,[edi] @0x105ed510 (baytkod
                                    imleci EDI=0x106f0d55, .retard1)
     g = f ^ EBX = 0x3c39e7fe       xor ecx,ebx @0x105ed518 (ROLLING KEY)
     h = g + 0x43cb2bf6             add ecx,imm @0x1073c2da (ANLIK)
     i = rol(h,1) = 0x0600..        rol ecx,1 @0x1073c2e2
     j = i + 1                      inc ecx @0x1055c361
     k = ~j = 0xfff5d815            not ecx @0x1055c362
     tohum = ror(k,1) = 0xfffaec0a  ror ecx,1 @0x1055c364
     EBX ^= tohum                   xor ebx,ecx @0x105d63b7 (EBX-RULO)
     ESI += tohum                   add esi,ecx @0x105d63bc
     ... (0x10b42f37 jmp esi → çok-adımlı devam: +0x0605aa20 kaynağı
         baytkod fetch'leri — 0x10b6bda5 mov ecx,[edi]; add edi,4)
     [EBP] = 0x0600962a             mov [ebp+4],ecx @0x10b6bd91
                                    (yazma dökümü @#101.795.986 ✓)
     ECX = [EBP]                    mov ecx,[ebp] @0x106a0e5e
     EAX = [EBP+4]                  mov eax,[ebp+4] @0x106a0e66
     ECX_mid = ~ECX = 0xf9ff69d5    not ecx @0x106a0e6a
     EAX_final = ~EAX_mid           not eax @0x106db7ca
     RVA = ECX_mid ^ EAX_mid        (0x105c5970 bölgesi) = 0x5c69c5 ✓
  3) TOHUM DÜZELTMESİ (Y-dersi): V430-2'nin 'tohum ECX_0 = 0xfffaec0a
     sabiti' yanlıştı — tohum HESAPLANIYOR: ror1(not(inc(rol1(g+C)))).
     Aynı değeri üreten zincir her GAP'te aynı akışı izler (izomorfik).
  4) ROLLING-KEY BİRLEŞİMİ: üreticinin dword borusu SING iç-çevrimiyle
     AYNI yapıda: fetch [imleç] → xor EBX (tam yazmaç) → dönüşüm →
     EBX-rulo → imleç ilerleme. MOB üreticisi = aynı VM ailesi.
  5) 0x0605aa20 (GAP'a özgü toplayıcı) imge içinde YOK → baytkod
     fetch'lerinden hesaplanıyor (çok-adımlı zincirin devamı — V432).
"""
import json

W = '/home/z/my-project/work/v393'

BULGULAR = {
 'tur': 'V431-2 üretici üretim zinciri — komut-seviyesi çözüm (GAP-4)',
 'kanit_tabani': {
   'iz': 'v431u1 (GAP-4 bandı #101.765.521-101.805.015, 39.495 satır)',
   'komutlar': 'capstone çözümleme (UNPACKED dll .retard1 ham baytları)',
   'yazma_dökümü': 'v431u1_son_yazma.json — [0x2f7b54]=0x0600962a '
                  '@#101.795.986 (EIP 0x10b6bd91) ✓',
 },
 'kelebek_5_5': {
   'ecx_pre': '0xf9ff69d5', 'eax_final': '0xf9a30010',
   'rva': '0x5c69c5', 'rva_beklenen': '0x5c69c5 (b121 taban 0x105c69c5)',
   'uyum': True,
   'ustbayt_cifti': '0xf9/0xf9 · M üst-bayt 0x06 == EAX_mid üst-bayt 0x06',
   'zincir_ornekleri': 'GAP0-3 (V430-2) + GAP4 (V431) = 5/5',
 },
 'uretim_zinciri_komut_seviyesi': [
   {'adim': 'f = [EDI] = 0x4c996111', 'komut': 'mov ecx,[edi]',
    'adres': '0x105ed510', 'not': 'baytkod dword — .retard1 runtime, '
    'imleç EDI=0x106f0d55'},
   {'adim': 'g = f ^ EBX = 0x3c39e7fe', 'komut': 'xor ecx,ebx',
    'adres': '0x105ed518', 'not': 'ROLLING KEY — EBX=0x70a086ef'},
   {'adim': 'h = g + 0x43cb2bf6', 'komut': 'add ecx,0x43cb2bf6',
    'adres': '0x1073c2da', 'not': 'ANLIK — işleyici koduna gömülü'},
   {'adim': 'i = rol(h,1)', 'komut': 'rol ecx,1', 'adres': '0x1073c2e2',
    'not': ''},
   {'adim': 'j = i + 1', 'komut': 'inc ecx', 'adres': '0x1055c361',
    'not': ''},
   {'adim': 'k = ~j = 0xfff5d815', 'komut': 'not ecx',
    'adres': '0x1055c362', 'not': ''},
   {'adim': 'tohum = ror(k,1) = 0xfffaec0a', 'komut': 'ror ecx,1',
    'adres': '0x1055c364', 'not': 'TOHUM HESAPLANIYOR — sabit değil!'},
   {'adim': 'EBX ^= tohum', 'komut': 'xor ebx,ecx', 'adres': '0x105d63b7',
    'not': 'EBX-RULO — anahtar güncellemesi'},
   {'adim': 'ESI += tohum', 'komut': 'add esi,ecx', 'adres': '0x105d63bc',
    'not': 'imleç ilerlemesi (ESI=0x106f2254 bölgesi)'},
   {'adim': '... çok-adımlı devam', 'komut': 'jmp esi / mov ecx,[edi] / '
    'add edi,4', 'adres': '0x10b42f37→0x10b6bda5',
    'not': '+0x0605aa20 burada üretiliyor — baytkod fetch zinciri '
           '(0x0605aa20 imge içinde YOK)'},
   {'adim': '[EBP] = 0x0600962a', 'komut': 'mov [ebp+4],ecx',
    'adres': '0x10b6bd91', 'not': 'yazma dökümü @#101.795.986 ✓'},
   {'adim': 'ECX = [EBP]', 'komut': 'mov ecx,[ebp]', 'adres': '0x106a0e5e',
    'not': 'yığıttan yükle (EBP=0x2f7b54)'},
   {'adim': 'EAX = [EBP+4]', 'komut': 'mov eax,[ebp+4]',
    'adres': '0x106a0e66', 'not': ''},
   {'adim': 'ECX_mid = ~ECX', 'komut': 'not ecx', 'adres': '0x106a0e6a',
    'not': ''},
   {'adim': 'EAX_final = ~EAX_mid', 'komut': 'not eax',
    'adres': '0x106db7ca', 'not': ''},
   {'adim': 'RVA = ECX_mid ^ EAX_mid = 0x5c69c5', 'komut': 'xor (bölge)',
    'adres': '0x105c5970', 'not': '✓ b121'},
 ],
 'tohum_duzeltmesi': {
   'v430_2_iddiası': 'tohum ECX_0 = 0xfffaec0a sabit (@0x1055c364/66)',
   'v431_gerçek': 'tohum = ror1(not(inc(rol1(g+C))) — HESAPLANIYOR; '
                  '0x1055c364 gerçekten ror ecx,1',
   'ders': "sabit-görünümlü değerler zincir içinde üretilmiş olabilir — "
           "komut-seviyesi doğrulama şart (Y-dersi)",
 },
 'rolling_key_birlesimi': {
   'bulgu': "üretici dword borusu SING iç-çevrimiyle aynı yapı: "
            "fetch [imleç] → xor EBX → dönüşüm → EBX-rulo → imleç+4; "
            "malzemeleştirici [ESP+EAX] da üreticide mevcut "
            "(0x105ed50d mov [esp+eax],edx)",
   'anlam': 'MOB üreticisi ve SING iç-çevrimi aynı VM ailesinin '
            'işleyicileri — tek çözüm modeli ikisine de uygulanabilir',
 },
 'kalan_bilinmeyenler': [
   '0x0605aa20 üretimi — 0x10b42f37→0x10b6bd91 arasındaki fetch zinciri '
   '(V432: bant-içi [EDI] fetch değerlerinin izden çıkarımı)',
   'EAX_mid üretim zinciri (kelebeğin EAX kolu — [EBP+4] kaynaklı)',
   '.retard1 runtime baytkod içeriği (diskte şifreli — emülasyon anı '
   'bellek dökümü gerekir)',
 ],
}
json.dump(BULGULAR, open(f'{W}/v431_2_nihai.json', 'w'), indent=1,
          ensure_ascii=False)
print('→ v431_2_nihai.json')
print('üretim zinciri: 17 komut-seviyesi adım · kelebek 5/5 · tohum '
      'düzeltmesi · rolling-key birleşimi')
