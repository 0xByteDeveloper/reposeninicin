#!/bin/bash
# V408k: MOB DOĞAL FAZ — IZP (iz-pencere) + CRCWRITE kanalları.
# AMAÇ (Görev 1): SVM akışı [0x106ea6aa+) okuyucu zincirlerinin CANLI TAM İZİ —
# xor-anındaki EBX, anahtar-güncelleme anı, vm_yazin ([ebp]/[esp+eax]) anı,
# add esi / jmp esi kesin sırası. V407 OKPREG okuma-anı snapshot'ı yetmedi;
# IZP her OKP okumasından (CRC-dışı) sonraki 48 talimatı TAM yazmaçlarla kaydeder.
# AMAÇ (Görev 2): 161 CRC yazımının akıbeti — CRCWRITE kanalı açık kalır.
#
# ÖNGÖRÜLER (koşudan ÖNCE):
#   Ö12: iz kayıtlarında 'xor e?,ebx/bl' anındaki EBX == OKPREG okuma-anı EBX'i
#        (zincir içinde EBX'i değiştiren yok — 1. geçişin kendi iç-tutarlılığı).
#   Ö13: izde vm_yazin 'mov [ebp],e?' yazma anında yazılan değer = decoded dword
#        (değer-aileleri) veya EDX (bayt tüketicisi) — offline formülle eşleşir.
#   Ö14: izde 'add esi,e?' + 'jmp esi' çifti geçiş-ailelerinde görünür ve
#        ESI_yeni − ESI_eski = decoded (işaretli) birebir.
#   Ö15: 2. geçiş izleri 1. geçişle talimat-talimat özdeş (determinizm).
#
# Kanallar: OKP [0x106e4b00,0x106e5200) + OKPREG + IZP(N=48, insn 400k-430k,
# EIP-dışı 0x10721d6d) + CRCWRITE @0x106141e9. Senaryo YOK — doğal faz, 113M.
cd /home/z/my-project
TAG=v408k
mkdir -p work/v387/log
export V372_DLL=/home/z/my-project/work/binaries/metin2-mobware-v3.dll
export V372_UNPACKED=/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll
export V373_OUTDIR=/home/z/my-project/work/v387
export V372_BUDGET=113000000
export V373_MINIHOST=0x042bb869
export V373_RINGEIP=0
export V373_OKPLO=106e4b00
export V373_OKPHI=106e5200
export V373_OKPREG=1
export V373_CRCWRITE=0x106141e9
export V373_IZP=1
export V373_IZPN=48
export V373_IZPFROM=400000
export V373_IZPTO=430000
export V373_IZPEXCL=0x10721d6d
export V373_TAG=$TAG
echo "KOŞU: $TAG — IZP iz-pencere + CRCWRITE (doğal faz, 113M) $(date +%H:%M:%S)"
/home/z/.venv/bin/python3 -u scripts/v373_diff.py > work/v387/log/$TAG.log 2>&1
RC=$?
echo "bitti ($RC) $(date +%H:%M:%S)"
grep -E "IZP|CRCWRITE|OKPREG" work/v387/log/$TAG.log | tail -6
