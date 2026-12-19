#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""W32ROOT kurulum AŞAMASI — Debian trixie i386 paket çözümleyici + indirici.
Hedef: wine32 + mesa llvmpipe i386 bağımlılık kapanımı -> w32root ağacı.
"""
import gzip, io, os, sys, urllib.request, subprocess, hashlib

KOK = '/home/z/my-project/work/w32root'
DEB_DIR = '/home/z/my-project/work/w32debs'
PKGS = '/home/z/my-project/work/Packages_i386.gz'
MIRROR = 'http://deb.debian.org/debian'
BASES = {'wine32', 'libgl1-mesa-dri'}   # i386'da arch'siz isimler
EXCLUDE_NAMES = {'debconf', 'debconf-2.0', 'dpkg', 'install-info', 'libc-bin'}
# yalnızca amd64 konakta zaten olan / şart olmayan halkaları atla
SKIP_PKGS = {'ucf', 'debconf', 'xdg-user-dirs', 'fonts-dejavu-core'}

def index_cek():
    if not os.path.exists(PKGS):
        url = MIRROR + '/dists/trixie/main/binary-i386/Packages.gz'
        print('Indir:', url)
        urllib.request.urlretrieve(url, PKGS)
    print('Packages boyut:', os.path.getsize(PKGS))

def parse():
    pkgs = {}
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

def dep_split(dep):
    # "libc6 (>= 2.38)" -> 'libc6'; alternatilerde ilk uygun paket adını al
    alts = [d.strip() for d in dep.split(',')]
    son = []
    for a in alts:
        if not a: continue
        best = a.split('|')[0].strip()
        name = best.split(' ')[0].split('(')[0].strip()
        if name: son.append(name)
    return son

def closure(pkgs, bases):
    need, seen = [], set()
    kuyruk = list(bases)
    while kuyruk:
        name = kuyruk.pop()
        if name in seen or name in SKIP_PKGS or name in EXCLUDE_NAMES: continue
        seen.add(name)
        p = pkgs.get(name)
        if not p:
            print('  YOK (atla):', name); continue
        need.append(p)
        for field in ('Depends',):
            for d in dep_split(p.get(field, '')):
                if d not in seen:
                    kuyruk.append(d)
    return need

def indir(need):
    os.makedirs(DEB_DIR, exist_ok=True)
    tot = 0
    plan = []
    for p in need:
        fn = p['Filename']
        dst = os.path.join(DEB_DIR, os.path.basename(fn))
        plan.append((MIRROR + '/' + fn, dst, int(p.get('Size', '0'))))
        tot += int(p.get('Size', '0'))
    print(f'{len(plan)} deb, toplam {tot/1e6:.1f} MB')
    # zaten inmiş olanları atla
    with open('/home/z/my-project/work/deb_listesi.txt', 'w') as f:
        for url, dst, sz in plan:
            f.write(f'{url}\t{dst}\t{sz}\n')
    return plan

if __name__ == '__main__':
    index_cek()
    pkgs = parse()
    print('paket sayısı:', len(pkgs))
    need = closure(pkgs, BASES)
    print('kapanım:', len(need), 'paket')
    for p in need[:10]:
        print('  -', p['Package'], p.get('Version', ''))
    plan = indir(need)
    print('LISTE HAZIR: work/deb_listesi.txt — kalan adım paralel indirme')
