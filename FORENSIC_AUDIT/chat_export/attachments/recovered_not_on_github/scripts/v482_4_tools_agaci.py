#!/usr/bin/env python3
"""V482-4: İş-A kapanışı — tools ağacı + fs.write doğrulaması.

 1) fs.read ile __deneme.txt geri okunur (fs.write gerçekten yazdı mı?)
 2) md ile tools ağacı açılır: bin, dlls, logs, bat
 3) 100KB rastgele payload fs.write -> fs.read -> sha256 karşılaştırma
    (büyük ikili deploy'un kanıtı)
"""
import sys, os, json, hashlib, base64, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from zbx import Kopru

KOK = 'C:\\Users\\Admib\\Desktop\\zbx4_yeni_kopru'
TOOLS = f'{KOK}\\tools'

k = Kopru(bekle=35)
k.ac()
sonuc = {}

# 1) fs.write doğrulaması
r = k.cagri('fs.read', {'path': f'{KOK}\\__deneme.txt'}, 20)
govde = r.get('ret', {})
icerik = govde.get('data_b64') or govde.get('b64') or govde.get('content_b64') or ''
try:
    print('[fs.read deneme]', base64.b64decode(icerik).decode('utf-8', 'replace') if icerik else json.dumps(govde)[:300])
except Exception:
    print('[fs.read deneme] ham:', json.dumps(govde)[:400])
sonuc['fs_read_deneme'] = govde

# fs.read şeması öğrenildi mi? (ilk denemenin anahtar adı)
r = k.cagri('fs.ls', {'path': TOOLS}, 15)
print('[fs.ls tools]', json.dumps(r.get('ret', r), ensure_ascii=False)[:200])

# 2) tools ağacı
r = k.cagri('sh', {'cmd': f'md "{TOOLS}\\bin" "{TOOLS}\\dlls" "{TOOLS}\\logs" "{TOOLS}\\bat" 2>&1 & dir /b "{TOOLS}"'}, 20)
print('[md tools]', json.dumps(r.get('ret', {}).get('out', ''), ensure_ascii=False))
sonuc['md_tools'] = r.get('ret', {})

# 3) 100KB roundtrip
veri = os.urandom(102400)
veri_b64 = base64.b64encode(veri).decode()
r = k.cagri('fs.write', {'path': f'{TOOLS}\\__rt100k.bin', 'data_b64': veri_b64}, 30)
sonuc['fs_write_100k'] = r.get('ret', r)
r = k.cagri('fs.read', {'path': f'{TOOLS}\\__rt100k.bin'}, 30)
govde = r.get('ret', {})
geri_b64 = ''
for ad in ('data_b64', 'b64', 'content_b64', 'icerik_b64', 'data'):
    if isinstance(govde.get(ad), str):
        geri_b64 = govde[ad]
        print(f'[fs.read anahtar] {ad} kullanıldı')
        break
if geri_b64:
    geri = base64.b64decode(geri_b64)
    ok = hashlib.sha256(geri).hexdigest() == hashlib.sha256(veri).hexdigest()
    print(f'[roundtrip] {len(geri)} bayt, sha eşleşti={ok}')
    sonuc['roundtrip_100k'] = {'boyut': len(geri), 'sha_eslesti': bool(ok)}
else:
    print('[roundtrip] anahtar bulunamadı, ham:', json.dumps(govde)[:300])
    sonuc['roundtrip_100k'] = {'hata': 'anahtar yok', 'ham': govde}

# temizlik
k.cagri('sh', {'cmd': f'del /q "{TOOLS}\\__rt100k.bin" "{KOK}\\__deneme.txt" 2>&1'}, 15)
k.kapat()

json.dump(sonuc, open('/home/z/my-project/scripts/v482_4_tools.json', 'w'),
          ensure_ascii=False, indent=1, default=str)
print('[kayit] scripts/v482_4_tools.json')
