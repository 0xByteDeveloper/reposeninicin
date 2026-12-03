#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V390-1a: UZAK-ZİNCİR KUYRUK KATALOĞU + MUTLAK-VIP ÇAPALARI + 0x105cd000
TABLOSU. (v2 — yürüyüş ilerleme hatası düzeltildi, EBP işleyicileri öne alındı,
tablo statik-dosya/demp ayrımı yapıldı)"""
import json, re, struct
from collections import Counter
import capstone
import pefile

WORK = '/home/z/my-project/work'
BASE = 0x10000000
M32 = 0xFFFFFFFF
DOSYA = f'{WORK}/binaries/metin2-mobware-v3.UNPACKED.dll'
DOSYA_B = open(DOSYA, 'rb').read()
DUMP = open(f'{WORK}/v378/sing_runtime_dump.bin', 'rb').read()

_pe = pefile.PE(DOSYA)
R1_VA, R1_VSZ, R1_PTR, R1_RSZ = None, None, None, None
for s in _pe.sections:
    if s.Name.decode().rstrip('\0') == '.retard1':
        R1_VA, R1_VSZ, R1_PTR, R1_RSZ = (s.VirtualAddress, s.Misc_VirtualSize,
                                         s.PointerToRawData, s.SizeOfRawData)
R1_LO = BASE + R1_VA
R1_HI = min(BASE + R1_VA + R1_VSZ, BASE + len(DUMP))


def statik_dword(va):
    """UNPACKED dosyanın .retard1 raw'ından dword (statik görüntü)."""
    return struct.unpack('<I', DOSYA_B[R1_PTR + va - R1_LO:R1_PTR + va - R1_LO + 4])[0]


def dump_dword(va):
    return struct.unpack('<I', DUMP[va - BASE:va - BASE + 4])[0]


RAP, SONUC = [], {}


def R(s):
    print(s, flush=True)
    RAP.append(s)


md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
md.detail = False
_dis_cache = {}


def insn_ala(va):
    if va in _dis_cache:
        return _dis_cache[va]
    for i in md.disasm(DUMP[va - BASE:va - BASE + 16], va):
        r = (i.mnemonic, i.op_str, i.size)
        break
    else:
        r = None
    if len(_dis_cache) > 500_000:
        _dis_cache.clear()
    _dis_cache[va] = r
    return r


site_tablo = json.load(open(f'{WORK}/v380/v389_site_boru.json'))['tablo']
add_index = {}
for k, v in site_tablo.items():
    if v['add_eip']:
        add_index[int(v['add_eip'], 16)] = k

uzak = {k: v for k, v in site_tablo.items() if v['kuyruk'] == 'uzak-zincir'}
R(f'A) UZAK-ZİNCİR KUYRUK KATALOĞU — {len(uzak)} site')

IMM_RE = re.compile(r'^(0x[0-9a-f]+|\d+)$')
JMP_RE = re.compile(r'^0x[0-9a-f]+$')
LEA_ESP_RE = re.compile(r'^(e(?:ax|bx|cx|dx|si|di)), \[esp ([+-]) (0x[0-9a-f]+|\d+)\]$')
LEA_EBP_ABS = re.compile(r'^ebp, \[(0x[0-9a-f]+)\]$')
LEA_EBP_REL = re.compile(r'^ebp, \[ebp ([+-]) (0x[0-9a-f]+|\d+)\]$')
LEA_ESI_REL = re.compile(r'^(esi|edi), \[(esi|edi) ([+-]) (0x[0-9a-f]+|\d+)\]$')
REGS = ('eax', 'ebx', 'ecx', 'edx', 'esi', 'edi', 'ebp', 'esp')


def kuyruk_yuru(add_eip, Rg, maks_adim=900, maks_ziplama=90):
    """add ebp,Rg'den terminal'e statik yürüyüş. Her işleyici va'yı ilerletir."""
    va = add_eip
    ins = insn_ala(va)
    if not ins or not (ins[0] == 'add' and ins[1] == f'ebp, {Rg}'):
        return None
    va += ins[2]
    sabitler, ic_ice, kararlar = [], [], []
    esi_net = 0
    ebp_sinif = 'const'
    sabit_toplam = 0
    reg_sinif = {'esi': 'stream', 'edi': 'stream', 'esp': 'stack', 'ebp': 'vip'}
    yigin = []
    ziplama = adim = jcc_say = 0
    bekleyen = None
    while adim < maks_adim and ziplama < maks_ziplama:
        ins = insn_ala(va)
        if not ins:
            return {'durum': 'cozulemedi', 'neden': 'insn-yok', 'adim': adim}
        mn, ops, boy = ins
        adim += 1
        nxt = va + boy
        # ---------- terminal ----------
        if mn == 'jmp' and ops == 'ebp':
            return {'durum': 'cozuldu', 'kuyruk_tip': 'jmp-ebp', 'kuyruk_eip': va,
                    'sabitler': sabitler, 'sabit_toplam': sabit_toplam,
                    'ic_ice': ic_ice, 'esi_net': esi_net, 'ebp_sinif': ebp_sinif,
                    'adim': adim, 'jcc': jcc_say, 'kararlar': kararlar}
        if mn == 'push' and ops == 'ebp':
            i2 = insn_ala(nxt)
            if i2 and i2[0] == 'ret':
                return {'durum': 'cozuldu', 'kuyruk_tip': 'push-ebp-ret',
                        'kuyruk_eip': va, 'sabitler': sabitler,
                        'sabit_toplam': sabit_toplam, 'ic_ice': ic_ice,
                        'esi_net': esi_net, 'ebp_sinif': ebp_sinif,
                        'adim': adim, 'jcc': jcc_say, 'kararlar': kararlar}
        # ---------- dallanmalar ----------
        if mn == 'jmp':
            if not JMP_RE.match(ops):
                return {'durum': 'cozulemedi', 'neden': f'jmp {ops}', 'adim': adim,
                        'kuyruk_eip': va, 'ic_ice': ic_ice, 'sabitler': sabitler}
            va = int(ops, 16)
            if not (R1_LO <= va < R1_HI):
                return {'durum': 'cozulemedi', 'neden': 'jmp-disari', 'adim': adim,
                        'ic_ice': ic_ice, 'sabitler': sabitler}
            ziplama += 1
            continue
        if mn in ('ret', 'retf', 'iret', 'hlt', 'int3', 'ud2', 'syscall', 'sysenter'):
            return {'durum': 'cozulemedi', 'neden': mn, 'adim': adim,
                    'kuyruk_eip': va, 'ic_ice': ic_ice, 'sabitler': sabitler}
        if mn.startswith('j'):
            jcc_say += 1
            if bekleyen and JMP_RE.match(ops):
                tur = bekleyen
                alinir = mn in ('ja', 'jae', 'jg', 'jge', 'jnbe', 'jnb')
                alinmaz = mn in ('jb', 'jbe', 'jl', 'jle', 'jnae', 'jna')
                if tur == 'above' and alinir:
                    kararlar.append((hex(va), mn, 'kesin-alindi'))
                    va = int(ops, 16)
                    ziplama += 1
                    bekleyen = None
                    continue
                if tur == 'below' and alinmaz:
                    kararlar.append((hex(va), mn, 'kesin-alinmadi'))
                    bekleyen = None
                    va = nxt
                    continue
            va = nxt
            bekleyen = None
            continue
        # ---------- EBP (genel aritmetikten ÖNCE) ----------
        if mn in ('add', 'sub') and ops.startswith('ebp, '):
            arg = ops[5:].strip()
            if IMM_RE.match(arg):
                v = int(arg, 0) * (1 if mn == 'add' else -1)
                sabitler.append((hex(va), mn, v))
                sabit_toplam += v
            elif va in add_index:
                ic_ice.append(add_index[va])
                ebp_sinif = 'dinamik' if ebp_sinif == 'const' else ebp_sinif
            else:
                ebp_sinif = 'dinamik'
                sabitler.append((hex(va), f'add-ebp-{arg}', None))
            va = nxt
            continue
        if mn in ('inc', 'dec') and ops == 'ebp':
            v = 1 if mn == 'inc' else -1
            sabitler.append((hex(va), mn, v))
            sabit_toplam += v
            va = nxt
            continue
        if mn == 'xchg' and 'ebp' in ops:
            ebp_sinif = 'ezildi'
            va = nxt
            continue
        if mn == 'mov' and ops.startswith('ebp, '):
            arg = ops[5:].strip()
            if arg == 'esp':
                ebp_sinif = 'stack'
                sabitler.append((hex(va), 'mov-ebp-esp', None))
            elif IMM_RE.match(arg):
                ebp_sinif = 'anchor'
                sabitler.append((hex(va), 'mov-ebp-imm', int(arg, 0)))
            else:
                ebp_sinif = 'ezildi'
                sabitler.append((hex(va), 'mov-ebp', arg))
            va = nxt
            continue
        if mn == 'lea' and ops.startswith('ebp, '):
            m = LEA_EBP_ABS.match(ops)
            if m:
                sabitler.append((hex(va), 'lea-ebp-abs', int(m.group(1), 16)))
                ebp_sinif = 'anchor'
                va = nxt
                continue
            m = LEA_EBP_REL.match(ops)
            if m:
                v = int(m.group(2), 0) * (1 if m.group(1) == '+' else -1)
                sabitler.append((hex(va), 'lea', v))
                sabit_toplam += v
                va = nxt
                continue
            ebp_sinif = 'ezildi'
            va = nxt
            continue
        # ---------- ESI/EDI izleme ----------
        if mn in ('inc', 'dec') and ops in ('esi', 'edi'):
            if ops == 'esi' and esi_net is not None:
                esi_net += 1 if mn == 'inc' else -1
            va = nxt
            continue
        if mn in ('add', 'sub') and ops[:4] in ('esi,', 'edi,'):
            if ops[:3] == 'esi':
                arg = ops[5:].strip()
                if esi_net is not None and IMM_RE.match(arg):
                    esi_net += int(arg, 0) * (1 if mn == 'add' else -1)
                elif not IMM_RE.match(arg):
                    esi_net = None
            va = nxt
            continue
        if mn == 'lea':
            m = LEA_ESI_REL.match(ops)
            if m:
                if m.group(1) == 'esi' and m.group(2) == 'esi' and esi_net is not None:
                    esi_net += int(m.group(4), 0) * (1 if m.group(3) == '+' else -1)
                va = nxt
                continue
        if mn == 'push' and ops in REGS:
            yigin.append(ops)
            va = nxt
            continue
        if mn == 'pop' and ops in REGS:
            if ops == 'esi':
                if esi_net is not None:
                    if 'esi' in yigin:
                        yigin.remove('esi')
                    else:
                        esi_net = None
            elif ops == 'ebp' and ebp_sinif == 'stack':
                ebp_sinif = 'ezildi'
            va = nxt
            continue
        if (mn in ('mov', 'xchg')) and re.match(r'^(esi|edi), ', ops):
            esi_net = None
            va = nxt
            continue
        # ---------- sınıf izleme / bayrak ----------
        if mn == 'mov' and ops.endswith(', esp') and ops.count(', ') == 1:
            hedef = ops.split(', ')[0]
            if hedef in ('eax', 'ebx', 'ecx', 'edx'):
                reg_sinif[hedef] = 'stackish'
            va = nxt
            continue
        if mn == 'lea':
            m = LEA_ESP_RE.match(ops)
            if m and m.group(1) in ('eax', 'ebx', 'ecx', 'edx'):
                reg_sinif[m.group(1)] = 'stackish'
            va = nxt
            continue
        if mn == 'cmp':
            bekleyen = None
            parca = [p.strip() for p in ops.split(', ')]
            if len(parca) == 2:
                s0 = reg_sinif.get(parca[0], '?')
                s1 = reg_sinif.get(parca[1], '?')
                if 'stream' in (s0, s1) and 'stackish' in (s0, s1):
                    bekleyen = 'above' if s0 == 'stream' else 'below'
            va = nxt
            continue
        if mn == 'test':
            bekleyen = None
            va = nxt
            continue
        if mn in ('and', 'or', 'xor', 'add', 'sub', 'adc', 'sbb') and ops.count(', ') == 1:
            bekleyen = None
            parca = [p.strip() for p in ops.split(', ')]
            if len(parca) == 2 and parca[0] == parca[1] and mn == 'xor':
                reg_sinif[parca[0]] = 'sifir'
            elif len(parca) == 2:
                # sınıf aktarımı: dst := src sınıfı (kaynak sınıflıysa)
                if parca[1] in reg_sinif and parca[0] in ('eax', 'ebx', 'ecx', 'edx'):
                    reg_sinif[parca[0]] = reg_sinif[parca[1]]
                elif parca[0] in ('eax', 'ebx', 'ecx', 'edx'):
                    reg_sinif.pop(parca[0], None)
            va = nxt
            continue
        if mn == 'mov' and ops.count(', ') == 1:
            parca = [p.strip() for p in ops.split(', ')]
            if len(parca) == 2:
                hedef, kaynak = parca
                if hedef in ('eax', 'ebx', 'ecx', 'edx'):
                    if kaynak in reg_sinif:
                        reg_sinif[hedef] = reg_sinif[kaynak]
                    else:
                        reg_sinif.pop(hedef, None)
            va = nxt
            continue
        if mn.startswith('rep') or mn in ('movsb', 'movsw', 'movsd', 'stosb', 'lodsb'):
            esi_net = None
            va = nxt
            continue
        va = nxt
    return {'durum': 'limit', 'adim': adim, 'ic_ice': ic_ice, 'sabitler': sabitler}


katalog, durum_say, terminal_say = {}, Counter(), Counter()
for k, v in uzak.items():
    sonuc = kuyruk_yuru(int(v['add_eip'], 16), v['R'])
    katalog[k] = sonuc if sonuc else {'durum': 'hata'}
    durum_say[katalog[k]['durum']] += 1
    if katalog[k]['durum'] == 'cozuldu':
        terminal_say[(katalog[k]['kuyruk_tip'], katalog[k]['kuyruk_eip'])] += 1
cozuldu = [k for k in katalog if katalog[k]['durum'] == 'cozuldu']
sabitli = [k for k in cozuldu if katalog[k]['sabitler']]
iciceli = [k for k in cozuldu if katalog[k]['ic_ice']]
dinamik_ebp = [k for k in cozuldu if katalog[k]['ebp_sinif'] != 'const']
kararli = [k for k in cozuldu if any(kd[2].startswith('kesin') for kd in katalog[k]['kararlar'])]
esi_iz = [k for k in cozuldu if katalog[k]['esi_net'] is not None]
R(f'   çözüldü: {len(cozuldu)}/{len(uzak)} · durumlar: {dict(durum_say)}')
R(f'   terminal yakınsaması (tip,eip) en sık 8: '
  + ', '.join(f'({t[0]},0x{t[1]:x})×{c}' for t, c in terminal_say.most_common(8)))
R(f'   sabit-katkılı kuyruk: {len(sabitli)} · iç-içe δ-segmentli: {len(iciceli)} '
  f'· EBP sabit-dışı sınıf: {len(dinamik_ebp)} · kesin-jcc kararlı: {len(kararli)} '
  f'· ESI izlenebilir: {len(esi_iz)}')
sabit_dag = Counter(len(katalog[k]['sabitler']) for k in cozuldu)
R(f'   kuyruk-başı sabit sayısı dağılımı: {dict(sorted(sabit_dag.items()))}')
ic_ice_toplam = sum(len(katalog[k]['ic_ice']) for k in cozuldu)
R(f'   iç-içe segment toplamı: {ic_ice_toplam} (VIP-birikimli dispatch kanıtı)')
ebp_sinif_dag = Counter(katalog[k]['ebp_sinif'] for k in cozuldu)
R(f'   EBP sınıf dağılımı: {dict(ebp_sinif_dag)}')
for k in [x for x in sabitli[:3]]:
    R(f'     sabitli örnek {k}: {json.dumps(katalog[k], ensure_ascii=False)[:220]}')
SONUC['uzak_zincir'] = {
    'site': len(uzak), 'cozuldu': len(cozuldu), 'durumlar': dict(durum_say),
    'terminal_en_sik': [[t[0], hex(t[1]), c] for t, c in terminal_say.most_common(10)],
    'sabitli': len(sabitli), 'ic_iceli': len(iciceli), 'ic_ice_toplam': ic_ice_toplam,
    'ebp_dinamik_sinif': len(dinamik_ebp), 'kesin_jcc_kararli': len(kararli),
    'esi_izlenebilir': len(esi_iz), 'ebp_sinif_dagilim': dict(ebp_sinif_dag)}
json.dump(katalog, open(f'{WORK}/v380/v390_uzak_zincir.json', 'w'),
          indent=1, ensure_ascii=False)

# ---------- B) MUTLAK-VIP ÇAPALARI ----------
R('')
R('B) MUTLAK-VIP ÇAPALARI — .retard1 tam süpürme (skipdata)')
capa_lea, capa_movesp = [], []
md_swp = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
md_swp.skipdata = True
for i in md_swp.disasm(DUMP[R1_VA:R1_HI - BASE], R1_LO):
    t = f'{i.mnemonic} {i.op_str}'
    m = re.match(r'^lea ebp, \[(0x[0-9a-f]+)\]$', t)
    if m:
        capa_lea.append((i.address, int(m.group(1), 16)))
    if t == 'mov ebp, esp':
        capa_movesp.append(i.address)
kendi = [(a, imm) for a, imm in capa_lea if imm == a]
# kod-doğrulama: uzak-zincir çözülen yürüyüşlerde görülen lea-ebp-abs sayısı
yuruyus_capa = Counter()
for k in cozuldu:
    for e in katalog[k]['sabitler']:
        if e[1] in ('lea-ebp-abs', 'mov-ebp-imm', 'mov-ebp-esp'):
            yuruyus_capa[e[1]] += 1
R(f'   lea ebp,[imm]: {len(capa_lea)} · KENDİ-ADRESİNE eşiti (lea ebp,[$]): {len(kendi)}'
  f' → {[hex(a) for a, _ in kendi]}')
R(f'   mov ebp,esp (aday): {len(capa_movesp)} · uzak-zincir yürüyüşlerinde görülen '
  f'çapa/stack yazımları: {dict(yuruyus_capa)}')
istisna_lea = [0x1061a316, 0x10bb2287, 0x10bd0c74]
eslesen = [hex(a) for a in istisna_lea if any(c[0] == a for c in capa_lea)]
R(f"   ring'de yürütülen mutlak-çapalar statik envanterde: {eslesen}")
SONUC['capalar'] = {'lea_ebp_imm': len(capa_lea), 'kendi_adresine': len(kendi),
                    'kendi_adresler': [hex(a) for a, _ in kendi],
                    'mov_ebp_esp_aday': len(capa_movesp),
                    'yurutulen_lea_statikte': eslesen,
                    'yuruyus_capa_yazimlari': dict(yuruyus_capa)}

# ---------- C) 0x105cd000 TABLOSU ----------
R('')
R('C) 0x105cd000 GÖSTERİCİ TABLOSU — anatomisi ve tüketim sırası')
T0, T1 = 0x105cd000, 0x105cd0a4


def isim_oku(rva):
    va = BASE + rva
    if not (R1_LO <= va < R1_HI - 64):
        return None
    b = DUMP[va - BASE:va - BASE + 64]
    if b[:2] == b'\x00\x00':
        b = b[2:]
    s = b.split(b'\x00')[0]
    try:
        t = s.decode('ascii')
        return t if 2 < len(t) < 48 and all(32 <= ord(c) < 127 for c in t) else None
    except Exception:
        return None


slotlar = []
for ofs in range(0, T1 - T0, 4):
    a = T0 + ofs
    fv, dv = statik_dword(a), dump_dword(a)
    isim = isim_oku(fv) if fv else None
    slotlar.append({'slot': ofs // 4, 'adres': hex(a), 'statik_rva': hex(fv),
                    'isim': isim, 'runtime_stub': hex(dv),
                    'baglandi': fv != 0 and dv != fv})
dolu = [s for s in slotlar if s['statik_rva'] != '0x0']
bagli = [s for s in slotlar if s['baglandi']]
R(f"   41 slot · dolu (isim-RVA'lı): {len(dolu)} · bağlanmış: {len(bagli)}")
for s in dolu:
    R(f'     slot {s["slot"]:2d} [{s["adres"]}] {(s["isim"] or "?")!r:38s} -> '
      f'{s["runtime_stub"]}{"  BAĞLI" if s["baglandi"] else ""}')
# tüketim: img-okuma (tablo adresi okuma) + olay-yazma (tablo DEĞERİNİN yazılması)
kanal_dosya = [('v377a-okuma', f'{WORK}/v377/v377a_olay_okuma.json'),
               ('v377c-okuma', f'{WORK}/v377/v377c_olay_okuma.json'),
               ('v377d-okuma', f'{WORK}/v377/v377d_olay_okuma.json'),
               ('v378m-img', f'{WORK}/v378/v378m_img_okuma.json'),
               ('v376-mpiv1-yaz', f'{WORK}/v376/mpiv1_olay_yazma.json'),
               ('v377b-yaz', f'{WORK}/v377/v377b_olay_yazma.json'),
               ('v378a-yaz', f'{WORK}/v378/v378a_olay_yazma.json'),
               ('v378m-yaz', f'{WORK}/v378/v378m_olay_yazma.json')]
tuketim = {}
for et, p in kanal_dosya:
    try:
        d = json.load(open(p))
    except Exception:
        continue
    kayit = []
    for r in d:
        if not isinstance(r, (list, tuple)) or len(r) < 4:
            continue
        try:
            adr = int(r[1], 16)
            deger = int(r[3], 16) if isinstance(r[3], str) else None
        except Exception:
            continue
        if T0 <= adr < T1:
            kayit.append({'insn': r[0], 'tip': 'okuma', 'hedef': hex(adr)})
        elif deger is not None and T0 <= deger < T1:
            kayit.append({'insn': r[0], 'tip': 'deger-kullanimi', 'hedef': hex(deger)})
    if kayit:
        tuketim[et] = kayit
for et, kayit in tuketim.items():
    ilk = []
    for kk in kayit:
        if kk['hedef'] not in ilk:
            ilk.append(kk['hedef'])
    R(f'   {et}: {len(kayit)} kayıt · ilk-görülüş sırası: {ilk}')
# ring'de okuyucu eip (v378m penceresi içindekiler)
KAYIT_RE = re.compile(r'^#(\d+) 0x([0-9a-f]+): (.*)$')
satir = []
for line in open(f'{WORK}/v378/v378m_olay_ring.txt'):
    m = KAYIT_RE.match(line.strip())
    if m:
        satir.append((int(m.group(1)), int(m.group(2), 16), m.group(3).strip()))
idx = {s[0]: i for i, s in enumerate(satir)}
okuyucular = []
for kk in tuketim.get('v378m-img', []):
    i = idx.get(kk['insn'])
    if i is not None:
        for j in range(max(0, i - 3), min(len(satir), i + 2)):
            t = satir[j][2]
            if re.match(r'^mov e?(ax|bx|cx|dx|si|di), dword ptr \[0x105cd0', t):
                okuyucular.append((hex(satir[j][1]), t, kk['hedef']))
R(f'   ring-okuyucu talimatları: {okuyucular[:6]}')
SONUC['tablo_105cd000'] = {
    'dolu_slot': len(dolu), 'bagli': len(bagli), 'slotlar': slotlar,
    'tuketim': {et: v for et, v in tuketim.items()},
    'okuyucular': [[a, t] for a, t, _ in okuyucular]}
json.dump(SONUC['tablo_105cd000'], open(f'{WORK}/v380/v390_tablo_105cd000.json', 'w'),
          indent=1, ensure_ascii=False)

# statik referanslar
ref_say, ref_ornek = 0, []
for i in md_swp.disasm(DUMP[R1_VA:R1_HI - BASE], R1_LO):
    t = f'{i.mnemonic} {i.op_str}'
    if re.search(r'0x105cd0[0-9a-f]{2}', t):
        ref_say += 1
        if len(ref_ornek) < 12:
            ref_ornek.append((hex(i.address), t))
R(f'   .retard1 içinde tabloya statik referanslı talimat: {ref_say}')
for a, t in ref_ornek:
    R(f'     {a}: {t}')
SONUC['tablo_105cd000']['statik_referans'] = {'toplam': ref_say,
                                              'ornek': [[a, t] for a, t in ref_ornek]}
json.dump(SONUC, open(f'{WORK}/v380/v390_1a_sonuc.json', 'w'), indent=1, ensure_ascii=False)
R('')
R('→ work/v380/v390_uzak_zincir.json · v390_tablo_105cd000.json · v390_1a_sonuc.json')
