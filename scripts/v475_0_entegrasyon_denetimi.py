#!/usr/bin/env python3
# v475_0_entegrasyon_denetimi.py — Yöntem entegrasyon denetimi (audit)
# Soru: "Tüm V-raporları + yöntemler + toollar projede mi?"
# Yöntem: Yontemler.md'deki her Y<no> referansı için, bilgi deposunun
# (knowledge/ + doc/ + vmp394/ + tests/) o yöntemi içerip içermediğini say.
# Çıktı: JSON + özet tablo (makine-denetlenebilir, kanıt-izli).
import re, os, json, sys, glob
from datetime import datetime

KOK = "/home/z/my-project"
DEPOLAR = {
    "knowledge": os.path.join(KOK, "knowledge"),
    "doc": os.path.join(KOK, "doc"),
    "vmp394": os.path.join(KOK, "vmp394"),
    "tests": os.path.join(KOK, "tests"),
    "guide": KOK,  # DEV_PROJECT_GUIDE.md + CHANGELOG.md
}

def dosya_oku(p):
    try:
        return open(p, encoding="utf-8", errors="replace").read()
    except OSError:
        return ""

# 1) Yontemler.md: Y-numaralarını ve bölüm başlıklarını çıkar
yont = dosya_oku(os.path.join(KOK, "download/Yontemler.md"))
y_refs = sorted(set(int(m) for m in re.findall(r'\bY(\d{1,3})\b', yont)))
# Yöntem tanım satırları (### YÖNTEM ... Y<no> ...) — gerçek yöntem kimlikleri
tanim = {}
for m in re.finditer(r'^###\s+YÖNTEM\s+([A-ZÇĞİÖŞÜ0-9]+)\s+([^\n]*)$', yont, re.M):
    kat, baslik = m.group(1), m.group(2).strip()
    nos = re.findall(r'Y(\d{1,3})', baslik)
    tanim[(kat, baslik)] = nos

# 2) Depo metinlerini topla (dosya bazında)
depolar = {}
for ad, dizin in DEPOLAR.items():
    deseni = {
        "knowledge": "*.yaml", "doc": "*.md", "vmp394": "*.py",
        "tests": "*.py", "guide": "*.md",
    }[ad]
    dosyalar = []
    for kok, _, fs in os.walk(dizin):
        if ".git" in kok or "__pycache__" in kok:
            continue
        for f in fs:
            if ad == "guide" and f not in ("DEV_PROJECT_GUIDE.md", "CHANGELOG.md"):
                continue
            dosyalar.append(os.path.join(kok, f))
    depolar[ad] = {}
    for p in dosyalar:
        depolar[ad][os.path.relpath(p, KOK)] = dosya_oku(p)

# 3) Her Y<no> için hangi depoda geçiyor?
kapsam = {}
for y in y_refs:
    yerler = {}
    for ad, dosyalar in depolar.items():
        vuran = [fp for fp, t in dosyalar.items() if re.search(r'\bY%d\b' % y, t)]
        if vuran:
            yerler[ad] = vuran
    kapsam[y] = yerler

araçta = [y for y in y_refs if "vmp394" in kapsam[y] or "tests" in kapsam[y]]
belgede = [y for y in y_refs if "doc" in kapsam[y] or "knowledge" in kapsam[y]]
rehberde = [y for y in y_refs if "guide" in kapsam[y]]
hiçbiri = [y for y in y_refs if not kapsam[y]]

# 4) V-raporları: download/ + upload/ envanterı ve rehbere işlenme
v_raporlari = sorted(glob.glob(os.path.join(KOK, "download/DURUM_RAPORU_V*.md"))) + \
              sorted(glob.glob(os.path.join(KOK, "upload/DURUM_RAPORU_V*.md")))
guide_txt = dosya_oku(os.path.join(KOK, "DEV_PROJECT_GUIDE.md"))
bl_txt = "".join(t for ad, fs in depolar.items() if ad in ("doc",) for t in fs.values())
kb_txt = "".join(t for ad, fs in depolar.items() if ad in ("knowledge",) for t in fs.values())

v_islenmis, v_islenmemis = [], []
for p in v_raporlari:
    vno = re.search(r'V(\d{3,4})', os.path.basename(p)).group(1)
    # rapor numarası rehberde/BL'de/KB'de geçiyor mu?
    if re.search(r'\bV%s\b' % vno, guide_txt + bl_txt + kb_txt):
        v_islenmis.append("V" + vno)
    else:
        v_islenmemis.append("V" + vno)

# 5) TotalGuided.md FAZ 0-11 kontrolü
tg = dosya_oku(os.path.join(KOK, "download/TotalGuided.md"))
fazlar = sorted(set(re.findall(r'\bFAZ\s+(\d+)\b', tg, re.I)))

# 6) KAPASITE_ENVANTERI bileşenleri
ke = dosya_oku(os.path.join(KOK, "download/KAPASITE_ENVANTERI.md"))

sonuc = {
    "zaman": datetime.now().isoformat(timespec="seconds"),
    "yontem_referanslari": {"aralik": [min(y_refs), max(y_refs)], "adet": len(y_refs)},
    "y_entegrasyon": {
        "aracta_kod_veya_test": {"adet": len(araçta), "liste": araçta},
        "doc_ve_ya_kb": {"adet": len(belgede), "liste": belgede},
        "rehberde": {"adet": len(rehberde), "liste": rehberde},
        "hicbir_yerde": {"adet": len(hiçbiri), "liste": hiçbiri},
    },
    "v_raporlari": {
        "dosya_adedi": len(v_raporlari),
        "rehber_bl_kb_islenmis": {"adet": len(v_islenmis), "liste": v_islenmis},
        "islenmemis": {"adet": len(v_islenmemis), "liste": v_islenmemis},
    },
    "totalguided_fazlar": fazlar,
}
os.makedirs(os.path.join(KOK, "out", "v475"), exist_ok=True)
with open(os.path.join(KOK, "out/v475/entegrasyon_denetimi.json"), "w", encoding="utf-8") as f:
    json.dump(sonuc, f, ensure_ascii=False, indent=1)

print("=== YÖNTEM ENTEGRASYON DENETİMİ (V475-0) ===")
print(f"Y referansları: Y{min(y_refs)}..Y{max(y_refs)} = {len(y_refs)} benzersiz")
print(f"  ARAÇTA (vmp394/ + tests/): {len(araçta)}/{len(y_refs)} = %{100*len(araçta)/len(y_refs):.1f}")
print(f"  DOC/KB:                     {len(belgede)}/{len(y_refs)} = %{100*len(belgede)/len(y_refs):.1f}")
print(f"  REHBERDE:                   {len(rehberde)}/{len(y_refs)} = %{100*len(rehberde)/len(y_refs):.1f}")
print(f"  HİÇBİR YERDE:               {len(hiçbiri)}  → {hiçbiri[:40]}")
print()
print(f"V-raporu dosyası: {len(v_raporlari)} (download+upload)")
print(f"  Rehber/BL/KB'de işlenmiş:   {len(v_islenmis)} → {v_islenmis}")
print(f"  İşlenmemiş:                 {len(v_islenmemis)} → {v_islenmemis}")
print()
print(f"TotalGuided FAZ'lar: {fazlar}")
print("JSON → out/v475/entegrasyon_denetimi.json")
