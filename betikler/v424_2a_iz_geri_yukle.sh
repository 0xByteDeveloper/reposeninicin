#!/bin/bash
# V424-2 hazırlık: 32M izini GitHub ham arşivinden geri yükle (4 parça).
# v422_0b_iz_geri_yukle.py deseninin bash hâli — parçaları indir, birleştir,
# satır sayısını kanıtla (32M satır = v423u1_tamiz.txt).
set -e
PAT=$(cat /home/z/my-project/work/.gh_token)
D=/home/z/my-project/work/v393
RAW="https://raw.githubusercontent.com/0xByteDeveloper/reposeninicin/main/ham_veri/v393"
cd /tmp
for i in 1 2 3 4; do
  if [ ! -f v423u1_tamiz.p$i.txt.gz ]; then
    echo "p$i indiriliyor..."
    curl -sL -m 600 -H "Authorization: token $PAT" -o v423u1_tamiz.p$i.txt.gz "$RAW/v423u1_tamiz.p$i.txt.gz"
  fi
  ls -la v423u1_tamiz.p$i.txt.gz
done
echo "birleştirme + açma..."
cat v423u1_tamiz.p1.txt.gz v423u1_tamiz.p2.txt.gz v423u1_tamiz.p3.txt.gz v423u1_tamiz.p4.txt.gz | gunzip > /tmp/v423u1_tamiz.txt
echo "satır sayısı (32.000.000 beklenir):"
wc -l /tmp/v423u1_tamiz.txt
echo "ilk satır:"; head -1 /tmp/v423u1_tamiz.txt
echo "son satır:"; tail -1 /tmp/v423u1_tamiz.txt
