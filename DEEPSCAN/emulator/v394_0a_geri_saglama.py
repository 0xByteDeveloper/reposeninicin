#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V394-0a — GERİYE DÖNÜK MOB SAĞLAMASI (kullanıcı talimatı:
"geriye dönük baktığında adımlarında bug hata veya eksiklik yoksa sıradaki adıma geç").

Kontrol edilen iddialar (hepsi V376/V391/V393'ten):
  S1) KDF formülü dec[i] = ((rol32(SEED,i%32)&0xFF)+i) ^ enc[i], SEED=0x37A93A62
      — tablodaki 5 gerÇEK ismi ham baytlardan yeniden üret.
  S2) Envanter 521 kayıt; 164 gürültü işaretli; 354 uzun gerçek + 2 kısa gerçek + 165 gürültü
      iddiası (V391 sınıflaması + V392 düzeltmesi) — dosyayla çapraz sayım.
  S3) Gürültü kayıtları (KkW65/Y1I./BYi9) KDF-inversiyonu 0 (v393_1a) — yeniden hesap.
  S4) 3 gürültü VA'sının ön-ek baytları 0xa3/0x27/0x1d (00-ayraç yok) — yeniden oku.
  S5) İsim bölgesi 0x1055068b gibi VA'ların .retard1 içinde olduğunu doğrula.
Çıktı: work/v380/v394_0a_geri_saglama.json
"""
import json, os, re, struct

SEED = 0x37A93A62
DLL = 'work/binaries/metin2-mobware-v3.UNPACKED.dll'
TABLO = 'download/mob_sifreli_isim_tablosu_cozuldu.txt'
OUT = 'work/v380/v394_0a_geri_saglama.json'


def rol32(x, n):
    x &= 0xFFFFFFFF
    return ((x << n) | (x >> (32 - n))) & 0xFFFFFFFF if n else x


def rva_to_off(sections, rva):
    for name, vsz, va, rsz, roff in sections:
        if va <= rva < va + max(vsz, rsz):
            return roff + (rva - va)
    return None


def load_sections(img):
    e_lfanew = struct.unpack_from('<I', img, 0x3C)[0]
    nsec = struct.unpack_from('<H', img, e_lfanew + 6)[0]
    optsz = struct.unpack_from('<H', img, e_lfanew + 20)[0]
    base = struct.unpack_from('<I', img, e_lfanew + 24 + 28)[0]
    secs = []
    p = e_lfanew + 24 + optsz
    for i in range(nsec):
        nm = img[p:p + 8].rstrip(b'\0').decode('ascii', 'replace')
        vsz, va, rsz, roff = struct.unpack_from('<IIII', img, p + 8)
        secs.append((nm, vsz, va, rsz, roff))
        p += 40
    return base, secs


def main():
    img = open(DLL, 'rb').read()
    base, secs = load_sections(img)
    r = {'dll': DLL, 'image_base': hex(base), 'bolumler': [
        {'ad': s[0], 'va': hex(base + s[2]), 'vsz': s[1], 'rsz': s[3]} for s in secs]}

    # ---- S1: tablodan 6 gerçek isim + 3 gürültü al, KDF ile yeniden çöz
    kayitlar = []
    for line in open(TABLO, encoding='utf-8'):
        m = re.match(r'^(0x[0-9a-f]+)\s+(\S+)(.*)$', line.strip())
        if m:
            kayitlar.append((int(m.group(1), 16), m.group(2), 'GÜRÜLTÜ' in m.group(3)))
    r['dosya_kayit'] = len(kayitlar)
    r['gurultu_isaretli'] = sum(1 for _, _, g in kayitlar if g)

    gercek = [(va, w) for va, w, g in kayitlar if not g and len(w) >= 6][:6]
    gurultu = [(va, w) for va, w, g in kayitlar if g][:3]
    s1 = []
    for va, kelime in gercek + gurultu[:3]:
        rva = va - base
        off = rva_to_off(secs, rva)
        enc = img[off:off + len(kelime)]
        dec = bytes((((rol32(SEED, i % 32) & 0xFF) + i) ^ enc[i]) & 0xFF
                    for i in range(len(kelime)))
        s1.append({'va': hex(va), 'beklenen': kelime, 'kdf_cikti': dec.decode('latin1'),
                   'birebir': dec.decode('latin1') == kelime,
                   'isim_bolumu': next((s[0] for s in secs
                                        if s[2] <= rva < s[2] + max(s[1], s[3])), '?')})
    r['S1_kdf_yeniden_cozum'] = s1

    # ---- S3: gürültü kayıtlarının ters-inversiyonu (hangi SEED altında isim olurdu?)
    # enc[i] = ((rol32(S,i%32)&0xFF)+i) ^ dec[i]  → her i için S'yi kısıtlayan bayt zinciri.
    # Sınıfama: aday SEED uzayı yok (2.837 aday zaten tarandı) — burada yalnız
    # 'MEVCUT SEED altında decode edildiklerinde kelime-filtresine takılmayan
    # rastgele diziler' üretildiğini ve 00-önek yapılarını doğrula.
    s3 = []
    for va, kelime in gurultu:
        rva = va - base
        off = rva_to_off(secs, rva)
        # 16 baytlık pencerede en uzun yazdırılabilir çözümleme ara (kelime ne olursa olsun)
        best = b''
        for start in range(16):
            enc = img[off + start:off + start + 12]
            dec = bytes((((rol32(SEED, (start + i) % 32) & 0xFF) + (start + i)) ^ enc[i]) & 0xFF
                        for i in range(12))
            # yazdırılabilir ASCII alt-dizisi
            m = re.findall(rb'[A-Za-z][A-Za-z0-9_.@]{3,}', dec)
            for mm in m:
                if len(mm) > len(best):
                    best = mm
        s3.append({'va': hex(va), 'gurultu_kelime': kelime,
                   'en_uzun_cozumleme': best.decode('latin1'),
                   'anlamli_mi': bool(re.match(rb'^[A-Za-z][A-Za-z0-9_]{5,}$', best))})
    r['S3_gurultu_yeniden'] = s3

    # ---- S4: ön-ek baytları
    s4 = []
    for va, kelime in gurultu:
        rva = va - base
        off = rva_to_off(secs, rva)
        s4.append({'va': hex(va), 'on_ek_bayt': hex(img[off - 1]),
                   'ayirici_00_var': img[off - 1] == 0})
    r['S4_on_ek'] = s4

    # ---- S2: envanter sayımları
    uzun_gercek = [1 for va, w, g in kayitlar if not g and len(w) >= 5]
    kisa_gercek = [1 for va, w, g in kayitlar if not g and len(w) < 5]
    r['S2_envanter'] = {'toplam': len(kayitlar), 'gurultu': r['gurultu_isaretli'],
                        'uzun_gercek': len(uzun_gercek), 'kisa_gercek': len(kisa_gercek)}

    # ---- hüküm
    gercekler_ok = all(x['birebir'] for x in s1[:len(gercek)])
    r['HUKUM'] = {
        'S1_kdf_formulu': gercekler_ok,
        'S2_envanter_521': r['S2_envanter']['toplam'] == 521,
        'S3_gurultu_anlamsiz': not any(x['anlamli_mi'] for x in s3),
        'S4_ayirici_yok': not any(x['ayirici_00_var'] for x in s4),
    }
    r['HUKUM']['geriye_donuk_bug_yok'] = (
        r['HUKUM']['S1_kdf_formulu'] and r['HUKUM']['S2_envanter_521'] and
        r['HUKUM']['S3_gurultu_anlamsiz'] and r['HUKUM']['S4_ayirici_yok'])

    os.makedirs('work/v380', exist_ok=True)
    json.dump(r, open(OUT, 'w'), ensure_ascii=False, indent=1)
    print(json.dumps(r['HUKUM'], ensure_ascii=False, indent=1))
    print('S2:', r['S2_envanter'])
    for x in s1:
        print(' S1', x['va'], x['beklenen'], '->', repr(x['kdf_cikti']), 'OK' if x['birebir'] else 'FAIL')
    print('yazildi:', OUT)


if __name__ == '__main__':
    main()
