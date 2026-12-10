#!/usr/bin/env python3
# v475_4_yakinsama_baglama.py — H4: yakınsama analiziyle koçan↔API bağlama
# Yöntem: çoklu-yol arama tüm fork yollarının ziyaret adreslerini toplar;
# VM adresleri tek-APİ (yalnız bir API'nin koçanlarında görünen) ise
# APİ-özgü çözümleyici bloğudur → koçanın ziyaret kümesindeki tek-APİ
# bloklarının çoğunluk oyu = koçanın API'si (referanssız).
# Kabul: IMGUIM'de referans eşlemesine karşı ≥%90.
import sys, os, time
from collections import Counter, defaultdict
sys.path.insert(0, '/home/z/my-project')
from vmp394.pe32 import PE32
from vmp394.asama_lzma import lzma_asamasi
from vmp394 import kb as kb_modul
from vmp394.asama_devirt import (referanssız_envanter, vm_bolumu_bul,
                                 kocan_envanteri)
from vmp394.emulatu import (bellek_gorseli, Emulator, EmulasyonHata,
                            DalBelirsiz)

KOK = '/home/z/my-project'
pak_veri = open(os.path.join(KOK, 'work/vmpliproje/ImguimDemo.vmp.exe'), 'rb').read()
orj_veri = open(os.path.join(KOK, 'work/vmpliproje/ImguimDemo.exe'), 'rb').read()
pak_pe = PE32(pak_veri)
orj_pe = PE32(orj_veri)
kb = kb_modul.kb_yukle()
akislar, _d, _k = lzma_asamasi(pak_pe, kb)

# referans eşlemesi (yalnız KABUL ÖLÇÜMÜ için — yöntem okumaz)
mt_o = orj_pe.metin_bolumu()
text_o = orj_veri[mt_o.ham:mt_o.ham + mt_o.rsz]
mt_p = pak_pe.metin_bolumu()
text_p = akislar[mt_p.va]
kocanlar, _ = kocan_envanteri(text_p, text_o, orj_pe, pak_pe)
ref = {}
for k in kocanlar:
    if k['paketli_ayni'] or not k['vm_girisleri']:
        continue
    for v in k['vm_girisleri']:
        ref[v['e8_rva']] = k['api']

girisler, _ = referanssız_envanter(pak_pe, akislar)
vm = vm_bolumu_bul(pak_pe, akislar)
b, IB = bellek_gorseli(pak_pe, akislar)
kod_alani = (IB + vm.va, IB + vm.va + vm.vsz)
kt = [g for g in girisler if g['kocan_tarzi'] and g['e8_rva'] in ref]
print(f"koçan-tarzı + referanslı: {len(kt)}")


def dallarla_izle(vm_rva, e8_rva, yol_butce=2500, toplam_butce=30000,
                  catal_siniri=300):
    """Çoklu-yol arama — ziyaret edilen tüm adresleri döndürür."""
    if b.gunluk is None:
        b.gunluk = []
    bas = len(b.gunluk)

    def anlik(e):
        return (list(e.r), e.eip, dict(e.fl), list(e.leke), list(e.belirsiz),
                dict(e.fl_belirsiz), list(e.yuk_kaynak), dict(e._ylk),
                e.adim_sayisi, len(b.gunluk), len(e.dallar))

    def geri(d):
        (r, eip, fl, lk, bl, fbl, yk, ylk, ad, gl, dl) = d
        b.gunluk_geri_sar(gl)
        e.r[:] = r
        e.eip = eip
        e.fl = dict(fl)
        e.leke[:] = lk
        e.belirsiz[:] = bl
        e.fl_belirsiz = dict(fbl)
        e.yuk_kaynak[:] = yk
        e._ylk = dict(ylk)
        e.adim_sayisi = ad
        del e.dallar[dl:]

    e = Emulator(b, IB + vm_rva, IB + e8_rva + 5, butce=yol_butce,
                 arguman=0x5A5A5A5A)
    e.kod_alani = kod_alani
    e.catal_modu = True
    for k in (0, 1, 2, 3, 5, 6, 7):
        e.r[k] = 0x5A5A5A5A
        e.belirsiz[k] = 1
    e.belirsiz[4] = 0
    yigin = [anlik(e)]
    ziyaret = set()
    toplam = 0
    while yigin and toplam < toplam_butce:
        durum = yigin.pop()
        geri(durum)
        try:
            while toplam < toplam_butce:
                toplam += 1
                ziyaret.add(e.eip)
                e.adim()
                if e.durum:
                    e.durum = None
                    e.hata = None
                    e.vip_aday = None
                    e.vip_slot = None
                    e.vip_belirsiz = None
                    break
        except DalBelirsiz as d:
            e.eip = d.sonraki
            yigin.append(anlik(e))
            e.eip = d.hedef
            yigin.append(anlik(e))
        except Exception:
            pass
    b.gunluk_geri_sar(bas)
    return ziyaret


t0 = time.time()
ziyaretler = []          # (g, ziyaret_set)
for g in kt:
    ziyaretler.append((g, dallarla_izle(g['vm_rva'], g['e8_rva'])))
print(f"izleme süresi: {time.time()-t0:.1f} sn")

# APİ-özgü blok tablosu (referanssız inşa: hangi adresler hangi
# 'koçan-kümesi'nde görünüyor — APİ adı YOK, yalnız koçan kimlikleri)
adres_kocan = defaultdict(set)
for n, (g, z) in enumerate(ziyaretler):
    for a in z:
        adres_kocan[a].add(n)
# tek-koçanlı bloklar = koçan-özgü; çok-koçanlı = ortak altyapı
tek_kocan_blok = {a: next(iter(ks)) for a, ks in adres_kocan.items()
                  if len(ks) == 1}
cok_kocan = sum(1 for a, ks in adres_kocan.items() if len(ks) > 1)
print(f"\nbüyük VM adresi: {len(adres_kocan)} · koçan-özgü: "
      f"{len(tek_kocan_blok)} · ortak: {cok_kocan}")

# koçan-özgü blokların OYLARINA göre koçan-küme ataması:
# her koçanın ziyaret setindeki koçan-özgü bloklar → sahibi koçanlar
# (adı değil — kimlik) → çoğunluk = küme temsilcisi
kume_oy = {}
for n, (g, z) in enumerate(ziyaretler):
    oylar = Counter()
    for a in z:
        if a in tek_kocan_blok:
            oylar[tek_kocan_blok[a]] += 1
    kume_oy[n] = oylar

# küme temsilcisi → üye koçanlar
temsilci_uye = defaultdict(list)
for n, oylar in kume_oy.items():
    if oylar:
        temsilci_uye[oylar.most_common(1)[0][0]].append(n)
    else:
        temsilci_uye[('bos', n)].append(n)      # oy yok — kendi başına

# KABUL ÖLÇÜMÜ (referansla): her kümenin API saflığı
dogru = 0
toplam = 0
kume_api_saflik = []
for temsilci, uyeler in temsilci_uye.items():
    apiler = [ref[kt[n]['e8_rva']] for n in uyeler]
    if not apiler:
        continue
    sayim = Counter(apiler)
    api, sayi = sayim.most_common(1)[0]
    dogru += sayi
    toplam += len(apiler)
    kume_api_saflik.append((len(uyeler), api, sayi, len(apiler)))

print(f"\n=== KABUL ÖLÇÜMÜ: küme → APİ saflığı (referansla) ===")
print(f"koçan: {toplam} · küme: {len(kume_api_saflik)} · "
      f"çoğunluk eşleşmesi: {dogru}/{toplam} = %{100*dogru/max(1,toplam):.1f}")

# ayrışma: aynı API farklı kümelere dağıldı mı?
api_kume = defaultdict(set)
for n in range(len(kt)):
    oylar = kume_oy[n]
    tem = oylar.most_common(1)[0][0] if oylar else ('bos', n)
    api_kume[ref[kt[n]['e8_rva']]].add(tem)
tek = sum(1 for s in api_kume.values() if len(s) == 1)
print(f"APİ: {len(api_kume)} · tek kümede: {tek}")

print("\n=== EN BÜYÜK 12 KÜME (saflıkla) ===")
for uye, api, sayi, topl in sorted(kume_api_saflik, reverse=True)[:12]:
    print(f"  {uye:>3} üye → {api[:46]:<46} saflık {sayi}/{topl}")

json_cikti = {
    'kabul_eslesme': dogru / max(1, toplam),
    'kocan': toplam, 'kume': len(kume_api_saflik),
    'api_sayisi': len(api_kume), 'tek_kumeli_api': tek,
}
import json
json.dump(json_cikti, open(os.path.join(KOK, 'out/v475/yakinsama_baglama.json'),
                           'w'), ensure_ascii=False, indent=1)
print("\nJSON → out/v475/yakinsama_baglama.json")
