# DURUM RAPORU — V447 (2026-12-09) — VM PROGRAM ÇÖZÜMÜ TURU

## Turun Kanıtlanmış Başlıkları

### VM PROGRAMI TAM PERİYODİK (V447-2/2b/2c) — turun ana bulgusu
Dispatch hedef dizisi otokorelasyonu: **lag 238 = %100,0000** (komşu
lag'ler %0,0000 — keskin periyot). Döngü bölgesi [123,23M-127,45M]:
**29.989 dispatch = 126 tam tur × 238 handler**; tur = **168 L1 + 70 L2**
(tur başına 2 dönem geçişi); **tur talimat süresi 32.730 SABİT (Δ=0)** —
veri-bağımsız program. Tur başı: **EBX := EBP = 0x10702ec6** — imaj
adresi = tur veri tabanı = başlangıç anahtarı (V446-2'nin 127× tekrarlı
anahtar değerinin KÖKENİ çözüldü). Turda 116 tekil handler (en sık 8×).

### HANDLER SABİT SÖZLÜĞÜ (V447-1)
1.029 tekil sabit · 32.419 geçiş · çift yapılar (0xa6+0x785364ea 2.062'şer;
0x4b635650+0x5bc2232e 1.267'şer — xor/sub ikilileri) · **L1∩L2 ortak
%39** · anahtar-güncelleme (çalışma-ağırlıklı): L2 `xor ebx,eax` 40.159 +
`xor ebx,ecx` 39.382 · L1 `xor ebx,edx` 34.926 · bellek: dword 11.548 ·
word 946 · byte 31. Her handler'ın çözücü formülü parametreleriyle kayıtlı.

### 0x44c220fe = DECOY (V447-3)
Dosyada 2 konum — İKİSİ de aynı desen: `cmp ebp,0x44c220fe → cmp ebp,eax
(bayrak ezme) → koşulsuz jmp`. İzden: 11.248 çalışma, **ebp==sabit
0/11.248**. Gerçek mantık: `cmp ebp,eax` — L2 çıkış imleci (−4 adım)
↔ buluşma adresi 0x2f7ac4. V443'ün "sabit-kontrol döngüsü"nün kimliği:
şayırtmacı; asıl mekanik imleç-buluşması.

### DİSPATCH MAKİNESİ TÜM İZDE (V447-3/Y431)
cmp-site sayısı 11.248 = L2 dispatch sayısı (BİREBİR) → **yürüyüş fazında
da 1.872 L2 dispatch çalıştı** — push/ret makinesi yürüyüşün de stack-
VM'nin de TEK çekirdek yürütme mekanizması; iki faz = aynı makinenin iki
programı.

## Tamamlanma (Katman 2 — Y375 etiketi)
MOB **100,0 (korundu)** · SING 95,5→**96,0** (VM program çözümü + sabit
sözlüğü + decoy eleme + makine-birliği) · GENEL 98,2→**%98,4** · çatlak yok.

## Canlı
Kampanya SING shard-0 sürüyor. İndirme 27. tur sürüyor (429 deseni).

## Arşiv
27f1949 → (V447: 8a + 8b ham [v447 analiz JSON'ları + VM programı kaydı]
+ 8c doğrulama + 8d kapanış).

## V448 Önerisi
- TUR VERİ-AKIŞI: 238 handler'lık turda FETCH/STORE hücre adresleri →
  turun girdi→çıktı haritası; 126 turun imleç profili (imleç de sabit mi?);
- YÜRÜYÜŞ-FAZI DİSPATCH PROGRAMI: 3.575 bölge-dışı dispatch — yürüyüş
  programı periyodik mi? Blok sınırlarıyla ilişkisi;
- 126 sayısının kökeni: imleç toplam ilerlemesi ↔ tur sayısı;
- 0x10702ec6 tur veri tabanı içeriğinin çözümü.
