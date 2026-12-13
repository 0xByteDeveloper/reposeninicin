#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V487 · 9 — ARŞİV PUSH (git-data API). Token yalnız başlıkta geçici."""
import base64, hashlib, json, os, time, glob, urllib.request

PAT = open('/home/z/my-project/work/.gh_token').read().strip()
API = 'https://api.github.com/repos/0xByteDeveloper/reposeninicin'
KOK = '/home/z/my-project'

def istek(metot, yol, govde=None, deneme=5):
    for d in range(deneme):
        try:
            veri = json.dumps(govde).encode('utf-8') if govde is not None else None
            h = {'Authorization': f'token {PAT}', 'Accept': 'application/vnd.github+json',
                 'User-Agent': 'v487-push'}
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
DOSYALAR += [(p, '100644', 'blob') for p in sorted(glob.glob('scripts/v487_*.py'))]
for p in ['work/tools_src/kalkan.c', 'work/tools_src/d3dx_host.c', 'work/tools_src/dump_host2.c',
          'work/tools_src/imza_bahce.h']:
    DOSYALAR.append((p, '100644', 'blob'))
# TEK_PROJE v0.9.0 kaynak + test + cli + docs
for p in ['download/TEK_PROJE/vmp394/string_sifre.py',
          'download/TEK_PROJE/tests/test_string_sifre.py',
          'download/TEK_PROJE/vmp394/cli.py',
          'download/TEK_PROJE/vmp394/__init__.py',
          'download/TEK_PROJE/CHANGELOG.md',
          'download/TEK_PROJE/KALAN_ISLER.md',
          'download/TEK_PROJE/work/tools_src/kalkan.c',
          'download/TEK_PROJE/work/tools_src/d3dx_host.c',
          'download/TEK_PROJE/work/tools_src/dump_host2.c',
          'download/TEK_PROJE/work/tools_src/imza_bahce.h']:
    if os.path.exists(os.path.join(KOK, p)):
        DOSYALAR.append((p, '100644', 'blob'))
# kanıt: V487 zincir logları (metin olanlar)
for p in sorted(glob.glob('scripts/v487_sdumps/kalkan_*.log')) + \
          sorted(glob.glob('scripts/v487_sdumps/host_*.log')) + \
          ['scripts/v487_1_sonuc.json', 'scripts/v487_2_imzalar.json',
           'scripts/v487_imza_tam_liste.json', 'scripts/v487_4_sonuc.json',
           'scripts/v487_bütünlük.json', 'scripts/v487_F_runtime.json',
           'scripts/v487_sonuc.json']:
    if os.path.exists(os.path.join(KOK, p)):
        DOSYALAR.append((p, '100644', 'blob'))
for p in ['download/COZULMUS_STRINGLER_SINGULARITY_V487.md',
          'download/DURUM_RAPORU_V487.md',
          'download/METRIK_DENETIMI_V487.md',
          'download/TEK_PROJE/download/COZULMUS_STRINGLER_SINGULARITY_V487.md',
          'download/TEK_PROJE/download/METRIK_DENETIMI_V487.md',
          'download/TEK_PROJE/download/DURUM_RAPORLARI/DURUM_RAPORU_V487.md']:
    DOSYALAR.append((p, '100644', 'blob'))

MESAJ = """V487 — akıllı tersine çevirici v0.9.0 (mono-F koda geçti) + süreç yaşatma kanıtı + imza bahçesi

İş-1 → akıllı tersine çevirici GÜNCELLENDİ (kullanıcı sorusu: 'güncelledin mi kaynak kodları?'):
- vmp394/string_sifre.py v2: mono-F modeli (V485 kanıt) KAYNAK KODA GEÇTİ;
  V481'in çürütülmüş S⊕CYCLE modeli + S-kutusu koddan SİLİNDİ
- F_KANITLI 18 çift + sablon_esle/F_ogren (birebir + çelişkisiz kabul kuralı)
- İki dürüst düzeltme: '26-bayt sabit periyot' iddiası geri alındı (tekrar
  satırlar gerçek: 460 grup, aralıklar değişken); HWID tablo adresi
  0xaa3940 → 0x10171934
- test_string_sifre.py 17/17; v0.9.0; CLI --stage strings uçtan uca;
  COZULMUS_..._V487.md artık ARAÇTAN üretiliyor (scripts/v487_8_md_arac.py)

Binary bütünlüğü (kullanıcı sorusu: 'binary değişiyor mu, yeniden unpack mi?'):
- HAYIR: 4 hash grubu kanıtı; mtimes 12-09/10; analiz salt-okunur;
  yeniden unpack YOK (UNPACKED.dll = V47x artefaktı); çalışma-zamanı
  deneyleri ORİJİNAL paketli DLL ile (zincir içi SHA256 doğrulaması)

İş-2 (süreç yaşatma — kullanıcı emri: 'engelleyenleri kontrol altına al'):
- Ölüm zinciri TAM ÇÖZÜLDÜ: Event1000 retrospektifi (kal8/9/10 hepsi
  +0x75361/64 C0000005) + canlı GEC/kayıt dökümü: imza taraması NULL
  zinciri → CRT → NtTerminateProcess → sessiz ölüm
- kalkan FIX1: cikis_guard dalı V486'da BOŞTU (kanca hiç kurulmuyordu) —
  düzeltildi; V487a: NtTerminateProcess park 60+ tur, süreç 15+ DK CANLI
  (42.620 kare); FIX2-5: isim+genel koruma, güvenli-okuma (sayfa bağlama),
  yığın taşması kurtarma, sessiz geçiş YOK (GEC logları), çökme kayıt dökümü,
  IPTAL hız limiti (kaskad bozulma önlendi)
- İmza bahçesi: 55 IDA imzası .text'e üretildi (51 slot + 34 rel-ret +
  ret-kayığı); çevrimdışı simülasyon doğrulandı; canlıda tarama aralığı
  bahçeye ulaşmadı (V487b-f) — aralık kaynağı VMP-virtualize (0x940861),
  sıradaki tur: kalkan'a 0x5cda0 giriş izleyicisi (this+4/this+8 logla)
- D3D sürümü KESİN: Singularity = d3dx9_43/D3D9 (import D3DXVec4Transform)
  → panel = D3D9 gerçek cihaz (zaten); D3D11 yalnız Mobware
- F12/INSERT/HOME gönderimi eklendi ('! F12 To Open/Close Menu')
- Havuzlar hâlâ çözülmedi (112 sayfa fark=0 — dürüst)

Metrik: GOD_SSS_TIER ~%97,5 · DEV_PROJECT_GUIDE ~%97
"""

def main():
    t0 = time.time()
    ref = istek('GET', '/git/ref/heads/main')
    ebeveyn = ref['object']['sha']
    print(f'V487 push — zincir: {ebeveyn[:7]} → yeni')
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
    json.dump({'ebeveyn': ebeveyn, 'yeni': c['sha']}, open(f'{KOK}/work/v487_push.json', 'w'))

if __name__ == '__main__':
    main()
