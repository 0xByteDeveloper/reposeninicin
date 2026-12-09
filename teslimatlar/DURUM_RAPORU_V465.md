# DURUM RAPORU — V465 (2026-12-09) — 0x2f70f8/0x2f710c VM DURUM MAKİNESİ TAM HARİTASI

## Turun Kanıtlanmış Başlıklar

### FAZ SÖZCÜĞÜ (0x2f710c) — TAM KAPALI-FORM ÜRETİM: 126/126
- **faz(t) = 0x83 | (b2(t)<<2) | (b4(t)<<4)** ile:
  - **b4(t) = (t mod 8 ∈ {1..5})** — 126/126 (V461 kuralı 0-tabanlı
    indeksle doğrulandı);
  - **b2(t) = B[t mod 48] XOR [48 ≤ t < 96 VE 30 ≤ t mod 48 ≤ 45]** —
    V465 keşfi: 48-bit taban desen B + **orta blokta 16-bit TERS pencere**
    ([78,93]): pencerenin 16/16'sı tabanın TAM tersi · temiz bölgeler 78/78 ·
    lag-96 kusur 0;
  - **tam üretim t'den: 126/126 SIFIR kusur** — faz sözcüğü t'nin SAF
    fonksiyonu, kapatılmış formül;
- t↔t+96 özdeşlik 30/30 (pencere yalnız orta blokta → üçüncü blok temiz).

### TİP SÖZCÜĞÜ (0x2f70f8) — KARAKTER SINIFLANDIRICISI OLDU (V465 keşfi)
- t'nin fonksiyonu DEĞİL: t↔t+96 özdeşlik yalnız 16/30 (faz 30/30) · hiçbir
  periyot yok · t mod k belirleyici değil;
- **KARAKTERİN fonksiyonu: 29 tekil karakter → 0 çakışma (126/126
  FONKSİYONEL)** — iki-sınıf karakter sınıflandırıcısı:
  - sınıf 0x2 (15): boşluk · F T · a b d g h k m n p s u y
  - sınıf 0x6 (14): satır sonu · ! ' . · V · c e f i l o r t w;
- sesli/sessiz testi DÜŞTÜ (a,u→0; e,i,o→1) — dilbilgisel değil; **VM veri-yolu
  yönlendirme sınıfı** (çok-yazarlı 0x2f70f8 trafiğinin karakter-etiketi);
- V461'in "üretici kural mesaj makinesi kapsamı DIŞI" hükmü DERİNLEŞTİ: kural
  VM-içi ama GİRDİSİ kanıtlandı → mesaj karakteri.

### BİRLEŞİK MAKİNE — GİZLİ DURUM YOK KANITI
- 8 durumun 8'i de ziyaret edildi (faz×tip tüm kombinasyonlar);
- (faz,tip) geçişi tek-başına belirsiz: 0/8 deterministik · t mod 8 ile
  genişletince 32 durumda 24 belirsiz — **çünkü tip=f(karakter), faz=f(t)**;
- **SONUÇ: VM kontrol sözcükleri (t, karakter) çiftinin SAF İZDÜŞÜMÜ —
  mesaj makinesinde GİZLİ VM DURUMU YOK.** Durum vektörü = tur sayacı +
  karakter; 17/17 kanal kimliği (V461) bu turla semantik kapanışa ulaştı.

## Turun Yöntem Dersi
0-tabanlı/1-tabanlı indeks hizası kural doğrulamasını bozuyordu (94/126) —
V461f'in indeksleme kuralıyla hizalanınca 126/126. **Ders: yasa doğrulamada
kaynak betiğin indeks uzayı birebir korunmalı.**

## Tamamlanma (Katman 2 — Y375 etiketi)
MOB **100,0** · SING **100,0** · GENEL **%99,3** · çatlak yok. Bu tur
ANALİTİK UZATMA: V463'ün isteğe bağlı uzatma önerisi (VM durum makinesi
haritası) kapandı — faz makinesi kapalı-formül, tip makinesi karakter
sınıflandırıcısı, gizli durum yok kanıtı.

Seriler: yasa 197/197 · denklem 117/117 · DFG L1 75/75 · L2 41/41 · karakter
126/126 · ızgara 126/126 · kanal 17/17 · **faz üretimi 126/126 (yeni)** ·
**tip sınıflandırıcı 126/126 (yeni)** · determinizm 8 kanıt.

## Canlı
- kampanya SING: s0 426/1303 (birim 427 ağır) · s1 10/1303 · hit 0 · kapsam
  %16,7 · λ=0,50 · P(0)=%60,5 (V464 ölçümü);
- 0x2f705c ailesinin TAMAMI kapalı: 17 yazı/tur = 1 karakter + 16 kontrol
  (t-türevli + sabit + VM kopyaları) + #17=t+1 (fringe 0x1060533d).

## Arşiv
0787013 (V463-8) → V464 → V465 teslimatı: bu rapor +
v465_vm_durum_makinesi.json + v465_vm_durum_makinesi.py.

## Sonraki Tur (V466)
- KAPASİTE ENVANTERİ: "MOB+SING %100'den sonra neler yapabiliriz" — çözülen
  bileşenlerin (IAT/LZMA/section/VM/mutasyon/ULTRA) tam listesi + aynı
  packer tespiti + anında çözüm kapasitesinin envanteri.
