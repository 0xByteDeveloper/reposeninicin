#!/usr/bin/env python3
"""hostx_kur — konak (amd64) X aracı tedariki: xdotool + X kütüphaneleri (root'suz).
Amaç: Xvfb :99'a XTEST tuş enjeksiyonu (ENTER=diyalog kapat, INSERT=menü toggle)."""
import gzip, os, subprocess, urllib.request
import concurrent.futures

W = '/home/z/my-project/work'
PKGS = f'{W}/Packages_amd64.gz'
DEB_DIR = f'{W}/hostxdebs'
ROOT = f'{W}/hostx'
MIRROR = 'http://deb.debian.org/debian'
BASES = {'xdotool'}
SKIP = {'libc6', 'libgcc-s1', 'gcc-14-base', 'libgcc-14'}  # konakta zaten var

def parse():
    pkgs = {}
    if not os.path.exists(PKGS):
        urllib.request.urlretrieve(MIRROR + '/dists/trixie/main/binary-amd64/Packages.gz', PKGS)
    with gzip.open(PKGS, 'rt', encoding='utf-8', errors='replace') as f:
        cur = {}
        for line in f:
            line = line.rstrip('\n')
            if not line:
                if cur.get('Package'):
                    pkgs[cur['Package']] = cur
                cur = {}
                continue
            if ':' in line:
                k, v = line.split(':', 1)
                cur[k.strip()] = v.strip()
        if cur.get('Package'):
            pkgs[cur['Package']] = cur
    return pkgs

def dep_names(dep):
    out = []
    for alt in dep.split(','):
        alt = alt.strip()
        if not alt:
            continue
        best = alt.split('|')[0].strip()
        out.append(best.split(' ')[0].split('(')[0].strip())
    return out

pkgs = parse()
need, seen, kuyruk = [], set(), list(BASES)
while kuyruk:
    n = kuyruk.pop()
    if n in seen or n in SKIP:
        continue
    seen.add(n)
    p = pkgs.get(n)
    if not p:
        continue
    need.append(p)
    for d in dep_names(p.get('Depends', '')):
        if d not in seen:
            kuyruk.append(d)

os.makedirs(DEB_DIR, exist_ok=True)
urls = []
for p in need:
    fn = p['Filename']
    dst = os.path.join(DEB_DIR, os.path.basename(fn))
    if not os.path.exists(dst):
        urls.append((MIRROR + '/' + fn, dst))
print(f'{len(need)} paket, {len(urls)} indirilecek')

def dl(u):
    urllib.request.urlretrieve(u[0], u[1])
    return u[1]

with concurrent.futures.ThreadPoolExecutor(8) as ex:
    list(ex.map(dl, urls))

os.makedirs(ROOT, exist_ok=True)
for p in need:
    dst = os.path.join(DEB_DIR, os.path.basename(p['Filename']))
    subprocess.run(['dpkg-deb', '-x', dst, ROOT], check=False)

ok = os.path.exists(f'{ROOT}/usr/bin/xdotool')
print('HOSTX HAZIR:', ROOT, '| xdotool:', ok)
