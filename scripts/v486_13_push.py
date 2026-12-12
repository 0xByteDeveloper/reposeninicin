#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V486 · 13 — ARŞİV PUSH (git-data API). Token yalnız başlıkta geçici."""
import base64, hashlib, json, os, time, glob, urllib.request

PAT = open('/home/z/my-project/work/.gh_token').read().strip()
API = 'https://api.github.com/repos/0xByteDeveloper/reposeninicin'
KOK = '/home/z/my-project'

def istek(metot, yol, govde=None, deneme=5):
    for d in range(deneme):
        try:
            veri = json.dumps(govde).encode('utf-8') if govde is not None else None
            h = {'Authorization': f'token {PAT}', 'Accept': 'application/vnd.github+json',
                 'User-Agent': 'v486-push'}
            if veri:
                h['Content-Type'] = 'application/json'
            req = urllib.request.Request(API + yol, data=veri, headers=h, method=metot)
            with urllib.request.urlopen(req, timeout=900) as r:
                ham = r.read()
                return json.loads(ham) if ham else {}
        except Exception as e:
            if d == deneme - 1:
                raise
            time.sleep(8 * (d + 1))

def blob_yukle(yol):
    ham = open(os.path.join(KOK, yol), 'rb').read()
    r = istek('POST', '/git/blobs', {'content': base64.b64encode(ham).decode('ascii'), 'encoding': 'base64'})
    return r['sha']

DOSYALAR = []
DOSYALAR += [(p, '100644', 'blob') for p in sorted(glob.glob('scripts/v486_*.py'))]
for p in ['work/tools_src/kalkan.c', 'work/tools_src/dump_host.c', 'work/tools_src/dump_host2.c']:
    DOSYALAR.append((p, '100644', 'blob'))
for p in ['scripts/v486_sdumps/sdump_log_kal9.txt', 'scripts/v486_sdumps/sdump_log_kal10.txt',
          'scripts/v486_sdumps/sdump_kal10_1.bin', 'scripts/v486_F3.json',
          'scripts/v486_tekrarlar.json', 'scripts/v486_lm.json',
          'scripts/v485_0_sayfalar.json', 'scripts/kullanici_stringleri.json']:
    if os.path.exists(os.path.join(KOK, p)):
        DOSYALAR.append((p, '100644', 'blob'))
for p in ['download/SIFRELI_STRINGLER_SINGULARITY_V486.md',
          'download/COZULMUS_STRINGLER_SINGULARITY_V486.md',
          'download/METRIK_DENETIMI_V486.md',
          'download/DURUM_RAPORU_V486.md',
          'download/KALAN_ISLER.md', 'download/CHANGELOG.md',
          'download/TEK_PROJE/KALAN_ISLER.md', 'download/TEK_PROJE/CHANGELOG.md',
          'download/TEK_PROJE/download/SIFRELI_STRINGLER_SINGULARITY_V486.md',
          'download/TEK_PROJE/download/COZULMUS_STRINGLER_SINGULARITY_V486.md',
          'download/TEK_PROJE/download/METRIK_DENETIMI_V486.md',
          'download/TEK_PROJE/download/DURUM_RAPORU_V486.md',
          'download/TEK_PROJE/download/DURUM_RAPORLARI/DURUM_RAPORU_V486.md']:
    DOSYALAR.append((p, '100644', 'blob'))

MESAJ = """V486 — F tablosu 18 kanıtlı çift + D3D panel deneyleri

İş-1 (string şifresi — full çözüm girişimi):
- F: 8 → 18 kanıtlı çift. Yeni imza eşleşmeleri: 'DriveName' (D,r,i,v),
  'generic' (g,n,c — r=32/i=16 çapraz-doğrulaması), '3.11.3' (3,.,1)
- 'Name: %s' = 14 06 2b 01 22 26 35 11 → 18 konumda birebir (joker arama)
- 26-bayt tablo periyodu keşfi; .rdata HWID alan-tablosu bağlamı (0xaa3940):
  MachineGUID/hwid_data.json/DriveSerial/MACAddress/.../PC Name: %s
- Kullanıcı 15: kısmi çözüm YALNIZ kilitli çiftlerle (· = bilinmeyen);
  LM tırmanışının tahminleri yanlış-atama riski nedeniyle çözüme DAHİL EDİLMEDİ (dürüst)
- Kalan ~20 F girişi: ?sName(×16), ri?s(×9), ??e :?ea?s(×6), ??D?%? — açık

İş-2 (D3D panel koşusu — kullanıcı emri: 'metin2 olmadan d3d panelde koş'):
- kal8/9/10 zincirleri; kalkan cikis_guard=acik modu (A4-only) eklendi
- KALKAN-ÖNCE sırası kanıtlandı: VMP yükleme bozulmadan tamam (0x724D0000, 2.8 sn)
- +0x75361 Event1000: VEH yakalayamadan ölüm (kalkan logu sessiz — çifte-hata şüphesi)
- Havuzlar oyun-dışı ortamda ÇÖZÜLMÜYOR (menü inşası tetiklenmiyor)

Metrik: GOD_SSS_TIER ~%97 · DEV_PROJECT_GUIDE ~%96,5
Teslim: SIFRELI/COZULMUS_STRINGLER_SINGULARITY_V486.md + kanıt arşivi
"""

def main():
    t0 = time.time()
    ref = istek('GET', '/git/ref/heads/main')
    ebeveyn = ref['object']['sha']
    print(f'V486 push — zincir: {ebeveyn[:7]} → yeni')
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
    print(f'TAMAM — {time.time()-t0:.1f} sn')
    json.dump({'ebeveyn': ebeveyn, 'yeni': c['sha']}, open(f'{KOK}/work/v486_push.json', 'w'))

if __name__ == '__main__':
    main()
