#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V491 uzaktan kurulum — PC'ye (zbagent üzerinden) deploy491 ağacını kur:
1) deploy490'dan sabit varlıkları kopyala (dlls/demos/inject/exe'ler)
2) V491 binary'lerini (kalkan_v491.dll, d3dx_host_v491.exe) base64 parçalarla aktar
3) 3 bat + OKUBENI yaz (CRLF)
4) tools\bin'e de kopyala (V490 bat'larının da çalışması için + kalkan_v490.dll oraya eksikti)
5) her dosyayı SHA256 ile doğrula
Kullanım: python3 v491_uzak_kur.py
"""
import sys, os, base64, hashlib, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__))))
from zbx import Kopru

KOK = '/home/z/my-project'
PC = r'C:\Users\Admib'
D491 = PC + r'\Desktop\deploy491'
D490 = PC + r'\Desktop\deploy490'
TOOLS = PC + r'\Desktop\zbx4_yeni_kopru\tools'
B64TMP = PC + r'\AppData\Local\Temp\zbx491.b64'
PARCA = 7000   # base64 karakter / komut (cmd.exe 8191 limiti — ölçüldü: 9000→8000 kırılıyor)

def sh(k, cmd, bekle=30):
    """ajan çağrısı + geçici MQTT kopmalarına karşı 4 yeniden deneme."""
    son = None
    for deneme in range(4):
        r = k.cagri('sh', {'cmd': cmd}, timeout=bekle)
        if r.get('hata') == 'zaman_asimi':
            son = r
            print(f'    [tekrar {deneme+1}/4] ajan asamasi, 8 sn sonra...')
            time.sleep(8)
            continue
        ret = r.get('ret', {})
        if ret.get('truncated'):
            raise RuntimeError('CIKTI KIRPILDI: ' + cmd[:80])
        out = ret.get('out', '')
        hata = ('WriteAllText' in out or 'AppendAllText' in out or
                'Exception' in out or 'CategoryInfo' in out or 'not recognized' in out)
        if hata and 'KIRPILDI' not in out:
            raise RuntimeError(f'UZAK HATA: {out[:200]!r} (komut: {cmd[:60]!r})')
        return out
    raise RuntimeError('AGENT ASAMASI (4 deneme): ' + cmd[:80])

def sh_yazdir(k, baslik, cmd, bekle=30):
    out = sh(k, cmd, bekle)
    print(f'--- {baslik} ---')
    print(out.rstrip() if out.strip() else '(bos)')
    return out

def dosya_yaz(k, yerel, uzak, bekle_verify=True):
    """base64 parçalarla uzak dosya yaz + SHA256 doğrula. Önce hızlı kontrol: hash eşitse ATLA."""
    ham = open(yerel, 'rb').read()
    # uzakta oluşacak içerik: bat/md CRLF'ye çevrilir → beklenen hash buna göre
    if yerel.endswith('.bat') or yerel.endswith('.md'):
        metin0 = ham.decode('utf-8').replace('\r\n', '\n').replace('\n', '\r\n')
        yerel_sha = hashlib.sha256(metin0.encode('utf-8')).hexdigest()
    else:
        yerel_sha = hashlib.sha256(ham).hexdigest()
    mevcut = sh(k, f'powershell -NoProfile -Command "if (Test-Path \'{uzak}\') {{ (Get-FileHash \'{uzak}\' -Algorithm SHA256).Hash.ToLower() }}"').strip()
    if mevcut.split('\r\n')[0].strip().replace(' ', '') == yerel_sha:
        print(f'  [sha] {os.path.basename(uzak)} ZATEN DOGRU — atla')
        return True
    ham = open(yerel, 'rb').read()
    b64 = base64.b64encode(ham).decode()
    # içerik: bat'lar CRLF'ye çevrilir
    if yerel.endswith('.bat') or yerel.endswith('.md'):
        metin = ham.decode('utf-8').replace('\r\n', '\n').replace('\n', '\r\n')
        b64 = base64.b64encode(metin.encode('utf-8')).decode()
    print(f'  [yaz] {os.path.basename(uzak)}: {len(ham)} bayt ({len(b64)} b64, {1 + (len(b64)-1)//PARCA} parca)')
    sh(k, f'del /f /q "{B64TMP}" >nul 2>&1')
    for i in range(0, len(b64), PARCA):
        parca = b64[i:i+PARCA]
        out = sh(k, f'powershell -NoProfile -Command "[IO.File]::AppendAllText(\'{B64TMP}\',\'{parca}\')"')
    # decode + hedefe yaz — çıktı BOŞ olmalı (hata metni varsa sh() yükseltir)
    sh(k, f'powershell -NoProfile -Command "[IO.File]::WriteAllBytes(\'{uzak}\',[Convert]::FromBase64String([IO.File]::ReadAllText(\'{B64TMP}\')))"')
    sh(k, f'powershell -NoProfile -Command "Remove-Item \'{B64TMP}\'"')
    sh(k, f'del /f /q "{B64TMP}" >nul 2>&1')
    if bekle_verify:
        cik = sh(k, f'powershell -NoProfile -Command "(Get-FileHash \'{uzak}\' -Algorithm SHA256).Hash.ToLower()"').strip()
        uzak_sha = cik.split('\r\n')[0].strip().replace(' ', '')
        if yerel_sha != uzak_sha:
            raise RuntimeError(f'HASH UYUSMAZLIK {uzak}: yerel={yerel_sha[:12]} uzak={uzak_sha[:12]} (ham cikti: {cik!r})')
        print(f'  [sha] {os.path.basename(uzak)} DOGRULANDI {yerel_sha[:12]}')
    return True

def ana():
    k = Kopru(bekle=30)
    k.ac()
    try:
        print('== Ajan canli, kurulum basliyor ==')
        # 0) süreç temizliği
        sh(k, 'taskkill /f /im d3dx_host.exe >nul 2>&1 & taskkill /f /im d3dx_host_v491.exe >nul 2>&1 & taskkill /f /im dump_host2.exe >nul 2>&1 & taskkill /f /im ImguimDemo.exe >nul 2>&1 & echo TEMIZ')
        # 1) klasör ağacı
        sh(k, f'if not exist "{D491}\\bin" mkdir "{D491}\\bin" & if not exist "{D491}\\dlls" mkdir "{D491}\\dlls" & if not exist "{D491}\\demos" mkdir "{D491}\\demos" & if not exist "{D491}\\logs" mkdir "{D491}\\logs" & echo KLASOR_OK')
        # 2) deploy490'dan sabit varlıklar
        sh(k, f'xcopy /E /I /Y "{D490}\\dlls\\*" "{D491}\\dlls\\" >nul & echo DLLS_OK')
        sh(k, f'xcopy /E /I /Y "{D490}\\demos\\*" "{D491}\\demos\\" >nul & echo DEMOS_OK')
        for f in ('zbx_inject.exe', 'zbx_pencere.exe', 'dump_host2.exe'):
            sh(k, f'copy /Y "{D490}\\bin\\{f}" "{D491}\\bin\\{f}" >nul & echo {f} OK')
        # 3) V491 binary'leri + bat'lar
        dosya_yaz(k, f'{KOK}/work/tools_bin/kalkan_v491.dll', f'{D491}\\bin\\kalkan_v491.dll')
        dosya_yaz(k, f'{KOK}/work/tools_bin/d3dx_host_v491.exe', f'{D491}\\bin\\d3dx_host_v491.exe')
        for f in ('deney_v491a_sing.bat', 'deney_v491b_mob.bat', 'deney_v491c_imgui.bat', 'OKUBENI_V491.md'):
            dosya_yaz(k, f'{KOK}/work/paket491/{f}', f'{D491}\\{f}')
        # 4) tools\bin de güncelle (V490 bat'larının da çalışması için)
        sh(k, f'copy /Y "{D490}\\bin\\kalkan_v490.dll" "{TOOLS}\\bin\\kalkan_v490.dll" >nul & copy /Y "{D490}\\bin\\d3dx_host_v490.exe" "{TOOLS}\\bin\\d3dx_host_v490.exe" >nul & echo TOOLS_V490_TAMIR_OK')
        sh(k, f'copy /Y "{D491}\\bin\\kalkan_v491.dll" "{TOOLS}\\bin\\kalkan_v491.dll" >nul & copy /Y "{D491}\\bin\\d3dx_host_v491.exe" "{TOOLS}\\bin\\d3dx_host_v491.exe" >nul & copy /Y "{D491}\\deney_v491a_sing.bat" "{TOOLS}\\..\\deney_v491a_sing.bat" >nul & echo TOOLS_V491_OK')
        # 5) final durum
        sh_yazdir(k, 'deploy491 SON DURUM', f'dir /b "{D491}" & dir /b "{D491}\\bin"')
        print('== KURULUM BITTI ==')
    finally:
        k.kapat()

if __name__ == '__main__':
    ana()
