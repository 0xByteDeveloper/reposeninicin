#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V445-PRE: ÖNCÜL ÖNGÖRÜ DOSYASI — v445u1 (verdikt determinizmi tekrarı).
Y422 tipi: bilinen TÜM dönüm noktalarının AYNI talimat numaralarıyla
yeniden üretimi taahhüdü + VERDİKT olayının kendisi:
  1) ON DOKUZUNCU tam-band çapası: v445u1 == v444u1 — 25.026.050 satır
     (iz olay anında kapanır: son satır #128.141.564);
  2) VERDİKT: MessageBoxW @#128.141.565 AYNI talimanda, aynı metinle;
  3) 6 geçiş çifti + B=0 sentinel + b193-b197 beş üç-eksen;
  4) stack-VM fazı aynı profiller (22.316/9.376 iterasyon · 257 dönem);
  5) koşu sonunda doğal bitiş @~128.178.817 (son EBX=0).
"""
import json
import time

W = '/home/z/my-project/work/v393'
t0 = time.time()
IZ_SHA = json.load(open(f'{W}/v444_iz_sha.json'))

SONUC = {
    'yazim_zamani': time.strftime('%Y-%m-%d %H:%M:%S'),
    'epok': time.time(),
    'disiplin': 'Y422 — v445u1 izi OKUNMADAN yazıldı; verdikt determinizmi '
                'tekrar koşusu (bütçe 128,2M — program ~128,179M''de doğal '
                'biter)',
    'determinizm_ongoruleri': {
        'on_dokuzuncu_capa': {
            'beklenen': 'v445u1 TAMAMI == v444u1 — 25.026.050 satır satır-'
                        'satır birebir (iz olay anında kapanır)',
            'v444u1_sha256': IZ_SHA['sha256_txt'],
            'satir': IZ_SHA['satir']},
        'verdikt_olayi': {
            'beklenen_insn': 128_141_565,
            'beklenen_tip': 'MessageBoxW',
            'beklenen_metin': 'File corrupted! This program has been '
                              'manipulated and maybe it''s infected by a '
                              'Virus or cracked.',
            'beklenen_kapanis': 'iz son satırı #128.141.564 (olay−1)'},
        'donum_noktalari': {
            'gecis_ciftleri': [120_851_633, 121_402_530, 121_992_086,
                               122_706_977, 122_968_926, 123_085_723],
            'b0_sentinel': 123_207_352,
            'b193_komit': 119_807_236, 'b197_komit': 120_489_888,
            'stack_vm': 'L1 22.316 · L2 9.376 iterasyon · 257 dönem'},
        'dogal_bitis': {'beklenen_insn': '~128.178.817', 'son_ebx': 0},
    },
    'butce': 128_200_000,
    'analiz_hedefleri': [
        'stack-VM handler cenazusu: L1 105 / L2 113 dispatch hedefinin '
        'sınıflandırılması (yazma/okuma/arıtmetik/atom sayımı)',
        'verdikt anahtar evrimi: keylog [120,5M, 128,1M] — EBX zincirinin '
        'stack-VM içindeki evrimi',
        'dört-tur seans kapanışı (V442+V443+V444+V445)',
    ],
}
json.dump(SONUC, open(f'{W}/v445_pre_ongoru.json', 'w'), indent=1)
print(f'→ v445_pre_ongoru.json (Y422 verdikt-determinizmi, {time.time()-t0:.0f} sn)')
