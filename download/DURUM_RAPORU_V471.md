# DURUM RAPORU — V471 (2026-12-10) — SÜRÜM MATRİSİ: vmp394 v0.4.0 (Aşama D)

## Turun Hedefi (rehber §6, Aşama D)
"Sürüm matrisi: 3.5.1-3.9.4 arası imza dayanıklılığı (universalAllver 12 örnek)"
— girdi değişikliği: universalAllver uploads'ta bulunamadı; kullanıcı yerine
**vmpliproje.rar** teslim etti ("full herşey açık"): ImguimDemo.vmp.exe (18,9 MB
paketli) + ImguimDemo.exe (935 KB ÖZGÜN) — proje tarihinde İLK KEZ paketli+özgün
çifti eldesiyle aile-dışı bir dosyanın TAM doğrulaması mümkün oldu.

## Sonuç Tek Cümlede
**Araç hiç görmediği bir aile-dışı dosyayı uçtan-uca çözdü: tespit 3/5 (doğru
davranış) · 7 akış decode · profil sınıflaması IMGUIM · OEP EXE-yolu
DOĞRULANDI (CRT 32/32) — ve çift-doğrulama sanallaştırma ayak izini İLK KEZ
ÖLÇTÜ (.text %99,5 özdeş, 153 import-koçanı) · matris 4 örnek 0 uyumsuz ·
72/72 test.**

## 1) KEŞİF TURLARI (scripts/v471_0a/0b/0c_kesif.py)

**V471-0a — yapı:** 10 bölüm (özgün 8'in 6'sı rsz=0 akış + .Okv 10,4 MB VM
bölümü O DA sikıştırılmış + .]9M EP bölümü ham 0x1205E00 + .rsrc korunmuş
0x200) · props TEK @0xbd6cae · tablo @0x26bb5c, **8 girdi** (props+7 akış),
Src=RVA — aile formatı birebir, girdi sayısı değişken (Ö27-Ö30).
Sürüm dizeleri YOK ('3.6/3.7/3.8' = şifreli bölge rastgele baytları — Ö32).

**V471-0b — akış↔özgün karşılaştırma (genelleme kanıtı):**

| Akış | Uzunluk | Özgünle eşitlik |
|---|---|---|
| .text | 752.128 | %99,5 — ham fark 2.284 B / 162 işlev bölgesi (3.667 B) |
| .rdata | 143.360 | 809 B fark / 8 bölge |
| .data | 1.536 | **BAYT-ÖZDEŞ** |
| .idata | 8.192 | %62,8 fark / 146 bölge — import dizini yok-edilmiş |
| .tls | 1.024 | **BAYT-ÖZDEŞ** |
| .00cfg | 512 | **BAYT-ÖZDEŞ** |
| .Okv | 10.378.752 | saf VM verisi (özgün karşılıksız) |

**V471-0c — sınıflama:** 153/162 bölge saf **import-koçanı** (4× ff25 + 149×
ff15 → push-reg/call-rel32, hedefler .Okv VM) — koruma sınıfı PAKETLEYİCİ +
IMPORT-KORUMA (kod sanallaştırması değil!). EP thunk 0x1a9b çözülmüş .text'te
duruR ama rel32 VM'ye yöneldi (0x27efd7); **CRT başlangıcı 0xb1dcd bayt-özdeş
sağlam** (Ö39). .x' = kalıcı IAT (256 dword, 19'u VM'ye) — SING .UzA1 ile aynı
yapısal rol (Ö33).

## 2) BULUNAN VE KAPATILAN ARAÇ BOŞLUĞU — EXE-OEP YOLU (Ö31)

İlk koşuşta OEP aşaması BOŞ çıktı: aile imzası (DllMain prologu)
DLL_PROCESS_ATTACH sınamasıdır — EXE'de YOKTUR. Kapatılan boşluk:
- **imza:** `e8 ?? ?? ?? ?? e9 ?? ?? ?? ?? cc cc` (CRT kuyruk-zincir girişi)
  → IMGUIM'de 3 aday (gerçek 0xb1dcd listede) · MOB/SING'de 0 (FP yok);
- **sha-anahtarlı bilinen-dosya:** oep 0x1a9b · crt 0xb1dcd · 32/32 birebir
  DOĞRULANDI; thunk raporu dürüst (hedef_crt=yanlış, VM'ye dönük);
- **protokol:** EP yazımı özgün başlık değeriyle, doğrulanmış adayla (B6 korunur).

## 3) AŞAMA D TESLİMATLARI

| Parça | Dosya | Kabul |
|---|---|---|
| Sürüm matrisi aşaması | vmp394/asama_surum.py (11 alan parmak izi + sınıflama + değişmezler) | `--stage surum` + `matris` komutu rc=0 |
| Matris KB | knowledge/imzalar_v2.yaml (3 profil + 4 örnek + motor değişmezleri + universalAllver 12 bekleyen slot) | kb_dogrula + test_surum 5 yapı testi |
| Çift-doğrulama | knowledge/altin.yaml (IMGUIM çifti + bölüm-düzeyi kabul kuralı) | sha256 çapraz-test |
| EXE-OEP | vmp394/asama_oep.py + oep.yaml | CRT 32/32 · 3 aday · 0 FP |
| Testler | tests/test_surum.py (17) | 17/17 · toplam **72/72** |

**Matris sonucu:** MOB ✓ · SING ✓ · IMGUIM ✓ (3 farklı profil kesin ayrışıyor;
IMGUIM_orijinal TEMIZ) — 0 uyumsuz. **Motor değişmezleri** üç gerçek örnekte
özdeş: props tekil · tablo Src=RVA · LZMA1 parametreleri · malzemeleştirme
kuralı → 3.5.1-türevi hat; sürüm ekseni universalAllver gelince kapanır.

## 4) İ6 — KAMPANYA RESTART (yönetim kararı, bu tur)

Yönetim devri gereği restart kararı araç ekibinde: **restart EDİLDİ**
(scripts/v460_b_kampanya_restart.sh; s0 ckpt 426/1303 birimden sürüyor, s1
sıfırdan; λ=0,50; hit protokolü yarı-oto K10). Not: süreçler oturum-dönüşümünde
durur → her tur restart ilerletir (ckpt kalıcı). Son kontrol noktası V464-1:
kapsam %16,7 · hit 0.

## 5) REHBER İLERLEMESİ (soru: "rehber % kaç?")

| Ölçüt | Durum |
|---|---|
| Yol haritası (§6, 15 satır) | **%87** — A0-A8 + B + C + D + E bitti (13/15); İ6 akışta, λ tetik-bekler (ikisi de dışsal koşullu) |
| Çekirdek araç işi (13 aşama) | **%100** — planlanan tüm aşamalar araçta/kaynaklı; L4 tam devirt = Aşama H (yeni tur hattı, BL_07/08 planlı) |
| Katman matrisi (§12) | L0 ✅ · L0.5 profil ✅ (YENİ) · L1 ✅ · L2 ✅ (+aile-dışı kanıt) · L2.5 çift-doğrulama ✅ (YENİ) · L3 ✅ (3 örnek) · L5 ✅ · L4 katalog+plan · sürüm ekseni ◐ (universalAllver bekliyor) |
| Bileşenler (§4) | 10/12 belgeli/araçlı · 09-11 arşiv+takip (tasarım gereği) |

## 6) SIRADA
- **Aşama H (L4 tam devirt):** BL_07/BL_08 planları uygulanır — ilk hedef
  IMGUIM'in 153 import-koçanı (Y73 VIP serimiyle API adı çözümü → IAT geri yazımı);
- **universalAllver ekseni:** 12 örnek gelince sürüm-başına tablo doldurulur;
- **İ6:** kampanya akışta — kapsam ≥%40 kontrol noktası beklenir.
