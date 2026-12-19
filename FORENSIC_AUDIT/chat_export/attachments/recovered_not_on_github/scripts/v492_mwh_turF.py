#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V492 Tur-F — derin init: kalkan_v492 (iptal_limit=400) + hibrit host.
V491 kalkani 16 IPTAL'de init thread'ini olduruyordu → menü inşası
DERINE INEMIYORDU. V492: iptal_limit=400 → thread null-çağrılar arasında
kayarak menü inşasına kadar gidebilir.
Kanıt: DURUM satırlarındaki CRASH toplam/iptal sayısı + KANCA9/KANCA11
satırları + ss9/ss11 oto-SS çiftleri + menü tuşları (PostMessage)."""
import sys, os, time, base64
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v492_lib import (Kopru, sh, ps, kaydet, dosya_yaz, dosya_cek, bmp_jpeg,
                      surec_yasiyor, MWH, D491, MOB_DLL, KANIT, PC)

INJ = D491 + r'\bin\zbx_inject.exe'
KALKAN = MWH + r'\kalkan_v492.dll'      # yeni — zip ile gelmis olacak
HOST = 'mwh_v492c.exe'
CFG = PC + r'\Desktop\kalkan.cfg'
LOG = MWH + r'\v492_log.txt'

TUSLAR = ['0x2D', '0x2D', '0x24', '0x2E', '0x70', '0x71', '0x72', '0x73',
          '0x74', '0x75', '0x76', '0x77', '0x78', '0x79']


def config_yaz(k):
    cfg = ('WindowTitle=Metin2\nWindowClass=Metin2Window\nDLLPath=\n'
           'Width=1280\nHeight=720\nWindowed=1\nFPSCap=60\nD3D11=1\n')
    b64 = base64.b64encode(cfg.replace('\n', '\r\n').encode()).decode()
    ps(k, f"[IO.File]::WriteAllBytes('{MWH}\\config.ini',[Convert]::FromBase64String('{b64}'))")


def kalkan_cfg_yaz(k):
    cfg = ('mod=canli\ngenel_koruma=acik\nguvenli_okuma=acik\npark=acik\n'
           'iptal_limit=400\nbahce=acik\nkancalar=kapali\neip_ms=250\n'
           'eip_izleyici=acik\nimgui_tara=acik\nimgui_ms=3000\nhavuz_ms=3000\n'
           'wow64_kapi=acik\nhedef_yukle=kapali\nmetin2-mobware-v3.dll\n')
    b64 = base64.b64encode(cfg.replace('\n', '\r\n').encode()).decode()
    ps(k, f"[IO.File]::WriteAllBytes('{CFG}',[Convert]::FromBase64String('{b64}'))")


def host_baslat(k):
    sh(k, f'del /f /q "{MWH}\\ss9_*.bmp" >nul 2>&1 & del /f /q "{MWH}\\ss11_*.bmp" >nul 2>&1 & del /f /q "{LOG}" >nul 2>&1 & echo SIL')
    ps(k, f"Start-Process -FilePath '{MWH}\\{HOST}' -ArgumentList '--wait','--oto','20' -WorkingDirectory '{MWH}' -RedirectStandardOutput '{LOG}' -RedirectStandardError '{MWH}\\v492_err.txt' -WindowStyle Minimized")


def log_oku(k, n=30):
    return ps(k, f"if (Test-Path '{LOG}') {{ Get-Content '{LOG}' | Select-Object -Last {n} }}")


def kalkan_durum(k):
    """en guncel kalkan logundan DURUM/KANCA satirlari."""
    klog = ps(k, f"$f=Get-ChildItem '{PC}\\Desktop\\logs\\kalkan_*.log' | Sort-Object LastWriteTime | Select-Object -Last 1; if ($f) {{ $f.FullName }}").strip()
    if not klog:
        return ''
    return sh(k, f'findstr /i "DURUM KANCA9 KANCA11 KANCA IPTAL-SINIR" "{klog}"', bekle=45)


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
        print('== 1) temizlik + dosya guncelleme ==')
        for c in ('taskkill /f /im mwh_v492c.exe >nul 2>&1',
                  'taskkill /f /im mwh_v492.exe >nul 2>&1',
                  'taskkill /f /im metin2client.exe >nul 2>&1',
                  'taskkill /f /im MobWareHost_console.exe >nul 2>&1'):
            sh(k, c)
        dosya_yaz(k, '/home/z/my-project/work/mwh492c.zip', MWH + r'\mwh492c.zip')
        sh(k, f'powershell -NoProfile -Command "Expand-Archive -Path \'{MWH}\\mwh492c.zip\' -DestinationPath \'{MWH}\' -Force"')
        print('  kalkan_v492 + host guncel:', sh(k, f'if exist "{KALKAN}" (echo VAR) else (echo YOK)').strip())
        config_yaz(k)
        kalkan_cfg_yaz(k)

        print('== 2) host --wait --oto 20 ==')
        host_baslat(k)
        bekle(8, 'host açılışı')
        print('  yasiyor:', surec_yasiyor(k, HOST))
        if not surec_yasiyor(k, HOST):
            print(sh(k, f'type "{MWH}\\v492_err.txt"'))
            return

        print('== 3) kalkan_v492 enjekte ==')
        out = sh(k, f'{INJ} --exe {HOST} --bekle 8000 {KALKAN}', bekle=60)
        kaydet('f_inject_kalkan.txt', out)
        print(out.strip().split('\r\n')[-2:])
        bekle(6, 'kalkan yerleşmesi')

        print('== 4) MobWare DLL enjekte ==')
        out = sh(k, f'{INJ} --exe {HOST} --bekle 5000 {MOB_DLL}', bekle=90)
        kaydet('f_inject_mob.txt', out)
        print(out.strip().split('\r\n')[-2:])

        print('== 5) 3 dk derin-init izleme (kalkan DURUM sayilari) ==')
        for i in range(12):
            bekle(15)
            canli = surec_yasiyor(k, HOST)
            d = kalkan_durum(k)
            son = [x for x in d.split('\r\n') if 'DURUM' in x]
            print(f'    +{(i+1)*15:3d}s: {"YASIYOR" if canli else "OLDU"} | {son[-1][12:75] if son else "(durum yok)"}')
            if not canli:
                olum_kaniti(k)
                return
        r = log_oku(k, 40)
        kaydet('f_init_sonrasi.txt', r)
        print(r)

        print('== 6) menü tuş turu ==')
        for vk in TUSLAR:
            tus_yolla(k, vk)
            bekle(3)
            if not surec_yasiyor(k, HOST):
                print(f'    süreç ÖLDÜ ({vk})')
                olum_kaniti(k)
                return
        bekle(15, 'oto-SS + init devam')
        r = log_oku(k, 50)
        kaydet('f_tur_logu.txt', r)
        print(r)

        print('== 7) kanıt toplama ==')
        kanit_topla(k)
    finally:
        k.kapat()


def olum_kaniti(k):
    r = log_oku(k, 60)
    kaydet('f_olum_host_logu.txt', r)
    print(r)
    d = kalkan_durum(k)
    kaydet('f_olum_kalkan.txt', d)
    print(d[-1800:] if d else '')


def kanit_topla(k):
    ss9 = sh(k, f'dir /b "{MWH}\\ss9_*.bmp" 2>nul').strip()
    ss11 = sh(k, f'dir /b "{MWH}\\ss11_*.bmp" 2>nul').strip()
    kaydet('f_ss9_liste.txt', ss9)
    kaydet('f_ss11_liste.txt', ss11)
    print(f'  SS9: {len(ss9.splitlines())} | SS11: {len(ss11.splitlines())}')
    for onek, liste in (('ss9', ss9), ('ss11', ss11)):
        dosyalar = [x.strip() for x in liste.replace('\r\n', '\n').split('\n') if x.strip()]
        for i, f in enumerate(dosyalar[-4:]):
            try:
                jb = bmp_jpeg(k, MWH + '\\' + f, MWH + f'\\f_{onek}_{i}.jpg', 850, 62)
                if jb > 0:
                    dosya_cek(k, MWH + f'\\f_{onek}_{i}.jpg', f'{KANIT}/f_{onek}_{i}_{f.replace(".bmp", "")}.jpg')
            except Exception as e:
                print(f'  SS hatasi {f}: {e}')
    d = kalkan_durum(k)
    kaydet('f_kalkan_durum_tam.txt', d)
    print(d[-1500:] if d else '(durum yok)')
    r = ps(k, f"if (Test-Path '{LOG}') {{ Get-Content '{LOG}' }}")
    kaydet('f_host_log_tam.txt', r)
    try:
        yanit = k.cagri('shot', {}, timeout=60)
        b64 = yanit.get('ret', {}).get('png_b64') or yanit.get('ret', {}).get('b64')
        if b64:
            ham = base64.b64decode(b64)
            open(f'{KANIT}/f_zbx_shot.png', 'wb').write(ham)
            print(f'  [kanit] tam ekran: {len(ham)} bayt')
    except Exception as e:
        print(f'  shot hatasi: {e}')


if __name__ == '__main__':
    ana()
