#!/bin/bash
# run_ld7.sh — YAMALI qemu + ZİNCİR kapısı + CPUID AVCISI ile loader koşusu
R=/home/z/my-project/work/w32root
P=/home/z/my-project/work/w32prefix3
export WINEPREFIX=$P WINEARCH=win32 DISPLAY=:99 \
       WINEDLLOVERRIDES="mscoree,mshtml=" WINEDEBUG=-all \
       LIBGL_ALWAYS_SOFTWARE=1 GALLIUM_DRIVER=llvmpipe \
       QEMU_CHAIN_GATE=$R/bin/zincir.sh \
       QEMU_CHAIN_LOG=/tmp/qemu_zincir.log \
       KOZ_CPUID_LOG=/tmp/koz_cpuid.log
rm -f /tmp/qemu_zincir.log /tmp/koz_cpuid.log /tmp/ld_run7.log
pkill -f 'qemu.*wineserver' 2>/dev/null; sleep 1
(nohup $R/bin/qemu-i386 -L $R $R/usr/lib/wine/wineserver -d > /tmp/ws_run.log 2>&1 &)
sleep 3
cd "$P/dosdevices/c:/mobware"
timeout "${SURE:-240}" /home/z/my-project/work/qemu-10.0.13/build-koz/qemu-i386 \
    -cpu qemu32,-hypervisor -R 0xC0000000 -L $R \
    -plugin /home/z/my-project/scripts/kozcpuid.so \
    $R/usr/lib/wine/wine.real metin2-mobware-v3-loader.exe "$@" > /tmp/ld_run7.log 2>&1
echo "rc=$?"
