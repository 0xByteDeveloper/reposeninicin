#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Tur-F2: kara dosyasi temizle + kalkan_v492 tekrar (differential test)."""
import sys, os, time, base64
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v492_lib import (Kopru, sh, ps, kaydet, surec_yasiyor, MWH, D491, MOB_DLL, PC)

INJ = D491 + r'\bin\zbx_inject.exe'
KALKAN = MWH + r'\kalkan_v492.dll'
HOST = 'mwh_v492c.exe'

def kalkan_cfg_yaz(k):
    cfg = ('mod=canli\ngenel_koruma=acik\nguvenli_okuma=acik\npark=acik\n'
           'iptal_limit=400\nkara_esik=200\nbahce=acik\nkancalar=kapali\neip_ms=250\n'
           'eip_izleyici=acik\nimgui_tara=acik\nimgui_ms=3000\nhavuz_ms=3000\n'
           'wow64_kapi=acik\nhedef_yukle=kapali\nmetin2-mobware-v3.dll\n')
    b64 = base64.b64encode(cfg.replace('\n', '\r\n').encode()).decode()
    ps(k, f"[IO.File]::WriteAllBytes('{PC}\\Desktop\\kalkan.cfg',[Convert]::FromBase64String('{b64}'))")

def durum(k):
    klog = ps(k, f"$f=Get-ChildItem '{PC}\\Desktop\\logs\\kalkan_*.log' | Sort-Object LastWriteTime | Select-Object -Last 1; if ($f) {{ $f.FullName }}").strip()
    if not klog: return ''
    return sh(k, f'findstr /i "DURUM KANCA9 KANCA11 IPTAL-SINIR KARA" "{klog}"', bekle=45)

def bekle(sn):
    t0 = time.time()
    while time.time() - t0 < sn:
        time.sleep(min(15, sn - (time.time() - t0)))

def ana():
    k = Kopru(bekle=30); k.ac()
    try:
        print('== temizlik: eski host + KARA dosyasi + eski loglar ==')
        for c in ('taskkill /f /im mwh_v492c.exe >nul 2>&1',):
            sh(k, c)
        out = sh(k, f'del /f /q "{PC}\\Desktop\\logs\\kalkan_kara.txt" >nul 2>&1 & del /f /q "{PC}\\Desktop\\logs\\kalkan_*.log" >nul 2>&1 & echo KARA_LOG_TEMIZ')
        print(out.strip())
        kalkan_cfg_yaz(k)
        # host zaten kurulu (v492c + kalkan_v492 dosyalari VAR)
        print('== host baslat ==')
        sh(k, f'del /f /q "{MWH}\\ss9_*.bmp" >nul 2>&1 & del /f /q "{MWH}\\ss11_*.bmp" >nul 2>&1 & del /f /q "{MWH}\\v492_log.txt" >nul 2>&1 & echo SIL')
        ps(k, f"Start-Process -FilePath '{MWH}\\{HOST}' -ArgumentList '--wait','--oto','20' -WorkingDirectory '{MWH}' -RedirectStandardOutput '{MWH}\\v492_log.txt' -RedirectStandardError '{MWH}\\v492_err.txt' -WindowStyle Minimized")
        bekle(8)
        print('  yasiyor:', surec_yasiyor(k, HOST))
        out = sh(k, f'{INJ} --exe {HOST} --bekle 8000 {KALKAN}', bekle=60)
        kaydet('f2_inject_kalkan.txt', out)
        bekle(6)
        out = sh(k, f'{INJ} --exe {HOST} --bekle 5000 {MOB_DLL}', bekle=90)
        kaydet('f2_inject_mob.txt', out)
        print(out.strip().split('\r\n')[-2:])
        print('== izleme (2.5 dk) ==')
        for i in range(10):
            bekle(15)
            canli = surec_yasiyor(k, HOST)
            d = durum(k)
            son = [x for x in d.split('\r\n') if 'DURUM' in x]
            print(f'    +{(i+1)*15:3d}s: {"YASIYOR" if canli else "OLDU"} | {(son[-1][12:80] if son else "(durum yok)")}')
            if not canli:
                kaydet('f2_olum_kalkan.txt', d)
                print(d[-1200:] if d else '')
                return
        kaydet('f2_durum_tam.txt', d)
        print(d[-1500:] if d else '')
        # menü turlari kisa
        for vk in ('0x2D', '0x2D', '0x24', '0x2E'):
            sh(k, f'powershell -NoProfile -ExecutionPolicy Bypass -File "{MWH}\\key_sender.ps1" {vk}', bekle=45)
            bekle(3)
        bekle(20, 'oto-SS')
        d = durum(k)
        kaydet('f2_durum_tur_sonrasi.txt', d)
        print(d[-1500:] if d else '')
    finally:
        k.kapat()

if __name__ == '__main__':
    ana()
