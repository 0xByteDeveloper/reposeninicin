#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V477-15: ARŞİV PUSH — V477 (git-data API — V476-5 yöntemi).

Zincir: 1e7e1def (V476 push) → bu commit (V477).
"""
import base64
import hashlib
import json
import os
import time
import urllib.request

PAT = open('/home/z/my-project/work/.gh_token').read().strip()
API = 'https://api.github.com/repos/0xByteDeveloper/reposeninicin'
KOK = '/home/z/my-project'


def istek(metot, yol, govde=None, deneme=5):
    for d in range(deneme):
        try:
            veri = json.dumps(govde).encode('utf-8') if govde is not None else None
            h = {'Authorization': f'token {PAT}',
                 'Accept': 'application/vnd.github+json',
                 'User-Agent': 'v477-push'}
            if veri:
                h['Content-Type'] = 'application/json'
            req = urllib.request.Request(API + yol, data=veri, headers=h,
                                         method=metot)
            with urllib.request.urlopen(req, timeout=900) as r:
                ham = r.read()
                return json.loads(ham) if ham else {}
        except Exception as e:
            if d == deneme - 1:
                raise
            print(f'  yeniden deneme ({d + 1}/{deneme}): {e}')
            time.sleep(8 * (d + 1))


def blob_yukle(yol):
    ham = open(os.path.join(KOK, yol), 'rb').read()
    sha = hashlib.sha256(ham).hexdigest()
    print(f'  blob: {yol} ({len(ham):,} B)')
    r = istek('POST', '/git/blobs',
              {'content': base64.b64encode(ham).decode('ascii'),
               'encoding': 'base64'})
    return r['sha']


DOSYALAR = [
    # kanıt betikleri
    ('scripts/v477_0_okv_tablo_kesif.py', '100644', 'blob'),
    ('scripts/v477_1_stub_derin_iz.py', '100644', 'blob'),
    ('scripts/v477_2_v_hash_testi.py', '100644', 'blob'),
    ('scripts/v477_3_duyarlilik.py', '100644', 'blob'),
    ('scripts/v477_4_veri_akisi.py', '100644', 'blob'),
    ('scripts/v477_5_idata_kume_kdf.py', '100644', 'blob'),
    ('scripts/v477_6_akis_seed_cozumu.py', '100644', 'blob'),
    ('scripts/v477_7_isim_blob_avi.py', '100644', 'blob'),
    ('scripts/v477_8_veri_hasadi.py', '100644', 'blob'),
    ('scripts/v477_9_hash_bataryasi.py', '100644', 'blob'),
    ('scripts/v477_10_kayit_cozum.py', '100644', 'blob'),
    ('scripts/v477_11_yinelemeli_baglama.py', '100644', 'blob'),
    ('scripts/v477_12_terminal_delta.py', '100644', 'blob'),
    ('scripts/v477_13_referanssiz_onyukleme.py', '100644', 'blob'),
    ('scripts/v477_14_fullunpack_v2.py', '100644', 'blob'),
    # kanıt çıktıları
    ('out/v477/okv_deterministik.json', '100644', 'blob'),
    ('out/v477/veri_hasadi.json', '100644', 'blob'),
    ('out/v477/temiz_v.json', '100644', 'blob'),
    ('out/v477/terminal_delta.json', '100644', 'blob'),
    ('out/v477/nihai_baglama.json', '100644', 'blob'),
    ('out/v477/fullunpack_v2.json', '100644', 'blob'),
    ('out/v477/idata_akis_seed.json', '100644', 'blob'),
    ('out/v477/kayit_coZum.json', '100644', 'blob'),
    ('out/v477/baglama_olcum.json', '100644', 'blob'),
    ('out/v477/k_cozum_v2.json', '100644', 'blob'),
    # belgeler
    ('download/Yontemler.md', '100644', 'blob'),
    ('knowledge/yontem_endeksi.yaml', '100644', 'blob'),
    ('DEV_PROJECT_GUIDE.md', '100644', 'blob'),
    ('CHANGELOG.md', '100644', 'blob'),
    ('download/DURUM_RAPORU_V477.md', '100644', 'blob'),
    ('download/GOD_SSS_TIER_REHBERI.md', '100644', 'blob'),
    ('download/ImguimDemo.vmp_FULLUNPACK_v2.exe', '100644', 'blob'),
]

MESAJ = """V477: H4-2b KAPANIŞI — import isim şifresi referanssız kırıldı

- Ö69 deterministik okuma kestirimi (Y459): 4-koşu rastgele-çağıran
  kesişimi — her koçan stub'ı tam 1 .Okv tablo okuması (junk elenir)
- Y460 koçan-tablo paylaşım kanunu: aynı API = aynı .Okv adresi + aynı
  4-bayt V (MessageBoxA 9 kopya → 0x6a6fdd → 0x9899a98a)
- Ö71 terminal-duyarlılık (Y461): terminal = V + K_junk + imm32 (bit
  pertürbasyonuyla toplama-deseni kanıtı)
- Ö75 çözücü kayıt dizisi (Y462): .]9M'de 12-bayt adımlı
  [dll-grup-başlığı][isim-blob RVA][.Okv-T RVA] — ~660 kayıt
- Ö76 konumsal-XOR isim şifresi (Y463): blob = isim ⊕ K(i); kanıt:
  MessageBoxA/W önekleri 10 bayt özdeş, 11. baytta A/W ayrışır
- Ö77 referanssız K önyüklemesi (Y464/Y465): .]9M düzmetin DLL adları +
  hint/name + .Okv CRT grubu çapa-oylaması → K[0..32] kanıtlı, kuyruk
  istatistiksel; tuzaklar: aynı-blob Fls çifti (aslında Tls kayıtları!)
  ve charset eşitlikleri
- Ö78 e8-atıf düzeltmesi (Y466): ±16 pencere 87/257 stub'ı komşu koçana
  atıyordu — hata ölçümdeymiş; doğru atıf delta ∈ {-1, 0}
- ÖLÇÜM: koçan↔API ad bağlaması %94,5 REFERANSSIZ (205/217, ≥%90 ✅)
  · %99,5 tam-K (216/217) · 266 girdilik referanssız import tablosu
  (DLL grupları çözüldü: d3d11/USER32/GDI32/SHELL32/IMM32/dwmapi/
  MSVCP140/VCRUNTIME140/api-ms-win-crt-×9…)
- FULLUNPACK v2: .text farkı 2284 → 53 bayt (%0,007; kalan 13 bölge =
  düz-e8 girişleri, L4 halkası)
- K evrensellik testi NEGATİF (dosya-başına anahtar) — önyükleme zinciri
  her dosyada çalışır
- GOD_SSS_TIER_REHBERI.md (YENİ): dört-a tanımı · katman merdiveni ·
  M1-M12 ~%94 · MVP kalan ~4-6 puan · yol haritası
- SING2 .data:1075CD0E string sorusu dürüst yanıt: ÇÖZÜLMEDİ — basit
  şifre aileleri + VA-referans negatif; Y42-kampanyası sıradaki
- Yöntem kataloğu 449 → 457/457 (+Y459-Y466) · test 133+1s · yontem 7/7
"""


def main():
    t0 = time.time()
    ref = istek('GET', '/git/ref/heads/main')
    ebeveyn = ref['object']['sha']
    print(f'V477 push — zincir: {ebeveyn[:7]} → yeni')
    agac = []
    for yol, mod, tip in DOSYALAR:
        sha = blob_yukle(yol)
        agac.append({'path': yol, 'mode': mod, 'type': tip, 'sha': sha})
    print(f'ağaç: {len(agac)} girdi')

    t = istek('POST', '/git/trees', {'base_tree': ebeveyn, 'tree': agac})
    print('tree:', t['sha'][:10])

    c = istek('POST', '/git/commits',
              {'message': MESAJ, 'tree': t['sha'], 'parents': [ebeveyn]})
    print('commit:', c['sha'][:10])

    r = istek('PATCH', '/git/refs/heads/main',
              {'sha': c['sha'], 'force': False})
    print('ref güncellendi:', r['object']['sha'][:10])
    dt = time.time() - t0
    print(f'TAMAM — {dt:.1f} sn')
    json.dump({'ebeveyn': ebeveyn, 'yeni': c['sha'], 'sure_sn': round(dt, 1),
               'dosya': len(DOSYALAR)},
              open(f'{KOK}/work/v477_push.json', 'w'), indent=1)


if __name__ == '__main__':
    main()
