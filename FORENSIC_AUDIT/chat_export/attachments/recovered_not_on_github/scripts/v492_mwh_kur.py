#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V492 MobWareHost kurulum — PC'ye host'u kur:
1) DLL var mı doğrula (deploy491\\dlls)
2) mwh_console.zip'i base64 parçalarıyla aktar + Expand-Archive + SHA256 doğrula
3) config.ini yaz (WindowTitle=Metin2, WindowClass=Metin2Window, DLLPath=MOB_DLL)
4) --shot öz-testi koş: renk bantları screenshot'unu çek + programatik doğrula
Kullanım: python3 v492_mwh_kur.py
"""
import sys, os, time, base64
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v492_lib import (Kopru, sh, ps, kaydet, dosya_yaz, dosya_cek, bmp_jpeg,
                      surec_yasiyor, log_kuyruk, MWH, MOB_DLL, KANIT, LOG, ERR)


def ana():
    k = Kopru(bekle=30)
    k.ac()
    try:
        print('== Ajan canli — kurulum basliyor ==')
        # 0) eski süreç temizliği
        sh(k, 'taskkill /f /im MobWareHost.exe >nul 2>&1 & taskkill /f /im MobWareHost_console.exe >nul 2>&1 & echo TEMIZ')
        # 1) klasör + DLL kontrolü
        sh(k, f'if not exist "{MWH}" mkdir "{MWH}" & echo KLASOR_OK')
        dll_boyut = ps(k, f"if (Test-Path '{MOB_DLL}') {{ (Get-Item '{MOB_DLL}').Length }} else {{ 0 }}").strip()
        print(f'  MobWare DLL: {dll_boyut} bayt')
        if dll_boyut in ('', '0'):
            raise RuntimeError('MOB DLL YOK: ' + MOB_DLL)
        # 2) zip aktarımı (2 exe, deflate)
        dosya_yaz(k, '/home/z/my-project/work/mwh_console.zip', MWH + r'\mwh_console.zip')
        sh(k, f'powershell -NoProfile -Command "Expand-Archive -Path \'{MWH}\\mwh_console.zip\' -DestinationPath \'{MWH}\' -Force"')
        # 3) config.ini — CRLF, DLLPath dolu
        cfg = ('WindowTitle=Metin2\nWindowClass=Metin2Window\n'
               f'DLLPath={MOB_DLL}\nWidth=1280\nHeight=720\nWindowed=1\nFPSCap=60\n')
        cfg_b64 = base64.b64encode(cfg.replace('\n', '\r\n').encode()).decode()
        ps(k, f"[IO.File]::WriteAllBytes('{MWH}\\config.ini',[Convert]::FromBase64String('{cfg_b64}'))")
        print('  config.ini yazildi (WindowTitle=Metin2, DLLPath=MOB)')
        # 4) --shot öz-test
        print('== --shot OZ-TEST ==')
        sh(k, f'del /f /q "{MWH}\\screenshot_*.bmp" >nul 2>&1 & del /f /q "{LOG}" >nul 2>&1 & del /f /q "{ERR}" >nul 2>&1 & echo SIL')
        ps(k, f"Start-Process -FilePath '{MWH}\\MobWareHost_console.exe' -ArgumentList '--shot' -WorkingDirectory '{MWH}' -RedirectStandardOutput '{LOG}' -RedirectStandardError '{ERR}' -WindowStyle Minimized")
        t0 = time.time()
        while time.time() - t0 < 20:
            time.sleep(3)
            if not surec_yasiyor(k):
                break
        time.sleep(2)
        sh(k, 'taskkill /f /im MobWareHost_console.exe >nul 2>&1 & echo BITTI')
        log = log_kuyruk(k, 60)
        kaydet('kur_oztest_log.txt', log)
        print(log)
        # 5) screenshot çek + programatik renk doğrulaması
        ss = sh(k, f'dir /b "{MWH}\\screenshot_*.bmp" 2>nul').strip()
        kaydet('kur_ss_liste.txt', ss)
        if ss:
            bmp = MWH + '\\' + ss.split('\r\n')[0].strip()
            jb = bmp_jpeg(k, bmp, MWH + r'\kur_oztest.jpg', 700, 60)
            if jb > 0:
                dosya_cek(k, MWH + r'\kur_oztest.jpg', KANIT + '/kur_oztest.jpg')
                # yerel programatik doğrulama: renk bantları (kırmızı/yeşil/mavi/beyaz)
                dogrula_bantlar(KANIT + '/kur_oztest.jpg')
        else:
            print('  !! öz-test screenshot YOK — D3D9 sorunlu')
        print('== KURULUM BITTI ==')
    finally:
        k.kapat()


def dogrula_bantlar(jpg):
    """özet-test JPEG'inde 5 renk bandı kontrolü (PIL yoksa sessiz geç)."""
    try:
        from PIL import Image
        im = Image.open(jpg).convert('RGB')
        w, h = im.size
        # bant merkezi y = h*(2/5+3/5)/2 = h*0.5 ; renk bantları x'e göre
        y = int(h * 0.5)
        beklenen = [
            (int(w * 0.25), (255, 40, 40)),
            (int(w * 0.5), (40, 255, 40)),
            (int(w * 0.75), (40, 40, 255)),
            (int(w * 0.5), (230, 230, 230)),
        ]
        sonuc = []
        for x, renk in beklenen[:3]:
            px = im.getpixel((min(x, w - 1), y))
            mesafeler = [abs(px[i] - renk[i]) for i in range(3)]
            sonuc.append((renk, px, max(mesafeler) < 60))
        yb = int(h * 0.75)
        px = im.getpixel((int(w * 0.5), yb))
        sonuc.append(((230, 230, 230), px, max([abs(px[i] - 230) for i in range(3)]) < 60))
        for renk, px, ok in sonuc:
            print(f'    bant {renk}: piksel {px} -> {"OK" if ok else "FARKLI"}')
        print(f'  OZ-TEST RENK SONUCU: {sum(1 for _,_,ok in sonuc if ok)}/4 bant dogru')
    except Exception as e:
        print(f'  (renk dogrulamasi atlandi: {e})')


if __name__ == '__main__':
    ana()
