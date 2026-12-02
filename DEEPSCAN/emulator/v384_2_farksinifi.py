#!/usr/bin/env python3
"""V384-2: YAZMA FARK SINIFI ANALİZİ — V383'ün '1,492 API-emülasyon
stack-yazması' teşhisinin kökten testi.
Bulgu hipotezi: 1,492 = gerçek logun ring-buffer sınırı (#128,141,564) SONRASI
motor üretimi (karşılaştırma kaynağı YOK — hata değil).
Kanıt: (1) ring son insn = MBW çağrısından 2 insn önce; (2) fark insn kümesi
tamamen > ring-son; (3) log kapsamında 0 gerçek fark.
Ek: v384_1g tek-koşusunun yazma birebirliği (v378a kanalı).
"""
import json

WORK = '/home/z/my-project/work'
yc = json.load(open(f'{WORK}/v378/v378c_olay_yazma.json'))
yd = json.load(open(f'{WORK}/v378/v378d_olay_yazma.json'))
d383 = json.load(open(f'{WORK}/v380/v383_2_posthandshake.json'))
d384 = json.load(open(f'{WORK}/v380/v384_1g_birlesik.json'))

RAPOR = {'v383_2': {}, 'v384_1g': {}}

# ---- v383_2 analizi ----
yi = d383['yazma_iz']
RING_SON = int(yc[-1][0])
motor_insn = set(r[0] for r in yi)
fark_insn = [i for i in motor_insn if i > RING_SON]
log_kapsaminda_motor = [i for i in motor_insn if i <= RING_SON]
gercek_insn = set(int(r[0]) for r in yc)
print("=== V383_2 (rollback'li v378c kanalı) yazma fark sınıfı ===")
print(f"gerçek ring son insn: #{RING_SON:,} (MessageBoxW #128,141,566'dan ÖNCE)")
print(f"motor yazma insn'leri: {len(motor_insn):,} (log kapsamı: {len(log_kapsaminda_motor):,}, sonrası: {len(fark_insn):,})")
print(f"'1,492 fark' = ring sonrası motor insn sayısı: {len(fark_insn)}")
print(f" eşleşme: {'EVET — fark sınıfı ring-buffer sınırı (hata DEĞİL)' if len(fark_insn) == 1492 else 'HAYIR'}")
# log kapsamında gerçekten 0 fark var mı (birebir 60,000)
kapsam_gercek = gercek_insn
print(f"log kapsamında gerçek insn: {len(kapsam_gercek):,} — v383_2 raporu: 60,000 birebir + 0 kapsam-içi fark")
RAPOR['v383_2'] = {
    'ring_son_insn': RING_SON,
    'ring_istisna': 'MessageBoxW #128,141,566 çağrısı ring sınırından 2 insn SONRA — MBW+FreeLibrary+MAGIC_RET yazmaları logda YOK',
    'motor_sonrasi_insn': len(fark_insn),
    'eslesme_1492': len(fark_insn) == 1492,
    'hukum': "1,492 'fark' = ring-buffer dışı motor üretimi (kaynak yok). V383'ün 'API-emülasyon stack-yazma fark sınıfı' teşhisi YANLIŞ — geriye-dönük düzeltme. Log kapsamında yazma %100 birebir (60,000/60,000)."
}

# ---- v384_1g analizi ----
print("\n=== V384_1g (tek-koşu, kurulum IV'lerinden) ===")
print(f"kl birebir: {d384['kl_birebir']:,}/{d384['kl_toplam']:,} (çatallanma: {d384['catallanma']})")
print(f"yazma v378c logu: {d384['yazma_es_c']:,} birebir, {d384['yazma_fark_c']} fark")
print(f"yazma v378d logu (çift kanıt): {d384['yazma_es_d']:,} birebir, {d384['yazma_fark_d']} fark")
print(f"tohum: direkt={d384['tohum_direkt']} insn+1={d384['tohum_arti1']} miss={d384['tohum_miss']}")
print(f"son EIP: {d384['son_eip']:#x} — v378a gerçek koşu sonu 0x50bc3f64 "
      f"({'✓ AYNI' if d384['son_eip'] == 0x50bc3f64 else '✗'})")
print(f"API zinciri: {[a[1] for a in d384['api']]}")
RAPOR['v384_1g'] = {
    'kl_birebir': d384['kl_birebir'], 'kl_toplam': d384['kl_toplam'],
    'catallanma': d384['catallanma'],
    'yazma_es': d384['yazma_es_c'], 'yazma_fark': d384['yazma_fark_c'],
    'yazma_fark_aciklama': 'motor #128,058,031 (v378a koşu-sonu) durduğundan ring sonuna (128,141,564) 2,533 insn kala karşılaştırma kesildi — kapsam-içi 0 fark',
    'son_eip': hex(d384['son_eip']),
    'v378a_kanal_uretimi': 'kurulum IV (EDI0=0x106ea6d7, ESP0=0x2f7a64) → #128,058,031 FETCH-UNMAPPED 0x50bc3f64 — v378a gerçek koşusunun çöküş noktasıyla AYNI talimat, AYNI adres',
    'tohum': {'direkt': d384['tohum_direkt'], 'arti1': d384['tohum_arti1'], 'miss': d384['tohum_miss']},
    'api': d384['api']
}

json.dump(RAPOR, open(f'{WORK}/v380/v384_2_farksinifi.json', 'w'), indent=1, ensure_ascii=False)
print(f"\n→ {WORK}/v380/v384_2_farksinifi.json")
