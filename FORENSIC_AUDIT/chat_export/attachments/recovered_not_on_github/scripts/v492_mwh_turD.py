#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V492 Tur-D — host'u OYUN ADI ile çalıştır (metin2client.exe):
OYUN_ADI_YAP.bat'ın varlık sebebi: DLL GetModuleHandle('metin2client.exe')
ile oyun tabanı arar → 0 alır → base+offset okumaları [2] gibi çöker.
Host EXE oyun adıyla çalışırsa taban GEÇERLİ → init zinciri derine iner.
+ tuşlar artık HWND'e (win.list) gidiyor (AppActivate konsol penceresini buldu).
"""
import sys, os, time, base64, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v492_lib import (Kopru, sh, ps, kaydet, dosya_cek, bmp_jpeg, surec_yasiyor,
                      MWH, D491, MOB_DLL, KANIT, PC)

INJ = D491 + r'\bin\zbx_inject.exe'
KALKAN = D491 + r'\bin\kalkan_v491.dll'
GAME_EXE = 'metin2client.exe'          # host'un yeni adı (oyun süreci adı)
CFG = PC + r'\Desktop\kalkan.cfg'

TUSLAR = ['{INSERT}', '{INSERT}', '{HOME}', '{DELETE}', '{F1}', '{F2}',
          '{F3}', '{F4}', '{F5}', '{F6}', '{F7}', '{F8}', '{F11}']


def kalkan_cfg_yaz(k):
    cfg = ('mod=canli\ngenel_koruma=acik\nguvenli_okuma=acik\npark=acik\n'
           'bahce=acik\nkancalar=kapali\neip_ms=250\neip_izleyici=acik\n'
           'imgui_tara=acik\nimgui_ms=3000\nhavuz_ms=3000\nwow64_kapi=acik\n'
           'hedef_yukle=kapali\nmetin2-mobware-v3.dll\n')
    b64 = base64.b64encode(cfg.replace('\n', '\r\n').encode()).decode()
    ps(k, f"[IO.File]::WriteAllBytes('{CFG}',[Convert]::FromBase64String('{b64}'))")


def config_yaz(k):
    cfg = ('WindowTitle=Metin2\nWindowClass=Metin2Window\nDLLPath=\n'
           'Width=1280\nHeight=720\nWindowed=1\nFPSCap=60\n')
    b64 = base64.b64encode(cfg.replace('\n', '\r\n').encode()).decode()
    ps(k, f"[IO.File]::WriteAllBytes('{MWH}\\config.ini',[Convert]::FromBase64String('{b64}'))")


def hwnd_bul(k):
    """win.list ile Metin2 penceresinin hwnd'sini bul (zbx çağrısı)."""
    r = k.cagri('win.list', {'filter': 'Metin2'}, timeout=45)
    ret = r.get('ret', {})
    pencereler = ret.get('windows') or ret.get('list') or ret if isinstance(ret, dict) else ret
    try:
        for p in pencereler:
            if isinstance(p, dict):
                if 'Metin2' in str(p.get('title', '')) or 'Metin2' in str(p.get('class', '')):
                    return p.get('hwnd') or p.get('handle')
    except Exception:
        pass
    return None


def tus_gonder(k, hwnd, tus):
    """zbx input.keys — doğrudan hwnd'e."""
    r = k.cagri('input.keys', {'hwnd': str(hwnd), 'keys': tus}, timeout=30)
    return r


def bekle(sn, etiket=''):
    t0 = time.time()
    while time.time() - t0 < sn:
        time.sleep(min(15, sn - (time.time() - t0)))


def ana():
    k = Kopru(bekle=30)
    k.ac()
    try:
        print('== 1) temizlik + host kopyasi metin2client.exe ==')
        for c in ('taskkill /f /im MobWareHost_console.exe >nul 2>&1',
                  f'taskkill /f /im {GAME_EXE} >nul 2>&1',
                  'taskkill /f /im MobWareHost.exe >nul 2>&1'):
            sh(k, c)
        sh(k, f'del /f /q "{MWH}\\screenshot_*.bmp" >nul 2>&1 & copy /Y "{MWH}\\MobWareHost_console.exe" "{MWH}\\{GAME_EXE}" >nul & echo KOPYA_OK')
        config_yaz(k)
        kalkan_cfg_yaz(k)

        print('== 2) metin2client.exe --wait başlat ==')
        sh(k, f'del /f /q "{MWH}\\run_log.txt" >nul 2>&1 & echo SIL')
        ps(k, f"Start-Process -FilePath '{MWH}\\{GAME_EXE}' -ArgumentList '--wait' -WorkingDirectory '{MWH}' -RedirectStandardOutput '{MWH}\\run_log.txt' -RedirectStandardError '{MWH}\\run_err.txt' -WindowStyle Minimized")
        bekle(6, 'host açılışı')
        print('  host yasiyor:', surec_yasiyor(k, GAME_EXE))
        hwnd = hwnd_bul(k)
        print('  Metin2 pencere hwnd:', hwnd)

        print('== 3) kalkan enjekte ==')
        out = sh(k, f'{INJ} --exe {GAME_EXE} --bekle 8000 {KALKAN}', bekle=60)
        kaydet('d_inject_kalkan.txt', out)
        print(out.strip().split('\r\n')[-2:])
        bekle(6, 'kalkan yerleşmesi')

        print('== 4) MobWare DLL enjekte ==')
        out = sh(k, f'{INJ} --exe {GAME_EXE} --bekle 5000 {MOB_DLL}', bekle=90)
        kaydet('d_inject_mob.txt', out)
        print(out.strip().split('\r\n')[-2:])

        print('== 5) 90 sn init izleme ==')
        for i in range(6):
            bekle(15)
            print(f'    +{(i+1)*15}s: {"YASIYOR" if surec_yasiyor(k, GAME_EXE) else "OLDU"}')
            if not surec_yasiyor(k, GAME_EXE):
                olum_kaniti(k)
                return
        r = ps(k, f"if (Test-Path '{MWH}\\run_log.txt') {{ Get-Content '{MWH}\\run_log.txt' | Select-Object -Last 25 }}")
        kaydet('d_host_init_sonrasi.txt', r)
        print(r)

        print('== 6) menü tuş turu (HWND hedefli) ==')
        hwnd = hwnd_bul(k) or hwnd
        for tus in TUSLAR:
            try:
                tus_gonder(k, hwnd, tus)
            except Exception as e:
                print(f'    tus hatasi {tus}: {e}')
            bekle(3)
            try:
                tus_gonder(k, hwnd, '{F12}')
            except Exception as e:
                print(f'    F12 hatasi: {e}')
            bekle(2)
            if not surec_yasiyor(k, GAME_EXE):
                print(f'    süreç ÖLDÜ (tuş {tus})')
                olum_kaniti(k)
                return
        r = ps(k, f"if (Test-Path '{MWH}\\run_log.txt') {{ Get-Content '{MWH}\\run_log.txt' | Select-Object -Last 25 }}")
        kaydet('d_tur_logu.txt', r)
        print(r)

        print('== 7) kanıt toplama ==')
        kanit_topla(k)
    finally:
        k.kapat()


def olum_kaniti(k):
    r = ps(k, f"if (Test-Path '{MWH}\\run_log.txt') {{ Get-Content '{MWH}\\run_log.txt' | Select-Object -Last 40 }}")
    kaydet('d_olum_host_logu.txt', r)
    print(r)
    klog = ps(k, f"$f=Get-ChildItem '{PC}\\Desktop\\logs\\kalkan_*.log' | Sort-Object LastWriteTime | Select-Object -Last 1; if ($f) {{ $f.FullName }}").strip()
    if klog:
        out = sh(k, f'findstr /i "IPTAL CRASH GEC KARA GUARD" "{klog}"', bekle=45)
        kaydet('d_olum_kalkan_logu.txt', out)
        print(out[-2500:] if out else '')


def kanit_topla(k):
    ss = sh(k, f'dir /b "{MWH}\\screenshot_*.bmp" 2>nul')
    kaydet('d_ss_liste.txt', ss)
    liste = [x.strip() for x in ss.replace('\r\n', '\n').split('\n') if x.strip()]
    print(f'  SS sayisi: {len(liste)}')
    for i, f in enumerate(liste[-8:]):
        try:
            jb = bmp_jpeg(k, MWH + '\\' + f, MWH + f'\\dck_{i}.jpg', 800, 60)
            if jb > 0:
                dosya_cek(k, MWH + f'\\dck_{i}.jpg', f'{KANIT}/d_ss_{i}_{f.replace(".bmp", "")}.jpg')
        except Exception as e:
            print(f'  SS hatasi {f}: {e}')
    r = ps(k, f"if (Test-Path '{MWH}\\run_log.txt') {{ Get-Content '{MWH}\\run_log.txt' }}")
    kaydet('d_host_log_tam.txt', r)
    klog = ps(k, f"$f=Get-ChildItem '{PC}\\Desktop\\logs\\kalkan_*.log' | Sort-Object LastWriteTime | Select-Object -Last 1; if ($f) {{ $f.FullName }}").strip()
    if klog:
        out = sh(k, f'findstr /i "IPTAL CRASH KARA GUARD HOOK A12 A13 havuz imgui PENCERE" "{klog}"', bekle=45)
        kaydet('d_kalkan_olaylar.txt', out)
        print(out[-2500:] if out else '(olay yok)')
    # tam ekran zbx shot
    try:
        yanit = k.cagri('shot', {}, timeout=60)
        ret = yanit.get('ret', {})
        b64 = ret.get('png_b64') or ret.get('b64')
        if b64:
            ham = base64.b64decode(b64)
            open(f'{KANIT}/d_zbx_shot.png', 'wb').write(ham)
            print(f'  [kanit] tam ekran shot: {len(ham)} bayt')
    except Exception as e:
        print(f'  shot hatasi: {e}')


if __name__ == '__main__':
    ana()
