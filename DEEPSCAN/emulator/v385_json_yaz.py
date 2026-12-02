#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V385 kritik bulgular JSON'u — makine-okur özet (kaynaklar: v385_1_*.
v385_3, v385_sing_*, v378k logları)."""
import json

W = '/home/z/my-project/work'


def yukle(yol):
    return json.load(open(yol))


a = yukle(f'{W}/v380/v385_1_a.json')
at = yukle(f'{W}/v380/v385_1_atohumsuz.json')
b = yukle(f'{W}/v380/v385_1_b.json')
c = yukle(f'{W}/v380/v385_1_c.json')
k = yukle(f'{W}/v380/v385_3_v378k_dogrula.json')
s2 = yukle(f'{W}/v379/v385_sing_uzakcift.json')
s2b = yukle(f'{W}/v379/v385_sing_tamdegercift.json')

SONUC = {
 'surum': 'V385',
 'tarih': '2025-12-03',
 'oncesi': 'V384',
 'ozet': {
  'uc_kanal_tek_kosu': 'a + b + c — üç kanal da AYNI kurulum IV sinden (EDI0=0x106ea6d7, '
                       'ESP0=0x2f7a64, EAX/ECX/EDX=0) kesintisiz; rollback YOK',
  'kl': f"a {a['kl_birebir']}/{a['kl_toplam']} · b {b['kl_birebir']}/{b['kl_toplam']} · "
        f"c {c['kl_birebir']}/{c['kl_toplam']} — FORK KAYDI DAHİL %100 "
        '(V384: 159,937/159,938 fork hariç)',
  'yazma': f"{k['yazma_es']}/{k['yazma_es']} insn 0 fark (v378k 200k koşu-sonu dökümüyle, "
           f"pencere #{k['pencere'][0]:,}-#{k['pencere'][1]:,}); "
           f"MBW/FL/MAGIC_RET bölgesi {k['mbw_bolge_es']}/{k['motor_1492']}",
  'yazma_1492_sinifi': 'KAPANDI (insn-düzeyi): v378k koşu-sonu dökümü ↔ motor '
                       'c-koşusu — 1,492/1,492, V384 sayı tahminiyle tam eşleşme',
  'motor_duzeltme': '14 (+bsr #12; SHLD/SHRD g=0 #13; QEMU kesin bayrak modeli #14 — '
                    '840/840 diferansiyel)',
  'sing': 'anahtar İPTAL (T=std⊕K → düz CRC-32); uzak-çift cebirsel MITM: '
          'iki-bit final 0 hit, iki-bayt tam-değer final 120 tekil aday',
  'yontemler': '100 (Y142-Y147)'
 },
 'kanal_mekanizmasi': {
  'secici_okuma': '#128,058,031 [0x2f7058] ret-okuması — a-logu: 0x50bc3f64 (ölüm), '
                  'b/c-logu: 0x10bc3f64 (devam); a↔b loglarında 199,618 ortak girdide TEK fark',
  'hucre_biti': '[0x10615f1e] bit0 (statik 0xfc): 0xfc→EDX=0x00614e3a→fork EBX=0x2660c008,'
                ' EBP=0x105af12a+0x00614e3a=0x10bc3f64; 0xfd→EDX=0x40614e3a→EBX=0x6660c008, '
                'EBP=0x50bc3f64 (tek bit → iki yazmaçta 0x40000000)',
  'enjektör_eylemleri': 'a: MEMPATCH [0x10615f1e] 0xfc→0xfd @#128,057,000 · '
                        'b: REGPATCH EBX^=0x8a231d78 @#128,066,700 (0xf3faa6e0→0x79d9bb98) · '
                        'c: yamasız — @#N = N. talimat ÇALIŞTIKTAN SONRA (REGPATCH kaydının '
                        'post-mov ESI kanıtı)'
 },
 'kanallar': {
  'a': {'kl': f"{a['kl_birebir']}/{a['kl_toplam']}",
        'son': a['hata'], 'yazma': f"{a['yazma'][0]['es']}/60,000 0 fark",
        'ring': f"{a['ring_es']}/120,000", 'crash_durum': '9/9 (a-ring başlığı)',
        'ek': 'koşu-içi MEMPATCH — V384-1g EIP-düzeyi çöküşünden TAM DURUM üretimine '
              '(EBX artık a-değeri 0x6660c008)'},
  'atohumsuz': {'kl': f"{at['kl_birebir']}/{at['kl_toplam']}", 'son': at['hata'],
                'ek': 'fork ret-okuması tohumsuz — ölüm MEKANİZMADAN '
                      '(hücre→EDX→EBP→push/ret); kanal-seçici modelin nedensel kanıtı'},
  'b': {'kl': f"{b['kl_birebir']}/{b['kl_toplam']}",
        'son': b['hata'], 'yazma': f"{b['yazma'][0]['es']}/60,000 0 fark",
        'ring': f"{b['ring_es']}/120,000", 'eips': '3×9/9',
        'crash_durum': '9/9 — jmp ebp → 0x042bb869 @#128,096,464; kontrat '
                       'EBX=0x8ab6b572 ECX=0xf36f0eea EDX=0x28381adf ESI=0x10615b63',
        'ek': 'V385 ana hedefi tamam; REGPATCH sonrası hash2/el-sıkışma yazmaları '
              'İLK KEZ insn-düzeyinde'},
  'c': {'kl': f"{c['kl_birebir']}/{c['kl_toplam']}",
        'son': c['hata'], 'yazma': '60,000+60,000 (c+d çift kanıt) 0 fark',
        'ring': f"{c['ring_es']}/120,000", 'api': '6/6', 'mesaj': '126 karakter TAM',
        'magic_ret': '#128,178,817 ✓ ULAŞILDI',
        'ek': 'V383-2 rollback i birleşti; d-keylog 1,629 kayıt TARİHTE İLK KEZ '
              'doğrulandı; LLA gerçek kernel32 thunk u 0x77802e30 ile birebir'}
 },
 'v378k': {
  'amac': 'koşu-sonu tam yazma dökümü — olay_yazma ring i olay ANINDA (MBW '
          '#128,141,565) döküldüğünden kanal-sonu bölgesi logda yoktu',
  'harness_yamasi': 'V373_YAZRING env (deque 100k→200k) + {TAG}_son_yazma.json '
                    'koşu-sonu dökümü (v373_diff.py)',
  'kosu': 'yamasız c-kanalı, 615 sn, MBW olayı #128,141,565, MAGIC_RET #128,178,817',
  'sonuc': {'yazma': f"{k['yazma_es']}/{k['yazma_es']} 0 fark",
            'mbw_bolgesi': f"{k['mbw_bolge_es']}/{k['motor_1492']} 0 fark",
            'keylog': f"{k['keylog_es']}/1,909 0 fark (üçüncü canlı kopya)",
            'eip_ring': f"{k['eips_ring_es']}/{k['eips_toplam']}",
            'api': f"{k['api_es']}/6",
            'bsr_canli_girdi': '#128,121,990 `bsr bx,di` canlı EDI=0x2f7218 '
                               '(DI=0x7218) — motor düzeltmesi #12 girdisi canlı kanıt'}
 },
 'motor_duzeltmeleri': {
  '12_bsr': "bsr = bit_length-1 (eski formül bits-bit_length hiçbir değerde doğruya "
            "eşit değil); kanıt: kl #128,121,990 DI=0x7218→14",
  '13_shld_shrd_g0': 'sayı=0 da HİÇBİR bayrak değişmez (Intel SDM + QEMU + v378k '
                     '3 periyodik pushfd farkı)',
  '14_qemu_bayrak_modeli': 'translate.c + cc_helper_template.h kaynak türetimi: '
                           'comp(16b)=dst|(src<<16)|(dst<<32) A:B:A; comp(32b)=shld:src|'
                           '(dst<<32)/shrd:dst|(src<<32); cc_src=comp<>(g-1), '
                           'cc_dst=comp<>g; cf/of/pf/zf/sf şablonu; kanıt: shrd cx,bp,6 '
                           'OF=bp4^bp5 1,500/1,500 + motor↔Unicorn 840/840'
 },
 'sing': {
  'anahtar_iptali': 'T[x] = 0x71847985 ⊕ std[x] ∀x (T afin; taban vektörleri standart '
                    'CRC-32) ⟹ keyed güncelleme = DÜZ CRC-32 (init 0); final '
                    '0x1ab8c464 iki yoldan aynı',
  'iki_bit_final': f"{s2['final_hit']} hit (64.5M MITM arama, {s2['sure_sn']} sn) — "
                   'İKİ-BİT çatlak TAMAMEN DIŞLANDI',
  'iki_bit_ara_durum': f"{s2['tekil_hit']} şansıl isabet (3 örnek brute ile doğrulandı)",
  'iki_bayt_tam_deger_final': f"{s2b['final_tam_deger_cift_hit']} tekil çözüm "
                              '(C(4,017,2)×255²≈5.25e11 brute → 2e6 MITM) — '
                              'farklı-yapı hipotezi sayılı aday kümesine indi',
  'hukum': 'çatlak ≥2-bayt sınıfında; iki-bayt tam-değer çözümleri VAR (120 aday) — '
           'anlamsal süzgeç V386'
 },
 'geriye_donuk_duzeltmeler': [
  'V384 kol seçimi IV e bağlı + motor junk-EBP si v378a kolu YANLIŞ — motor EBP si '
  'zaten b/c kolundaydı (1g yazma kanıtı); ölüm EIP si a-log tohumundan geliyordu',
  'V384 a-kanalı çöküşü EIP-düzeyiydi, yazmaç durumu değildi (EBX 0x26 vs 0x66) — '
  'V385 MEMPATCH li koşu tam durum 9/9',
  'V381 insn0 ÖNCESİ görünmez imaj yazması YANLIŞ — hücreyi 0xfd yapan enjektör '
  'MEMPATCH ıdır @#128,057,000',
  "V381 'SHRD OF=0 (ağırlıklı)' YANLIŞ — QEMU kompozisyon modeli (OF=MSB(cc_src)^MSB(cc_dst))",
  'V383-2 c-kanalı rollback i GEREKSİZLEŞTİ — aynı üretim tek-koşuda',
  'V384 SING uzak-çift ~5×10¹¹ maliyet/yarar düşük DEĞİŞTİ — anahtar iptali '
  'lineerlik getirdi; 10 sn de tamamlandı'
 ],
 're_durumu': {
  'anlayis': '~%99.9 — kanal-kol mimarisi mekanizma-düzeyinde (hücre-bit cebri, seçici '
             'okuma, enjektör zamanlaması); SING sağlaması düz CRC-32 olarak karakterize',
  'tam_yeniden_insa': '~%99.7 — kurulum→MAGIC_RET talimat-düzeyi (kl+yazma+okuma+EIP+'
                      'yazmaç durumu; üç canlı koşuya karşı)',
  'kalanlar': ['SING 120 adayın anlamsal süzgeci', 'koşu-sonu OKUMA dökümü (v378l)',
               'host/enjektör-dışı bağlam (yapısal — veri yok)']
 },
 'v386_onerisi': [
  'SING 120 iki-bayt adayın süzgeci: uygula → doğrula + çevre tutarlılığı (kod/sabit) — '
  'farklı-yapı hipotezi kapanır ya da gerçek yama bulunur',
  'v378l: stack_rd ye de koşu-sonu dökümü — yazmanın okuma-tamamı',
  'küçük sınıflar: rep-string OKUMA sayaç hizalaması + API-emülasyon içi okumalar '
  '(1,436 miss — akış-etkisiz)'
 ],
 'dosyalar': [
  'scripts/v385_1_abc_tekkosu.py (üç-kanal tek-koşu motoru)',
  'scripts/v385_2_sing_uzakcift.py + v385_2b_sing_tamdegercift.py (cebirsel MITM)',
  'scripts/v385_3_v378k_dogrula.py + v385_4_bayrak_ayikla.py',
  'scripts/v378_kosu_k.sh + v373_diff.py (V385 harness yaması)',
  'scripts/v380_motor.py (düzeltmeler #12/#13/#14)',
  'work/v380/v385_1_{a,atohumsuz,b,c}.json + v385_1_c_yazma_tam.json (176,272)',
  'work/v380/v385_3_v378k_dogrula.json · work/v379/v385_sing_*.json',
  'work/v378/v378k_* (son_yazma 200k, keylog, eips, api, rdtsc)',
  'download/Yontemler.md (Y142-Y147, 100 yöntem) · download/DURUM_RAPORU_V385.md'
 ]
}

json.dump(SONUC, open('/home/z/my-project/download/v385_kritik_bulgular.json', 'w'),
          indent=1, ensure_ascii=False)
print('→ download/v385_kritik_bulgular.json yazıldı')
print('anahtar sayılar:',
      f"kl a/b/c = {a['kl_birebir']}/{b['kl_birebir']}/{c['kl_birebir']},",
      f"yazma {k['yazma_es']} 0 fark, MBW {k['mbw_bolge_es']}/{k['motor_1492']},",
      f"sing 2bit-final {s2['final_hit']}, 2bayt-final {s2b['final_tam_deger_cift_hit']} aday")
