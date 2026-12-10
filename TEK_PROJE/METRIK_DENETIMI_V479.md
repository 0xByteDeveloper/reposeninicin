# METRİK DENETİMİ — V479 (2026-12-11) · TEK PROJE %=?

**Soru:** TEK PROJE, DEV_PROJECT_GUIDE.md ve GOD_SSS_TIER_REHBERI.md
metriklerine yüzde kaç uyumlu? Bu belge iki rehberin ölçülebilir her
maddesini tek tek denetler — dürüstlük ilkesi: "çözüldü" her cümle
TANIMLI KAPSAMLA okunur (§7).

---

## 1) TEK PROJE ↔ DEV_PROJECT_GUIDE.md

### 1a. DEPO MİMARİSİ (§3) — bileşen bazında

| Bileşen | Rehberdeki yeri | TEK PROJE | Durum |
|---------|-----------------|-----------|-------|
| Ana rehber (DEV_PROJECT_GUIDE.md) | monorepo kökü | ✔ | ✅ |
| CHANGELOG (semver) | kök | ✔ v0.1.0→v0.7.0 | ✅ |
| doc/ BL_01-BL_12 | doc/ | ✔ 12 belge (+BL_03 §7 V479) | ✅ |
| knowledge/ YAML | knowledge/ | ✔ 13 dosya (464-yöntem endeksi) | ✅ |
| vmp394/ araç paketi | vmp394/ | ✔ 18 modül (+asama_idata) | ✅ |
| tests/ | tests/ | ✔ 12 dosya · 163 test | ✅ |
| work/ altın ikililer | work/ | ✔ 7 ikili (66 MB) | ✅ |
| download/ V-rapor arşivi | download/ | ✔ 100+ rapor + Yontemler + TotalGuided | ✅ |
| scripts/ V-betikleri | monorepo kökü | ✖ TEK PROJE'de yok — **bilinçli karar**: betikler arşiv/laboratuvar (KAYNAK_HARITASI §5); üretim araçta | ◐ (bilinçli) |
| upload/ kullanıcı girdileri | monorepo | ✖ (girdi, dağıtım paketine girmez) | ◐ (bilinçli) |

**Mimari uyum: 8/10 tam + 2 bilinçli dışarıda → %100 işlevsel uyum**
(tek-giriş Project.py · VS2019-benzeri tek klasör · "vXXX betiği kullan"
dönemi kapalı — V478 kanıtıyla).

### 1b. V468 İCRA PLANI (§6) — aşama bazında

A0-A8 ✅ · B (V469) ✅ · C (V470) ✅ · D (V471) ✅ · E (V472) ✅ ·
H (V473) ✅ · H3 (V474) ✅ · H4-1 (V475) ✅ · H4-2a (V476) ✅ ·
H4-2b (V477) ✅ · **H4-2c ◐ dilim-1 (V479): .idata+TLS+çerez KURULDU —
kalan: gerçek yükleyici testi (dışsal) + 5 boşluk ismi + dilim-2
(MOB/SING/SING2)** · İ6 🔄 akışta · λ ⬜ tetik-bekler.

**Plan uyumu: 10/12 aşama TAM · 1 dilim-halinde ◐ · 1 akışta** → **%92**

### 1c. TAMAMLANMA KARNESİ (M1-M12 — §1b güncel değerler)

| # | Metrik (%100 koşulu) | V479 değeri | Durum |
|---|----------------------|-------------|-------|
| M1 | Yöntem kataloğu testli | **464/464** | ✅ |
| M2 | Tespit paketi 7/7 | 7/7 | ✅ |
| M3 | Profil matrisi 5 örnek 0 uyumsuz | 5/5 | ✅ |
| M4 | Statik unpack altın + aile-dışı | 2/2 + 2 | ✅ |
| M5 | Çift-doğrulama | IMGUIM TAM | ✅ |
| M6 | Tohum 4 profil | 4/4 | ✅ |
| M7 | L4-referanslı .text bayt-özdeş | 752128/752128 | ✅ |
| M8 | L4-referanssız 6 halka | 5,5/6 (~%92) | ◐ |
| M9 | Kapsül 5 ayar × 7 | TAM | ✅ |
| M10 | universalAllver | 2/12 | ◐ dışsal girdi |
| M11 | Test paketi | **163/163** | ✅ |
| M12 | doc↔KB↔kod çapraz-tutarlılık | bağlı | ✅ |

**Eşit-ağırlık ham: (10×100 + 92 + 17)/12 = %92,4** · dışsal M10
hariç: **%94,6**

---

## 2) TEK PROJE ↔ GOD_SSS_TIER_REHBERI.md

### 2a. DÖRT-A TESTİ (§0 — GOD SSS TIER tanımı)

| | Ölçüt | V479 durumu |
|---|-------|-------------|
| a | Herhangi dosya | ✅ 5 profil matriste (aile-dışı IMGUIM kanıtı) |
| b | Referanssız | ✅ üretim yolunda özgün okunmaz (Y458); .idata isimleri **163/168 referanssız** |
| c | Tam statik unpack | ✅ yapısal: tespit→LZMA→bölüm→import→OEP→koçan geri-yazım→**.idata+TLS+çerez yeniden-inşası (v3)** · kalan doğrulama: gerçek yükleyici (dışsal-insan) |
| d | Devirt | ◐ tohum %100 · ad-bağlama %94,5 · tam fonksiyon-devirt kalan (~2 puan) |

**a+b+c TAM · d kısmi** — MVP eşiği (a+b+c tam · d ≥ tohum+bağlama ·
testli · tek-komut): **SAĞLANIYOR** (146→163 test · Project.py tek komut).

### 2b. METRİK SİSTEMİ (M1-M12 — §3)

M1 464/464 ✅ · M2 7/7 ✅ · M3 5/5 ✅ · M4 2/2+2 ✅ · M5 TAM ✅ ·
M6 4/4 ✅ · M7 bayt-özdeş ✅ · M8 5,5/6 ◐ · M9 5×7 ✅ · M10 2/12 ◐ dışsal ·
M11 163/163 ✅ · M12 bağlı ✅

### 2c. HONEST GAP LİSTESİ (§4 — V479 güncellemesi)

| Halka | V477 | V479 | Ağırlık (kalan) |
|-------|------|------|------|
| K-kuyruğu %100 | ◐ %94,5 | **K 43 B (Y467: 33/34 düzeltildi + 43'e uzadı)** — kalan 5 boşluk ismi | 1,5 → **0,2** |
| FULLUNPACK çalıştırılabilirlik | ⬜ | **◐ dilim-1: .idata 168/168 %100 + TLS + çerez** — kalan: yükleyici testi (dışsal) + dilim-2 | 1,5 → **0,45** |
| Düz-e8 devirt (53 bayt) | ⬜ | ⬜ | 1 |
| MOB/SING tam fonksiyon-devirt | ◐ | ◐ | 2 |
| universalAllver | 2/12 | 2/12 (dışsal — kullanıcı girdisi) | 1 |
| SING2 .data string tablosu | ⬜ | ⬜ | 0,5 |

**Ağırlıklı genel: V477 ~%94 → V479 ~%95** (açık 6,5 → 5,15 puan;
dışsal universalAllver hariç saf teknik açık ~4,15).

---

## 3) SONUÇ TABLOSU

| Rehber | Uyum | Not |
|--------|------|-----|
| DEV_PROJECT_GUIDE.md (mimari) | **%100 işlevsel** (8/10 bileşen + 2 bilinçli dışarıda) | scripts/upload arşiv kararı KAYNAK_HARITASI §5 |
| DEV_PROJECT_GUIDE.md (V468 planı) | **%92** (10/12 TAM + H4-2c dilim-halinde + İ6 akışta) | — |
| DEV_PROJECT_GUIDE.md (M1-M12) | **%92,4 ham / %94,6 dışsal-hariç** | M10 kullanıcı girdisi bekler |
| GOD_SSS_TIER_REHBERI.md (dört-a) | **a-b-c TAM, d ◐** | MVP eşiği SAĞLANIYOR |
| GOD_SSS_TIER_REHBERI.md (ağırlıklı) | **~%95** (V477: ~%94) | kalan ~5,15 puan (2'si dışsal/insan) |

**Kısa cevap:** DEV_PROJECT_GUIDE ~%94 · GOD_SSS_TIER ~%95 — ve bu
oturumda +1 puanlık teknik kütle (.idata çalıştırılabilirlik + K-kuyruğu)
kapatıldı; kalanın yarısı dışsal girdi/insan oturumu, yarısı devirt
katmanı.

---

## 4) DENETİM YÖNTEMİ

Her satır bu oturumda yeniden ölçüldü veya test paketine atıfla kanıtlandı:
163/163 test (Project.py test) · bayt-özdeşlik (sha256) · kabul ölçümü
(Y458: 168/168) · yapısal doğrulama (bağımsız çözümleyici) · kod-gözlem
(test_yontem 'aracta' denetimi). Hiçbir sayı önceki rapordan kopyalanmadı.
