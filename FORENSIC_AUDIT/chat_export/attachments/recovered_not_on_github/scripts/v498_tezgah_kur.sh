#!/bin/bash
# v498_tezgah_kur.sh — V498 tezgah yeniden kurulumu (V496 reçetesi, idempotent)
# Yol A koşusu için: düz qemu-i386 (ztsc yamasına Yol A'da gerek yok — VMP stub koşmaz)
# Aşamalar: qemu → i386 deb kapanımı → wq kapısı → w32q_env → ET_EXEC wine → wineboot → staging
set -u
W=/home/z/my-project/work
R=$W/w32root
DEBS=$W/w32debs
PREFIX=$W/w32prefix
MIRROR=http://deb.debian.org/debian
PC_USER_AGENT="Mozilla/5.0 (X11; Linux x86_64)"
export HOME=/home/z

ts() { date '+%H:%M:%S'; }
P() { echo "[$(ts)] $*"; }

# ---------- Aşama 1: qemu-i386 (qemu-user-static deb, root'suz) ----------
if [ ! -x "$R/bin/qemu-i386" ]; then
  P "A1: qemu-user-static indiriliyor..."
  cd "$W"
  apt-get download qemu-user-static >/dev/null 2>&1 || {
    # manuel: Packages listesinden çöz
    P "  apt-get download başarısız — manuel çözüm"
    QURL=$(curl -s "$MIRROR/dists/trixie/main/binary-amd64/Packages.gz" | zcat | \
      awk '/^Package: qemu-user-static$/,/^$/' | rg "^Filename:" | head -1 | cut -d' ' -f2)
    [ -n "${QURL:-}" ] && curl -s -o qemu-user-static.deb "$MIRROR/$QURL"
  }
  QDEB=$(ls -t "$W"/qemu-user-static_*.deb 2>/dev/null | head -1)
  if [ -n "$QDEB" ]; then
    mkdir -p "$R/bin" "$W/qemu_x"
    dpkg-deb -x "$QDEB" "$W/qemu_x"
    cp "$W/qemu_x/usr/bin/qemu-i386-static" "$R/bin/qemu-i386"
    chmod 755 "$R/bin/qemu-i386"
    P "  qemu-i386 hazır: $($R/bin/qemu-i386 --version | head -1)"
  else
    P "  !! qemu deb alınamadı"
  fi
else
  P "A1: qemu-i386 zaten var"
fi

# ---------- Aşama 2: i386 paket kapanımı (wine32 + mesa) ----------
if [ ! -f "$W/deb_listesi.txt" ]; then
  P "A2: paket kapanımı hesaplanıyor (w32kur_a_paketler.py)..."
  python3 /home/z/my-project/scripts/w32kur_a_paketler.py || P "  !! kapanım hatası"
else
  P "A2: deb_listesi.txt hazır ($(wc -l < "$W/deb_listesi.txt") satır)"
fi

# ---------- Aşama 3: deb'leri indir (paralel, devamınabilir) ----------
if [ -f "$W/deb_listesi.txt" ]; then
  mkdir -p "$DEBS"
  P "A3: deb'ler indiriliyor (paralel)..."
  cat "$W/deb_listesi.txt" | while IFS=$'\t' read -r url dst sz; do
    [ -s "$dst" ] || echo "$url $dst"
  done > "$W/eksik.txt"
  EKSIK=$(wc -l < "$W/eksik.txt")
  P "  eksik: $EKSIK deb"
  if [ "$EKSIK" -gt 0 ]; then
    cut -d' ' -f1,2 "$W/eksik.txt" | xargs -P 8 -n 2 sh -c '
      curl -s -L --retry 3 -o "$1" "$0" && echo "OK  $0" || echo "ERR $0"
    ' >> "$W/indirme.log" 2>&1 &
    INDIR_PID=$!
    # ilerlemeyi periyodik raporla
    while kill -0 $INDIR_PID 2>/dev/null; do sleep 20; done
    wait $INDIR_PID 2>/dev/null
  fi
  HATA=$(rg -c "^ERR" "$W/indirme.log" 2>/dev/null || echo 0)
  P "  indirme bitti — hata: $HATA"
fi

# ---------- Aşama 4: deb'leri w32root'a aç ----------
if [ ! -d "$R/usr/lib/wine" ]; then
  P "A4: deb'ler w32root'a açılıyor..."
  mkdir -p "$R"
  ls "$DEBS"/*.deb | while read -r d; do
    dpkg-deb -x "$d" "$R" 2>/dev/null
  done
  P "  açma bitti: $(ls "$DEBS" | wc -l) deb → $R ($(du -sh "$R" | cut -f1))"
else
  P "A4: w32root/usr/lib/wine mevcut — atlama"
fi

# ---------- Aşama 5: wq kapısı (gcc, 64-bit ELF — wq32.S AMD64 koddur) ----------
if [ ! -f /home/z/wq ] || [ ! -s /home/z/wq ]; then
  P "A5: wq kapısı derleniyor (gcc -nostdlib, x86-64)..."
  gcc -nostdlib -static -fno-pie -no-pie \
      /home/z/my-project/scripts/wq32.S -o "$W/wq_gate" 2>/dev/null
  if [ -s "$W/wq_gate" ]; then
    cp "$W/wq_gate" /home/z/wq && chmod 755 /home/z/wq
    cp "$W/wq_gate" "$R/wq_gate"
    P "  kapı hazır (ELF32 static)"
  else
    P "  !! kapı derlenemedi"
  fi
else
  P "A5: /home/z/wq mevcut"
fi

# ---------- Aşama 6: w32q_env.sh (PT_INTERP + wineserver + Xvfb) ----------
P "A6: w32q_env.sh çalıştırılıyor..."
bash /home/z/my-project/scripts/w32q_env.sh 2>&1 | sed 's/^/  /'

# ---------- Aşama 7: wine ET_EXEC @ 0x1F000000 ----------
if [ ! -f "$R/usr/lib/wine/wine.exec" ]; then
  P "A7: wine ET_EXEC dönüşümü (0x1F000000)..."
  python3 /home/z/my-project/scripts/elf_exec_yap.py "$R/usr/lib/wine/wine" 0x1F000000 2>&1 | sed 's/^/  /'
else
  P "A7: wine.exec mevcut"
fi

# ---------- Aşama 8: wineboot (önek kurulumu) ----------
if [ ! -f "$PREFIX/system.reg" ]; then
  P "A8: wineboot (önek + kayıt defteri)..."
  mkdir -p "$PREFIX"
  export WINEPREFIX=$PREFIX
  export WINEDLLOVERRIDES="mscoree,mshtml="
  export WINEDEBUG=-all
  export LIBGL_ALWAYS_SOFTWARE=1
  export GALLIUM_DRIVER=llvmpipe
  export DISPLAY=:99
  cd "$PREFIX"
  timeout 900 "$R/bin/qemu-i386" -L "$R" "$R/usr/lib/wine/wine.exec" wineboot -i \
    > "$W/wineboot_v498.log" 2>&1
  RC=$?
  P "  wineboot rc=$RC — kayıt: $(wc -l < "$PREFIX/system.reg" 2>/dev/null || echo 0) satır system.reg"
else
  P "A8: önek mevcut ($(wc -l < "$PREFIX/system.reg") satır)"
fi

# ---------- Aşama 9: smoke test + staging ----------
P "A9: wine sürüm smoke test..."
timeout 120 "$R/bin/qemu-i386" -L "$R" "$R/usr/lib/wine/wine.exec" --version 2>&1 | head -2 | sed 's/^/  /'

mkdir -p "$PREFIX/drive_c/mob"
if [ -f "$W/mob497/mob497_sabit.zip" ]; then
  P "A9b: orijinal çift drive_c/mob'a açılıyor..."
  python3 - "$W/mob497/mob497_sabit.zip" "$PREFIX/drive_c/mob" <<'PY'
import zipfile, sys, os
z = zipfile.ZipFile(sys.argv[1])
z.extractall(os.path.dirname(sys.argv[1]))
for n in z.namelist():
    if n.endswith(('.exe', '.dll')):
        print('  ', os.path.basename(n))
PY
fi
P "TEZGAH KURULUMU BİTTİ — durum:"
ls "$PREFIX/drive_c/mob" 2>/dev/null | sed 's/^/  mob\/ /'
P "bitiş $(ts)"
