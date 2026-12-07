# v423u1 yazma-günlüğü notu (Y349 — Y340 teşhis düzeltmesi)
YAZRING=800.000 konfigüre edildi; olay_yazma.json YİNE tam 60.000 olay
(ilk insn #12.787.196 — ≤#12.787.195 yazmaları günlükte yok).
Kök neden: v373_diff.py:1105 döküm dilimleyicisi `[-60000:]` — deque
800K dolabiliyordu, DÖKÜM 60K kısılıyordu. Y340'ın "halka 60.000
kapasiteli" teşhisi yanlıştı (okuma dökümü zaten tam: 156.628 olay).
v373_diff.py yamalandı (tam deque dökümü) — V424+ koşuları TAM günlükler.
Telafi (bu koşu): v421t7 (≤#7.991.281) + v422t9 (#8.363.174-16M) +
v423u1 (#12.787.196-29.361.758) birleşimi + determinizm (ilk 16M satır
birebir) + izden commit çıkarımı (previous-line deseni) — hiçbir analiz
etkilenmedi.
