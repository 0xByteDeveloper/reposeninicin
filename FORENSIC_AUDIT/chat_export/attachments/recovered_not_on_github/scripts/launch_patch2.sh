#!/bin/bash
# launch_patch2.sh — loader + -d cpu → IDT keşif → env yaması (otomatik)
set -u
cd /home/z/my-project
source scripts/w32q_env.sh >/dev/null 2>&1
R=/home/z/my-project/work/w32root
export WINEPREFIX WINEDLLOVERRIDES="mscoree,mshtml=" LIBGL_ALWAYS_SOFTWARE=1 \
       GALLIUM_DRIVER=llvmpipe DISPLAY=:99 WINEDEBUG="+module"
CPULOG=/tmp/ld_cpu_$$.log
LOG=/tmp/ldrun_p$$.log
cd $WINEPREFIX/drive_c/mobware
setsid bash -c "timeout 1700 $R/bin/qemu-i386-ztsc -cpu qemu32,-hypervisor -R 0xC0000000 -d cpu -D $CPULOG -L $R $R/usr/lib/wine/wine.exec metin2-mobware-v3-loader.exe" > "$LOG" 2>&1 < /dev/null &
echo "başladı log=$LOG cpulog=$CPULOG"
# qemu PID bekle
LP=""
for i in $(seq 1 60); do
  LP=$(pgrep -f "qemu-i386-ztsc -cpu qemu32" | head -1)
  [ -n "$LP" ] && break
  sleep 0.25
done
echo "qemu pid: $LP"
# IDT değerini cpu logundan bekle
for i in $(seq 1 80); do
  IDTV=$(grep -m1 -oE "IDT= *([0-9a-f]+)" "$CPULOG" 2>/dev/null | grep -oE "[0-9a-f]{7,8}" | head -1)
  [ -n "$IDTV" ] && break
  sleep 0.5
done
GDTV=$(grep -m1 -oE "GDT= *([0-9a-f]+)" "$CPULOG" 2>/dev/null | grep -oE "[0-9a-f]{7,8}" | head -1)
echo "IDT=0x$IDTV GDT=0x$GDTV"
if [ -n "$IDTV" ]; then
  python3 /home/z/my-project/scripts/env_idt_hizli.py "$LP" "0x$IDTV" 0x8003F400
fi
echo "TAMAM — log: $LOG"
