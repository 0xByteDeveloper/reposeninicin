#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V485-14: ARŞİV PUSH — V485 (git-data API — V476-5/V477-15 yöntemi).
Token yalnız istek başlığında geçici kullanılır; ekrana/depo/config'e yazılmaz."""
import base64, hashlib, json, os, time, glob, urllib.request

PAT = open('/home/z/my-project/work/.gh_token').read().strip()
API = 'https://api.github.com/repos/0xByteDeveloper/reposeninicin'
KOK = '/home/z/my-project'

def istek(metot, yol, govde=None, deneme=5):
    for d in range(deneme):
        try:
            veri = json.dumps(govde).encode('utf-8') if govde is not None else None
            h = {'Authorization': f'token {PAT}',
                 'Accept': 'application/vnd.github+json',
                 'User-Agent': 'v485-push'}
            if veri:
                h['Content-Type'] = 'application/json'
            req = urllib.request.Request(API + yol, data=veri, headers=h, method=metot)
            with urllib.request.urlopen(req, timeout=900) as r:
                ham = r.read()
                return json.loads(ham) if ham else {}
        except Exception as e:
            if d == deneme - 1:
                raise
            print(f'  yeniden deneme ({d+1}/{deneme}): {e}')
            time.sleep(8 * (d + 1))

def blob_yukle(yol):
    ham = open(os.path.join(KOK, yol), 'rb').read()
    sha = hashlib.sha256(ham).hexdigest()
    r = istek('POST', '/git/blobs', {'content': base64.b64encode(ham).decode('ascii'), 'encoding': 'base64'})
    return r['sha']

DOSYALAR = []
# 1) v485 betikleri
DOSYALAR += [(p, '100644', 'blob') for p in sorted(glob.glob('scripts/v485_*.py'))]
# 2) araç kaynakları + ikilileri
for p in ['work/tools_src/dump_host.c', 'work/tools_src/dump_host2.c',
          'work/tools_bin/dump_host.exe', 'work/tools_bin/dump_host2.exe']:
    DOSYALAR.append((p, '100644', 'blob'))
# 3) kanıt arşivi (küçük günlükler + iki anlık-görüntü)
for p in ['scripts/v485_sdumps/dl_kal7.txt', 'scripts/v485_sdumps/dl_kal6.txt',
          'scripts/v485_sdumps/sdump_log_kal8.txt', 'scripts/v485_sdumps/sdump_log_kal4.txt',
          'scripts/v485_sdumps/sdump_kal7_1.bin', 'scripts/v485_sdumps/sdump_kal8_1.bin']:
    if os.path.exists(os.path.join(KOK, p)):
        DOSYALAR.append((p, '100644', 'blob'))
# 4) teslim MD'leri (ana + TEK_PROJE aynaları)
for p in ['download/SIFRELI_STRINGLER_SINGULARITY_V485.md',
          'download/STRING_SIFRE_COZUM_V485.md',
          'download/DENETIM_VRAPOR_TARAMA_V485.md',
          'download/METRIK_DENETIMI_V485.md',
          'download/DURUM_RAPORU_V485.md',
          'download/KALAN_ISLER.md', 'download/CHANGELOG.md',
          'download/TEK_PROJE/KALAN_ISLER.md', 'download/TEK_PROJE/CHANGELOG.md',
          'download/TEK_PROJE/download/SIFRELI_STRINGLER_SINGULARITY_V485.md',
          'download/TEK_PROJE/download/STRING_SIFRE_COZUM_V485.md',
          'download/TEK_PROJE/download/DENETIM_VRAPOR_TARAMA_V485.md',
          'download/TEK_PROJE/download/METRIK_DENETIMI_V485.md',
          'download/TEK_PROJE/download/DURUM_RAPORU_V485.md',
          'download/TEK_PROJE/download/DURUM_RAPORLARI/DURUM_RAPORU_V485.md']:
    DOSYALAR.append((p, '100644', 'blob'))

MESAJ = """V485 — Singularity string şifresi: MODEL KIRILDI (mono-F)

İş-1 (string şifresi):
- Tek-alfabetik ikame F kanıtlandı: 3 farklı-hiza tekrar çifti (Δ20/Δ194/Δ30, hiçbiri 8'in katı değil)
  + 14 06 2b 01 deseninin 8 hizanın TÜMÜNDE dağılımı — dönen-XOR/CYCLE kesin öldü
- V481 S⊕CYCLE modeli dürüstçe çürütüldü (S-kutusunun pozisyon-bulaşık yaratık olduğu;
  kullanıcı-15 kısmi okumaları geçersiz)
- .data başlangıç tablosu (0x1017a000-0x1017a483) = ASLR rebase (delta=taban>>16,
  iki farklı tabanla canlı kanıt) — şifre değil
- 4 koşu-zamanı deneyi: +0x75361 imza-tarama çökmesi canlı; kalkan inline kancaları
  VMP yüklemesini bozar (stealth=acik kuralı); string havuzları oyun-dışı çözülmüyor
  (D3D9 host dahil) → decryptor menü inşasında (oyun-içi) çalışıyor
- F tablosu: 8-çift hipotez ('Name: ' satır şablonu; 0x01=frekans-1 → F('e'))
- Teslim: SIFRELI_STRINGLER_SINGULARITY_V485.md (şifreli envanter, 112 sayfa)
  + STRING_SIFRE_COZUM_V485.md (çözüm-durumu + iki saldırı yolu)

İş-2: V-Rapor tam taraması — 154 rapor, 1 anahtarsız; 6 yeni yöntem aktarımı
(dump_host: bellek-tarama taban-keşfi, guard-page VEH; dump_host2: harici izleyici;
ASLR-rebase ayrımı; VMP-kanca-yasağı; farklı-hiza tekrar testi)

İş-3: katmanlı ilerleme algılaması yaşıyor (10-aşama boru hattı + tespitçi + manifest);
manipulated-doktrin genişletildi (VMP hedeflerinde inline-kanca yasağı)

Metrik: GOD_SSS_TIER ~%97 · DEV_PROJECT_GUIDE ~%96
Dürüst kalan: F tablosu (oyun-içi döküm / kriptogram), devirt-d, offs işlevi
"""

def main():
    t0 = time.time()
    ref = istek('GET', '/git/ref/heads/main')
    ebeveyn = ref['object']['sha']
    print(f'V485 push — zincir: {ebeveyn[:7]} → yeni')
    agac = []
    for yol, mod, tip in DOSYALAR:
        sha = blob_yukle(yol)
        agac.append({'path': yol, 'mode': mod, 'type': tip, 'sha': sha})
    print(f'ağaç: {len(agac)} girdi')
    t = istek('POST', '/git/trees', {'base_tree': ebeveyn, 'tree': agac})
    print('tree:', t['sha'][:10])
    c = istek('POST', '/git/commits', {'message': MESAJ, 'tree': t['sha'], 'parents': [ebeveyn]})
    print('commit:', c['sha'][:10])
    r = istek('PATCH', '/git/refs/heads/main', {'sha': c['sha'], 'force': False})
    print('ref güncellendi:', r['object']['sha'][:10])
    dt = time.time() - t0
    print(f'TAMAM — {dt:.1f} sn')
    json.dump({'ebeveyn': ebeveyn, 'yeni': c['sha'], 'sure_sn': round(dt, 1), 'dosya': len(DOSYALAR)},
              open(f'{KOK}/work/v485_push.json', 'w'), indent=1)

if __name__ == '__main__':
    main()
