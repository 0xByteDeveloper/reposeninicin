#!/bin/bash
# V407k: MOB DOĞAL FAZ — CRC FETCH + SÜRÜCÜ YAKALAMA (Görev 3 canlı).
# V406'da OKP penceresi [0x106e4c60,0x106e4ca0)'da 64 baytlık yürüyüş görüldü
# (EIP 0x10721d6d, 16-talimat adım). V407 statik bulgu: bu bir CRC-32 döngüsü
# (tablo=maskeli CRC32, tüketicideki sabit maskeyi iptal ediyor).
#
# ÖNGÖRÜLER (koşudan ÖNCE):
#   Ö5: ECX zinciri birebir CRC-32 aritmetiği: c'=(c>>8)^CRC32[(b^c)&0xff],
#       c0=0 (girişte sub ecx,ecx @0x10b51143).
#   Ö9: [ebp]'ye yazılan sonuç = ~crc_final; bölge 64 bayt (EDX=0x40).
#   Ö10: sürücü EDI'de şifreli tanımlayıcı akışı işliyor (xor ebx + ror3/dec/
#        ror2/not zinciri) — birden çok bölge CRC'lenebilir (adres serbest kanal).
#   Ö11: her yeni bölgede ECX=0'a sıfırlanır.
#
# Kanallar: CRCFETCH @0x10721d6d (fetch) + 0x106141f1 (tanımlayıcı yükü);
# CRCWRITE @0x106141e9 (sonuç deposu [ebp]); OKP [0x106e4b00,0x106e5200) + OKPREG.
# Senaryo YOK (V388_HOST=0) — doğal faz, bütçe 113M (yürüyüş #110.93M'de).
cd /home/z/my-project
TAG=v407k
mkdir -p work/v385/log
export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v385
export V372_BUDGET=113000000
export V373_MINIHOST=0x042bb869
export V373_RINGEIP=0
export V373_OKPLO=106e4b00
export V373_OKPHI=106e5200
export V373_OKPREG=1
export V373_CRCFETCH=0x10721d6d,0x106141f1
export V373_CRCWRITE=0x106141e9
export V373_TAG=$TAG
echo "KOŞU: $TAG — CRC fetch + sürücü yakalama (doğal faz, 113M) $(date +%H:%M:%S)"
/home/z/.venv/bin/python3 -u scripts/v373_diff.py > work/v385/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
grep -E "CRCFETCH|CRCWRITE|OKPREG|OKU-PENCERE" work/v385/log/$TAG.log | tail -5
