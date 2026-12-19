#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V495 push — DURUM_RAPORU_V495 + kanit + betikler GitHub'a (reposeninicin)."""
import base64, glob, json, os, time, urllib.request

PAT = open('/home/z/my-project/work/.gh_token').read().strip()
API = 'https://api.github.com/repos/0xByteDeveloper/reposeninicin'
KOK = '/home/z/my-project'

def istek(metot, yol, govde=None, deneme=5):
    for d in range(deneme):
        try:
            veri = json.dumps(govde).encode('utf-8') if govde is not None else None
            h = {'Authorization': f'token {PAT}', 'Accept': 'application/vnd.github+json',
                 'User-Agent': 'v495-push'}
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
for p in ('scripts/mwh_v495.cpp', 'scripts/v495_imza_bahce.py', 'scripts/v495_imza_cikar.py',
          'scripts/v495_menu_render.py', 'scripts/v495_uzak_kur.py', 'scripts/v495_uzak_izle.py',
          'work/tools_src/imza_bahce_mob.h'):
    D.append((p, '100644', 'blob'))
D.append(('download/DURUM_RAPORU_V495.md', '100644', 'blob'))
for p in [x for x in sorted(glob.glob('download/v495_kanit/*')) if os.path.isfile(os.path.join(KOK, x))]:
    D.append((p, '100644', 'blob'))
for p in ('work/paket495b_mwh_v495.exe',):
    if os.path.exists(os.path.join(KOK, p)):
        D.append((p, '100644', 'blob'))

MESAJ = """V495 — MENÜ FORMU GÖRÜNÜR (gerçek .rdata/.data verisinden ImGui-sadık render + VLM doğrulaması) + 49 GERÇEK imza çıkarımı + canlıda 91 kopyalı bahçe dikimi + İPTAL özel-yığın taraması KIRILDI (30+ temiz tamamlama) + orijinal DLL 57+ dk yaşadı (File-corrupted HİÇ) + kalan engel: oyun-bağlam bekleme döngüsü (DLL+00C18C null-CALL / DLL+009CB0 null-READ @10Hz)"""

agac = []
for yol, mod, tip in D:
    if not os.path.exists(os.path.join(KOK, yol)):
        print('  [ATLA] yok:', yol); continue
    print('  blob:', yol)
    agac.append({'path': yol, 'mode': mod, 'type': 'blob', 'sha': blob(yol)})

ana = istek('GET', '/git/refs/heads/main')
eski = istek('GET', f"/git/commits/{ana['object']['sha']}")
yeni = istek('POST', '/git/commits', {'message': MESAJ, 'tree': agac[0]['sha'], 'parents': [eski['sha']]}) \
        if False else None
# ağacı oluştur
tree = istek('POST', '/git/trees', {'tree': agac, 'base_tree': eski['tree']['sha']})
commit = istek('POST', '/git/commits', {'message': MESAJ, 'tree': tree['sha'], 'parents': [eski['sha']]})
istek('PATCH', '/git/refs/heads/main', {'sha': commit['sha']})
print('PUSH TAMAM:', commit['sha'])
