#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V489-11: ARŞİV PUSH — V489 (git-data API — V485-14 yöntemi)."""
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
                 'User-Agent': 'v489-push'}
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
    b64 = base64.b64encode(ham).decode()
    r = istek('POST', '/git/blobs', {'content': b64, 'encoding': 'base64'})
    return r['sha']

DOSYALAR = []
DOSYALAR += [(p, '100644', 'blob') for p in sorted(glob.glob('scripts/v489_*.py'))]
DOSYALAR.append(('work/tools_src/kalkan_v489.c', '100644', 'blob'))
DOSYALAR.append(('work/tools_src/yeni/v489_ek_blok.c', '100644', 'blob'))
# kanıt: kalkan logları + deney çıktıları (metin olanlar)
for p in sorted(glob.glob('scripts/v489_kanit/kalkan_*.log')) + \
          sorted(glob.glob('scripts/v489_kanit/*.txt')) + \
          sorted(glob.glob('scripts/v489_kanit/kalkan_taradi.txt')) + \
          sorted(glob.glob('scripts/v489_kanit/imgui_pencere.txt')):
    DOSYALAR.append((p, '100644', 'blob'))
for p in ['scripts/v489_S_kutusu_tam.json', 'scripts/v489_S2.json']:
    if os.path.exists(os.path.join(KOK, p)):
        DOSYALAR.append((p, '100644', 'blob'))
# raporlar (hem download/ hem TEK_PROJE mirror)
for p in ['download/DURUM_RAPORU_V489.md',
          'download/COZULMUS_STRINGLER_SINGULARITY_V489.md',
          'download/METRIK_DENETIMI_V489.md',
          'download/TEK_PROJE/download/DURUM_RAPORU_V489.md',
          'download/TEK_PROJE/download/COZULMUS_STRINGLER_SINGULARITY_V489.md',
          'download/TEK_PROJE/download/METRIK_DENETIMI_V489.md',
          'download/TEK_PROJE/download/DURUM_RAPORLARI/DURUM_RAPORU_V489.md',
          'download/TEK_PROJE/work/tools_src/kalkan_v489.c']:
    if os.path.exists(os.path.join(KOK, p)):
        DOSYALAR.append((p, '100644', 'blob'))

MESAJ = """V489 — dış kaynak entegrasyonu (KozDbg + VMP 3.5.1 src + UniversalMVPUIAlgorithm) + kök-neden kanıtları + S-kutusu saldırısı

Kullanıcı emri: KozDbg/VMP-kaynağı/UMVP ile antidbg adımını tamamla,
menüye ulaş + kapanmayı engelle + stringleri çöz; menüyü SS al (Singularity+Mobware).

Kalkan V489 (work/tools_src/kalkan_v489.c — 2316 satır, yeni A9-A16):
- A9 temiz PEB (VMP loader.cc:1798 karşılığı), A10 DOKUZ kancalı tam
  ölüm-parkı (RaiseFailFastException/RtlExitUserProcess/RtlReportSilentProcessExit/
  NtRaiseHardError/FatalAppExitA/abort×2 + mevcut üçlüsü — hepsi park +
  tüm-thread EIP dökümü), A11 EIP izleyici (250 ms ölüm-anı kanıtı),
  A12 ImGui form tarayıcı (UniversalMVPUIAlgorithm yaklaşımı — ID==ImHashStr(Name);
  ImHashStr portu 30/30 yerel doğrulama, CRC32-LUT + CRC32C çift varyant),
  A13 havuz dökümcü (S0 ANINDA diske + delta + tam), A14 cfg-bahçe
  [0x400000,0x1630000) 64K adım, A15 WOW64 syscall kapısı (fs:[0xC0] — dürüst
  başarısızlık: A16 histogram 0 syscall = geçiş yolu değil), A16 syscall
  histogramı, kancalar=kapali (Themida temiz mod), VEH tarayıcı-bölgesi
  kayıt dökümü + kalkan_taradi.txt madenciliği

x1 — STRINGLER:
- S: 9 kanıtlı → 17 çift (alfabe-çıpası + 100 kelimelik sözlük + bijeksiyon
  oylaması — scripts/v489_10_s_saldiri.py); kapsam %23.2 → %33.6
- HAVUZ KEŞFİ: çalışma-zamanı .data %100 SIFIR (havuz_tam kanıt) — şifreli
  havuz unpacked restorasyonda; VMP ihtiyaç anında yazar → tam çözüm menüye
  bağımlı (KESİNLEŞTİ)
- Mobware .data: decryptor ÇALIŞTI (31 sayfa, 1868 string — imagehlp/Detours
  API'leri dahil: Mobware Microsoft Detours kullanıyor)

x2 — MENÜLER: dürüst — GÖRÜNTÜLENEMEDİ. Singularity kök nedeni KANITLANDI:
+0x75290 = MSVC float→string formatlayıcı (v489_5 çözümlemesi; V487'nin
'imza tarayıcı' yorumu düzeltildi); oyun istemcisi süreçte yok → NULL → init
ölümü. VMware PC'de yok (vm.count=0). Mobware: Themida fast-fail, temiz modda
bile ~60 sn'de öldü.

x3 — ÖLÜM: dokuzlu park kuruldu; süreç yine öldü — TEŞHİS MODUNDA DA
(VEH tamamen dokunmasız) ölüm sürdüğü için sistematik olduğu KANITLANDI;
VMP 3.5.1 kaynağından TF+DR tuzağı (loader.cc:2438-56) ve ProcessDebugObjectHandle
'|| debug_object==0' kanca-dedektör tuzağı satır kanıtlarıyla belgelendi.

Metrik: pytest 177+1 skip yeşil · deney zinciri 6 koşu kanıtlı
(v489_3/7/9 + teshis + mobware) · raporlar V489 üçlüsü yazıldı
"""

def main():
    t0 = time.time()
    ref = istek('GET', '/git/ref/heads/main')
    ebeveyn = ref['object']['sha']
    print(f'V489 push — zincir: {ebeveyn[:7]} → yeni')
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
    json.dump({'ebeveyn': ebeveyn, 'yeni': r['object']['sha']},
              open(os.path.join(KOK, 'work/v489_push.json'), 'w'))
    print(f'süre: {time.time()-t0:.0f} sn')

if __name__ == '__main__':
    main()
