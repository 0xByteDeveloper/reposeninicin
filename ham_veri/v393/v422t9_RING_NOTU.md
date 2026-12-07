# v422t9 yazma-halkası notu (Y340)
YAZRING=800000 → 60.000 kayıt kapasitesi. 16M koşusunda halka DÖNDÜ:
0-#8.363.173 yazmaları kayboldu; kalan son 60.000 kayıt (min insn
#8.363.174). 8M koşusu (v421t7) 60.000 yazma ile tam sınırdı.
Telafi: iz birebir (ilk 7.999.999 satır 8M iziyle aynı — determinizm);
commit değerleri previous-line deseniyle izden çıkarıldı (v422_3b).
