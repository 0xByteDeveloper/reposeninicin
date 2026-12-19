#!/bin/bash
R=/home/z/my-project/work/w32root
P=/home/z/my-project/work/w32prefix3
export WINEPREFIX=$P WINEARCH=win32 WINELOADERNOEXEC=1 DISPLAY=:99 \
       WINEDLLOVERRIDES="mscoree,mshtml=" WINEDEBUG="${WINEDEBUG:--all}" \
       LIBGL_ALWAYS_SOFTWARE=1 GALLIUM_DRIVER=llvmpipe \
       WINELOADER=/home/z/wq_ld.sh WINESERVER=/home/z/wq_ws.sh
pkill -f 'qemu.*wineserver' 2>/dev/null; sleep 1
(nohup $R/bin/qemu-i386 -L $R $R/usr/lib/wine/wineserver -d > /tmp/ws_run.log 2>&1 &)
sleep 3
cd "$P/dosdevices/c:/mobware"
timeout "${SURE:-150}" $R/bin/qemu-i386 -cpu qemu32,-hypervisor -R 0xC0000000 -L $R \
    $R/usr/lib/wine/wine metin2-mobware-v3-loader.exe "$@" > /tmp/ld_run4.log 2>&1
echo "rc=$?"
