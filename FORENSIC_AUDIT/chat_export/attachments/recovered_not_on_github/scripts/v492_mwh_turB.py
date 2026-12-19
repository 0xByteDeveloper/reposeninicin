#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V492 Tur-B — MobWareHost + kalkan + MobWare DLL (enjeksiyon yolu):
1) temiz --shot öz-testi (DLL YOK): renk bantları D3D9 kanıtı
2) host --wait (sahte Metin2 pencere + D3D9 cihaz, DLL'siz)
3) kalkan_v491 enjekte (park=acik — A10/A17/A18 ölüm-parkı)
4) metin2-mobware-v3.dll enjekte (host otomatik tespit eder + vtable tarama)
5) menü tuş turu: INSERT/HOME/DELETE/F1..F12 → her tuştan sonra F12 screenshot
6) BMP'leri JPEG'e çevir + çek; zbx shot (tam ekran) son kanıt
Kullanım: python3 v492_mwh_turB.py
"""
import sys, os, time, base64, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v492_lib import (Kopru, sh, ps, kaydet, dosya_cek, bmp_jpeg, surec_yasiyor,
                      MWH, D491, MOB_DLL, KANIT, LOG, ERR)

INJ = D491 + r'\bin\zbx_inject.exe'
KALKAN = D491 + r'\bin\kalkan_v491.dll'
HOST_EXE = 'MobWareHost_console.exe'

TUSLAR = ['{INSERT}', '{HOME}', '{DELETE}', '{F1}', '{F2}', '{F3}', '{F4}', '{F5}',
          '{F6}', '{F7}', '{F8}', '{F11}']   # F9/F10/F12 host'a ait; F10 DLL-dialog acar


def config_yaz(k, dll_yolu=''):
    cfg = (f'WindowTitle=Metin2\nWindowClass=Metin2Window\nDLLPath={dll_yolu}\n'
           'Width=1280\nHeight=720\nWindowed=1\nFPSCap=60\n')
    b64 = base64.b64encode(cfg.replace('\n', '\r\n').encode()).decode()
    ps(k, f"[IO.File]::WriteAllBytes('{MWH}\\config.ini',[Convert]::FromBase64String('{b64}'))")


def host_baslat(k, log_adi, argumanlar):
    """host'u --wait modunda başlat, çıktı ayrı loga."""
    sh(k, f'del /f /q "{MWH}\\{log_adi}" >nul 2>&1 & echo SIL')
    ps(k, f"Start-Process -FilePath '{MWH}\\{HOST_EXE}' -ArgumentList '{argumanlar}' -WorkingDirectory '{MWH}' -RedirectStandardOutput '{MWH}\\{log_adi}' -RedirectStandardError '{MWH}\\err_{log_adi}' -WindowStyle Minimized")


def kalkan_cfg_yaz(k):
    cfg = ('mod=teshis\nkancalar=kapali\npark=acik\nbahce=acik\neip_ms=250\n')
    b64 = base64.b64encode(cfg.replace('\n', '\r\n').encode()).decode()
    ps(k, f"[IO.File]::WriteAllBytes('{MWH}\\kalkan.cfg',[Convert]::FromBase64String('{b64}'))")


def log_oku(k, log_adi, n=60):
    return ps(k, f"if (Test-Path '{MWH}\\{log_adi}' {{}} ) {{}} ; if (Test-Path '{MWH}\\{log_adi}') {{ Get-Content '{MWH}\\{log_adi}' | Select-Object -Last {n} }}")


def bekle(sn, etiket=''):
    t0 = time.time()
    while time.time() - t0 < sn:
        time.sleep(min(15, sn - (time.time() - t0)))


def ana():
    k = Kopru(bekle=30)
    k.ac()
    try:
        print('== 1) temizlik ==')
        for c in ('taskkill /f /im MobWareHost_console.exe >nul 2>&1',
                  'taskkill /f /im MobWareHost.exe >nul 2>&1',
                  'taskkill /f /im d3dx_host_v491.exe >nul 2>&1',
                  'taskkill /f /im dump_host2.exe >nul 2>&1'):
            sh(k, c)
        sh(k, f'del /f /q "{MWH}\\screenshot_*.bmp" >nul 2>&1 & del /f /q "{MWH}\\mwh_*.txt" >nul 2>&1 & echo SIL')

        print('== 2) temiz --shot öz-testi (DLL yok) ==')
        config_yaz(k, dll_yolu='')
        host_baslat(k, 'oztest_log.txt', '--shot --wait')
        bekle(12, 'renk bantları çiziliyor')
        sh(k, f'taskkill /f /im {HOST_EXE} >nul 2>&1 & echo BITTI')
        ozt = log_oku(k, 'oztest_log.txt', 30)
        kaydet('b_oztest_log.txt', ozt)
        print(ozt)
        ss = sh(k, f'dir /b "{MWH}\\screenshot_*.bmp" 2>nul').strip()
        print(f'  oz-test SS: {ss or "(yok)"}')
        if ss:
            dosya_cek_bmp(k, ss.split('\r\n')[0].strip(), 'b_oztest')

        print('== 3) host --wait başlat (DLL siz) ==')
        sh(k, f'del /f /q "{MWH}\\screenshot_*.bmp" >nul 2>&1 & echo SIL')
        config_yaz(k, dll_yolu='')
        host_baslat(k, 'run_log.txt', '--wait')
        bekle(6, 'host açılışı')
        print('  host yasiyor:', surec_yasiyor(k, HOST_EXE))
        r = log_oku(k, 'run_log.txt', 15)
        kaydet('b_host_acilis.txt', r)
        print(r)

        print('== 4) kalkan enjekte (ölüm-parkı) ==')
        kalkan_cfg_yaz(k)
        out = sh(k, f'{INJ} --exe {HOST_EXE} --bekle 8000 {KALKAN}', bekle=60)
        kaydet('b_inject_kalkan.txt', out)
        print(out.strip().split('\r\n')[-4:])
        bekle(6, 'kalkan yerleşmesi')

        print('== 5) MobWare DLL enjekte ==')
        out = sh(k, f'{INJ} --exe {HOST_EXE} --bekle 5000 {MOB_DLL}', bekle=90)
        kaydet('b_inject_mob.txt', out)
        print(out.strip().split('\r\n')[-5:])

        bekle(10, 'DllMain + worker başlaması')
        r = log_oku(k, 'run_log.txt', 30)
        kaydet('b_host_dll_sonrasi.txt', r)
        print(r)

        print('== 6) süreç yaşıyor mu (DLL sonrası) ==')
        for i in range(4):
            canli = surec_yasiyor(k, HOST_EXE)
            print(f'    +{(i+1)*15}s: {"YASIYOR" if canli else "OLDU"}')
            if not canli:
                r = log_oku(k, 'run_log.txt', 40)
                kaydet('b_olum_logu.txt', r)
                print(r)
                return
            bekle(15)

        print('== 7) menü tuş turu (12 tuş x ~10 sn) ==')
        ss_once = sh(k, f'dir /b "{MWH}\\screenshot_*.bmp" 2>nul').strip()
        for tus in TUSLAR:
            ps(k, f"$w=New-Object -ComObject WScript.Shell; $null=$w.AppActivate('Metin2'); Start-Sleep -m 400; $w.SendKeys('{tus}')")
            bekle(4, f'tuş {tus}')
            # F12 = host screenshot (menü backbuffer'daysa görünür)
            ps(k, f"$w=New-Object -ComObject WScript.Shell; $null=$w.AppActivate('Metin2'); Start-Sleep -m 300; $w.SendKeys('{{F12}}')")
            bekle(3, 'F12 SS')
            if not surec_yasiyor(k, HOST_EXE):
                print(f'    süreç ÖLDÜ (tuş {tus} sonrası)')
                r = log_oku(k, 'run_log.txt', 40)
                kaydet('b_olum_logu.txt', r)
                print(r)
                break
        r = log_oku(k, 'run_log.txt', 50)
        kaydet('b_tur_logu.txt', r)
        print(r)

        print('== 8) kanıt toplama ==')
        kanit_topla(k)
    finally:
        k.kapat()


def dosya_cek_bmp(k, bmp_adi, onek):
    bmp = MWH + '\\' + bmp_adi
    jpg = MWH + f'\\{onek}.jpg'
    jb = bmp_jpeg(k, bmp, jpg, 800, 60)
    if jb > 0:
        dosya_cek(k, jpg, f'{KANIT}/{onek}.jpg')
    return jb


def kanit_topla(k):
    ss = sh(k, f'dir /b "{MWH}\\screenshot_*.bmp" 2>nul')
    kaydet('b_ss_liste.txt', ss)
    liste = [x.strip() for x in ss.replace('\r\n', '\n').split('\n') if x.strip()]
    print(f'  SS sayisi: {len(liste)}')
    # son 6 SS'yi JPEG'e çevirip çek
    for i, f in enumerate(liste[-6:]):
        try:
            jb = bmp_jpeg(k, MWH + '\\' + f, MWH + f'\\bck_{i}.jpg'.replace('\\bck', r'\bck'), 800, 60)
            if jb > 0:
                dosya_cek(k, MWH + f'\\bck_{i}.jpg', f'{KANIT}/b_ss_{i}_{f.replace(".bmp", "")}.jpg')
        except Exception as e:
            print(f'  SS cekme hatasi {f}: {e}')
    # host log tam
    r = ps(k, f"if (Test-Path '{MWH}\\run_log.txt') {{ Get-Content '{MWH}\\run_log.txt' }}")
    kaydet('b_host_log_tam.txt', r)
    # zbx shot: tam ekran PNG kanıtı (menü ekranda mı?)
    try:
        yanit = k.cagri('shot', {}, timeout=60)
        b64 = yanit.get('ret', {}).get('png_b64') or yanit.get('ret', {}).get('b64')
        if b64:
            ham = base64.b64decode(b64)
            open(f'{KANIT}/b_zbx_shot.png', 'wb').write(ham)
            print(f'  [kanit] tam ekran shot: {len(ham)} bayt')
    except Exception as e:
        print(f'  shot hatasi: {e}')


if __name__ == '__main__':
    ana()
