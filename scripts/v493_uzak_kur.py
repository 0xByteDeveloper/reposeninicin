#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V493 uzaktan kurulum — PC'ye deploy493 ağacını kur + el-sıkışma yakalayıcı host'u aktar.
1) deploy493 klasörünü kur (bin/dlls)
2) PC'deki hazır varlıkları kopyala (orijinal MOB DLL + kalkan_v491b + zbx_inject)
3) mwh_v493.exe'yi base64 parçalarla aktar (891KB)
4) Desktop\kalkan.cfg'yi G-round konfigürasyonuyla yaz (MOB hedef)
5) deney_v493a.bat yaz
Kullanım: python3 v493_uzak_kur.py
"""
import sys, os, time
sys.path.insert(0, '/home/z/my-project/scripts')
from v491_uzak_kur import sh, dosya_yaz, sh_yazdir
from zbx import Kopru

KOK = '/home/z/my-project'
PC = r'C:\Users\Admib'
D493 = PC + r'\Desktop\deploy493'
MW492 = PC + r'\Desktop\mwh492'
D491 = PC + r'\Desktop\deploy491'
TOOLS = PC + r'\Desktop\zbx4_yeni_kopru\tools'


def ana():
    k = Kopru(bekle=30)
    k.ac()
    try:
        print('== Ajan canli, V493 kurulumu basliyor ==')
        # 0) temizlik
        sh(k, 'taskkill /f /im mwh_v493.exe >nul 2>&1 & taskkill /f /im mwh_v492c.exe >nul 2>&1 & echo TEMIZ')
        # 1) klasör ağacı
        sh(k, f'if not exist "{D493}\\bin" mkdir "{D493}\\bin" & if not exist "{D493}\\dlls" mkdir "{D493}\\dlls" & if not exist "{D493}\\logs" mkdir "{D493}\\logs" & echo KLASOR_OK')
        # 2) PC'deki hazır varlıklar
        sh(k, f'copy /Y "{D491}\\dlls\\metin2-mobware-v3.dll" "{D493}\\dlls\\metin2-mobware-v3.dll" >nul & echo MOB_DLL_OK')
        sh(k, f'copy /Y "{MW492}\\kalkan_v491b.dll" "{D493}\\bin\\kalkan_v491b.dll" >nul & echo KALKAN_OK')
        sh(k, f'copy /Y "{TOOLS}\\bin\\zbx_inject.exe" "{D493}\\bin\\zbx_inject.exe" >nul & echo INJECT_OK')
        # 3) mwh_v493.exe aktarimi (buyuk — parca parca)
        dosya_yaz(k, f'{KOK}/work/paket493/mwh_v493.exe', f'{D493}\\bin\\mwh_v493.exe')
        # 4) Desktop kalkan.cfg (G-round konfigurasyonu + MOB hedef) — buyukbaba klasör kuralı
        cfg = ("mod=teshis\r\n"
               "kancalar=kapali\r\n"
               "park=acik\r\n"
               "bahce=acik\r\n"
               "eip_ms=250\r\n"
               "hedef_yukle=kapali\r\n"
               "C:\\Users\\Admib\\Desktop\\deploy493\\dlls\\metin2-mobware-v3.dll\r\n")
        open(f'{KOK}/work/paket493/kalkan.cfg', 'w', newline='').write(cfg)
        dosya_yaz(k, f'{KOK}/work/paket493/kalkan.cfg', f'{PC}\\Desktop\\kalkan.cfg')
        dosya_yaz(k, f'{KOK}/work/paket493/kalkan.cfg', f'{D493}\\kalkan.cfg')
        # 5) deney bat'i
        bat = ("@echo off\r\n"
               "setlocal\r\n"
               "set T=%~dp0\r\n"
               "cd /d \"%T%\"\r\n"
               "echo [%time%] V493-A: MOBWARE + el-sikisma yakalayici (0x042bb869)\r\n"
               "taskkill /f /im mwh_v493.exe >nul 2>&1\r\n"
               "del /q mwh_v493_log.txt >nul 2>&1\r\n"
               "del /q akis_v493.bin >nul 2>&1\r\n"
               "del /q dump400000_*.bin >nul 2>&1\r\n"
               "del /q ss9_*.bmp ss11_*.bmp >nul 2>&1\r\n"
               "echo [%time%] host baslat — DLL 12 sn sonra yuklenecek (kalkan penceresi)\r\n"
               "start \"\" bin\\mwh_v493.exe --dll dlls\\metin2-mobware-v3.dll --bekle 12 --oto 20\r\n"
               "timeout /t 3 /nobreak >nul\r\n"
               "echo [%time%] kalkan_v491b enjekte\r\n"
               "bin\\zbx_inject.exe --exe mwh_v493.exe --bekle 8000 bin\\kalkan_v491b.dll\r\n"
               "echo [%time%] kalkan enjekte edildi — DLL host tarafindan 12. sn'de yuklenecek\r\n"
               "timeout /t 30 /nobreak >nul\r\n"
               "echo [%time%] durum:\r\n"
               "tasklist | findstr /i \"mwh_v493\"\r\n")
        open(f'{KOK}/work/paket493/deney_v493a.bat', 'w', newline='').write(bat)
        dosya_yaz(k, f'{KOK}/work/paket493/deney_v493a.bat', f'{D493}\\deney_v493a.bat')
        # 6) son durum
        sh_yazdir(k, 'deploy493 SON DURUM', f'dir /b "{D493}" & dir /b "{D493}\\bin" & dir /b "{D493}\\dlls" & type "{PC}\\Desktop\\kalkan.cfg"')
        print('== V493 KURULUM BITTI ==')
    finally:
        k.kapat()


if __name__ == '__main__':
    ana()
