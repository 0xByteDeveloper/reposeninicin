#!/bin/bash
# launch_patch_loader.sh — loader'ı başlat + qemu PID'ini yakala + env IDT yaması uygula
set -u
cd /home/z/my-project
source scripts/w32q_env.sh >/dev/null 2>&1
R=/home/z/my-project/work/w32root
export WINEPREFIX WINEDLLOVERRIDES="mscoree,mshtml=" LIBGL_ALWAYS_SOFTWARE=1 \
       GALLIUM_DRIVER=llvmpipe DISPLAY=:99 WINEDEBUG="+module"
LOG=/tmp/ldrun_p$$.log
cd $WINEPREFIX/drive_c/mobware
setsid bash -c "timeout 1700 $R/bin/qemu-i386-ztsc -cpu qemu32,-hypervisor -R 0xC0000000 -L $R $R/usr/lib/wine/wine.exec metin2-mobware-v3-loader.exe" > "$LOG" 2>&1 < /dev/null &
echo "başlatıldı, log: $LOG"
# qemu PID'ini bekle (2-10 sn)
LP=""
for i in $(seq 1 40); do
  LP=$(pgrep -f "qemu-i386-ztsc -cpu qemu32" | head -1)
  [ -n "$LP" ] && break
  sleep 0.25
done
echo "qemu pid: $LP"
[ -z "$LP" ] && exit 1
sleep 1
python3 /home/z/my-project/scripts/env_idt_hizli.py "$LP" 0x40802000 0x8003F400
echo "yama akışı tamam — log: $LOG"
