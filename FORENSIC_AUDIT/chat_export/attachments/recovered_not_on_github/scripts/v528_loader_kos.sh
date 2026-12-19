#!/bin/bash
# v528_loader_kos.sh — V525 loader TEZGAH koşumu
# yamalı qemu (zincir + ET_DYN) + kozcpuid TCG plugin + qemu32,-hypervisor
# + XAUTHORITY cookie + tamamlanmış wineboot prefix → hedef: ImGui menüsü ekranda.
set -u
W=/home/z/my-project/work
R=$W/w32root
Q=$W/qemu-10.0.13/build-koz/qemu-i386
P3=$W/w32prefix3

export WINEPREFIX=$P3
export WINEARCH=win32
export DISPLAY=:99
export XAUTHORITY=/tmp/xvfb_auth
export WINELOADERNOEXEC=1
export WINEDLLOVERRIDES="mscoree,mshtml="
export LIBGL_ALWAYS_SOFTWARE=1
export GALLIUM_DRIVER=llvmpipe
export QEMU_CHAIN_GATE=$R/bin/zincir.sh
export QEMU_CHAIN_LOG=$W/kur/zincir_loader.log
export QEMU_ET_DYN_BASE=0x70000000
export KOZ_CPUID_LOG=/tmp/koz_cpuid_v528.log
export WINEDEBUG="${WINEDEBUG:-+loaddll}"

pkill -f 'qemu.*wineserver' 2>/dev/null; sleep 1
rm -f /tmp/koz_cpuid_v528.log $W/kur/ld_v528.log $W/kur/zincir_loader.log
(nohup "$Q" -L "$R" "$R/usr/lib/wine/wineserver" -d > $W/kur/ws_loader.log 2>&1 &)
sleep 3

# ---- önek sakinleştirme: kirli wineserver-ölümü .update-timestamp'i bayatlatır;
# ---- güncelleme loader'la YARIŞMASIN (tur3b'deki trap-fırtınasının kökü)
timeout 300 "$Q" -L "$R" "$R/usr/lib/wine/wine.real" wineboot -u \
    > $W/kur/wineboot_settle.log 2>&1
echo "[$(date '+%H:%M:%S')] settle wineboot rc=$?"

cd "$P3/dosdevices/c:/mobware"
echo "[$(date '+%H:%M:%S')] V525 loader koşusu başlıyor (SURE=${SURE:-360}s)"
timeout "${SURE:-360}" "$Q" -cpu qemu32,-hypervisor -R 0xC0000000 -L "$R" \
    -plugin /home/z/my-project/scripts/kozcpuid_v528.so \
    "$R/usr/lib/wine/wine.real" metin2-mobware-v3-loader.V525.exe "$@" \
    > $W/kur/ld_v528.log 2>&1
echo "[$(date '+%H:%M:%S')] loader rc=$?"
echo "--- kozcpuid ozet ---"
rg "leaf=0x1 |leaf=0x40000000" /tmp/koz_cpuid_v528.log 2>/dev/null | head -6
wc -l < /tmp/koz_cpuid_v528.log 2>/dev/null
echo "--- ld log ozet ---"
rg -i "error|fail|cannot|not found" $W/kur/ld_v528.log 2>/dev/null | head -10
wc -l < $W/kur/ld_v528.log 2>/dev/null
