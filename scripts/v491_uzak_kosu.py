#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V491 uzaktan koşu — deneyleri zbagent üzerinden BİZ koşarız (kullanıcı eli yok):
kosu_c: ImGui demo (SS-pipeline kanıtı)   ~45 sn
kosu_a: Singularity (D3D9 panel + kalkan tam park)   ~3.5 dk
kosu_b: Mobware (D3D11 panel + temiz mod + park)     ~3 dk
Kanıtlar scripts/v491_kanit/ altına düşer (log/SS/havuz listesi + çekilen SS'ler).
Kullanım: python3 v491_uzak_kosu.py [c|a|b|hepsi]
"""
import sys, os, time, base64, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from zbx import Kopru

PC = r'C:\Users\Admib'
D491 = PC + r'\Desktop\deploy491'
KANIT = '/home/z/my-project/scripts/v491_kanit'
os.makedirs(KANIT, exist_ok=True)

def sh(k, cmd, bekle=30, sessiz=False):
    """ajan çağrısı + 4 yeniden deneme; çıktı döner."""
    for deneme in range(4):
        r = k.cagri('sh', {'cmd': cmd}, timeout=bekle)
        if r.get('hata') == 'zaman_asimi':
            if not sessiz: print(f'    [tekrar {deneme+1}/4] ajan asamasi...')
            time.sleep(8)
            continue
        return r.get('ret', {}).get('out', '')
    raise RuntimeError('AGENT ASAMASI (4 deneme): ' + cmd[:60])

def ps(k, ifade, bekle=30, sessiz=False):
    return sh(k, f'powershell -NoProfile -Command "{ifade}"', bekle, sessiz)

def bekle(k, sn, etiket=''):
    """ajanı canlı tutarak yerel bekleme + süreç yoklaması."""
    t0 = time.time()
    while time.time() - t0 < sn:
        time.sleep(min(15, sn - (time.time() - t0)))
        sh(k, 'echo .', 15, sessiz=True)
    if etiket: print(f'  [bekle {sn}s] {etiket}')

def kaydet(ad, metin):
    open(os.path.join(KANIT, ad), 'w', encoding='utf-8', errors='replace').write(metin or '')
    print(f'  [kanit] {ad}: {(metin or "").count(chr(10))+1} satir')

def dosya_cek(k, uzak, yerel, parca=7000):
    """uzak dosyayı base64 parçalarıyla geri çek (son parçada Substring taşmasını önle)."""
    boy = int(ps(k, f"(Get-Item '{uzak}').Length").strip() or 0)
    if boy == 0:
        print(f'  [cek] {uzak}: YOK/BOS')
        return False
    toplam = ''
    i = 0
    while True:
        c = ps(k, f"$s=[Convert]::ToBase64String([IO.File]::ReadAllBytes('{uzak}')); $s.Substring({i}, [Math]::Min({parca}, $s.Length-{i}))").strip()
        c = c.replace('\r\n', '').replace('\n', '')
        if not c: break
        import re as _re
        if not _re.fullmatch(r'[A-Za-z0-9+/=]+', c):
            raise RuntimeError(f'CEK PARCA HATASI i={i}: {c[:120]!r}')
        toplam += c
        if len(c) < parca: break
        i += parca
    ham = base64.b64decode(toplam)
    open(yerel, 'wb').write(ham)
    print(f'  [cek] {os.path.basename(uzak)}: {len(ham)} bayt -> {yerel}')
    return True

def bmp_jpeg(k, bmp, jpg, genislik=800, kalite=55):
    """uzakta BMP'yi JPEG'e küçült (System.Drawing)."""
    ps(k, f"Add-Type -AssemblyName System.Drawing; $i=[System.Drawing.Image]::FromFile('{bmp}'); $w={genislik}; $h=[int]($i.Height*$w/$i.Width); $n=New-Object System.Drawing.Bitmap($w,$h); $g=[System.Drawing.Graphics]::FromImage($n); $g.DrawImage($i,0,0,$w,$h); $ep=New-Object System.Drawing.Imaging.EncoderParameters(1); $ep.Param[0]=New-Object System.Drawing.Imaging.EncoderParameter([System.Drawing.Imaging.Encoder]::Quality,[long]{kalite}); $ci=[System.Drawing.Imaging.ImageCodecInfo]::GetImageEncoders() | Where-Object {{$_.MimeType -eq 'image/jpeg'}}; $n.Save('{jpg}',$ci,$ep); $i.Dispose(); $n.Dispose()")
    return int(ps(k, f"if (Test-Path '{jpg}') {{ (Get-Item '{jpg}').Length }}").strip() or 0)

def png_jpeg(k, png, jpg, genislik=1000, kalite=55):
    return bmp_jpeg(k, png, jpg, genislik, kalite)

# ---------------- deney C ----------------
def kosu_c(k):
    print('== DEN C: ImGui demo (SS-pipeline kanıtı) ==')
    sh(k, 'taskkill /f /im ImguimDemo.exe >nul 2>&1 & echo TEMIZ')
    sh(k, f'del /f /q "{D491}\\ss_imgui_demo.png" >nul 2>&1 & echo SIL')
    sh(k, f'start "" "{D491}\\demos\\ImguimDemo.exe" & echo BASLAT')
    bekle(k, 9, 'demo açılışı')
    ps(k, "$w=New-Object -ComObject WScript.Shell; $null=$w.AppActivate('Dear ImGui Demo'); Start-Sleep -m 600; $w.SendKeys('{INSERT}'); Start-Sleep -s 2; $w.SendKeys('{HOME}')")
    bekle(k, 4, 'tuşlar gönderildi')
    sh(k, f'powershell -NoProfile -Command "Add-Type -AssemblyName System.Windows.Forms,System.Drawing; $b=[System.Windows.Forms.Screen]::PrimaryScreen.Bounds; $bmp=New-Object System.Drawing.Bitmap($b.Width,$b.Height); $g=[System.Drawing.Graphics]::FromImage($bmp); $g.CopyFromScreen($b.Location,[System.Drawing.Point]::Empty,$b.Size); $bmp.Save(\'{D491}\\ss_imgui_demo.png\',[System.Drawing.Imaging.ImageFormat]::Png); $g.Dispose(); $bmp.Dispose()"')
    bekle(k, 3, 'SS alındı')
    boy = int(ps(k, f"(Get-Item '{D491}\\ss_imgui_demo.png').Length").strip() or 0)
    print(f'  ss_imgui_demo.png: {boy} bayt')
    if boy > 0:
        jboy = png_jpeg(k, f'{D491}\\ss_imgui_demo.png', f'{D491}\\ss_c.jpg', 1000)
        print(f'  JPEG: {jboy} bayt')
        if jboy > 0:
            dosya_cek(k, f'{D491}\\ss_c.jpg', f'{KANIT}/ss_c_imgui.jpg')
            return True
    print('  !! pipeline BAŞARISIZ — SS yok')
    return False

# ---------------- deney A (Singularity) ----------------
def kosu_a(k):
    print('== DEN A: SINGULARITY (kalkan tam park + D3D9 panel) ==')
    for cmd in ('taskkill /f /im d3dx_host_v491.exe >nul 2>&1',
                'taskkill /f /im dump_host2.exe >nul 2>&1'):
        sh(k, cmd)
    sh(k, f'del /f /q "{D491}\\ss_host_*.bmp" >nul 2>&1 & del /f /q "{D491}\\havuz_*.bin" >nul 2>&1 & del /f /q "{D491}\\logs\\*.log" >nul 2>&1 & echo TEMIZ')
    # kalkan.cfg — V491: hedef satırı + park=acik (V490'da YOKTU → A12/A13 pasifti)
    cfg = ('mod=teshis\nkancalar=acik\nstealth=acik\ncikis_guard=acik\npark=acik\n'
           'bahce=acik\neip_ms=250\nimgui_ms=3000\nhavuz_ms=3000\n'
           'hedef_yukle=kapali\n' + D491 + '\\dlls\\Singularity.vmp.dll')
    cfg_b64 = base64.b64encode(cfg.replace('\n', '\r\n').encode()).decode()
    ps(k, f"[IO.File]::WriteAllBytes('{D491}\\kalkan.cfg',[Convert]::FromBase64String('{cfg_b64}'))")
    print('  kalkan.cfg yazildi (hedef: Singularity.vmp.dll, park=acik)')
    sh(k, f'cmd /c "cd /d {D491} & start "" bin\\d3dx_host_v491.exe" & echo HOST_BASLAT')
    bekle(k, 5, 'host açılışı (CWD=deploy491)')
    print('  -- kalkan enjekte --')
    out = sh(k, f'{D491}\\bin\\zbx_inject.exe --exe d3dx_host_v491.exe --bekle 8000 {D491}\\bin\\kalkan_v491.dll', bekle=60)
    kaydet('a_inject_kalkan.txt', out)
    bekle(k, 6, 'kalkan yerleşmesi')
    sh(k, f'start "" "{D491}\\bin\\dump_host2.exe" d3dx_host_v491.exe Singularity v491a & echo IZLEYICI')
    print('  -- Singularity enjekte --')
    out = sh(k, f'{D491}\\bin\\zbx_inject.exe --exe d3dx_host_v491.exe --bekle 5000 {D491}\\dlls\\Singularity.vmp.dll', bekle=60)
    kaydet('a_inject_sing.txt', out)
    # 75 sn init — ömür yoklaması her 15 sn'de
    yasayan = []
    for tur in range(5):
        bekle(k, 15, f'init {tur*15+15}/75')
        t = sh(k, 'tasklist /fi "IMAGENAME eq d3dx_host_v491.exe" | findstr /i d3dx', 20, sessiz=True)
        yasayan.append('YASIYOR' if 'd3dx' in t else 'OLDU')
        print(f'    süreç: {yasayan[-1]}')
    kaydet('a_yasar.txt', chr(10).join(yasayan))
    if 'YASIYOR' not in yasayan:
        print('  !! host ÖLDÜ — logları topla ve dur')
        kanit_topla(k, 'a_')
        return False
    # menü turları
    for tus in ('{INSERT}', '{F12}', '{HOME}', '{END}'):
        ps(k, f"$w=New-Object -ComObject WScript.Shell; $null=$w.AppActivate('ZBX D3DX HOST V491 [D3D9]'); Start-Sleep -m 400; $w.SendKeys('{tus}')")
        bekle(k, 3, f'tuş {tus}')
    ps(k, f"$w=New-Object -ComObject WScript.Shell; $null=$w.AppActivate('ZBX D3DX HOST V491 [D3D9]'); Start-Sleep -m 300; $w.SendKeys('{{F10}}')")
    bekle(k, 6, 'F10 SS')
    t = sh(k, 'tasklist /fi "IMAGENAME eq d3dx_host_v491.exe" | findstr /i d3dx', 20, sessiz=True)
    print(f'  tur sonu süreç: {"YASIYOR" if "d3dx" in t else "OLDU"}')
    kaydet('a_yasar_tursonu.txt', 'YASIYOR' if 'd3dx' in t else 'OLDU')
    kanit_topla(k, 'a_')
    return 'd3dx' in t

def kanit_topla(k, onek):
    print('  -- kanıt toplama --')
    ss = sh(k, f'dir /b "{D491}\\ss_host_*.bmp" 2>nul')
    hv = sh(k, f'dir /b "{D491}\\havuz_*.bin" 2>nul')
    kaydet(f'{onek}ss_liste.txt', ss)
    kaydet(f'{onek}havuz_liste.txt', hv)
    print(f'  SS dosyalari: {ss.strip() or "(yok)"}')
    print(f'  havuz dosyalari: {hv.strip() or "(yok)"}')
    hostlog = sh(k, f'dir /b "{D491}\\logs\\host_*.log" 2>nul').strip().split('\r\n')
    kallog = sh(k, f'dir /b "{D491}\\logs\\kalkan_*.log" 2>nul').strip().split('\r\n')
    for f in [x for x in hostlog if x.strip()][:1]:
        metin = ps(k, f"Get-Content '{D491}\\logs\\{f}' | Select-Object -Last 80") 
        kaydet(f'{onek}host_log.txt', metin)
    for f in [x for x in kallog if x.strip()][:1]:
        metin = ps(k, f"Get-Content '{D491}\\logs\\{f}' | Select-String 'BANNER|A10|A17|A18|A12|A13|PARK|CRASH|IPTAL|EIP|GUARD|OLUM|hedef' | Select-Object -First 100")
        kaydet(f'{onek}kalkan_log.txt', metin)
        son = ps(k, f"Get-Content '{D491}\\logs\\{f}' | Select-Object -Last 40")
        kaydet(f'{onek}kalkan_log_son.txt', son)
    # son 2 SS'yi (oto9/oto11 en güncel) çek — JPEG'e çevirip
    liste = [x.strip() for x in ss.replace('\r\n', '\n').split('\n') if x.strip()]
    for i, f in enumerate(liste[-2:]):
        try:
            jb = bmp_jpeg(k, f'{D491}\\{f}', f'{D491}\\kck_{i}.jpg', 800)
            if jb > 0:
                dosya_cek(k, f'{D491}\\kck_{i}.jpg', f'{KANIT}/{onek}ss_{i}_{f.replace(".bmp","")}.jpg')
        except Exception as e:
            print(f'  SS cekme hatasi {f}: {e}')

# ---------------- deney B (Mobware) ----------------
def kosu_b(k):
    print('== DEN B: MOBWARE (temiz mod + park + D3D11) ==')
    for cmd in ('taskkill /f /im d3dx_host_v491.exe >nul 2>&1',
                'taskkill /f /im dump_host2.exe >nul 2>&1'):
        sh(k, cmd)
    sh(k, f'del /f /q "{D491}\\ss_host_*.bmp" >nul 2>&1 & del /f /q "{D491}\\havuz_*.bin" >nul 2>&1 & del /f /q "{D491}\\logs\\*.log" >nul 2>&1 & echo TEMIZ')
    cfg = ('mod=canli\nkancalar=kapali\npark=acik\nbahce=acik\neip_ms=250\n'
           'imgui_ms=3000\nhavuz_ms=3000\nhedef_yukle=kapali\ndlls\\metin2-mobware-v3.dll')
    cfg_b64 = base64.b64encode(cfg.replace('\n', '\r\n').encode()).decode()
    ps(k, f"[IO.File]::WriteAllBytes('{D491}\\kalkan.cfg',[Convert]::FromBase64String('{cfg_b64}'))")
    print('  kalkan.cfg yazildi (temiz mod AMA park=acik — V491)')
    sh(k, f'cmd /c "cd /d {D491} & start "" bin\\d3dx_host_v491.exe" & echo HOST_BASLAT')
    bekle(k, 5, 'host açılışı (CWD=deploy491)')
    print('  -- kalkan enjekte --')
    out = sh(k, f'{D491}\\bin\\zbx_inject.exe --exe d3dx_host_v491.exe --bekle 8000 {D491}\\bin\\kalkan_v491.dll', bekle=60)
    kaydet('b_inject_kalkan.txt', out)
    bekle(k, 6, 'kalkan yerleşmesi')
    sh(k, f'start "" "{D491}\\bin\\dump_host2.exe" d3dx_host_v491.exe metin2-mobware-v3.dll v491b & echo IZLEYICI')
    print('  -- Mobware enjekte --')
    out = sh(k, f'{D491}\\bin\\zbx_inject.exe --exe d3dx_host_v491.exe --bekle 5000 {D491}\\dlls\\metin2-mobware-v3.dll', bekle=60)
    kaydet('b_inject_mob.txt', out)
    yasayan = []
    for tur in range(4):
        bekle(k, 15, f'init {tur*15+15}/60')
        t = sh(k, 'tasklist /fi "IMAGENAME eq d3dx_host_v491.exe" | findstr /i d3dx', 20, sessiz=True)
        yasayan.append('YASIYOR' if 'd3dx' in t else 'OLDU')
        print(f'    süreç: {yasayan[-1]}')
    kaydet('b_yasar.txt', chr(10).join(yasayan))
    if 'YASIYOR' not in yasayan:
        print('  !! host ÖLDÜ (yine) — kanıt topla')
        kanit_topla(k, 'b_')
        return False
    for tus in ('{INSERT}', '{F12}', '{HOME}', '{END}'):
        ps(k, f"$w=New-Object -ComObject WScript.Shell; $null=$w.AppActivate('ZBX D3DX HOST V491 [D3D11]'); Start-Sleep -m 400; $w.SendKeys('{tus}')")
        bekle(k, 2.5, tus)
    ps(k, f"$w=New-Object -ComObject WScript.Shell; $null=$w.AppActivate('ZBX D3DX HOST V491 [D3D11]'); Start-Sleep -m 300; $w.SendKeys('{{F10}}')")
    bekle(k, 6, 'F10 SS')
    t = sh(k, 'tasklist /fi "IMAGENAME eq d3dx_host_v491.exe" | findstr /i d3dx', 20, sessiz=True)
    print(f'  tur sonu süreç: {"YASIYOR" if "d3dx" in t else "OLDU"}')
    kaydet('b_yasar_tursonu.txt', 'YASIYOR' if 'd3dx' in t else 'OLDU')
    kanit_topla(k, 'b_')
    return 'd3dx' in t

def ana():
    hedef = sys.argv[1] if len(sys.argv) > 1 else 'hepsi'
    k = Kopru(bekle=30)
    k.ac()
    try:
        if hedef in ('c', 'hepsi'):
            kosu_c(k)
        if hedef in ('a', 'hepsi'):
            kosu_a(k)
        if hedef in ('b', 'hepsi'):
            kosu_b(k)
        print('== KOŞU BİTTİ ==')
    finally:
        k.kapat()

if __name__ == '__main__':
    ana()
