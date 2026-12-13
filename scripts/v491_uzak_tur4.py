#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V491 tur-4: maksimum hayatta kalma (hedef yok → A12/A13 kapalı; VMP yabancı okuma görmez)
+ 3 dakika sabırlı menü turu (her 30 sn INSERT/F12) + SS kanıtı."""
import sys, os, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v491_uzak_kosu import sh, ps, kaydet, dosya_cek, bmp_jpeg, KANIT, D491
from zbx import Kopru
import base64

def ana():
    k = Kopru(bekle=30); k.ac()
    try:
        for cmd in ('taskkill /f /im d3dx_host_v491.exe >nul 2>&1',
                    'taskkill /f /im dump_host2.exe >nul 2>&1'):
            sh(k, cmd)
        sh(k, f'del /f /q "{D491}\\ss_host_*.bmp" >nul 2>&1 & del /f /q "{D491}\\havuz_*.bin" >nul 2>&1 & del /f /q "{D491}\\logs\\*.log" >nul 2>&1 & echo TEMIZ')
        # cfg: tur-1 ile aynı + teshis (hedef satırı YOK — A12/A13/isim-koruması kapalı)
        cfg = ('mod=teshis\nkancalar=acik\nstealth=acik\ncikis_guard=acik\npark=acik\n'
               'bahce=acik\neip_ms=250\n')
        cfg_b64 = base64.b64encode(cfg.replace('\n', '\r\n').encode()).decode()
        ps(k, f"[IO.File]::WriteAllBytes('{D491}\\kalkan.cfg',[Convert]::FromBase64String('{cfg_b64}'))")
        print('cfg: teshis + park + hedef yok (A12/A13 kapali)')
        sh(k, f'cmd /c "cd /d {D491} & start "" bin\\d3dx_host_v491.exe" & echo HOST_BASLAT')
        bekle = lambda sn, et: None
        t0 = time.time()
        while time.time() - t0 < 5: time.sleep(2); sh(k, 'echo .', 15, sessiz=True)
        print('  kalkan enjekte...')
        out = sh(k, f'{D491}\\bin\\zbx_inject.exe --exe d3dx_host_v491.exe --bekle 8000 {D491}\\bin\\kalkan_v491.dll', bekle=60)
        kaydet('t4_inject_kalkan.txt', out)
        t0 = time.time()
        while time.time() - t0 < 6: time.sleep(2); sh(k, 'echo .', 15, sessiz=True)
        print('  Singularity enjekte...')
        out = sh(k, f'{D491}\\bin\\zbx_inject.exe --exe d3dx_host_v491.exe --bekle 5000 {D491}\\dlls\\Singularity.vmp.dll', bekle=60)
        kaydet('t4_inject_sing.txt', out)
        # 3 dakika: her 30 sn INSERT turu + canlılık + SS
        yasayan = 0
        for tur in range(6):
            for _ in range(30): time.sleep(1)
            t = sh(k, 'tasklist /fi "IMAGENAME eq d3dx_host_v491.exe" | findstr /i d3dx', 20, sessiz=True)
            canli = 'd3dx' in t
            if canli: yasayan += 1
            ps(k, "$w=New-Object -ComObject WScript.Shell; $null=$w.AppActivate('ZBX D3DX HOST V491 [D3D9]'); Start-Sleep -m 400; $w.SendKeys('{INSERT}')")
            for _ in range(4): time.sleep(1)
            if canli:
                ps(k, "$w=New-Object -ComObject WScript.Shell; $null=$w.AppActivate('ZBX D3DX HOST V491 [D3D9]'); Start-Sleep -m 300; $w.SendKeys('{F10}')")
                for _ in range(4): time.sleep(1)
            print(f'  tur {tur+1}/6: surec {"YASIYOR" if canli else "OLDU"} — INSERT + F10 gonderildi')
            if not canli:
                break
        kaydet('t4_yasar.txt', f'6 turdan {yasayan} canli')
        kanit_topla(k)
    finally:
        k.kapat()

def kanit_topla(k):
    print('  -- kanıt --')
    ss = sh(k, f'dir /b "{D491}\\ss_host_*.bmp" 2>nul')
    kaydet('t4_ss_liste.txt', ss)
    liste = [x.strip() for x in ss.replace('\r\n', '\n').split('\n') if x.strip()]
    print(f'  SS sayisi: {len(liste)}')
    for i, f in enumerate(liste[-4:]):
        try:
            jb = bmp_jpeg(k, f'{D491}\\{f}', f'{D491}\\kckT{i}.jpg', 800)
            if jb > 0:
                dosya_cek(k, f'{D491}\\kckT{i}.jpg', f'{KANIT}/t4_ss_{i}_{f.replace(".bmp","")}.jpg')
        except Exception as e:
            print(f'  hata: {e}')
    for ad, out in (('host', 't4_host_log.txt'), ('kalkan', 't4_kalkan_log.txt')):
        try:
            lst = sh(k, f'dir /b /o-d "{D491}\\logs\\{ad}_*.log"')
            f0 = lst.split('\r\n')[0].strip()
            cmd = ("powershell -NoProfile -Command \"$t=[IO.File]::ReadAllText('" + D491 + f"\\logs\\{f0}'); $n=[Math]::Min(6600,$t.Length); ($t.Substring($t.Length-$n) -replace '[^\\x00-\\x7F]','?')\"")
            r = k.cagri('sh', {'cmd': cmd}, timeout=60)
            open(os.path.join(KANIT, out), 'w', encoding='utf-8').write(r.get('ret', {}).get('out', ''))
            print(f'  {out} cekildi')
        except Exception as e:
            print(f'  {ad} logu alinamadi: {e}')

if __name__ == '__main__':
    ana()
