#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V415-4a/5a: HOST EXE AV RAPORU + SÜTUN DÜZELTMESİ DENETİMİ (JSON çıktıları)."""
import json

W = '/home/z/my-project/work/v393'

# ================= GÖREV 4: AV RAPORU =================
av = {
    'joe_sandbox_1413717': {
        'deneme': '6. kez (V415)',
        'sonuc': '403 (joesandbox.com) + giriş duvarı (jbxcloud.joesecurity.org → login)',
        'hukum': 'İnsan-oturumu zorunluluğu SÜRÜYOR — analiz raporuna oturumla erişim gerekiyor',
    },
    'yeni_istihbarat_dll_icinden': {
        'mob_hedef': {
            'haritalar': ['metin2_map_c1', 'metin2_map_BayBlackSand',
                          'metin2_map_dawnmistwood', 'metin2_map_Mt_Thunder'],
            'font_tarihi': '08-02-2023 (ttfautohint v1.6)',
            'hukum': 'MOB = Gameforge RESMİ istemcisi ~2022-2023 (GF harita adları + 2023 font damgası)',
        },
        'sing_hedef': {
            'ipuclari': ['d:/rodnia_pack_dump_py', 'HEADER_CG_CLIENT_VERSION',
                         'Python Injector', 'target_metins', 'Metins (Mythic)',
                         'sendrpt.exe'],
            'hukum': 'SING = RODNIA özel sunucu istemcisi (pack-dump araç izi + istemci sürüm başlığı kontrolü)',
        },
    },
    'aday_kaynaklar': [
        {'kaynak': 'unknowncheats Downloads — mobware-metin2.dll (id=40993)',
         'url': 'https://www.unknowncheats.me/forum/downloads.php?do=file&id=40993',
         'durum': 'JS doğrulama duvarı — oturum gerekli',
         'deger': 'ORİJİNAL (çatlak-öncesi?) mobware DLL — en yüksek öncelik'},
        {'kaynak': 'elitepvpers — [RELEASE] Mobware Multihack - GF (5149223)',
         'url': 'https://www.elitepvpers.com/forum/metin2-hacks-bots-cheats-exploits-macros/5149223-release-mobware-multihack-gf.html',
         'durum': 'Cloudflare insan doğrulaması',
         'deger': 'MOB orijinal eki + sürüm geçmişi'},
        {'kaynak': 'elitepvpers — [RODNIA] Singularity Multihack (5248669)',
         'url': 'https://www.elitepvpers.com/forum/metin2-hacks-bots-cheats-exploits-macros/5248669-free-release-rodnia-singularity-multihack.html',
         'durum': 'Cloudflare insan doğrulaması',
         'deger': 'SING orijinal eki ("Xenos ile enjekte" talimatı — host = oyun istemcisi)'},
        {'kaynak': 'metin2hub — MOBWARE UPDATED (3096)',
         'url': 'https://metin2hub.com/threads/mobware-updated-only-gameforge.3096',
         'durum': 'Cloudflare',
         'deger': 'MOB güncel sürüm ailesi'},
        {'kaynak': 'archive.org — Metin2 Client Collection (metin2-clients, 94.9GB, 111 istemci)',
         'url': 'https://archive.org/details/metin2-clients',
         'durum': 'Koleksiyon VAR; sandbox ağından doğrudan erişim reddedildi (bağlantı refused)',
         'deger': 'HOST EXE (metin2client.bin) kaynağı — 2005-2023 arası; '
                  'MOB hedefi için 2023 SetupFull stub var (572KB çevrimiçi kurucu); '
                  'SING hedefi (Rodnia) koleksiyonda YOK'},
        {'kaynak': 'metin2.download / metin2.dev Official Client Collection',
         'url': 'https://metin2.dev/topic/23501-official-client-collection',
         'durum': 'Cloudflare',
         'deger': 'GF istemci binarileri (MOB hedefi için sürüm eşleştirme)'},
    ],
    'operator_alisveris_listesi': [
        '1) UC oturumuyla mobware-metin2.dll (id=40993) indir → upload/',
        '2) elitepvpers oturumuyla Singularity (5248669) + Mobware (5149223) ekleri → upload/',
        '3) GF 2023 istemcisi (metin2.download veya Gameforge kurucusu) — metin2client.bin çıkar '
        '(MOB el-sıkışması 0x042bb869 = 0x400000+0x2bb869 sürüm-duyarlı)',
        '4) Rodnia istemcisi (rodnia.to / Discord) — SING el-sıkışma adresinin sürüm eşleşmesi',
    ],
    'not': 'Host EXE bulunduğunda ilk işlem: 0x42bb869 (VE 0x4xxxxxx bölgesi) statik analiz — '
           'el-sıkışma protokolünün host tarafı (V388 mini-host bulgusunun tamamlayıcısı). '
           'Sürüm eşleşmesi kritik: yanlış sürümde 0x2bb869 anlamsız bayta düşer.',
}

# ================= GÖREV 5: SÜTUN DÜZELTMESİ DENETİMİ =================
denetim = {
    'duzeltme': 'tamiz sütunları (kaynak): insn, eip, eax, ebx, ecx, edx, esi, edi, ESP, EBP — '
                'v413_6a p[7]=EBP/p[8]=ESP etiketlemesi TERSDİ (V414 bulgusu)',
    'etkilenen_betikler': [
        {'betik': 'v413_6a_vm_adimlar.py',
         'etki': 'etiket kaynağı — "ESP=akış imleci" iddiası aslında EBP=VIP, '
                 '"EBP=VM yığın" aslında ESP=gerçek yığın',
         'hukum': 'MEKANİZM Doğru, YAZMAÇ ADI düzeltildi — türevler yeniden okunmalı'},
        {'betik': 'v413_1f_fetch_envanter.py',
         'etki': "unpack edi/ebp/esp sırası — ebp/esp değerleri takas",
         'hukum': 'fetch envanteri ESI/EDI tabanlıydı; EBP/ESP alanları etiket-dışı — sonuçlar ayakta'},
        {'betik': 'v413_1g_fetch_mekanizma.py',
         'etki': '"ESP = akış imleci (0x10702f55)" dersi — değer aslında EBP',
         'hukum': 'mekanizma (imleç-yazmacı + [reg+idx] fetch) doğru; imleç yazmacı EBP olarak düzeltildi'},
        {'betik': 'v413_6c_adim_semantik.py',
         'etki': "IMLEC olayları 'esp,ecx' olarak etiketlendi — talimatlar aslında add ebp,ecx",
         'hukum': 'IMLEC olay akışı geçerli (VIP ilerlemesi); yazmaç etiketi düzeltildi'},
        {'betik': 'v412_1g/1h/1j',
         'etki': 'keşif çıktılarındaki EBP=/ESP= etiketleri takas',
         'hukum': 'nicel sonuçlara (ring/EIP analizi) etki etmedi — yalnız çıktı etiketleri'},
        {'betik': 'v414_1b_yuruyus_akisi.py',
         'etki': "REG_IDX 'ebp':7/'esp':8 — takas",
         'hukum': 'ETKİSİZ: 360 fetchin TAMAMI ESI-tabanlı (v415 programatik teyit) — '
                  'EA hesapları doğru'},
        {'betik': 'v414_1a_hukum_zinciri.py',
         'etki': "regs[7] 'ebp' olarak okundu",
         'hukum': 'ETKİSİZ: değerler yerinde doğrulandı — hüküm anında EBP=0x10bca97f, '
                  'ESP=0x002f705c, iniş 0x106da258 (v415 yerinde yeniden okuma)'},
    ],
    'v415_yerinde_dogrulama': {
        'hukum_penceresi': '#128,096,435-465 doğru sütunlarla yeniden okundu: '
                           'EBP=0x10bca97f (VIP) → add ebp,ecx → EBP=0x106da258 (FAIL iniş) — '
                           'V414 rapor değerlerinin tamamı geçerli',
        'v415_motor': 'doğru sütunlarla: 360/360 delta keylog birebir + k=0xf3faa6e0 birebir',
        'genel_hukum': 'Etiket hatası KOPYALAMA kaynaklıydı (v413_6a); tüm NİCEL sonuçlar '
                       '(deltalar, anahtarlar, inişler, VIP zincirleri) doğru yazmaç '
                       'değerleriyle üretilmişti — yalnız anlatı etiketleri düzeltildi',
    },
}

json.dump(av, open(f'{W}/v415_4a_av_raporu.json', 'w'), indent=1, ensure_ascii=False)
json.dump(denetim, open(f'{W}/v415_5a_sutun_denetimi.json', 'w'), indent=1, ensure_ascii=False)
print('→ v415_4a_av_raporu.json · v415_5a_sutun_denetimi.json')
