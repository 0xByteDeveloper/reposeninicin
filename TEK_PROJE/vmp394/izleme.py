# -*- coding: utf-8 -*-
"""izleme — İzleme-6 + λ protokolü (K9/K10 · DEV_PROJECT_GUIDE §10).

Kampanya (SING 3-bayt atfüzyon uzayı taraması · scripts/v418_2c) ayrı
aksında akar (K9): bu modül yalnız DURUM OKUR ve raporlar — asla
kendiliğinden restart etmez (K10: hit gelirse rapor + hazır komut +
TEK insan onayı; otomatik restart YOKTUR).

  python Project.py izleme            → durum + Poisson + (hit varsa) λ=3,0 bloğu
  python Project.py izleme --json     → makine-okur

Model (V455/V459): uzay = 2606 birim (2 shard × 1303) · tam uzay
beklenen-hit λ=3,0 · anlık λ = 3,0 × kapsam · P(0 hit) = e^(−λ).
"""
import json
import math
import os

# kampanya geometrisi (V418 fizibilite modeli · V455 restart yapısı)
TOPLAM_BIRIM = 2606
SHARD_BIRIM = 1303
TAM_UZAY_LAMBDA = 3.0
HEDEF_K = '0x0702c7c1'          # K_TASARIM (Δk_sing — V414/V416)

# öntanımlı konumlar (monorepo köküne göre — KOK/work/v393)
def _kok_bul():
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


CKPT_YOLLARI = [
    ('s0', os.path.join(_kok_bul(), 'work', 'v393', 'v418_2c_ckpt_s0.jsonl')),
    ('s1', os.path.join(_kok_bul(), 'work', 'v393', 'v418_2c_ckpt_s1.jsonl')),
]
LOG_YOLLARI = [
    ('s0', os.path.join(_kok_bul(), 'work', 'v393', 'log',
                        'v460_kampanya_sing_s0.log')),
    ('s1', os.path.join(_kok_bul(), 'work', 'v393', 'log',
                        'v460_kampanya_sing_s1.log')),
]


def _ckpt_say(yol):
    """JSONL checkpoint satır sayısı = tamamlanan birim."""
    if not os.path.isfile(yol):
        return 0, None
    n = 0
    son_degisiklik = None
    with open(yol, 'rb') as f:
        for _satir in f:
            n += 1
    son_degisiklik = os.path.getmtime(yol)
    return n, son_degisiklik


def _hit_ara(log_yolu, ckpt_yolu):
    """Kampanya çıktılarında hit kaydı ara (hit_kayit / 'HIT' satırları)."""
    bulgular = []
    for yol in (log_yolu, ckpt_yolu):
        if not os.path.isfile(yol):
            continue
        try:
            with open(yol, 'r', encoding='utf-8', errors='replace') as f:
                for satir in f:
                    if 'HIT' in satir.upper() and 'c12_hit' not in satir:
                        if 'kisitli' in satir.lower() or 'kontrol' in satir.lower():
                            continue        # pozitif-kontrol satırları
                        bulgular.append(satir.strip()[:160])
        except OSError:
            continue
    return bulgular


def izleme_durumu():
    """Kampanya durum sözlüğü — okuma-yalnız (K9/K10)."""
    shards = {}
    toplam = 0
    for ad, yol in CKPT_YOLLARI:
        n, mtime = _ckpt_say(yol)
        shards[ad] = {'ckpt': yol, 'birim': n, 'son_degisiklik': mtime}
        toplam += n
    kapsam = toplam / TOPLAM_BIRIM if TOPLAM_BIRIM else 0.0
    lam = TAM_UZAY_LAMBDA * kapsam
    p0 = math.exp(-lam)

    hitler = []
    for (ad, _yol), (_ad2, log) in zip(CKPT_YOLLARI, LOG_YOLLARI):
        hitler.extend(_hit_ara(log, _yol))

    durum = {
        'kampanya': 'SING 3-bayt atfüzyon taraması (V418-2c · 2 shard)',
        'hedef_k': HEDEF_K,
        'toplam_birim': TOPLAM_BIRIM,
        'shard': {ad: {'birim': s['birim'],
                       'kalan': max(0, SHARD_BIRIM - s['birim']),
                       'son_degisiklik': s['son_degisiklik']}
                  for ad, s in shards.items()},
        'tamamlanan': toplam,
        'kapsam': round(kapsam, 4),
        'poisson': {
            'lambda_anlik': round(lam, 3),
            'P_sifir_hit': round(p0, 4),
            'lambda_tam_uzay': TAM_UZAY_LAMBDA,
            'not': 'λ = 3,0 × kapsam · P(0 hit) = e^(−λ) — V455 modeli',
        },
        'hit': hitler,
        'hit_var': bool(hitler),
        'kanit': 'K9/K10 · V455 · V459 · DEV_PROJECT_GUIDE §10',
    }
    return durum


def _lambda_bloku(durum):
    """Hit geldiyse λ=3,0 tam-uzay protokol metni (yarı-oto — K10)."""
    kok = _kok_bul()
    satirlar = [
        '',
        '═══ λ=3,0 PROTOKOLÜ — HIT ALINDI (yarı-oto · K10) ═══',
        '',
        "Tam uzayın beklenen-hit değeri λ=3,0. Kısmi taramada hit gelirse",
        'kalan uzayın TAMAMI taranmalı (tüm adaylar çapraz doğrulanmalı).',
        '',
        'Hazır komut (ÇALIŞTIRMAK İÇİN TEK İNSAN ONAYI BEKLER —',
        'bu araç kendiliğinden restart ETMEZ):',
        '',
        f'  cd {kok}',
        '  nohup taskset -c 0 python3 -u scripts/v418_2c_sing_ucbayt.py tara 0 '
        '>> work/v393/log/kampanya_s0.log 2>&1 &',
        '  nohup taskset -c 1 python3 -u scripts/v418_2c_sing_ucbayt.py tara 1 '
        '>> work/v393/log/kampanya_s1.log 2>&1 &',
        '',
        'Onay verirsen yukarıdaki iki satırı çalıştır (çekirdek sabitleme:',
        'taskset 0/1 — V458 disiplini). Hit kaydı:', '',
    ]
    for h in durum['hit'][:8]:
        satirlar.append(f'  · {h}')
    return '\n'.join(satirlar)


def izleme_raporu(json_cikti=False):
    """İnsan-okur rapor (veya JSON)."""
    durum = izleme_durumu()
    if json_cikti:
        return json.dumps(durum, indent=1, ensure_ascii=False)
    s0 = durum['shard']['s0']
    s1 = durum['shard']['s1']
    satirlar = [
        '═══ İZLEME-6 — kampanya durumu (salt-okur · K9) ═══',
        f"hedef k       : {durum['hedef_k']} (K_TASARIM · Δk_sing)",
        f"shard-0       : {s0['birim']}/{SHARD_BIRIM} birim "
        f"(kalan {s0['kalan']})",
        f"shard-1       : {s1['birim']}/{SHARD_BIRIM} birim "
        f"(kalan {s1['kalan']})",
        f"kapsam        : %{100 * durum['kapsam']:.2f} "
        f"({durum['tamamlanan']}/{TOPLAM_BIRIM})",
        f"λ anlık       : {durum['poisson']['lambda_anlik']} "
        f"(tam uzay λ=3,0)",
        f"P(0 hit)      : %{100 * durum['poisson']['P_sifir_hit']:.1f}",
    ]
    if durum['hit_var']:
        satirlar.append(_lambda_bloku(durum))
    else:
        satirlar += [
            '',
            'hit           : YOK — tarama sürüyor (restart için: '
            'scripts/v460_b_kampanya_restart.sh — İ6 akışı, K9)',
            'λ=3,0 tetikleme: hit gelince bu komut hazır bloğu basar.',
        ]
    return '\n'.join(satirlar)
