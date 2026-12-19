#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Tur-G: YAMALI kalkan_v491b.dll (limit 127 — kanitlanmis binary + 1 bayt yama)
+ hibrit host + mob DLL → derin init + menü turlari + oto-SS kanitlari."""
import sys, os, time, base64
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v492_lib import (Kopru, sh, ps, kaydet, dosya_yaz, dosya_cek, bmp_jpeg,
                      surec_yasiyor, MWH, D491, MOB_DLL, KANIT, PC)

INJ = D491 + r'\bin\zbx_inject.exe'
KALKAN = MWH + r'\kalkan_v491b.dll'
HOST = 'mwh_v492c.exe'
CFG = PC + r'\Desktop\kalkan.cfg'
LOG = MWH + r'\v492_log.txt'

TUSLAR = ['0x2D', '0x2D', '0x24', '0x2E', '0x70', '0x71', '0x72', '0x73',
          '0x74', '0x75', '0x76', '0x77', '0x78', '0x79']

def kalkan_cfg_yaz(k):
    # Round-C cfg'si aynen (kanitlanmis calisan) — yama limiti hallediyor
    cfg = ('mod=canli\ngenel_koruma=acik\nguvenli_okuma=acik\npark=acik\n'
           'bahce=acik\nkancalar=kapali\neip_ms=250\neip_izleyici=acik\n'
           'imgui_tara=acik\nimgui_ms=3000\nhavuz_ms=3000\nwow64_kapi=acik\n'
           'hedef_yukle=kapali\nmetin2-mobware-v3.dll\n')
    b64 = base64.b64encode(cfg.replace('\n', '\r\n').encode()).decode()
    ps(k, f"[IO.File]::WriteAllBytes('{CFG}',[Convert]::FromBase64String('{b64}'))")

def config_yaz(k):
    cfg = ('WindowTitle=Metin2\nWindowClass=Metin2Window\nDLLPath=\n'
           'Width=1280\nHeight=720\nWindowed=1\nFPSCap=60\nD3D11=1\n')
    b64 = base64.b64encode(cfg.replace('\n', '\r\n').encode()).decode()
    ps(k, f"[IO.File]::WriteAllBytes('{MWH}\\config.ini',[Convert]::FromBase64String('{b64}'))")

def durum(k):
    klog = ps(k, f"$f=Get-ChildItem '{PC}\\Desktop\\logs\\kalkan_*.log' | Sort-Object LastWriteTime | Select-Object -Last 1; if ($f) {{ $f.FullName }}").strip()
    if not klog: return ''
    return sh(k, f'findstr /i "DURUM KANCA9 KANCA11 IPTAL-SINIR KARA OLAY-A12 A13" "{klog}"', bekle=45)

def bekle(sn, e=''):
    t0 = time.time()
    while time.time() - t0 < sn:
        time.sleep(min(15, sn - (time.time() - t0)))

def ana():
    k = Kopru(bekle=30); k.ac()
    try:
        print('== 1) temizlik + kalkan_v491b kurulumu ==')
        for c in ('taskkill /f /im mwh_v492c.exe >nul 2>&1',):
            sh(k, c)
        sh(k, f'del /f /q "{PC}\\Desktop\\logs\\kalkan_kara.txt" >nul 2>&1 & del /f /q "{PC}\\Desktop\\logs\\kalkan_*.log" >nul 2>&1 & echo TEMIZ')
        dosya_yaz(k, '/home/z/my-project/work/tools_bin/kalkan_v491b.dll', KALKAN)
        config_yaz(k)
        kalkan_cfg_yaz(k)
        print('  kalkan_v491b kuruldu')

        print('== 2) host --wait --oto 20 ==')
        sh(k, f'del /f /q "{MWH}\\ss9_*.bmp" >nul 2>&1 & del /f /q "{MWH}\\ss11_*.bmp" >nul 2>&1 & del /f /q "{LOG}" >nul 2>&1 & echo SIL')
        ps(k, f"Start-Process -FilePath '{MWH}\\{HOST}' -ArgumentList '--wait','--oto','20' -WorkingDirectory '{MWH}' -RedirectStandardOutput '{LOG}' -RedirectStandardError '{MWH}\\v492_err.txt' -WindowStyle Minimized")
        bekle(8)
        print('  yasiyor:', surec_yasiyor(k, HOST))
        if not surec_yasiyor(k, HOST):
            print(sh(k, f'type "{MWH}\\v492_err.txt"')); return

        print('== 3) kalkan_v491b enjekte ==')
        out = sh(k, f'{INJ} --exe {HOST} --bekle 8000 {KALKAN}', bekle=60)
        kaydet('g_inject_kalkan.txt', out)
        print(out.strip().split('\r\n')[-2:])
        bekle(6)

        print('== 4) MobWare DLL enjekte ==')
        out = sh(k, f'{INJ} --exe {HOST} --bekle 5000 {MOB_DLL}', bekle=90)
        kaydet('g_inject_mob.txt', out)
        print(out.strip().split('\r\n')[-2:])

        print('== 5) 3 dk derin izleme ==')
        for i in range(12):
            bekle(15)
            canli = surec_yasiyor(k, HOST)
            d = durum(k)
            son = [x for x in d.split('\r\n') if 'DURUM' in x]
            print(f'    +{(i+1)*15:3d}s: {"YASIYOR" if canli else "OLDU"} | {(son[-1][12:80] if son else "(durum yok)")}')
            if not canli:
                kaydet('g_olum_kalkan.txt', d)
                print(d[-1500:] if d else '')
                return
        r = ps(k, f"if (Test-Path '{LOG}') {{ Get-Content '{LOG}' | Select-Object -Last 30 }}")
        kaydet('g_init_sonrasi.txt', r)
        print(r)

        print('== 6) menü tuş turu ==')
        for vk in TUSLAR:
            sh(k, f'powershell -NoProfile -ExecutionPolicy Bypass -File "{MWH}\\key_sender.ps1" {vk}', bekle=45)
            bekle(3)
            if not surec_yasiyor(k, HOST):
                print(f'    ÖLDÜ ({vk})'); return
        bekle(20, 'oto-SS')
        d = durum(k)
        kaydet('g_durum_tur_sonrasi.txt', d)
        print(d[-1200:] if d else '')

        print('== 7) kanıt ==')
        kanit_topla(k)
    finally:
        k.kapat()

def kanit_topla(k):
    ss9 = sh(k, f'dir /b "{MWH}\\ss9_*.bmp" 2>nul').strip()
    ss11 = sh(k, f'dir /b "{MWH}\\ss11_*.bmp" 2>nul').strip()
    kaydet('g_ss9_liste.txt', ss9); kaydet('g_ss11_liste.txt', ss11)
    print(f'  SS9: {len(ss9.splitlines())} | SS11: {len(ss11.splitlines())}')
    for onek, liste in (('ss9', ss9), ('ss11', ss11)):
        dosyalar = [x.strip() for x in liste.replace('\r\n','\n').split('\n') if x.strip()]
        for i, f in enumerate(dosyalar[-4:]):
            try:
                jb = bmp_jpeg(k, MWH + '\\' + f, MWH + f'\\g_{onek}_{i}.jpg', 850, 62)
                if jb > 0:
                    dosya_cek(k, MWH + f'\\g_{onek}_{i}.jpg', f'{KANIT}/g_{onek}_{i}_{f.replace(".bmp","")}.jpg')
            except Exception as e:
                print(f'  SS hatasi {f}: {e}')
    d = durum(k)
    kaydet('g_kalkan_durum_tam.txt', d)
    print(d[-1200:] if d else '')
    r = ps(k, f"if (Test-Path '{LOG}') {{ Get-Content '{LOG}' }}")
    kaydet('g_host_log_tam.txt', r)
    try:
        yanit = k.cagri('shot', {}, timeout=60)
        b64 = yanit.get('ret', {}).get('png_b64') or yanit.get('ret', {}).get('b64')
        if b64:
            ham = base64.b64decode(b64)
            open(f'{KANIT}/g_zbx_shot.png','wb').write(ham)
            print(f'  [kanit] tam ekran: {len(ham)} bayt')
    except Exception as e:
        print(f'  shot hatasi: {e}')

if __name__ == '__main__':
    ana()
