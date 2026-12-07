#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V427-8a: KRİTİK BULGULAR + TAMAMLANMA + ANA PUSH.
V427 kanıtlanmış başlıkları: b117 çift eksen (yasa 117/117, denklem
37/37) + b118 keşfi · bölge programı kaynağı (VM çalıştırıyor) ·
SING prolog semantiği (statik+ampirik) · motor kurtarma #2.
"""
import glob
import json
import os
import shutil
import subprocess
import sys

PAT = open('/home/z/my-project/work/.gh_token').read().strip()
USER, REPO = '0xByteDeveloper', 'reposeninicin'
URL = f"https://{USER}:{PAT}@github.com/{USER}/{REPO}.git"
WORK = '/tmp/push_v427a'
if os.path.exists(WORK):
    shutil.rmtree(WORK)
os.makedirs(WORK)
r = subprocess.run(['git', 'clone', '--depth', '1', URL, 'repo'], cwd=WORK,
                   capture_output=True, text=True)
if not os.path.exists(f'{WORK}/repo/.git'):
    print('CLONE FAIL', r.stderr[-300:])
    sys.exit(1)


def git(*a):
    return subprocess.run(['git'] + list(a), cwd=f'{WORK}/repo',
                          capture_output=True, text=True)


def kopyala(src, rel):
    if not os.path.exists(src):
        print(f'  YOK: {src}')
        return
    dst = f'{WORK}/repo/{rel}'
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copy2(src, dst)


W = '/home/z/my-project/work/v393'
DL = '/home/z/my-project/download'

# ---- 1) kritik bulgular ----
b117 = json.load(open(f'{W}/v427_1_b117_test.json'))
kaynak = json.load(open(f'{W}/v427_2c_bolge_kaynak_nihai.json'))
prolog = json.load(open(f'{W}/v427_4_sing_disgovde_nihai.json'))

KRITIK = {
    'tur': 'V427',
    'b117_cift_eksen': {
        'denklem_konum_farki': b117['b117_testi']['denklem_konum_farki'],
        'crc_fark': b117['b117_testi']['crc_fark'],
        'yasa': '117/117', 'denklem': '37/37',
        'commit': b117['b117_testi']['gercek']['commit_insn'],
        'capalar': {k: v['birebir'] for k, v in b117['capalar'].items()},
        'iz': f"{b117['iz']['satir']:,} satır Δ≠1={b117['iz']['delta_ne1']}"},
    'b118_kesfi': b117.get('b118_kesfi', {}),
    'b118_yuruyus_govdesi': {
        'hiz': '16 talimat/bayt',
        'parcalar': ['DONGU_A kümesi 0x10721d6d-86',
                     'CRC alt-çevrimi 0x105813c2-d2 (shr ecx,8 = Y361)',
                     'tablo adımı 0x106141d9'],
        'yazmaclar': 'EAX imaj-imleç · EDX kalan-bayt · ECX CRC'},
    'bolge_programi_kaynagi': kaynak['hukum'],
    'sing_prolog': {
        'statik': {p: v['canli_talimatlar'] for p, v in prolog['statik'].items()},
        'ampirik': prolog['ampirik_yasalar']},
    'sing_iz_reproduksiyon': {
        'kapı': 'NtRaiseHardError @#141.307.785 — v421s5 ile özdeş',
        'crash': '@#142.988.310 FETCH-UNMAPPED — özdeş',
        'keylog': '7.657 — özdeş',
        'olay_yazma': 'son-ek 60K birebir (v427u2 600K halka ⊃ v421s5 60K)'},
    'motor_kurtarma': {
        'modul': '102 + v417_2a dinamik-import zinciri (v427_0b özyinelemeli)',
        'ikili': '2 UNPACKED DLL — blob sha birebir',
        'motor_sonda': '4/4 (v426_0a)'},
    'crack': 'YOK',
}
json.dump(KRITIK, open(f'{DL}/v427_kritik_bulgular.json', 'w'), indent=1,
          ensure_ascii=False)

# ---- 2) tamamlanma ----
MOB_YENI, SING_YENI = 92.0, 79.0
TAMAMLANMA = {
    'tur': 'V427 tamamlanma analizi',
    'mob': {
        'onceki': 90.6, 'yeni': MOB_YENI, 'artis': round(MOB_YENI - 90.6, 1),
        'gerekce': [
            'b117 ÇİFT EKSEN KESİN (V427-1): denklem +0 · crc sıfır — YASA 117/117 · DENKLEM 37/37 (v427u1: 900.000 satır Δ≠1=0, 4 çapa birebir)',
            'b118 keşfi iki-eksen-kesin: @#100.288.070 · 0x107763e3 · 13.626 · crc 0x66daaff7 · commit @#100.506.091',
            'b118 yürüyüş gövdesi doğrulandı: 16 talimat/bayt — DONGU_A + 0x105813c2-d2 CRC alt-çevrimi (shr ecx,8 = Y361) + 0x106141d9 · EDX bayt-sayacı tutarlı',
            'BÖLGE PROGRAMININ KAYNAĞI ÇÖZÜLDÜ (Y369): tanımlayıcılar SAKLANMIYOR — VM bytecode ÜRETİYOR; taban = RVA | 0x10000000 @0x105da89a evrensel (b114/b116/b117/b118; 128 yazım)',
            'yükleyici paylaşılan kod: 0x1055f45f→[0x2f7b54] · 0x105d6303→[0x2f7b58] · kazıma [esp+0x3c] — üç örnekte aynı',
            'negatif kanıtlar: statik arama 0 (ham+3 maske × 2 imaj) · öz-referans 0 (5 desen) · anahtar yalnız VM yığın bandında',
        ]},
    'sing': {
        'onceki': 78.0, 'yeni': SING_YENI, 'artis': round(SING_YENI - 78.0, 1),
        'gerekce': [
            'prolog STATİK semantik: poz0/1/3/4 = fetch+EBP+++xor dl,bl · poz2 deşifresiz istisna · poz5 [esi]+ESI+=4',
            'ölü-gürültü sınıflaması kaydırma-maskelemeyle (sar 0xd9→25, sal 0x96→22, rcr 0x85→5)',
            'prolog AMPİRİK (v427u2, 1.647.785 satır): açıklık TAM 5 bayt (278/278 %100) · sıralı 5-li 31 geçiş · BL anahtar {70,181,57,18,76} segment-başı · poz5 = .UzA2 işaretçi akışı (0x105d7709 ↔ 0x10ac227c dönüşümlü)',
            'SING iz yeniden-üretimi: v427u2 → v421s5 4 çapa birebir (kapı/crash/keylog/olay-son-ek)',
            'motor kurtarma #2 (Y368): özyinelemeli bağımlılık çözücü + blob-sha ikili kurtarma',
        ]},
    'genel': {'onceki': 85.6,
              'yeni': round(MOB_YENI * 0.6 + SING_YENI * 0.4, 1),
              'formul': 'MOB %60 + SING %40',
              'hesap': f'{MOB_YENI} × 0,6 + {SING_YENI} × 0,4 = '
                       f'{MOB_YENI * 0.6 + SING_YENI * 0.4:.2f}'},
    'crack': 'YOK — çatlak bulunmadı; kanıt disiplini sürüyor',
    'v428_onerileri': [
        'b118 testi — bütçe ≥100,6M; commit @#100.506.091 (denklem KESİN) · crc 0x66daaff7 (yasa KESİN)',
        'tanımlayıcı ÜRETİCİ programın tam türetimi — 0x105da89a zincirinin bytecode karşılığı (Y369 derinleştirme)',
        'kampanya sürdürme — shard-0 (ilk hit beklentisi ~3)',
        'SING iç-çevrim faz handler semantiği (6-handler dairesel kuyruk)',
        'orijinal dosya — 14. tur (429 sürerse)',
    ],
}
json.dump(TAMAMLANMA, open(f'{DL}/v427_tamamlanma_analizi.json', 'w'),
          indent=1, ensure_ascii=False)
print('kritik bulgular + tamamlanma yazıldı')

# ---- 3) ana push ----
for f, rel in (
        (f'{DL}/DURUM_RAPORU_V427.md', 'DURUM_RAPORU_V427.md'),
        (f'{DL}/v427_kritik_bulgular.json', 'v393_ciktilar/v427_kritik_bulgular.json'),
        (f'{DL}/v427_tamamlanma_analizi.json', 'v393_ciktilar/v427_tamamlanma_analizi.json'),
        (f'{DL}/Yontemler.md', 'Yontemler.md'),
        (f'{DL}/TotalGuided.md', 'TotalGuided.md')):
    kopyala(f, rel)
for f in ('v427_1_b117_test.json', 'v427_2a_bolge_kaynak.json',
          'v427_2b_koken_zinciri.json', 'v427_2c_bolge_kaynak_nihai.json',
          'v427_4a_prolog_statik.json', 'v427_4b_prolog_ampirik.json',
          'v427_4c_prolog_nihai.json', 'v427_4_sing_disgovde_nihai.json'):
    kopyala(f'{W}/{f}', f'v393_ciktilar/{f}')
kopyala(f'{W}/log/v427_kampanya_s0.log', 'kampanya/log/v427_kampanya_s0.log')
kopyala('/home/z/my-project/work/orijinal/indirme_denemeleri.log',
        'orijinal/indirme_denemeleri.log')
for f in glob.glob(f'{W}/log/v427u1*.log') + glob.glob(f'{W}/log/v427u2*.log'):
    kopyala(f, f'ham_veri/v393/log/{os.path.basename(f)}')

git('add', '-A')
git('commit', '-m', 'V427-8a: b117 çift eksen kesin (yasa 117/117, denklem '
                    '37/37) + bölge programı kaynağı çözüldü (VM üretiyor) '
                    '+ SING prolog semantiği (statik+ampirik) + katalog '
                    'Y368-Y371')
r = git('push', 'origin', 'HEAD:main')
print(r.stdout[-150:], r.stderr[-200:])
head = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=f'{WORK}/repo',
                      capture_output=True, text=True).stdout.strip()
print('ANA PUSH HEAD:', head[:7])
open(f'{W}/v427_ana_push_head.txt', 'w').write(head)
shutil.rmtree(WORK, ignore_errors=True)
print('/tmp klonu temizlendi')
