# LiveStep / Unicorn Analizi

## 1. "LiveStep" Nedir? (ismin kökeni)

Livestep, kullanıcının **kendi eski proje dosyalarının adıdır** (livestep.cpp / livestep.py — MyRepo). Sohbet arşivinde geçen kullanıcı mesajı (24.11, önceki sohbet): "lan mal mısın neden benim MyRepo yu siliyosun 8 commit? içinde livestep.cpp vardı" — V313'te 83 commit / 4.559 dosya / livestep.cpp+py **tamamı geri kurtarıldı** (git rev-list + reflog).

Bu sohbette "livestep" adı, **adım-adım canlı emülasyon motorunun** (Unicorn tabanlı) adı olarak devam etti: "Bu turün emülatör yeniden-kanıtları (Unicorn 'livestep' motoru, sandbox'ta)" (V493).

## 2. Motor Gerçekte Ne Yaptı (kanıtlı işler)

| Yetenek | Kanıt | Seviye |
|---|---|---|
| PE-girişinden tam emülasyon | 123-141 milyon talimatlık koşular (v373-v378 ring kuyrukları, k4/s4 koşuları) | A→B (kanıtlı koşu) |
| Verdict anatomisi | `cmp` aldatmaca; gerçek karar `add ebp,ecx`; EBP deterministik (0x10bca97f); OK hedefi 0x042bb869 gerçek | A (algoritma, birebir doğrulandı) |
| Mutasyon boru hattı | `rol edx,1; add edx,0x24fe7638; ror edx,3; xor ebx,edx; add ebp,edx` (Y73) | A |
| CRC modeli | PYTHON CRC MODELİ %100 doğrulandı (epilog rawCRC birebir); SING 203 segment, MOB 197 segment | A |
| REGPATCH / MEMPATCH | doğal anahtar-düzeltme deneyleri (v378b: #128,066,700); mflip96 zehir analizi; W_b girdisi; keylog pencere filtresi keşfi ("361 adım aslında eksik kayıt") | A/B |
| Δk bütünlük geçişi | k4: EBX→0x79d9bb98, 128.102.513 talimat, "File corrupted" HİÇ; s4: NtRaiseHardError HİÇ | B (emülatörde uçtan uca geçiş) |
| KozVM port'u | Unicorn'da PE-girişinden emüle → 3-yaprak CPUID zinciri doğrula → "Microsoft Hv" sahtele (kod baytlarına dokunma) | B (tezgahta doğrulandı) |

## 3. Ne Yapamadı / Sınırları

1. **Gerçek Windows ortamı yok:** shim'ler (LocalAlloc, modül handle'ları, path) sahte değer döndürüyordu — zehirin ÇEVREDEN geldiği tezi (V376: "Shim implementasyonlarımızın döndürdüğü sahte değerler anahtar zincirine besleniyor olabilir") tam çözülemedi; gerçek kernel32/ntdll görüntüleri gerekti.
2. **Devirtualization yok:** emülatör akışı izledi ama VM bytecode'u x86'ya geri çevirmedi.
3. **Menü/init yolu hiç koşulamadı:** emülasyon verdict sonrası kontrolü DLL dışına (loader/host bölgesi 0x042bb869) devrediyor — host ikilisi emülasyona hiç girmedi.
4. **"Livestep ile %100" algısı:** kullanıcının anısı doğru kökende — unicorn livestep koşuları bütünlük katmanını emülatörde geçti (B-seviye). Ancak (a) genel unpack %100 değildi, (b) gerçek ortamda (VMware) bütünlük+VM bacakları yeniden tetiklendi. **Livestep çalıştı; sınırları bugün de geçerli.**

## 4. Kalıcı Varlık (kurtarılan)

- v373-v378, v413-v416, v481 nihai.json, koz_v523 koşu betikleri — `recovered_not_on_github/scripts/` içinde
- Hatalar.md + Yontemler.md'de motor dersleri (Y55-Y73+)
- TEK_PROJE `emulatu.py` + `x86mini.py` — motorun testli, yapılandırılmış hali (163 testin parçası)
