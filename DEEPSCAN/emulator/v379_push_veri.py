#!/usr/bin/env python3
"""V379 kritik bulgular veri dosyası — push için."""
import json, subprocess, os

BULGULAR = {
    "surum": "V379",
    "tarih": "2026-12-02",
    "ana_basarilar": {
        "statik_devirt_kaniti": {
            "slot_fazi": "361/361 adım birebir (260 dword + 100 bayt + 1 reset)",
            "bytecode_fazi": "214/214 adım birebir (değer-enjekte)",
            "final_k": "0xf3faa6e0 (zehir) saf statik hesap — imaj baytlarından",
            "ebp_zinciri": "359/359 tutarlı (226 delta + 133 sabit)",
            "site_yapisi": "130 site → 50 semantik şekil (mutasyon kopyaları)",
        },
        "delta_modeli_duzeltmesi": {
            "eski_Y93": "delta = rol/add/ror(D) — anahtarsız, EBP dairesel türetilmiş",
            "dogru_model": "delta = pipeline_site(D ^ k) — anahtar-girişli",
            "kanal_1": "doğal delta 0x00614e3a = EBP ilerlemesi (0x105af12a→0x10bc3f64)",
            "kanal_2": "flip XOR-farkı 0x40000000 = gözlenen EBX etkisi",
            "kanal_3": "flip hedef 0x50bc3f64 = v378a FETCH-UNMAPPED birebir",
        },
        "hash2_statikligi": {
            "girdi": "1653 okuma — iki koşuda adres+değer birebir, 1653/1653 statik imaj",
            "v377_arte faktı": "0x1060b356 sitesi çoklu hash örneği paylaşıyor (mkey11: 0x106c1d3c, mkey12: 0x1078488a bölgesi — hash2 değil)",
            "reset_bagisikligi": "walk reset (mov ebx,esi) k@verdict'i tüm yukarı-akış pertürbasyonlarından bağımsızlaştırır",
        },
        "sing_catlak_kaniti": {
            "yontem": "32.136 bit-flip + 1.024.335 tam-değer tam-zincir simülasyonu",
            "sonuc": "sentinel 0x6a8864dd HİÇBİR tek-bayt değişiminde doğmuyor",
            "hüküm": "çatlak ≥2 bayt (çoklu-bayt — derleyici/yapı farkı)",
        },
        "iat_rebuild": {
            "uretim": "mob_iat_rebuild.json + .def — 21 modül, 458+33 isim, .idata RVA 0xC03000/9900 bayt",
            "pe_kanıtı": "import dizini RVA=0 SIZE=0 (VMP tam sanallaştırma)",
            "ntdll_yürüyüşü": "#151k BULUNAMADI araması — hedef sahte listede yok, tolerance (tembel model)",
        },
        "el_sıkışma_sözleşmesi": {
            "koşu": "v379a (MINIHOST ret-sondası)",
            "yazmaçlar": "EAX=0, EBX=0x8ab6b572 (k^delta), ECX=0xf36f0eea, EDX=0x28381adf (hash2 sonucu!), ESI=0x10615b63, yığın tepesi=0",
            "protokol": "PARAMETRELİ ama DÖNÜŞSÜZ — ret → null-yürüyüş (6048 sıfır talimat) → 0x3000 çöküş",
            "sonrası": "0 çözümleme — kalan ~516 isim yalnız host ihracat-çağrılarıyla tetiklenir",
        },
    },
    "re_yuzdesi": {"anlayış": "~%96", "yeniden_inşa": "~%82-84"},
    "yontemler": "Y97-Y104 (Yontemler.md, toplam 77)",
    "kosular": ["v379a: MINIHOST+REGPATCH #128,102,513 null-yürüyüş çöküşü"],
    "dosyalar": ["DURUM_RAPORU_V379.md", "Yontemler.md (Y97+)", "mob_iat_rebuild.json",
                 "mob_iat_rebuild.def", "v379_mutasyon_tablosu.json",
                 "v379_walk_modeller_tam.json", "v379_slot_adimlar.json",
                 "v379_bytecode_adimlar.json", "v379_sing_sentinel.json"],
}

with open('/home/z/my-project/download/v379_kritik_bulgular.json', 'w') as f:
    json.dump(BULGULAR, f, indent=1, ensure_ascii=False)
print("v379_kritik_bulgular.json yazıldı")
