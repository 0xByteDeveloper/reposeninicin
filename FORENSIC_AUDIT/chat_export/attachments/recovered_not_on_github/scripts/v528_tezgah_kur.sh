#!/bin/bash
# v528_tezgah_kur.sh — tezgahın w32root + köprü katmanının yeniden kurulması (idempotent)
# Debian trixie i386 kapanımı w32root üzerinde:
#   PT_INTERP=/home/z/wq hilesi (qemu -L R: R/home/z/wq = i386 ld-linux)
#   wine.real + wineserver32 yamalı; zincir.sh = QEMU_CHAIN_GATE kapısı
#   Xvfb :99 (1280x800x24) + llvmpipe GL ortamı
# wineboot/prefix adımı AYRI (qemu derlemesi gerekir) — bu script ortamı hazırlar.
set -u
W=/home/z/my-project/work
R=$W/w32root
QEMU=$W/qemu-10.0.13/build-koz/qemu-i386
PREFIX3=$W/w32prefix3
DISPLAY_NO=99

ts() { date '+%H:%M:%S'; }
P() { echo "[$(ts)] $*"; }

# ---- A1: w32root kontrolü ----
if [ ! -f "$R/usr/lib/wine/wine" ]; then
  P "A1: !! w32root/usr/lib/wine/wine yok — deb açma bitmedi mi?"
  exit 1
fi
P "A1: w32root OK ($(ls "$R/usr/lib/wine" | wc -l) wine dosyası)"

# ---- A2: wine.real (PT_INTERP=/home/z/wq yamalı kopya) ----
python3 - <<'EOP'
import struct, os, shutil
R = '/home/z/my-project/work/w32root'
def yamala(path, newinterp=b'/home/z/wq', inplace=False):
    if not os.path.exists(path):
        print(f"  !! YOK: {path}"); return
    if not inplace:
        dst = path + '.real' if path.endswith('wine') else None
    with open(path,'rb') as f: d = bytearray(f.read())
    if d[:4] != b'\x7fELF': print(f"  !! ELF değil: {path}"); return
    phoff = struct.unpack_from('<I', d, 28)[0]
    phentsize = struct.unpack_from('<H', d, 42)[0]
    phnum = struct.unpack_from('<H', d, 44)[0]
    for i in range(phnum):
        o = phoff + phentsize*i
        p_type = struct.unpack_from('<I', d, o)[0]
        if p_type == 3:  # PT_INTERP
            off = struct.unpack_from('<I', d, o+4)[0]
            sz  = struct.unpack_from('<I', d, o+16)[0]
            old = bytes(d[off:off+sz]).split(b'\x00')[0]
            assert len(newinterp) < sz, "interp yolu sığmıyor"
            d[off:off+sz] = newinterp + b'\x00' * (sz - len(newinterp))
            print(f"  PT_INTERP {old.decode()} -> {newinterp.decode()} ({os.path.basename(path)})")
    out = path
    if not inplace:
        out = path + '.real'
    with open(out,'wb') as f: f.write(bytes(d))
    if not inplace:
        os.chmod(out, 0o755)

# wine → wine.real (yamalı kopya; orijinal deb formunda kalır)
yamala(f'{R}/usr/lib/wine/wine')
# wineserver32 → in-place yama (wineserver symlink'leri buna bağlanır)
yamala(f'{R}/usr/lib/wine/wineserver32', inplace=True)
EOP

# ---- A3: R/home/z/wq = i386 ld-linux kopyası ----
mkdir -p "$R/home/z"
cp -f "$R/usr/lib/i386-linux-gnu/ld-linux.so.2" "$R/home/z/wq"
P "A3: R/home/z/wq (i386 ld-linux kopyası) OK"

# ---- A4: zincir.sh (QEMU_CHAIN_GATE kapısı) ----
mkdir -p "$R/bin"
cat > "$R/bin/zincir.sh" <<'EOS'
#!/bin/bash
# QEMU_CHAIN_GATE — qemu execve-zincir yaması buraya düşer.
# $@ = (hedef-ELF32 yolu, orijinal-argv[1..])  → yamalı qemu altında başlat
R=/home/z/my-project/work/w32root
Q=/home/z/my-project/work/qemu-10.0.13/build-koz/qemu-i386
exec "$Q" -L "$R" "$@"
EOS
chmod 755 "$R/bin/zincir.sh"
P "A4: zincir.sh kapısı OK"

# ---- A5: wineserver symlink'leri ----
rm -f "$R/usr/lib/wine/wineserver"
ln -sf wineserver32 "$R/usr/lib/wine/wineserver"
[ -e "$R/usr/lib/i386-linux-gnu/wineserver" ] || ln -sf ../wine/wineserver32 "$R/usr/lib/i386-linux-gnu/wineserver"
[ -e "$R/usr/bin/wineserver" ] || ln -sf ../lib/wine/wineserver32 "$R/usr/bin/wineserver"
P "A5: wineserver symlink'leri OK"

# ---- A6: /home/z/w32q.sh (yardımcı köprü — konak çağrılara yedek) ----
cat > /home/z/w32q.sh <<'EOS'
#!/bin/bash
R=/home/z/my-project/work/w32root
BIN="$1"; shift
exec "$R/bin/qemu-i386" -L "$R" "$BIN" "$@" 2>/dev/null || \
exec /home/z/my-project/work/qemu-10.0.13/build-koz/qemu-i386 -L "$R" "$BIN" "$@"
EOS
chmod 755 /home/z/w32q.sh
P "A6: /home/z/w32q.sh OK"

# ---- A7: Xvfb :99 ----
xkontrol() { [ -e /tmp/.X11-unix/X$DISPLAY_NO ] && pgrep -f "Xvfb :$DISPLAY_NO" >/dev/null 2>&1; }
if ! xkontrol; then
  rm -rf /tmp/.X11-unix/X$DISPLAY_NO /tmp/X$DISPLAY_NO-lock 2>/dev/null
  setsid Xvfb :$DISPLAY_NO -screen 0 1280x800x24 >/tmp/xvfb.log 2>&1 < /dev/null &
  echo $! > /tmp/xvfb.pid
  sleep 1.5
fi
xkontrol && P "A7: Xvfb :$DISPLAY_NO AYAKTA" || P "A7: !! Xvfb SORUNLU"

# ---- A8: wine.exec (ET_EXEC@0x1F000000, opsiyonel yedek) ----
if [ ! -f "$R/usr/lib/wine/wine.exec" ]; then
  P "A8: wine.exec ET_EXEC dönüşümü..."
  python3 /home/z/my-project/scripts/elf_exec_yap.py "$R/usr/lib/wine/wine" 0x1F000000 2>&1 | tail -2 | sed 's/^/  /'
else
  P "A8: wine.exec mevcut"
fi

# ---- A9: GL yığını kontrolü ----
P "A9: GL kontrolü:"
ls "$R/usr/lib/i386-linux-gnu/dri" 2>/dev/null | head -3 | sed 's/^/  dri: /'
ls "$R/usr/lib/i386-linux-gnu/" | rg "^libGL" | head -3 | sed 's/^/  /' || true

# ---- A10: qemu derlemesi kontrolü ----
if [ -x "$QEMU" ]; then
  P "A10: yamalı qemu OK: $($QEMU --version 2>/dev/null | head -1)"
else
  P "A10: !! yamalı qemu henüz derlenmemiş (make sürüyor olmalı)"
fi

# ---- A11: kozcpuid.so (yamalı kaynaktan derle — .so zaten varsa dokunma) ----
if [ ! -f /home/z/my-project/scripts/kozcpuid_v528.so ]; then
  P "A11: kozcpuid_v528.so derleniyor..."
  gcc -shared -fPIC -O2 \
      -I"$W/qemu-10.0.13/include" \
      /home/z/my-project/scripts/kozcpuid.c \
      -o /home/z/my-project/scripts/kozcpuid_v528.so \
      $(pkg-config --cflags --libs glib-2.0) 2>&1 | tail -2 | sed 's/^/  /' || true
  [ -f /home/z/my-project/scripts/kozcpuid_v528.so ] && P "  kozcpuid_v528.so OK" || P "  !! derlenemedi (eski kozcpuid.so kullanılır)"
else
  P "A11: kozcpuid_v528.so mevcut"
fi

mkdir -p "$PREFIX3"
P "TEZGAH ORTAMI HAZIR — wineboot adımı: v528_wineboot.sh"
