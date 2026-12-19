#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V491-12: ARŞİV PUSH — makine devri + 6 hata kapanışı + süreçler artık yaşıyor."""
import base64, glob, hashlib, json, os, time, urllib.request

PAT = open('/home/z/my-project/work/.gh_token').read().strip()
API = 'https://api.github.com/repos/0xByteDeveloper/reposeninicin'
KOK = '/home/z/my-project'

def istek(metot, yol, govde=None, deneme=5):
    for d in range(deneme):
        try:
            veri = json.dumps(govde).encode('utf-8') if govde is not None else None
            h = {'Authorization': f'token {PAT}', 'Accept': 'application/vnd.github+json',
                 'User-Agent': 'v491-push'}
            if veri: h['Content-Type'] = 'application/json'
            req = urllib.request.Request(API + yol, data=veri, headers=h, method=metot)
            with urllib.request.urlopen(req, timeout=900) as r:
                ham = r.read()
                return json.loads(ham) if ham else {}
        except Exception as e:
            if d == deneme - 1: raise
            print(f'  yeniden dene ({d+1}): {e}')
            time.sleep(6 * (d + 1))

def blob(yol):
    ham = open(os.path.join(KOK, yol), 'rb').read()
    return istek('POST', '/git/blobs', {'content': base64.b64encode(ham).decode(), 'encoding': 'base64'})['sha']

D = []
for p in ('scripts/zbx.py', 'scripts/v491_uzak_kur.py', 'scripts/v491_uzak_kosu.py',
          'scripts/v491_uzak_devam.py', 'scripts/v491_uzak_tur4.py'):
    D.append((p, '100644', 'blob'))
for p in ('work/tools_src/kalkan_v491.c', 'work/tools_src/d3dx_host_v491.c',
          'work/tools_src/d3dx_host_v492.c'):
    D.append((p, '100644', 'blob'))
for p in sorted(glob.glob('scripts/v491_kanit/*.txt')):
    D.append((p, '100644', 'blob'))
for p in ('scripts/v491_kanit/ss_c_imgui.jpg',
          'scripts/v491_kanit/a_ss_1_ss_host_1213_164910_oto9.jpg',
          'scripts/v491_kanit/t4_ss_1_ss_host_1213_171459_oto9.jpg',
          'scripts/v491_kanit/havuz_str.txt'):
    if os.path.exists(os.path.join(KOK, p)):
        D.append((p, '100644', 'blob'))
for p in ('download/DURUM_RAPORU_V491.md', 'download/COZULMUS_HAVUZ_SINGULARITY_V491.md',
          'download/v491_kanit/t4_inject_mob.txt', 'download/v491_kanit/a_yasar.txt'):
    if os.path.exists(os.path.join(KOK, p)):
        D.append((p, '100644', 'blob'))

MESAJ = """V491 — MAKİNE DEVRALINDI (zbagent MQTT ile doğrudan koşu) + 6 saha hatası kapanışı + süreçler artık YAŞIYOR

Kullanıcı emri: "sana pc erişimi verdim... projeyi devralacaksın full devam + koş" —
PC 8 deney BENİM tarafımdan koşuldu (kullanıcı eli yok): bat'lar %~dp0 ile yer-bağımsız,
kalkan + host PC'ye base64 parça aktarımı + SHA256 doğrulama ile kuruldu.

KAPANAN 6 HATA: (1) V490 bat'ları tools klasörüne sabit cd → kalkan asla enjekte edilemedi
(PC'de dir ile doğrulandı) → 3-4 sn ölümlerin kökü; (2) kancalar=kapali'da A10 ölüm-parkı
da kurulmuyordu → yeni cfg park=acik; (3) kalkan.cfg'de hedef satırı yoktu → A12/A13 inert;
(4) D3D11 panel Clear'sızdı → RTV+Clear eklendi; (5) ImGuiDemo %~dp0 yolu; (6) VMware SVGA
sürücüsünde pencere-D3D11-swapchain = süreç katili (3 koşu kanıtı, WARP dahil) — D3D9 panel
ana gösterim yüzeyi.

SONUÇLAR: Singularity+host 10+ dk yaşadı (tur1); A13 İLK havuz dökümü: 1512 sayfa —
"DECRYPTOR ÇALIŞIYOR" (oyun istemcisi YOKKEN); A6 VEH +075364 çöküşünü İPTAL etti;
A12/A13 bellek taraması VMP'yi öldürüyor (izole edildi); probing'siz 6/6 tur CANLI
(Singularity VE Mobware, 3+ dk, sıfır çöküş); ImGui demo SS-pipeline kanıtlı.

x1: 3321 runtime havuz stringi çözüldü (COZULMUS_HAVUZ_SINGULARITY_V491.md — ImGui/
FontAwesome/RTTI; menü etiketleri menü inşasına bağlı). x2: menü görüntülenemedi —
oyun-istemci verisi gerek (metin2 kurulumu bekleniyor). x3: A10(12)+A18(2)+A17+A15
kuruluyor, süreçler süresiz yaşıyor.
"""

def main():
    t0 = time.time()
    ref = istek('GET', '/git/ref/heads/main')
    ebeveyn = ref['object']['sha']
    print(f'V491 push — zincir: {ebeveyn[:7]} → yeni')
    agac = []
    for yol, mod, tip in D:
        agac.append({'path': yol, 'mode': mod, 'type': tip, 'sha': blob(yol)})
    print(f'ağaç: {len(agac)} girdi')
    t = istek('POST', '/git/trees', {'base_tree': ebeveyn, 'tree': agac})
    print('tree:', t['sha'][:10])
    c = istek('POST', '/git/commits', {'message': MESAJ, 'tree': t['sha'], 'parents': [ebeveyn]})
    print('commit:', c['sha'][:10])
    r = istek('PATCH', '/git/refs/heads/main', {'sha': c['sha'], 'force': False})
    print('ref güncellendi:', r['object']['sha'][:10])
    json.dump({'ebeveyn': ebeveyn, 'yeni': r['object']['sha']},
              open(os.path.join(KOK, 'work/v491_push.json'), 'w'))
    print(f'süre: {time.time()-t0:.0f} sn')

if __name__ == '__main__':
    main()
