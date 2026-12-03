#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V391-0h: NİHAİ SINIFLANDIRMA — 00-önek yapı testi + 521 kaydın kararı.
Kanıt zinciri:
  E1 gürültü kalibrasyonu (20 SEED): kısa isabet sayısı 167 = 1.9σ (anlamsız)
  E2 mekânsal dağılım: kısa isabetler gürültü profiliyle aynı
  E3 yapı: gerçek isimler ham 00 baytıyla öncelenir (önceki dizinin sonu /
     tablo ayracı) — kısa isabetlerde bu yapı yok
  E4 runtime: 12 kanalın KDF-okumasında 167 kısa kaydın HİÇBİRİ okunmamış
  E5 VM döngüsü (V376): 21 talimatlık KDF tek katman — çıktı doğrudan isim
Sonuç: kısa kayıtlar = tarama gürültüsü (yanlış-pozitif). Sleep×2 gerçek
(mini-IAT listesinde). Çıktı: güncellenmiş çözülmüş tablo + rapor.
"""
import json
from collections import Counter
import pefile

MOB = '/home/z/my-project/work/binaries/metin2-mobware-v3.dll'
BASE = 0x10000000
env = json.load(open('/home/z/my-project/download/mob_isim_envanteri.json'))
env.sort(key=lambda e: int(e[0], 16))

pe = pefile.PE(MOB)
data = open(MOB, 'rb').read()
for s in pe.sections:
    if s.Name.decode(errors='replace').rstrip('\x00') == '.retard1':
        rva, roff, rsz = s.VirtualAddress, s.PointerToRawData, s.SizeOfRawData


def va2off(va):
    return roff + (va - BASE - rva)


# E3: 00-önek istatistiği
uzun_00 = uzun_n = kisa_00 = kisa_n = 0
for va_hex, sec, nm, uz in env:
    va = int(va_hex, 16)
    o = va2off(va)
    on_00 = o > 0 and data[o - 1] == 0
    if len(nm) > 5:
        uzun_n += 1
        uzun_00 += on_00
    else:
        kisa_n += 1
        kisa_00 += on_00
print(f"[E3] 00-önek: UZUN {uzun_00}/{uzun_n} ({uzun_00/uzun_n:.0%}) · "
      f"KISA {kisa_00}/{kisa_n} ({kisa_00/kisa_n:.0%})")

# Sleep özel: yapısı ve tekrarı
sleep = [(va_hex, nm) for va_hex, sec, nm, uz in env if nm == 'Sleep']
for va_hex, nm in sleep:
    va = int(va_hex, 16)
    o = va2off(va)
    print(f"  Sleep @ {va_hex}: önce={data[o-4:o].hex(' ')} · 00-önek={'EVET' if data[o-1]==0 else 'HAYIR'}")

# E5: mini-IAT (V390) doğrulanan isimler
mini_iat = {'D3D11CreateDeviceAndSwapChain','PathStripPathA','GlobalFree','GetWindowLongA',
            'GetDeviceCaps','Shell_NotifyIconA','D3DX11CreateShaderResourceViewFromFileA',
            'ImmAssociateContextEx','D3DCompile','DwmExtendFrameIntoClientArea','WTSSendMessageW',
            'VirtualQuery','GetProcessWindowStation','LocalAlloc','LocalFree','GetModuleFileNameW',
            'GetProcessAffinityMask','SetProcessAffinityMask','SetThreadAffinityMask','Sleep',
            'ExitProcess','FreeLibrary','LoadLibraryA','GetModuleHandleA','GetProcAddress',
            'GetUserObjectInformationW'}
env_isim = set(e[2] for e in env)
print(f"[E5] mini-IAT 26 isimden envanterde: {len(mini_iat & env_isim)}/26")

# nihai sınıf
sinif = []
for va_hex, sec, nm, uz in env:
    if len(nm) > 5:
        s = 'GERÇEK'
    elif nm in mini_iat:
        s = 'GERÇEK (mini-IAT doğrulalı)'
    else:
        s = 'GÜRÜLTÜ (tarama yanlış-pozitifi)'
    sinif.append((va_hex, nm, uz, s))

dag = Counter(s for _, _, _, s in sinif)
print("\n=== NİHAİ SINIF ===")
for k, v in dag.most_common():
    print(f"  {k}: {v}")

# ---- deliverable: güncellenmiş çözülmüş tablo ----
# (orijinal dosya başlığı korunur, sınıf sütunu eklenir)
yaml = """# MOB — VMP isim-KDF ile statik çözülen şifreli isim tablosu (V376 + V391 sınıflaması)
# KDF: dec[i] = ((rol32(SEED, i mod 32) & 0xFF) + i) ^ enc[i]
# SEED = 0x37A93A62  (toplam 521 kayıt)
#
# V391 SINIFLAMASI (kullanıcı sorusu: 'bazıları sanki şifreli mi?'):
#   HİÇBİRİ ikinci-katman şifreli DEĞİL — kısa (4-5 karakter) anlamsız
#   görünen kayıtlar brute-force taramanın istatistiksel gürültüsüdür.
#   Kanıt zinciri (v391_0* betikleri):
#   E1 20-SEED gürültü kalibrasyonu: kısa isabet 167 = 130.3±19.3'ün 1.9σ'sı
#      (kontrol SEED'lerden biri 174 üretti — fazlalık anlamsız)
#   E2 mekânsal dağılım gürültü profiliyle aynı (isabetlerin %58'i gerçek
#      isimlerden >16KB uzakta; kontrol taramalarıyla aynı profil)
#   E3 yapısal ayırıcı: gerçek isim blob'larının %86'sı ham 00 ayraç baytıyla
#      öncelenir; gürültü kayıtlarında yok
#   E4 12 emülatör kanalının KDF-okuma dökümünde 165 gürültü kaydının HİÇBİRİ
#      hiç okunmadı (gerçek blob'lar çözülürken okunur)
#   E5 VM'in 21-talimat KDF döngüsü TEK katman (V376'dan beri tam anlaşılmış):
#      çıktı doğrudan isim olarak kullanılır — ikinci katman yok
#   GERÇEK kısa isim: Sleep ×2 (0x105cd000 mini-IAT listesinde, V390)
#
# sütunlar: RVA-adresi · çözülmüş-metin · (uzunluk) · [sınıf]
"""
satirlar = []
for va_hex, nm, uz, s in sinif:
    etiket = '' if s == 'GERÇEK' else ('  << ' + s)
    satirlar.append(f"{va_hex}  {nm}{etiket}")
with open('/home/z/my-project/download/mob_sifreli_isim_tablosu_cozuldu.txt', 'w') as f:
    f.write(yaml + '\n'.join(satirlar) + '\n')
print(f"\n→ download/mob_sifreli_isim_tablosu_cozuldu.txt güncellendi ({len(satirlar)} kayıt)")

json.dump({'v391_karar': {
    'toplam': len(sinif),
    'gercek_uzun': dag.get('GERÇEK', 0),
    'gercek_kisa': dag.get('GERÇEK (mini-IAT doğrulalı)', 0),
    'gurultu': dag.get('GÜRÜLTÜ (tarama yanlış-pozitifi)', 0),
    'kanitlar': ['E1 gürültü kalibrasyonu 1.9σ (20 SEED)',
                 'E2 mekânsal dağılım gürültü profili',
                 'E3 00-önek yapısı: uzun %' + f'{uzun_00/uzun_n:.0%}' + ' vs kısa %' + f'{kisa_00/kisa_n:.0%}',
                 'E4 runtime KDF-okuma: 0/165 gürültü kaydı okunmadı',
                 'E5 KDF döngüsü tek katman (V376)'],
    'hukum': 'H2 doğru: kısa kayıtlar tarama gürültüsü; ikinci şifre katmanı YOK'}},
    open('/home/z/my-project/work/v380/v391_kisa_isim_karar.json', 'w'), ensure_ascii=False, indent=1)
print("→ work/v380/v391_kisa_isim_karar.json")
