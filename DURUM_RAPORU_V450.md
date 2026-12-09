# DURUM RAPORU — V450 (2026-12-09) — KAPALI FORM TURU

## Turun Kanıtlanmış Başlıkları

### char[t] = EDX @ tur+23.516 — KAPALI FORM KANITLANDI (V450-1/4) — turun ana bulgusu
Karakterin tur içindeki ÜRETİM ANI ve DEĞER YAZACI kanıtlandı: tur-göreli konum
**+23.516**'da **`mov dword [ebp], edx` @ 0x1056cd87** (runtime baytlar: 89 54
25 00; EBP=0x2f70f4 sahnelme yuvası) karakteri sahneliyor ve **EDX o anda
tam olarak char[t]**: **83/83 izlenebilir tur BİREBİR** (tur-1 EDX=0x69='i',
tur-2 0x6c='l', tur-3 0x65='e', tur-4 0x20=' ', tur-5 0x63='c'…). Sahne
anında diğer TÜM yazmaçlar sabit (eax=0x0c, ebx=0x4345c4cc, ecx=0xffe9de67,
esi=0x106dfd73). Tur-0 özel: 'F' ayrı yoldan — EAX @ +18.932, `mov [esi],eax`
@ 0x105e8a73 (u16 tampondaki 0x2f711c ayrı sahnelenmesiyle tutarlı).

### t-ENJEKSİYON NOKTASI: `sbb edx, ecx` @ 0x105e464e (V450-1)
Karakter-doğuş girdisinin 5-tur karşılaştırması (doğru sütunlarla): **YALNIZ
ECX = 0x2f7f00+t farklı** (t-imleci); ESI/ESP/EBP/EAX sabit. Runtime çözümleme:
0x105e464e = `sbb edx, ecx` — **imleç değeri çalışma durumundan ÇIKARILARAK
kripto durumuna giriyor**. 126 karakterin tamamının t-bağımlılığı TEK bir
çıkarma işleminden kaynaklanıyor.

### TÜRETME PROGRAMI RUNTIME ÇÖZÜLDÜ (V450-2/3/4 — IMGDUMP)
v450s1 koşusu (bütçe 123,32M) üç noktada retard0+1 dökümü aldı (11.194.368
bayt × 3): **dökümler %100 ÖZDEŞ — 0 bayt fark — kendi-kendini-değiştiren kod
KESİN ELENDİ.** 125-talimatlık türetme penceresi talimat-talimat çözümlendi:
- **ALU zinciri**: xor dl,bl → sub dl,0x9e → not dl → inc dl → neg dl → xadd
  dl,dl · sabitler 0x30683c42, 0x14e47915, 0xd99107f, 0x2016, 0x9e;
- **Görüntü-bayt anahtarı**: `movzx edx, byte [ebp]` + `mov edx, [ebp]` —
  EBP = görüntü imleci 0x1057d2a9 (+1/+4 adım; konum turlar arası SABİT —
  anahtar materyali her turda AYNI görüntü baytları; 0x1057d000 sayfası
  28.350 okuma);
- **Anahtar çizelgesi**: xor ebx,edx · xor bl,dl (EBX durumu);
- **HESAPLANMIŞ DISPATCH**: `add edi,edx` → `jmp edi` — **sonraki kod adresi
  veriden türetiliyor** (V448'in hesaplanmış-dispatch mimarisinin talimat-
  düzeyi kanıtı).

### İZ FORMAT DÜZELTMESİ (V450-0 disiplin katmanı)
Tam-iz sütun sırası **…ESI EDI ESP EBP** (ESP sütun 9, EBP sütun 10) —
kaynak (v373_diff.py iz-yazıcı) okunarak doğrulandı; önceki oturumların tüm
ebp/esp okumaları yer değişikti. bswap/sbb çapraz-testle teyit: `sub ebp,2`
EBP'yi 0x2f7104→0x2f7102 yapıyor, `mov [ebp],dx` 0x2f7102'ye yazıyor (olay
adresiyle birebir). Ders: veri formatı YAZICININ KAYNAĞINDAN doğrulanır.
Kimlik güncellemeleri: 0x2f705c = ESP'nin gösterdiği sahne alanı;
0x1057d2a9 = EBP görüntü imleci.

## Tamamlanma (Katman 2 — Y375 etiketi)
MOB **100,0 (korundu)** · SING 97,5→**98,0** (+0,5 — kapalı form 83/83 +
t-enjeksiyon + runtime program + döküm-stabilite) · GENEL 98,8→**%98,9** ·
çatlak yok.

Seriler: yasa 197/197 · denklem 117/117 · zincir 90/90 · A-çizelge 65/65 ·
kapalı form 83/83 · döküm-özdeşlik 3×11.194.368 bayt (0 fark).

## Canlı
Kampanya SING shard-0: ckpt 387 (birim 388 uzun sürüyor), hit 0. İndirme
28. tur (429 deseni sürüyor).

## Arşiv
… → 89b317e (V449-8) → V450 push'u (bu teslimat): DURUM_RAPORU_V450.md +
JSON'lar + ham ürünler (v450_1/3/4 analizleri + v450s1 koşu çıktıları +
3 imgdump dökümü sha-kayıtlı) + betikler + Y438-Y440.

## V451 Önerisi
- SEMBOLİK YENİDEN-OYNATMA: v450_4 talimat listesini yorumlayıcıya çevir
  (iz girişleri + döküm baytları) → 84 turda char[t] üret, sapma 0 hedefi;
- EDX_pre[t] dizisi (sbb anındaki durum) → t↦char cebirsel formu;
- tur-0 'F' özel yol analizi;
- SING shard-0 bitiş izleme + shard-1 hazırlığı.
