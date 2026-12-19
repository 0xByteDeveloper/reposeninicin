# DURUM RAPORU — V453 (2026-12-09) — KARAKTER DEĞERİNİN KÖKENİ TURU

## Turun Kanıtlanmış Başlıkları

### PAY MİMARİSİ: char[t] = (~A_t) | (~B_t) — 126/126 (V453-2)
Karakter değeri İKİ AYRIK PAYDAN birleşiyor:
- **A = [0x2f7106]** (u16) · **B = [0x2f7108]** (u16) · paylar bitwise
  AYRIK (~A & ~B == 0) — 126/126;
- birleşme zinciri (+5898..+5901): `mov ax,[esi]` → `mov dx,[esi+2]` →
  `not ax` → `not dx` → **`or ax,dx` @ 0x1074e852** → `mov [esi+4],ax`
  @ 0x1074e857 (= +5901 ilk-giriş yazısı);
- örnek tur-1: ~0xffd7 = 0x28, ~0xffbe = 0x41 → **0x28 | 0x41 = 0x69 = 'i'**.

### PAY YAZICILARI: yapı 126/126 sabit (V453-2)
- **A ← 0x106a033d @ +5789** (u16) · **B ← 0x1070a4f1 @ +4709** (u16);
- profiller 126 turda özdeş · yazılan == okunan (A 126/126 · B 126/126).

### t-SAYACI HÜCRESİ: [0x2f705c] = t (V453-4/5) — turun ana bulgusu
- t-kanalının hesaplama düzlemine girişi TEK nokta:
  **`movzx cx, byte [esp+eax]` @ 0x105fed99 (+221)** — slot = ESP+EAX =
  **0x2f705c** (yığın tablosunun TABAN hücresi, EAX indeksi 0);
- **CX düşük bayt == t: 126/126** (tur-1: 0x0001 · tur-50: 0x0032);
- V449-2b'deki 0x2f705c'nin 17 yazım/tur çok-amaçlılığı bu rolle çözüldü.

### SABİT ANAHTAR MALZEMESİ: [0,+5901) bölgesi tur-değişmez (V453-3)
Akan ilk-sapma taraması (tur-0 referanslı, 5.901 offset, O(offset) bellek):
- **EIP dizisi: 126 tur tamamen ÖZDEŞ** (yol sapması YOK);
- **ebx / esi / edi / esp / ebp: SIFIR sapma** — tüm bağlam sabit;
- tek sapmalar: **ecx @ +222** (değer = t'nin kendisi), **eax @ +282**,
  **edx @ +1184** — üçü de t-okumasının şaşırtısı;
- image imleci **EBP = 0x10702f1f** (tekil) · anahtar **EBX = 0xd262e396**
  (tekil).

### t-ROTASYON ŞİFRESİ (V453-4)
t, CL üzerinden **rotasyon sayısı** olarak doğrudan şifre parametresi:
`rcl ax,cl` @ +281 · `shl ah,cl` @ +285 (+286 kontrol noktasında 16 tekil
AX/126 — rotasyon sınıflarının izi). Mesaj şifresi = **sabit anahtar
malzemesi (image .retard1 @ 0x10702f1f) + t-rotasyonu**; turdan tura
değişen tek şey döndürme miktarı. Kapalı cebir form f_A(t), f_B(t) —
sonraki tur hedefi.

## Tamamlanma (Katman 2 — Y375 etiketi)
MOB **100,0 (korundu)** · SING 99,0→**99,5** (+0,5 — köken mimarisi:
paylar + t-hücresi + sabit anahtar + rotasyon şifresi) · GENEL
99,1→**%99,2** · çatlak yok.

Seriler: yasa 197/197 · denklem 117/117 · zincir 90/90 · A-çizelge 65/65 ·
pay birleşimi 126/126 · pay yazıcı profilleri 2×126/126 · t-bayt 126/126 ·
anahtar tekilliği 3/3 (EBX/EBP/EIP-dizisi) · üretim okumaları 126/126 ·
röle 6×126/126.

## Canlı
Kampanya SING shard-0: ckpt 387 (yeniden başlatılacak). İndirme 28. tur
(yeniden başlatılacak).

## Arşiv
… → 26e40d5 (V452-8) → V453 push'u (bu teslimat): rapor + JSON'lar +
v453_1..v453_5 ham çıktıları + betikler + Y445-Y446.

## V454 Önerisi
- **A-çizelge bölge-2**: b198+ yürüyüş koşulları — +39.494 zincir yasası
  b197'de kırıldıktan sonraki yeni fazın tanımı (yürüyüş @偏移 · taban ·
  komit üç-ekseni b198-b2xx aralığında);
- alternatif derinlik: pay kapalı formuna sembolik yürütme yaklaşımı;
- SING shard-0 + indirme akışının yeniden başlatılması.
