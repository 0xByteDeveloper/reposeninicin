#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V495 uzak kurulum + koşu — PC'ye gerçek-imza bahçeli host'u kur ve ÇALIŞTIR.
1) deploy495 ağacını kur (bin/dlls/logs)
2) PC'deki hazır varlıkları kopyala (ORİJİNAL MOB DLL + kalkan_v491b + zbx_inject)
3) mwh_v495.exe'yi base64 parçalarla aktar (406KB) + SHA256 doğrula
4) Desktop\kalkan.cfg'yi V495 konfigürasyonuyla yaz (bahce=kapalı — host diker)
5) deney_v495a.bat yaz + BAŞLAT
Kullanım: python3 v495_uzak_kur.py
"""
import sys, os, time
sys.path.insert(0, '/home/z/my-project/scripts')
from v491_uzak_kur import sh, dosya_yaz, sh_yazdir
from zbx import Kopru

KOK = '/home/z/my-project'
PC = r'C:\Users\Admib'
D495 = PC + r'\Desktop\deploy495'
D493 = PC + r'\Desktop\deploy493'

def ana():
    k = Kopru(bekle=30)
    k.ac()
    try:
        print('== Ajan canli, V495 kurulumu basliyor ==')
        # 0) temizlik
        sh(k, 'taskkill /f /im mwh_v495.exe >nul 2>&1 & echo TEMIZ')
        # 1) klasör ağacı
        sh(k, f'if not exist "{D495}\\bin" mkdir "{D495}\\bin" & if not exist "{D495}\\dlls" mkdir "{D495}\\dlls" & if not exist "{D495}\\logs" mkdir "{D495}\\logs" & echo KLASOR_OK')
        # 2) PC'deki hazır varlıklar (ORİJİNAL DLL + kalkan + inject)
        sh(k, f'copy /Y "{D493}\\dlls\\metin2-mobware-v3.dll" "{D495}\\dlls\\metin2-mobware-v3.dll" >nul & echo MOB_DLL_OK')
        sh(k, f'copy /Y "{D493}\\bin\\kalkan_v491b.dll" "{D495}\\bin\\kalkan_v491b.dll" >nul & echo KALKAN_OK')
        sh(k, f'copy /Y "{D493}\\bin\\zbx_inject.exe" "{D495}\\bin\\zbx_inject.exe" >nul & echo INJECT_OK')
        # 3) mwh_v495.exe aktarımı (406KB — parça parça)
        dosya_yaz(k, f'{KOK}/work/paket495b_mwh_v495.exe', f'{D495}\\bin\\mwh_v495.exe')
        # 4) Desktop kalkan.cfg — V495: bahce=KAPALI (host kendi diker), iptal_limit=400
        cfg = ("mod=canli\r\n"
               "genel_koruma=acik\r\n"
               "guvenli_okuma=acik\r\n"
               "park=acik\r\n"
               "bahce=kapali\r\n"
               "kancalar=kapali\r\n"
               "eip_ms=250\r\n"
               "iptal_limit=400\r\n"
               "hedef_yukle=kapali\r\n"
               "C:\\Users\\Admib\\Desktop\\deploy495\\dlls\\metin2-mobware-v3.dll\r\n")
        open(f'{KOK}/work/paket495_kalkan.cfg', 'w', newline='').write(cfg)
        dosya_yaz(k, f'{KOK}/work/paket495_kalkan.cfg', f'{PC}\\Desktop\\kalkan.cfg')
        dosya_yaz(k, f'{KOK}/work/paket495_kalkan.cfg', f'{D495}\\kalkan.cfg')
        # 5) deney bat'i — host + kalkan + 25 sn gözlem
        bat = ("@echo off\r\n"
               "setlocal\r\n"
               "set T=%~dp0\r\n"
               "cd /d \"%T%\"\r\n"
               "echo [%time%] V495-A: MOBWARE + GERCEK-IMZA BAHCESI + hesaplanan-inis yakalayici\r\n"
               "taskkill /f /im mwh_v495.exe >nul 2>&1\r\n"
               "del /q mwh_v495_log.txt >nul 2>&1\r\n"
               "del /q el_sikisma_v495.txt >nul 2>&1\r\n"
               "del /q akis_v495.bin >nul 2>&1\r\n"
               "del /q ss9_*.bmp ss11_*.bmp >nul 2>&1\r\n"
               "echo [%time%] host baslat — DLL 12 sn sonra yuklenecek (kalkan penceresi)\r\n"
               "start \"\" bin\\mwh_v495.exe --dll dlls\\metin2-mobware-v3.dll --bekle 12 --oto 15\r\n"
               "timeout /t 3 /nobreak >nul\r\n"
               "echo [%time%] kalkan_v491b enjekte\r\n"
               "bin\\zbx_inject.exe --exe mwh_v495.exe --bekle 8000 bin\\kalkan_v491b.dll\r\n"
               "echo [%time%] kalkan enjekte edildi — DLL host tarafindan 12. sn'de yuklenecek\r\n"
               "timeout /t 25 /nobreak >nul\r\n"
               "echo [%time%] durum:\r\n"
               "tasklist | findstr /i \"mwh_v495\"\r\n")
        open(f'{KOK}/work/paket495_deney_a.bat', 'w', newline='').write(bat)
        dosya_yaz(k, f'{KOK}/work/paket495_deney_a.bat', f'{D495}\\deney_v495a.bat')
        # 6) BAŞLAT
        sh(k, f'cd /d "{D495}" & start "" deney_v495a.bat & echo BASLATILDI')
        print('== V495 KOŞUSU BAŞLATILDI — 12 sn sonra DLL yükleniyor ==')
    finally:
        k.kapat()

if __name__ == '__main__':
    ana()
