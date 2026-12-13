#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V491 kanıt devamı — deney A hâlâ koşarken SS/logları çek (pipe'siz, -Tail ile)."""
import sys, os, time, base64
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v491_uzak_kosu import sh, ps, kaydet, dosya_cek, bmp_jpeg, KANIT, D491
from zbx import Kopru

def ana():
    k = Kopru(bekle=30); k.ac()
    try:
        t = sh(k, 'tasklist /fi "IMAGENAME eq d3dx_host_v491.exe" | findstr /i d3dx', 20)
        print('süreç:', 'YASIYOR' if 'd3dx' in t else 'OLDU')
        kaydet('a_uyansi_cek.txt', 'YASIYOR' if 'd3dx' in t else 'OLDU')
        # host hâlâ yaşıyorsa taze F10 SS
        if 'd3dx' in t:
            ps(k, "$w=New-Object -ComObject WScript.Shell; $null=$w.AppActivate('ZBX D3DX HOST V491 [D3D9]'); Start-Sleep -m 300; $w.SendKeys('{F10}')")
            time.sleep(5)
        # SS listesi + en yeni 4'ü çek (oto9/oto11 son çiftler)
        ss = sh(k, f'dir /b /o-d "{D491}\\ss_host_*.bmp"')
        kaydet('a_ss_liste_tarih_sira.txt', ss)
        liste = [x.strip() for x in ss.replace('\r\n', '\n').split('\n') if x.strip()]
        print(f'SS sayisi: {len(liste)}')
        for i, f in enumerate(liste[:6]):
            jb = bmp_jpeg(k, f'{D491}\\{f}', f'{D491}\\kckA{i}.jpg', 800)
            if jb > 0:
                dosya_cek(k, f'{D491}\\kckA{i}.jpg', f'{KANIT}/a_ss_{i}_{f.replace(".bmp","")}.jpg')
        # host log — pipe yok, -Tail
        hl = sh(k, f'dir /b /o-d "{D491}\\logs\\host_*.log"')
        f0 = hl.split('\r\n')[0].strip()
        metin = ps(k, f"Get-Content -Tail 100 '{D491}\\logs\\{f0}'")
        kaydet('a_host_log.txt', metin)
        # kalkan log — BANNER + kanıt satırları (Select-String -Path, pipe tek)
        kl = sh(k, f'dir /b /o-d "{D491}\\logs\\kalkan_*.log"')
        for j, kf in enumerate([x.strip() for x in kl.replace(chr(13), '').split('\n') if x.strip()][:2]):
            metin = ps(k, f"Select-String -Path '{D491}\\logs\\{kf}' -Pattern 'BANNER','A10','A17','A18','A12','A13','A9 ','PARK','CRASH','IPTAL','GUARD','hedef' | Select-Object -First 120", bekle=45)
            kaydet(f'a_kalkan_log_{j}.txt', metin)
            son = ps(k, f"Get-Content -Tail 60 '{D491}\\logs\\{kf}'")
            kaydet(f'a_kalkan_log_{j}_son.txt', son)
        print('== KANIT DEVAM BITTI ==')
    finally:
        k.kapat()

if __name__ == '__main__':
    ana()
