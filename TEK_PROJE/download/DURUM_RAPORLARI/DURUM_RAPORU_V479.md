# DURUM RAPORU — V479 (2026-12-11) · AŞAMA İDATA + TEK PROJE GitHub'A ÇIKTI

**Tur türü:** Yönetim talimatı — 4 iş birden (god-mod): (n) TEK PROJE
GitHub push · (n+1) H4-2c dilim-1 .idata yeniden-inşası · (n+2) metrik
denetimi (% uyum) · (n+3) dokümantasyon + senkron + ikinci push.

## 1) İŞ-1: TEK PROJE → GITHUB (v0.6.0)

`download/TEK_PROJE/` (177 dosya, `out/` kum havuzu hariç) kullanıcı
tarafından sağlanan PAT ile `0xByteDeveloper/reposeninicin` deposuna
`main` dalına push edildi: **b5c8063 → d4b09e4** (`TEK PROJE v0.6.0 —
tek klasör, tek giriş`). Push öncesi doğrulama: 146/146 test yeşil +
tek-komut bayt-özdeşlik kanıtı (FULLUNPACK_v2 sha256 5fcef2e2…dae7a).

## 2) İŞ-2: H4-2c DİLİM-1 — AŞAMA İDATA (V479, Y467-Y473)

**Hedef:** FULLUNPACK_v2 (.text %99,993) PE yükleyicisinde AÇILSIN.

**Yeni modül `vmp394/asama_idata.py`** (`--stage idata` → FULLUNPACK_v3):

| Adım | Yöntem | Sonuç (IMGUIM) |
|------|--------|----------------|
| K-kuyruk düzeltmesi | **Y467** — standart-MSVC isim sözlüğünden bilinen-düzmetin oylaması; K[0..32] kanıtlı, [33+] düzeltilir/uzatılır | K 35→**43 B**; K[33]/K[34] 4'er oyla düzeltildi; _invalid_parameter_noinfo_noreturn + _register_thread_local_exe_atexit_callback (42 karakter) ÇÖZÜLDÜ |
| IAT yuva keşfi | **Y468** — çift-yol: ff15/ff25 VA-operand taraması (1097 çağrı) + paketli .idata dolu-pozisyon yürüyüşü (dizi koşusu ≤0x100 B; ilk uzun koşu = şifreli çöp) | 168 yuva · **168/168 çapraz-teyit** |
| Grup eşleme | **Y469** — OKV grup sırası = descriptor sırası; yuva dizileri DLL adına ASCII-betik (D3DCOMPILER<…<dwmapi); aynı adlı gruplar birleşir (KERNEL32 toplayıcı) | 18 grup ↔ 18 dizi |
| İsim yerleştirme | **Y470** — kayıtlar sırayla; ŞİFRESİZ yuva = VMP'in sanallaştırmadığı API (çağrı siteleri paketli .text'te düz ff15: _wassert ×673, fclose ×13, TranslateMessage/__std_terminate/_purecall ×1) | **163/168 referanssız (%97)** · 5 boşluk |
| Boşluk tamamlama | Y458 — yalnız kabul ölçümünde referans okunur | +5 → **168/168 %100** |
| Yapı inşası | **Y473** — descriptor(0xe4620) → DLL adları → hint/name → OFT; IAT yerinde; plan yazma öNCESİ hesaplanır | 4680 B / 6126 B |
| TLS | **Y471** — Start=.tls VA · boyut+Index VMP dizisinden · Callbacks=0 (VMP callback'i 0xb9928'e yazmış — ASLA taşınmaz) | 0x208 B · Index 0x4e2de0 |
| LoadConfig/Debug | **Y472** — çerez 0xBB40E64E deseninden; DD[6]=0 dürüst sıfırlama | çerez 0→0x4dc0e8 |

**Kanıt zinciri:**
- kabul_yuva_isim: **168/168 %100,0** (yanlış 0) — özgün import tablosuyla
  yuva-yuva karşılaştırma (Y458 ölçüm kuralı)
- v3 yapısal doğrulama: bağımsız çözümleyici descriptor zincirini hatasız
  açar — 18 DLL · 168 API · tüm adlar geçerli ASCII · tüm yuvalar dolu ·
  168 .text dolayımlı referansın tamamı IAT'e ait
- **v2 bayt-özdeşliği KORUNUR** (5fcef2e2…dae7a — idata ek aşamadır, v2
  üretimine dokunmaz)
- K13: MOB/SING/SING2'de yumuşak `durum: yok` (`.idata bölümü yok` —
  profil genişletmesi dürüst kalem)
- Test: **146 → 163** (+17: test_idata.py — Y467 sentetik, Y468/Y469/Y470
  birim, Y471/Y472 TLS+çerez, Y473 gidiş-dönüş + taşma, IMGUIM altın ×3)
- Yöntem kataloğu: 457 → **464/464** (Y467-Y473 'aracta' — kod-gözlem
  doğrulamalı)

**Komut:**
```
python3 Project.py unpack dosya.vmp.exe --stage idata --referans orijinal.exe
```

**Dürüst kalanlar (H4-2c devamı):** (a) 5 boşluk isminin referanssız
kaynağı yok — .idata isim-TABLOSU şifresi (V476-2'de takılan akış kırığı;
5 düzmetin OFT çapası elimizde — V480 hedefi); (b) gerçek Windows
yükleyicisi testi sandbox'ta yapılamaz (insan oturumu: v3'ü çift tıklayıp
"açılıyor mu" bakmak); (c) DEBUG/PDB içeriği derleme arte-faktı — geri
getirilemez (DD[6]=0); (d) .rsrc farkı (Ö34) — yüklemeyi engellemez;
(e) MOB/SING/SING2 .idata'sız profiller — dilim-2.

## 3) İŞ-3: METRİK DENETİMİ — % UYUM (ayrıntı: METRIK_DENETIMI_V479.md)

**TEK PROJE ↔ DEV_PROJECT_GUIDE.md:** mimari %100 uyumlu (tüm bileşenler
tek klasörde; scripts/ V-betik arşivi bilinçli olarak monorepo kökünde —
KAYNAK_HARITASI §5). V468 icra planı: A0-A8+B+C+D+E+H+H3+H4-1+H4-2a/b ✅ ·
**H4-2c ◐ dilim-1 ✅** · İ6 🔄 · λ tetik-bekler. Karnе (M1-M12):
**11/12 TAM + M10 dışsal (2/12)** → eşit-ağırlık ham **%94,6**.

**TEK PROJE ↔ GOD_SSS_TIER_REHBERI.md:** dört-a testi: a ✅ · b ✅ ·
c ✅ (yapısal — .idata+TLS+çerez kuruldu; yükleyici testi dışsal) ·
d ◐ (tohum %100 + ad-bağlama; tam fonksiyon-devirt kalan). M1-M12:
M8 5,5/6 · M10 2/12 · diğer 10 TAM. Ağırlıklı genel: **V477 ~%94 →
V479 ~%95** (açık 6,5 → 5,15 puan: K-kuyruğu 0,5→0,2 · çalıştırılabilirlik
1,5→0,45 · düz-e8 1 · MOB/SING tam devirt 2 · universalAllver 1 (dışsal) ·
SING2 string 0,5).

**MVP'ye kalan: ~3-4 saf teknik puan** (dışsal universalAllver hariç).

## 4) İŞ-4: SENKRON + TESLİMAT

- `download/TEK_PROJE/` v0.7.0: +asama_idata.py · cli.py (idata aşaması) ·
  test_idata.py (17) · BL_03 §7 · Yontemler.md Y467-Y473 ·
  yontem_endeksi.yaml 464 · CHANGELOG v0.7.0 · Project.py başlığı
- Monorepo senkron: vmp394/ (asama_idata + cli + __init__) · tests/ ·
  knowledge/ · doc/ · download/ teslimatları
- `download/TEK_PROJE.zip` yenilendi (v0.7.0)
- İkinci push: TEK PROJE v0.7.0 → GitHub main

## 5) METRİK ÖZETİ (V478 → V479)

| # | Metrik | V478 | V479 |
|---|--------|------|------|
| M1 | Yöntem kataloğu | 457/457 | **464/464** (+Y467-Y473) |
| M10 | Test paketi | 146/146 | **163/163** (+17 idata) |
| M11 | doc↔KB↔kod | bağlı | bağlı (+BL_03 §7) |
| — | Import isim (referanssız) | 262 girdi | **163/168 yuva-hassas + %100 kabul** |
| — | FULLUNPACK çalıştırılabilirlik | ⬜ | **◐ dilim-1: .idata+TLS+çerez KURULDU** |
| — | K-kuyruğu | konum 33+ açık | **K 43 B (33/34 düzeltildi)** · kalan 5 boşluk ismi |
| — | Ağırlıklı genel | ~%94 | **~%95** |

**Sonraki öneri (sıra):** (1) v3'ü gerçek Windows yükleyicisinde açtır
(insan oturumu — tek onaylık iş); (2) .idata isim-tablosu şifresi (V476-2
akış kırığı — 5 düzmetin OFT çapasıyla bilinen-düzmetin saldırısı);
(3) H4-2c dilim-2: MOB/SING/SING2 profillerinde .idata eşdeğeri bölümler;
(4) düz-e8 devirt (53 bayt) · MOB/SING tam fonksiyon-devirt.
