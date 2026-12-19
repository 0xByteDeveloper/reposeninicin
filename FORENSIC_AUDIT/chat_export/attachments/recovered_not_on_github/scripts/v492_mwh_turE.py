#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V492 Tur-E — HIBRIT HOST (D3D9+D3D11) ile MobWare menü denemesi:
1) mwh492b.zip'i PC'ye aktar + aç (mwh_v492c.exe console sürümü)
2) host --wait --oto 20  (Metin2 pencere + D3D9 + D3D11 swapchain + otomatik SS)
3) kalkan tam park (Desktop\\kalkan.cfg)
4) metin2-mobware-v3.dll enjekte → DLL'in D3D11 swapchain kancasını görmeyi bekle
5) KANCA satırları + SS ciftleri + menü tuş turları (PostMessage)
"""
import sys, os, time, base64
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v492_lib import (Kopru, sh, ps, kaydet, dosya_yaz, dosya_cek, bmp_jpeg,
                      surec_yasiyor, MWH, D491, MOB_DLL, KANIT, PC)

INJ = D491 + r'\bin\zbx_inject.exe'
KALKAN = D491 + r'\bin\kalkan_v491.dll'
HOST = 'mwh_v492c.exe'
CFG = PC + r'\Desktop\kalkan.cfg'
LOG = MWH + r'\v492_log.txt'

TUSLAR = ['0x2D', '0x2D', '0x24', '0x2E', '0x70', '0x71', '0x72', '0x73',
          '0x74', '0x75', '0x76', '0x77', '0x78', '0x79']  # INSERT x2 HOME DELETE F1-F9


def config_yaz(k):
    cfg = ('WindowTitle=Metin2\nWindowClass=Metin2Window\nDLLPath=\n'
           'Width=1280\nHeight=720\nWindowed=1\nFPSCap=60\nD3D11=1\n')
    b64 = base64.b64encode(cfg.replace('\n', '\r\n').encode()).decode()
    ps(k, f"[IO.File]::WriteAllBytes('{MWH}\\config.ini',[Convert]::FromBase64String('{b64}'))")


def kalkan_cfg_yaz(k):
    cfg = ('mod=canli\ngenel_koruma=acik\nguvenli_okuma=acik\npark=acik\n'
           'bahce=acik\nkancalar=kapali\neip_ms=250\neip_izleyici=acik\n'
           'imgui_tara=acik\nimgui_ms=3000\nhavuz_ms=3000\nwow64_kapi=acik\n'
           'hedef_yukle=kapali\nmetin2-mobware-v3.dll\n')
    b64 = base64.b64encode(cfg.replace('\n', '\r\n').encode()).decode()
    ps(k, f"[IO.File]::WriteAllBytes('{CFG}',[Convert]::FromBase64String('{b64}'))")


def host_baslat(k):
    sh(k, f'del /f /q "{MWH}\\ss9_*.bmp" >nul 2>&1 & del /f /q "{MWH}\\ss11_*.bmp" >nul 2>&1 & echo SIL')
    sh(k, f'del /f /q "{LOG}" >nul 2>&1 & echo SILLOG')
    ps(k, f"Start-Process -FilePath '{MWH}\\{HOST}' -ArgumentList '--wait','--oto','20' -WorkingDirectory '{MWH}' -RedirectStandardOutput '{LOG}' -RedirectStandardError '{MWH}\\v492_err.txt' -WindowStyle Minimized")


def log_oku(k, n=30):
    return ps(k, f"if (Test-Path '{LOG}') {{ Get-Content '{LOG}' | Select-Object -Last {n} }}")


def tus_yolla(k, vk):
    return sh(k, f'powershell -NoProfile -ExecutionPolicy Bypass -File "{MWH}\\key_sender.ps1" {vk}', bekle=45).strip()


def bekle(sn, etiket=''):
    t0 = time.time()
    while time.time() - t0 < sn:
        time.sleep(min(15, sn - (time.time() - t0)))


def ana():
    k = Kopru(bekle=30)
    k.ac()
    try:
        print('== 1) temizlik + host kurulum ==')
        for c in ('taskkill /f /im mwh_v492c.exe >nul 2>&1',
                  'taskkill /f /im mwh_v492.exe >nul 2>&1',
                  'taskkill /f /im metin2client.exe >nul 2>&1',
                  'taskkill /f /im MobWareHost_console.exe >nul 2>&1'):
            sh(k, c)
        # host yükle
        mevcut = sh(k, f'if exist "{MWH}\\{HOST}" (echo VAR) else (echo YOK)').strip()
        if 'YOK' in mevcut:
            dosya_yaz(k, '/home/z/my-project/work/mwh492b.zip', MWH + r'\mwh492b.zip')
            sh(k, f'powershell -NoProfile -Command "Expand-Archive -Path \'{MWH}\\mwh492b.zip\' -DestinationPath \'{MWH}\' -Force"')
        print('  host dosyasi:', sh(k, f'if exist "{MWH}\\{HOST}" (echo VAR) else (echo YOK)').strip())
        config_yaz(k)
        kalkan_cfg_yaz(k)

        print('== 2) host --wait --oto 20 ==')
        host_baslat(k)
        bekle(8, 'host açılışı')
        print('  yasiyor:', surec_yasiyor(k, HOST))
        r = log_oku(k, 25)
        kaydet('e_host_acilis.txt', r)
        print(r)
        if not surec_yasiyor(k, HOST):
            print('  !! host acilmadi — err dosyasi:')
            print(sh(k, f'type "{MWH}\\v492_err.txt"'))
            return

        print('== 3) kalkan enjekte ==')
        out = sh(k, f'{INJ} --exe {HOST} --bekle 8000 {KALKAN}', bekle=60)
        kaydet('e_inject_kalkan.txt', out)
        print(out.strip().split('\r\n')[-2:])
        bekle(6, 'kalkan yerleşmesi')

        print('== 4) MobWare DLL enjekte ==')
        out = sh(k, f'{INJ} --exe {HOST} --bekle 5000 {MOB_DLL}', bekle=90)
        kaydet('e_inject_mob.txt', out)
        print(out.strip().split('\r\n')[-2:])

        print('== 5) 90 sn izleme (vtable kancalari araniyor) ==')
        for i in range(6):
            bekle(15)
            print(f'    +{(i+1)*15}s: {"YASIYOR" if surec_yasiyor(k, HOST) else "OLDU"}')
            if not surec_yasiyor(k, HOST):
                olum_kaniti(k)
                return
        r = log_oku(k, 40)
        kaydet('e_init_sonrasi.txt', r)
        print(r)

        print('== 6) menü tuş turu (PostMessage) ==')
        for vk in TUSLAR:
            out = tus_yolla(k, vk)
            bekle(3.5)
            if not surec_yasiyor(k, HOST):
                print(f'    süreç ÖLDÜ ({vk} sonrası)')
                olum_kaniti(k)
                return
        bekle(10, 'oto-SS periyodu')
        r = log_oku(k, 50)
        kaydet('e_tur_logu.txt', r)
        print(r)

        print('== 7) kanıt toplama ==')
        kanit_topla(k)
    finally:
        k.kapat()


def olum_kaniti(k):
    r = log_oku(k, 60)
    kaydet('e_olum_host_logu.txt', r)
    print(r)
    klog = ps(k, f"$f=Get-ChildItem '{PC}\\Desktop\\logs\\kalkan_*.log' | Sort-Object LastWriteTime | Select-Object -Last 1; if ($f) {{ $f.FullName }}").strip()
    if klog:
        out = sh(k, f'findstr /i "IPTAL CRASH GEC KARA GUARD" "{klog}"', bekle=45)
        kaydet('e_olum_kalkan_logu.txt', out)
        print(out[-2000:] if out else '')


def kanit_topla(k):
    ss9 = sh(k, f'dir /b "{MWH}\\ss9_*.bmp" 2>nul').strip()
    ss11 = sh(k, f'dir /b "{MWH}\\ss11_*.bmp" 2>nul').strip()
    kaydet('e_ss9_liste.txt', ss9)
    kaydet('e_ss11_liste.txt', ss11)
    print(f'  SS9: {len(ss9.splitlines())} | SS11: {len(ss11.splitlines())}')
    # son SS'leri JPEG'e çevir + çek
    for onek, liste in (('ss9', ss9), ('ss11', ss11)):
        dosyalar = [x.strip() for x in liste.replace('\r\n', '\n').split('\n') if x.strip()]
        for i, f in enumerate(dosyalar[-3:]):
            try:
                jb = bmp_jpeg(k, MWH + '\\' + f, MWH + f'\\e_{onek}_{i}.jpg', 850, 62)
                if jb > 0:
                    dosya_cek(k, MWH + f'\\e_{onek}_{i}.jpg', f'{KANIT}/e_{onek}_{i}_{f.replace(".bmp", "")}.jpg')
            except Exception as e:
                print(f'  SS hatasi {f}: {e}')
    # host log TAM
    r = ps(k, f"if (Test-Path '{LOG}' {{}} else {{}}; if (Test-Path '{LOG}') {{ Get-Content '{LOG}' }}")
    kaydet('e_host_log_tam.txt', r)
    kalkan_olaylar(k)
    # zbx tam ekran shot
    try:
        yanit = k.cagri('shot', {}, timeout=60)
        b64 = yanit.get('ret', {}).get('png_b64') or yanit.get('ret', {}).get('b64')
        if b64:
            ham = base64.b64decode(b64)
            open(f'{KANIT}/e_zbx_shot.png', 'wb').write(ham)
            print(f'  [kanit] tam ekran: {len(ham)} bayt')
    except Exception as e:
        print(f'  shot hatasi: {e}')


def kalkan_olaylar(k):
    klog = ps(k, f"$f=Get-ChildItem '{PC}\\Desktop\\logs\\kalkan_*.log' | Sort-Object LastWriteTime | Select-Object -Last 1; if ($f) {{ $f.FullName }}").strip()
    if klog:
        out = sh(k, f'findstr /i "IPTAL CRASH KARA GUARD A12 A13 havuz imgui PENCERE HOOK" "{klog}"', bekle=45)
        kaydet('e_kalkan_olaylar.txt', out)
        print(out[-2500:] if out else '(kalkan olay yok)')


if __name__ == '__main__':
    ana()
