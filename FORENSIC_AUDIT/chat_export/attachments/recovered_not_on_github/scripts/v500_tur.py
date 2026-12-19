#!/usr/bin/env python3
r"""V500 TUR ORKESTRATÖRÜ (ajan canlanınca):
  A) yamalı DLL'i 16KB parçalarla NAZİK yükle (128KB ajanı öldürüyor — kanıtlı!)
     → merge → SHA → orijinali yedekle → takas
  B) host kurulumu: denemeler\MobWareHost_console.exe → metin2client.exe
     + config.ini (DLLPath=yamalı DLL) + Start-Process (log v500_host.log'a)
  C) izleme: her 25 sn log + shot (t+15/45/90/150/240) + t+60'ta INSERT (input.keys)
Kullanım: nohup python3 v500_tur.py &
Log: scripts/v500_tur.log
"""
import base64, hashlib, importlib.util, json, time, subprocess, os, re, sys

KOK = '/home/z/my-project'
LOG = open(f'{KOK}/scripts/v500_tur.log', 'a', buffering=1)

def P(*a):
    m = ' '.join(str(x) for x in a)
    print(time.strftime('%H:%M:%S'), m, flush=True)
    LOG.write(time.strftime('%H:%M:%S') + ' ' + m + '\n')

spec = importlib.util.spec_from_file_location('zbx', f'{KOK}/scripts/zbx.py')
zbx = importlib.util.module_from_spec(spec); spec.loader.exec_module(zbx)

PCD = r'C:\Users\Admib\Desktop\mobware_mt2'
KANIT = f'{KOK}/download/v500_kanit'
os.makedirs(KANIT, exist_ok=True)

YEREL_DLL = f'{KOK}/download/metin2-mobware-v3.dll.VM499.dll'
PCH = 16 * 1024          # 16KB b64 — NAZİK (128KB ajanı öldürüyor)
PARCA_ON = 'dll500'      # yeni önek (eski dll499 karışmasın)

HOST_PS1 = r'''# V500 host kurulumu
$PCD = 'C:\Users\Admib\Desktop\mobware_mt2'
$D = 'C:\Users\Admib\Desktop\denemeler'
# eski host sureci varsa oldur
Get-Process metin2client -ErrorAction SilentlyContinue | Stop-Process -Force
# 1) host kopyasi (oyun adi!)
Copy-Item "$D\MobWareHost_console.exe" "$PCD\metin2client.exe" -Force
# 2) config.ini
$ini = "WindowTitle=Metin2`r`nWindowClass=Metin2Window`r`nDLLPath=$PCD\metin2-mobware-v3.dll`r`nWidth=1280`r`nHeight=720`r`nWindowed=1`r`nFPSCap=60"
[IO.File]::WriteAllText("$PCD\config.ini", $ini)
# 3) host'u DLL ile baslat (log dosyaya)
Start-Process -FilePath "$PCD\metin2client.exe" -WorkingDirectory $PCD `
  -ArgumentList "`"$PCD\metin2-mobware-v3.dll`"" `
  -RedirectStandardOutput "$PCD\v500_host.log" -RedirectStandardError "$PCD\v500_host_err.log"
Start-Sleep 3
Write-Output '=== metin2client sureci ==='
Get-Process metin2client -ErrorAction SilentlyContinue |
  ForEach-Object { Write-Output ("pid={0} baslik={1}" -f $_.Id, $_.MainWindowTitle) }
Write-Output '=== KURULUM TAMAM ==='
'''


def tur(k, cmd, sn=30):
    r = k.cagri('sh', {'cmd': cmd}, sn)
    return (r.get('ret') or {}).get('out', ''), (r.get('ret') or {}).get('exit')


def ajan_hazir_mi(k):
    r = k.cagri('sh', {'cmd': 'echo hazir'}, 12)
    ret = r.get('ret')
    return isinstance(ret, dict) and 'hazir' in str(ret.get('out', ''))


def dll_yukle(k):
    ham = open(YEREL_DLL, 'rb').read()
    sha = hashlib.sha256(ham).hexdigest()
    b64 = base64.b64encode(ham).decode()
    n = (len(b64) + PCH - 1) // PCH
    P(f'DLL: {len(ham)} B → {n} parca (16KB)')
    tur(k, rf'if not exist {PCD}\parts mkdir {PCD}\parts', 20)
    out, _ = tur(k, rf'dir {PCD}\parts\{PARCA_ON}.*.b64 2>nul', 30)
    mevcut = {}
    for satir in (out or '').replace('\r', '').split('\n'):
        if PARCA_ON + '.' in satir and satir.strip().endswith('.b64'):
            try:
                parca = satir.split()[-1]
                boyut = int(satir.split()[-2].replace(',', ''))
                idx = int(parca.split('.')[-3])
                mevcut[idx] = boyut
            except Exception:
                pass
    beklenen = {i: len(b64[i*PCH:(i+1)*PCH]) for i in range(n)}
    P(f'resume: {sum(1 for i in range(n) if mevcut.get(i)==beklenen[i])}/{n} parca hazir')
    bas, hata = time.time(), 0
    for i in range(n):
        if mevcut.get(i) == beklenen[i]:
            continue
        ok = False
        for deneme in range(3):
            r = k.cagri('fs.write', {'path': rf'{PCD}\parts\{PARCA_ON}.{i:04d}.b64',
                                     'b64': b64[i*PCH:(i+1)*PCH]}, 20)
            if isinstance(r.get('ret'), dict) and r['ret'].get('path'):
                ok = True; break
            time.sleep(2.0)
        if not ok:
            hata += 1
            P(f'  !! parca {i} yazilmadi — AJAN OLMUS OLABILIR, duruyorum')
            return False
        time.sleep(0.25)
        if (i + 1) % 32 == 0:
            P(f'  {i+1}/{n} ({time.time()-bas:.0f}s)')
    P(f'parcalar bitti ({time.time()-bas:.0f}s, hata {hata})')
    if hata:
        return False
    # birlestir + dogrula + takas
    for deneme in range(3):
        tur(k, rf'del /f /q "{PCD}\metin2-mobware-v3.dll.NEW" & copy /b "{PCD}\parts\{PARCA_ON}.*.b64" "{PCD}\metin2-mobware-v3.dll.NEW"', 120)
        out2, _ = tur(k, rf'certutil -hashfile "{PCD}\metin2-mobware-v3.dll.NEW" SHA256', 40)
        m = re.search(r'[0-9a-f]{64}', out2 or '')
        if m and m.group(0).lower() == sha.lower():
            P(f'SHA DOGRULANDI: {sha[:16]}…')
            tur(k, rf'if not exist "{PCD}\metin2-mobware-v3.dll.ORIGINAL.dll" copy /y "{PCD}\metin2-mobware-v3.dll" "{PCD}\metin2-mobware-v3.dll.ORIGINAL.dll"', 40)
            tur(k, rf'move /y "{PCD}\metin2-mobware-v3.dll.NEW" "{PCD}\metin2-mobware-v3.dll"', 40)
            return True
        P(f'SHA uyusmadi — tekrar ({deneme+1})')
    return False


def host_kur_ve_baslat(k):
    ps1 = base64.b64encode(HOST_PS1.encode()).decode()
    r = k.cagri('fs.write', {'path': rf'{PCD}\v500_host.ps1', 'b64': ps1}, 25)
    if not (isinstance(r.get('ret'), dict) and r['ret'].get('path')):
        P('v500_host.ps1 yazilamadi'); return False
    out, exit_ = tur(k, rf'powershell -NoProfile -ExecutionPolicy Bypass -File {PCD}\v500_host.ps1', 90)
    P('host kurulum ciktisi:', (out or '')[-500:])
    return 'KURULUM TAMAM' in (out or '')


def shot_al(k, ad):
    yan = k.cagri('shot', {'name': ad}, 60)
    ret = yan.get('ret') or {}
    b64 = ret.get('b64') or ret.get('png_b64') if isinstance(ret, dict) else None
    if b64:
        yol = f'{KANIT}/{ad}.png'
        open(yol, 'wb').write(base64.b64decode(b64))
        P(f'  [png] {yol} ({ret.get("w")}x{ret.get("h")})')
        return yol
    P('  shot alinamadi:', json.dumps(yan)[:150])
    return None


def ana():
    P('=== V500 TUR — ajan canliligi bekleniyor ===')
    k = None
    for tur_say in range(400):
        try:
            k = zbx.Kopru(bekle=10); k.ac()
            if ajan_hazir_mi(k):
                P('  ajan CANLI — V500 zinciri basliyor'); break
            k.kapat()
        except Exception as e:
            P(f'  ({tur_say}) bekle: {type(e).__name__}')
        time.sleep(40)
    else:
        P('AJAN GELMEDI'); return 1

    try:
        # mevcut DLL zaten yamalı mi?
        out, _ = tur(k, rf'certutil -hashfile "{PCD}\metin2-mobware-v3.dll" SHA256', 40)
        sha_hedef = hashlib.sha256(open(YEREL_DLL, 'rb').read()).hexdigest()
        if sha_hedef[:16] in (out or '').lower():
            P('DLL zaten yamali — yukleme atlandi')
        else:
            P('FAZ B: yamali DLL yukleniyor (16KB nazik parcalar)')
            if not dll_yukle(k):
                P('DLL yuklemesi basarisiz — tur sonlandi'); return 1

        P('FAZ C: host kurulumu + baslatma')
        if not host_kur_ve_baslat(k):
            P('host kurulumu basarisiz'); return 1

        # host pid ogren
        out, _ = tur(k, 'tasklist /fi "IMAGENAME eq metin2client.exe" /fo csv', 25)
        m = re.search(r'"metin2client\.exe","(\d+)"', out or '')
        hpid = int(m.group(1)) if m else None
        P(f'host pid: {hpid}')

        P('FAZ D: izleme (5 dk) — INSERT t+60 ve t+240 (VMP unpack yavas olabilir)')
        SS = {15: 'v500_t15', 45: 'v500_t45', 75: 'v500_t75', 120: 'v500_t120',
              150: 'v500_t150', 210: 'v500_t210', 250: 'v500_t250', 285: 'v500_t285'}
        KEYS = {60: ['INSERT'], 240: ['INSERT'], 100: ['F12']}
        bas = time.time(); son_log = ''
        while time.time() - bas < 300:
            sn = int(time.time() - bas)
            if sn in SS:
                P(f'[t+{sn}s] shot: {SS[sn]}')
                shot_al(k, SS[sn])
            if sn in KEYS:
                P(f'[t+{sn}s] tus: {KEYS[sn]}')
                r = k.cagri('input.keys', {'keys': KEYS[sn], **({'pid': hpid} if hpid else {})}, 25)
                P('  input.keys:', json.dumps(r.get('ret') if isinstance(r, dict) else r)[:120])
                shot_al(k, 'v500_k_' + str(sn))
            out, _ = tur(k, rf'type {PCD}\v500_host.log', 20)
            if out and out != son_log:
                son_log = out
                P(f'[log] son: {(out or "").strip().splitlines()[-1][:160] if out.strip() else ""}')
            time.sleep(15)
        P('TUR BITTI — nihai host log:')
        out, _ = tur(k, rf'type {PCD}\v500_host.log', 25)
        P((out or '')[-1500:])
    finally:
        k.kapat()
    return 0


if __name__ == '__main__':
    sys.exit(ana())
