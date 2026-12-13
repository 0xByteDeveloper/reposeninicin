#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V495 uzak izleme — canlı koşuyu gözle: log kuyrukları + zbx ekran SS'leri.
Kullanım: python3 v495_uzak_izle.py [dongu_sayisi] [dongu_araligi_sn]
Çıktılar: download/v495_kanit/ (png SS'ler + log kuyrukları)
"""
import sys, os, time, json, base64
sys.path.insert(0, '/home/z/my-project/scripts')
from v491_uzak_kur import sh
from zbx import Kopru

KOK = '/home/z/my-project'
PC = r'C:\Users\Admib'
D495 = PC + r'\Desktop\deploy495'
KANIT = f'{KOK}/download/v495_kanit'
os.makedirs(KANIT, exist_ok=True)

def kaydet(name, data):
    yol = os.path.join(KANIT, name)
    if isinstance(data, str): data = data.encode('latin-1', 'replace')
    open(yol, 'wb').write(data)
    print(f'  [kayit] {yol} ({len(data)} bayt)')

def shot_al(k, hwnd=None, etiket='ss'):
    args = {'hwnd': hwnd} if hwnd else {}
    r = k.cagri('shot', args, timeout=40)
    ret = r.get('ret', {}) or {}
    for key in ('png_b64', 'b64', 'data_b64'):
        v = ret.get(key)
        if isinstance(v, str) and len(v) > 100:
            try:
                kaydet(f'{etiket}.png', base64.b64decode(v))
                return True
            except Exception as e:
                print(f'  [hata] b64 cozum: {e}')
    print(f'  [shot] yanit anahtarlari: {list(ret.keys())[:6]} — png alinamadi')
    return False

def ana():
    dongu = int(sys.argv[1]) if len(sys.argv) > 1 else 8
    aralik = int(sys.argv[2]) if len(sys.argv) > 2 else 18
    k = Kopru(bekle=45)
    k.ac()
    try:
        for i in range(dongu):
            print(f'\n===== İZLEME DÖNGÜSÜ {i+1}/{dongu} =====')
            # 1) host log kuyruğu (son 40 satır)
            try:
                out = sh(k, f'powershell -NoProfile -Command "Get-Content \'{D495}\\mwh_v495_log.txt\' -Tail 40"', bekle=35)
                print('--- mwh_v495_log (kuyruk) ---')
                print(out.rstrip())
                open(f'{KANIT}/v495_log_kuyruk_{i+1:02d}.txt', 'w').write(out)
            except Exception as e:
                print(f'log hatasi: {e}')
            # 2) süreç durumu
            try:
                out = sh(k, 'tasklist | findstr /i "mwh_v495" & echo .', bekle=20)
                print('--- tasklist ---'); print(out.rstrip() or '(ÖLÜ)')
            except Exception as e:
                print(f'tasklist hatasi: {e}')
            # 3) host penceresi + tam ekran SS
            try:
                r = k.cagri('win.list', {'filter': 'mwh'}, timeout=35)
                hwnd = None
                for w in (r.get('ret', {}) or {}).get('pencereler', []) if isinstance((r.get('ret', {}) or {}).get('pencereler', []), list) else []:
                    if 'mwh' in str(w.get('baslik', '')).lower() or 'Metin2' in str(w.get('baslik', '')):
                        hwnd = w.get('hwnd'); break
                if not hwnd and isinstance((r.get('ret', {}) or {}).get('liste', None), list):
                    for w in r['ret']['liste']:
                        if 'mwh' in str(w).lower(): hwnd = str(w).split('hwnd=')[1].split(',')[0].split(' ')[0] if 'hwnd=' in str(w) else None; break
                t = time.strftime('%H%M%S')
                shot_al(k, None, f'v495_t{i+1:02d}_tum_{t}')
                if hwnd: shot_al(k, hwnd, f'v495_t{i+1:02d}_host_{t}')
            except Exception as e:
                print(f'SS hatasi: {e}')
            # 4) SS/bmp durumu
            try:
                out = sh(k, f'dir /b "{D495}\\ss9_*.bmp" "{D495}\\ss11_*.bmp" 2>nul', bekle=20)
                print('--- SS bmp dosyalari ---'); print(out.rstrip() or '(yok)')
            except Exception:
                pass
            if i + 1 < dongu:
                time.sleep(aralik)
    finally:
        k.kapat()

if __name__ == '__main__':
    ana()
