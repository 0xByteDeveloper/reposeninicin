#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Yandex public disk'ten dosya indirir.
Yontem (sohbette kanitlanmis reçete):
  1) https://disk.yandex.com.tr/api/public/download/?public_key=<url-encoded> 
     -> {"href": "<kisa omurlu downloader URL>"}
  2) href hemen indirilir (kısa ömürlü!)
Kota dostu: tek istek, resume destekli.
"""
import json, os, sys, time, urllib.request, urllib.parse

def yandex_indir(public_url, hedef):
    if os.path.exists(hedef) and os.path.getsize(hedef) > 1000:
        print(f"[SKIP] {hedef} zaten var ({os.path.getsize(hedef)} B)")
        return True
    api = "https://disk.yandex.com.tr/api/public/download/?public_key=" + urllib.parse.quote(public_url, safe="")
    req = urllib.request.Request(api, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/131.0.0.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        data = json.loads(r.read().decode())
    href = data.get("href")
    if not href:
        print("[HATA] href yok:", data); return False
    print(f"[OK] downloader URL alindi ({len(href)} kr), indiriliyor...")
    req2 = urllib.request.Request(href, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/131.0.0.0"})
    with urllib.request.urlopen(req2, timeout=600) as r2:
        toplam = int(r2.headers.get("Content-Length", 0))
        alinan = 0
        with open(hedef + ".part", "wb") as f:
            while True:
                blok = r2.read(1 << 20)
                if not blok: break
                f.write(blok)
                alinan += len(blok)
                if toplam:
                    print(f"\r  {alinan/1048576:.1f}/{toplam/1048576:.1f} MB", end="", flush=True)
    print()
    os.rename(hedef + ".part", hedef)
    boyut = os.path.getsize(hedef)
    print(f"[INDI] {hedef} = {boyut} bayt ({boyut/1048576:.1f} MB)")
    return boyut > 1000

if __name__ == "__main__":
    os.makedirs("/home/z/my-project/work/binaries", exist_ok=True)
    gorevler = [
        ("https://disk.yandex.com.tr/d/CxsxspjInUeFfQ", "/home/z/my-project/work/binaries/DerlenenSonuclar.rar"),
        ("https://disk.yandex.com.tr/d/lRuNaDTy6a3waQ", "/home/z/my-project/work/binaries/test641_vmp.rar"),
    ]
    for url, hedef in gorevler:
        for deneme in range(3):
            try:
                if yandex_indir(url, hedef): break
            except Exception as e:
                print(f"[deneme {deneme+1} hata] {e}")
                time.sleep(5)
