#!/bin/bash
# run_ld6.sh — tezgah tanı koşusu: tam izlemeli direkt in-process loader koşusu
R=/home/z/my-project/work/w32root
P=/home/z/my-project/work/w32prefix3
export WINEPREFIX=$P WINEARCH=win32 WINELOADERNOEXEC=1 \
       WINEDLLOVERRIDES="mscoree,mshtml=" WINEDEBUG=-all
pkill -f 'qemu.*wineserver' 2>/dev/null; sleep 1
(nohup $R/bin/qemu-i386 -L $R $R/usr/lib/wine/wineserver -d > /tmp/ws_run.log 2>&1 &)
sleep 3
cd "$P/dosdevices/c:/mobware"
TRC=${TRC:-/tmp/ld6_trace.log}
rm -f "$TRC"
timeout "${SURE:-180}" $R/bin/qemu-i386 -cpu qemu32,-hypervisor -R 0xC0000000 -L $R \
    -d in_asm,int -D "$TRC" \
    $R/usr/lib/wine/wine.real metin2-mobware-v3-loader.exe "$@" > /tmp/ld_run6.log 2>&1
echo "rc=$?"
echo "--- trace boyut:"; ls -la "$TRC" 2>/dev/null
echo "--- qemu log:"; tail -20 /tmp/ld_run6.log
