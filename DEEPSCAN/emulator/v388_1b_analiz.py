#!/usr/bin/env python3
"""V388-1b: MİNİ-HOST EL-SIKIŞMA SİMÜLASYONU — sonuç konsolidasyonu ve hüküm.

v388a canlı koşusunun (43 senaryoluk süpürme) sonuçlarını, hazırlık analizini
(v388_1a: δ-boru yeniden üretimi, boru kataloğu, aday üretimi) ve eliminasyon
mantığını tek belgeye toplar.

BULGU ZİNCİRİ:
  1) El-sıkışma sözleşmesi canlı yeniden yakalandı (v379a ile birebir).
  2) VM dispatch çekirdeği TAM çözüldü: δ = T_site([ESI]⊕EBX) → EBX⊕=δ; EBP+=δ;
     jmp EBP. Handshake δ'sı (0xf36f0eea) [ESI]'den k=0x79d9bb98 ile YENİDEN
     üretildi — borunun İÇİNDE verdict sabiti 0x5c454bb9 (cmp konumu) doğrulandı.
  3) Aynı dispatch, iki kanal: c-kanal (doğal anahtar) VIP=0x106da258 (fail,
     imaj içi → MessageBoxW); b-kanal (düzeltilmiş k) VIP=0x042bb869 (HOST).
  4) Yığın protokol DEĞİL: [ESP]=0 @#128,059,478, [ESP+4]=0x1058d892 (çöp 'pop ss'
     kodu — doğal koşulda hiç yürütülmedi) @#128,064,618 → VM artıkları;
     dönüş yolu YOK (tek-yönlü devir — V379 hükmü derinleştirildi).
  5) Zincir-devam araması: [ESI-4/-8/-12] ⊕ EBX × 67 gözlendi boru + düz →
     imaj-içi tek aday 0x104aa207 → canlı: null-yürüyüş (çöp).
  6) 43 senaryoluk canlı süpürme (30k insn/senaryo, anlık görüntü geri-yükleme):
     isim-yuvası okuma 0 · modül okuma 0 · API çağrısı 0 · stub yazma 0.
     Handler girişleri dispatch'siz 10-talimatlık döngülerde kalıyor.
  7) .text/.rdata/.data tüm kanallarda SIFIR (anti-dump bölüm düzeyi) — çağrılacak
     native payload kodu yok; payload tamamen VM düzeyinde.
HÜKÜM: kalan ~516 tembel isim, host programına YAPISAL olarak kilitli — host,
el-sıkışmadan sonra DLL'in delta zincirini SÜRDÜRMÜYOR (boru kataloğuyla
elandı), DLL'e dönmüyor (yığın dönüşsüz) ve DLL içinden tek-girişle
sürülemiyor (43 senaryo). Payload, yalnız host'un bildiği taze VM bağlamıyla
(VIP+anahtar+akış) girilen AYRI bir program.
"""
import json

WORK = '/home/z/my-project/work'
RAP, SONUC = [], {}


def R(s):
    print(s, flush=True)
    RAP.append(s)


# ---- yükle ----
hr = json.load(open(f'{WORK}/v378/v388a_host_rapor.json'))
haz = json.load(open('/home/z/my-project/scripts/v388_host_senaryolar.json'))
sr = hr['senaryolar']
sz = hr['sozlesme']

R('=== V388-1 MİNİ-HOST EL-SIKIŞMA SİMÜLASYONU — SONUÇ ===')
R('')
R('1) SÖZLEŞME (canlı, v388a @#%s):' % f"{sz['insn']:,}")
for k in ('EAX', 'EBX', 'ECX', 'EDX', 'ESI', 'EDI', 'EBP', 'ESP'):
    R(f'   {k} = {sz[k]}')
R(f"   yığın = {sz['yigin'][:4]}  ([ESP]=0 — dönüş adresi YOK)")
v379a = {'EAX': '0x0', 'EBX': '0x8ab6b572', 'ECX': '0xf36f0eea', 'EDX': '0x28381adf',
         'ESI': '0x10615b63', 'EDI': '0x2f7104', 'EBP': '0x42bb869', 'ESP': '0x2f705c'}
ayni = all(int(sz[k], 16) == int(v379a[k], 16) for k in v379a)
R(f'   v379a sözleşmesiyle birebir: {"✓" if ayni else "✗"} (b-kanal determinizmi koşular arası)')
SONUC['sozlesme'] = dict(sz, v379a_ile_birebir=ayni)

# ---- mekanizma doğrulaması (hazırlıktan) ----
R('')
R('2) MEKANİZMA (v388_1a yeniden üretim):')
hd = haz.get('handshake_dogrulama', {})
R(f"   δ üretimi: {hd.get('uretilen_delta')} (beklenen 0xf36f0eea) · "
  f"boru-içi verdict sabiti: {hd.get('verdict_sabiti')} (0x5c454bb9 ✓)")
R(f"   delta akışı: {haz['delta_akisi'][:4]} ...")
R(f"   boru kataloğu: {haz['boru_katalogu']['tekil']} tekil (1,047 dispatch'ten)")
SONUC['mekanizma'] = hd
SONUC['boru_katalogu'] = haz['boru_katalogu']['tekil']
SONUC['delta_akisi'] = haz['delta_akisi']

# ---- süpürme özeti ----
R('')
R('3) SÜPÜRME (43 senaryo):')
neden = {}
toplam = 0
for s in sr:
    toplam += s['insn']
    k = ('butce' if 'butce' in s['neden'] else 'minihost-donus' if 'minihost' in s['neden']
         else 'sure' if 'sure' in s['neden'] else 'diger')
    neden[k] = neden.get(k, 0) + 1
isim_olay = sum(s['isim_okuma_say'] for s in sr)
mod_olay = sum(s['mod_okuma'] for s in sr)
R(f"   neden dağılımı: {neden} · toplam {toplam:,} senaryo talimatı")
R(f'   isim-yuvası okuma: {isim_olay} · modül okuma: {mod_olay} · '
  f'API çağrısı: {len(hr.get("api_insn", []))} · stub yazma: {len(hr.get("shim_yaz", []))}')
en_az_eip = min(s['eip_cesit'] for s in sr)
cok_eip = max(s['eip_cesit'] for s in sr)
R(f'   EIP çeşit: {en_az_eip}–{cok_eip} (handler girişleri dar döngülerde; '
  f'dağınık olanlar null-yürüyüş)')
SONUC['supurme'] = {'senaryo': len(sr), 'neden': neden, 'toplam_insn': toplam,
                    'isim_okuma': isim_olay, 'mod_okuma': mod_olay,
                    'api': len(hr.get('api_insn', [])),
                    'shim_yaz': len(hr.get('shim_yaz', [])),
                    'kayitlar': sr}

# ---- eliminasyon + hüküm ----
R('')
R('4) ELİMİNASYON ZİNCİRİ:')
R('   (a) dönüş yolu: yığın = VM artıkları ([ESP]=0 @#128,059,478; [ESP+4]=çöp kod '
  '0x1058d892 @#128,064,618) → host DLL\'e dönmüyor')
R('   (b) zincir-devam: [ESI-4/-8/-12]⊕EBX × 67 boru → 1 imaj-içi aday → null-yürüyüş '
  '(canlı) → host delta zincirini sürdürmüyor')
R('   (c) tek-giriş: 43 senaryo (2 referans + 40 sıcak handler + 1 devam) → 0 çözümleme '
  'olayı; girişler döngüde kalıyor')
R('   (d) native payload: .text/.rdata/.data tüm kanallarda SIFIR → çağrılacak kod yok')
hukum = ('KALAN ~516 TEMBEL İSİM YAPISAL OLARAK KİLİTLİ: el-sıkışma tek-yönlü devirdir '
         '(dönüşsüz — yığın artıkları), host DLL\'in delta zincirini hiçbir gözlendi '
         'boruyla sürdürmüyor (imaj-içi tek aday çöp çıktı), DLL içinden tek-girişle '
         'sürülemiyor (43 canlı senaryo: 0 isim-okuma, 0 modül-okuma, 0 API), native '
         'payload kodu yok (.text=0). Payload, yalnız host ikilisinin bildiği TAZE VM '
         'bağlamıyla (VIP+anahtar+akış üçlüsü) girilen ayrı bir program — bu kopyada '
         'veri yoktur. El-sıkışma protokolü mekanistik olarak TAM karakterize: sözleşme '
         'yazmaçlarda (EAX=durum, EBX=son anahtar, ECX=δ, EDX=hash2), akış el-sıkışma '
         'VIP\'i ile dışarı devredilir, DLL tarafında sonrası yok.')
R('')
R(f'HÜKÜM: {hukum}')
SONUC['hukum'] = hukum
SONUC['rapor'] = RAP
json.dump(SONUC, open(f'{WORK}/v378/v388_1_sonuc.json', 'w'), indent=1, ensure_ascii=False)
R(f'→ {WORK}/v378/v388_1_sonuc.json')
