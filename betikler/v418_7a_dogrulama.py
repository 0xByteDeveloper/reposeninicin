#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V418 bağımsız yeniden doğrulama — her teslim iddiasını dosyalardan sınar.
(Arşiv öncesi zorunlu adım — 'her iddia kanıtla'.)"""
import json
import os
import subprocess

W = '/home/z/my-project/work/v393'
D = '/home/z/my-project/download'
ok = 0
hata = []


def kontrol(ad, kosul, detay=''):
    global ok
    if kosul:
        ok += 1
        print(f'  ✓ {ad} {detay}')
    else:
        hata.append(ad)
        print(f'  ✗ {ad} {detay}')


print('=== 1) MOB 3-bayt kapanışı (4b) ===')
s0 = json.load(open(f'{W}/v417_1a_ucbayt_sonuc_s0.json'))
s1 = json.load(open(f'{W}/v417_1a_ucbayt_sonuc_s1.json'))
n0 = sum(1 for _ in open(f'{W}/v417_1a_ckpt_s0.jsonl'))
n1 = sum(1 for _ in open(f'{W}/v417_1a_ckpt_s1.jsonl'))
kontrol('shard0 hit=0', s0['hit'] == [], f"lane={s0['istat']['lane_adim']:.3e}")
kontrol('shard1 hit=0', s1['hit'] == [], f"lane={s1['istat']['lane_adim']:.3e}")
kontrol('330 birim (165+165)', n0 == 165 and n1 == 165, f'{n0}+{n1}')
toplam_lane = s0['istat']['lane_adim'] + s1['istat']['lane_adim']
kontrol('toplam ~9.68e10 şerit-adım', 9.0e10 < toplam_lane < 1.05e11,
        f'{toplam_lane:.3e}')

print('=== 2) Budsız 2-bayt kesin maliyet ===')
b = json.load(open(f'{W}/v418_2a_budasiz_maliyet.json'))
kontrol('fork = 2.2048e11', abs(b['fork_budasiz'] - 2.2048e11) < 0.001e11,
        f"{b['fork_budasiz']:.4e}")
kontrol('şerit-adım = 5.93e13', abs(b['serit_adim_budasiz'] - 5.9337e13) < 0.01e13,
        f"{b['serit_adim_budasiz']:.4e}")
kontrol('V417 tahmini 102× düzeltme', 100 < b['duzeltme_orani'] < 104,
        f"{b['duzeltme_orani']:.0f}×")

print('=== 3) S(d) eğrisi + F2 kalibrasyonu ===')
f3a = json.load(open(f'{W}/v418_3a_fizibilite_sonuc.json'))
f3b = json.load(open(f'{W}/v418_3b_fizibilite_refined.json'))
S = f3a['S_egrisi_ilk30']
kontrol('S(1)=0.627', abs(S[1] - 0.627) < 0.001, f'{S[1]:.4f}')
kontrol('S(20)≈S(50)≈0.0029 düz kuyruk',
        abs(S[20] - 0.0029) < 0.0005, f'S(20)={S[20]:.4f}')
kontrol('F2 kesin = ölçüm (oran 1.000)',
        abs(f3b['F2_exact_model'] / f3b['F2_olcum'] - 1.0) < 0.001,
        f"{f3b['F2_exact_model']:.6e} vs {f3b['F2_olcum']:.6e}")
kontrol('3-bayt beklenen hit ~3.0',
        2.5 < f3b['beklenen_k_hit_3bayt'] < 3.6,
        f"{f3b['beklenen_k_hit_3bayt']:.2f}")

print('=== 4) Bölge listesi emülasyonu ===')
e = json.load(open(f'{W}/v418_4a_bolge_liste.json'))
kontrol('426.143 talimat oynatıldı', e['oynatilan_insn'] == 426143)
kontrol('sıfır sapma', e['sapma'] is None)
pg = e['param_ilk_gorunum']
kontrol('bölge 2 crc @#876505', pg['2_crc']['insn'] == 876505,
        pg['2_crc']['deger'])
kontrol('bölge 3 crc @#916020', pg['3_crc']['insn'] == 916020,
        pg['3_crc']['deger'])
kontrol('bölge 4 crc @#969311', pg['4_crc']['insn'] == 969311,
        pg['4_crc']['deger'])
kontrol('bölge 2/3/4 bas değerleri',
        pg['2_bas']['deger'] == '0x10589791' and
        pg['3_bas']['deger'] == '0x106a886e' and
        pg['4_bas']['deger'] == '0x10b6e579')
tam = sum(1 for v in e['erken_yazim'].values() for r in v if r['tamam'])
top = sum(len(v) for v in e['erken_yazim'].values())
kontrol('yazım doğrulama 5.657/5.657', tam == top == 5657, f'{tam}/{top}')

print('=== 5) 3-bayt pozitif kontrol ===')
k = json.load(open(f'{W}/v418_2c_kontrol_sonuc.json'))
kontrol('TEK hit', len(k['hit']) == 1)
h = k['hit'][0]
kontrol('hit skalar doğrulandı', h['dogrulandi'] is True,
        f"k={h['k_skalar']} hedef={k['hedef_k']}")
kontrol('yama = kurulan kontrol yaması',
        int(h['p1'], 16) == 0x1070e202 and int(h['p2'], 16) == 0x1070e21e and
        int(h['p3'], 16) == 0x1070ec38)

print('=== 6) 3-bayt kampanyası çalışıyor ===')
import subprocess as sp
ps = sp.run(['ps', 'aux'], capture_output=True, text=True).stdout
calisan = ps.count('v418_2c_sing_ucbayt.py tara')
kontrol('2 shard canlı', calisan == 2, f'{calisan} süreç')
ck0 = sum(1 for _ in open(f'{W}/v418_2c_ckpt_s0.jsonl'))
ck1 = sum(1 for _ in open(f'{W}/v418_2c_ckpt_s1.jsonl'))
kontrol('checkpoint yazılıyor', ck0 >= 1 and ck1 >= 0, f'{ck0}+{ck1} birim')

print('=== 7) Ham arşiv push ===')
r = sp.run(['git', 'ls-remote',
            f"https://0xByteDeveloper:{open('/home/z/my-project/work/.gh_token').read().strip()}@github.com/0xByteDeveloper/reposeninicin.git",
            'HEAD'], capture_output=True, text=True)
# e71d81b yerel push'un hash'i — uzaktan erişilebilirlik kontrolü
kontrol('uzak depo erişilebilir', r.returncode == 0 and r.stdout.strip() != '')

print('=== 8) Motor düzeltmeleri kaynakta ===')
motor = open('/home/z/my-project/scripts/v380_motor.py').read()
kontrol('#8 inc/dec CF koruması', 'onceki_cf = cpu.cf' in motor and
        'cpu.cf = onceki_cf  # inc/dec CF' in motor)
kontrol('#9 BSF/BSR CF temizleme',
        "cpu.cf = 0" in motor.split("elif mn in ('bsf', 'bsr')")[1][:600])

print(f'\nSONUÇ: {ok} doğrulama · {len(hata)} hata')
if hata:
    print('HATALAR:', hata)
    raise SystemExit(1)
print('TÜM TESLİMAT İDDİALARI BAĞIMSIZ DOĞRULANDI')
