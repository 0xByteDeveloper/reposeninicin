#!/bin/bash
# v528_wineboot.sh — w32prefix3'ü TEMİZ kur: yamalı qemu + execve-zinciri ile TAM wineboot.
# Amaç: wineboot/PnP boot'un TAMAMLANMASI → görüntü sürücüsü kaydı (Video\...GraphicsDriver)
# plugplay.exe tarafından kendisinin yazması → CreateWindow çalışsın.
set -u
W=/home/z/my-project/work
R=$W/w32root
Q=$W/qemu-10.0.13/build-koz/qemu-i386
P3=$W/w32prefix3

export WINEPREFIX=$P3
export WINEARCH=win32
export DISPLAY=:99
export WINELOADERNOEXEC=1   # preloader exec dansını atla → execve wine ELF32'ye düşer → ZİNCİR
export WINEDLLOVERRIDES="mscoree,mshtml="
export LIBGL_ALWAYS_SOFTWARE=1
export GALLIUM_DRIVER=llvmpipe
export QEMU_CHAIN_GATE=$R/bin/zincir.sh
export QEMU_CHAIN_LOG=$W/kur/zincir_boot.log
export QEMU_ET_DYN_BASE=0x70000000
unset WINEDEBUG

pkill -f 'qemu.*wineserver' 2>/dev/null; sleep 1

rm -rf "$P3"
mkdir -p "$P3"
cd "$P3"

# zlib1.dll (native, 32-bit) — Debian wine user32.dll'inin bağımlılığı; system32'ye
mkdir -p "$P3/drive_c/windows/system32"
python3 - <<'EOP'
import zipfile
z = zipfile.ZipFile('/home/z/my-project/work/kur/zlib-bin.zip')
data = z.read('bin/zlib1.dll')
open('/home/z/my-project/work/w32prefix3/drive_c/windows/system32/zlib1.dll', 'wb').write(data)
print(f'zlib1.dll: {len(data):,} bayt → system32')
EOP

rm -f $W/kur/zincir_boot.log $W/kur/ws_v528.log $W/kur/wineboot_v528.log
(nohup "$Q" -L "$R" "$R/usr/lib/wine/wineserver" -d > $W/kur/ws_v528.log 2>&1 &)
sleep 3
echo "[$(date '+%H:%M:%S')] wineserver ayakta — wineboot -i başlıyor (timeout 1800)"
timeout 1800 "$Q" -L "$R" "$R/usr/lib/wine/wine.real" wineboot -i \
    > $W/kur/wineboot_v528.log 2>&1
RC=$?
echo "[$(date '+%H:%M:%S')] wineboot rc=$RC"
echo "--- zincir özeti ---"
wc -l < $W/kur/zincir_boot.log 2>/dev/null
rg "^ZINCIR:" $W/kur/zincir_boot.log 2>/dev/null | head -20
echo "--- system.reg ---"
wc -l < "$P3/system.reg" 2>/dev/null || echo "system.reg YOK"
echo "--- display kaydı kontrol ---"
rg -c "VideoCard|GraphicsDriver|Display" "$P3/system.reg" 2>/dev/null || echo "display anahtarı YOK"
