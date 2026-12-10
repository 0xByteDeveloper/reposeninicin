# DURUM RAPORU — V461 (2026-12-10) — AÇIK KANALLAR TURU (#1/#11 KİMLİĞİ)

## Turun Kanıtlanmış Başlıklar

### KANAL #11 KİMLİĞİ ÇÖZÜLDÜ (V461-1..f) — turun ana bulgusu
- değer ailesi {0x83,0x87,0x93,0x97} = **0x83|bit2|bit4** — VM kod/sözcük
  biçimi; yazıcı 0x1070720a (`mov [esp+edx],eax`, EDX=0) 126/126 tur;
- **kaynak zinciri ÇÖZÜLDÜ** (değer-doğuş geriye-izlemesi, Y454):
  `mov eax,[ebp]`@0x10721984 (**EBP=0x2f710c**) → EAX → [ESP] — kanal =
  **VM hücresi 0x2f710c'nin t-hücresine KOPYASI**;
- 0x2f710c = VM işleyici/opcode yazmacı hücresi (7.325 yazma/126 tur;
  değerler: işleyici adresleri + 0x83-ailesi);
- **KESİN KURAL**: bit4 = (t mod 8 ∈ {1..5}) — **126/126, SIFIR istisna**;
  bit2: periyot-48, [30,45] bitişik kusur bloğu;
- **KARAKTERDEN BAĞIMSIZLIK KANITI**: #11 dizisi t ve t+96'da ÖZDEŞ
  (pencerelerde FARKLI karakterler) → kanal mesaj verisi DEĞİL, VM
  kontrol verisi.

### KANAL #1 KİMLİĞİ ÇÖZÜLDÜ (V461)
- değer {0x2,0x6} = 0x2|bit2 — VM tip/etiket sözcüğü (69×0x2/57×0x6);
  yazıcı 0x106d002d (`mov [esp+edx],ecx`) 126/126;
- kaynak zinciri: `mov ecx,[esi]`@0x10bd2a62 (**ESI=0x2f70f8**) → ECX →
  [ESP] — kanal = **VM yuvası 0x2f70f8'in KOPYASI** (2.306 yazma/126 tur
  yoğun tip trafiği; çok-yazarlı);
- kesin üretici kural (0x2f70f8'in bit-2'si) VM-içi durum makinesinde —
  mesaj makinesi kapsamı DIŞI; sınıf-kısmi yapılar belgelendi (boşluk
  19/19→0x2 · noktalama 5/5→0x6 · harfler karışık).

### 0x2f705c'NİN TAM KİMLİĞİ (17 kanal sentezi)
- **0x2f705c = YIĞIN TEPE (ESP)** — 17 yazı/tur GEÇİCİ kazıma trafiği;
- son değer #17=t+1 kalıcı; **#9=KARAKTER (tek mesaj-semantik kanal —
  V457)** · #12/#17=t-türevli · #2-#8/#10/#13-#16=sabit · **#1/#11=VM
  kontrol kopyası (bu tur)** — 17/17 kanalın kimliği KAPALI;
- SING aynası derinleşti: SING'de t-hücresi [0x2f705c]=t (V453), MOB'da
  aynı adres yığın-tepe + karakter sahnesi — aile aynı hücreyi farklı
  rolle kullanıyor.

## Tamamlanma (Katman 2 — Y375 etiketi)
MOB **100,0 (korundu)** · SING **100,0 (korundu)** · GENEL **%99,3
(korundu)** · çatlak yok. V461 MOB'ın mesaj makinesinin SON iki açık
kanalını kapattı — 0x2f705c trafiğinin %100'ü kimlikli.

Seriler: … DFG L1 75/75 · DFG L2 41/41 · karakter 126/126 · ızgara
126/126 · **kanal kimliği 17/17 (YENİ)** · determinizm 8 kanıt.

## Canlı
- kampanya SING: s0 426/1303 (ağır birim) · s1 5/1303 · hit 0;
- indirme 30. tur.
