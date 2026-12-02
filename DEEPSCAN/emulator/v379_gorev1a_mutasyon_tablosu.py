#!/usr/bin/env python3
"""V379 Görev 1a: SİTE-SİTE MUTASYON TABLOSU — tam statik devirt motorunun temeli.
1.656 EBX-yazar sitenin her biri için:
  - yazmaç sınıfı (xor ebx,reg / mov ebx,reg / kısmi / başka)
  - GERİYE TILING disassembly ile delta-yazmacın boru hattı (rol/add/ror/not/bswap/...)
  - kaynağın yüklenmesi (mov reg,[esi] vb.)
Çıktı: v379_mutasyon_tablosu.json (site → pipeline spec) + istatistik.
Yöntem: Y97 (geriye-tiling pipeline çıkarımı)."""
import json, struct, re
from capstone import Cs, CS_ARCH_X86, CS_MODE_32
from collections import Counter

WORK = '/home/z/my-project/work'
BASE = 0x10000000
M32 = 0xFFFFFFFF

class PE:
    def __init__(self, yol):
        self.img = open(yol, 'rb').read()
        e_lfanew = struct.unpack('<I', self.img[0x3C:0x40])[0]
        nsec = struct.unpack('<H', self.img[e_lfanew+6:e_lfanew+8])[0]
        opt_size = struct.unpack('<H', self.img[e_lfanew+20:e_lfanew+22])[0]
        sec_off = e_lfanew + 24 + opt_size
        self.bolumler = []
        for i in range(nsec):
            s = self.img[sec_off + 40*i:sec_off + 40*i + 40]
            vsize, vaddr, rsize, raddr = struct.unpack('<IIII', s[8:24])
            self.bolumler.append((vaddr, vsize, raddr, rsize))
    def bayt(self, adres, n=16):
        rva = adres - BASE
        for vaddr, vsize, raddr, rsize in self.bolumler:
            if vaddr <= rva < vaddr + max(vsize, rsize):
                d = rva - vaddr
                if d + n <= rsize:
                    return self.img[raddr+d:raddr+d+n]
                return self.img[raddr+d:raddr+rsize] if d < rsize else None
        return None

mob = PE(f'{WORK}/binaries/metin2-mobware-v3.UNPACKED.dll')
md = Cs(CS_ARCH_X86, CS_MODE_32)
md.detail = False

kl = json.load(open(f'{WORK}/v377/v377b_keylog.json'))
yazar_sayac = Counter(r[1] for r in kl)
print(f"{len(yazar_sayac)} benzersiz yazar EIP (toplam {len(kl)} EBX güncellemesi)")

# ---------- boru hattı op ayrıştırıcı ----------
def op_ayristir(insn):
    """Bir talimatı (reg hedefli) pipeline op'una çevir. None = alakasız/bilinmeyen."""
    m, op = insn.mnemonic, insn.op_str
    parts = [p.strip() for p in op.split(',')]
    if m in ('rol','ror','shl','shr','sar') and len(parts)==2:
        return (m, parts[0], int(parts[1]) if parts[1].isdigit() else None)
    if m == 'bswap':
        return (m, parts[0], None)
    if m in ('not','neg','inc','dec'):
        return (m, parts[0], None)
    if m in ('add','sub','xor','and','or') and len(parts)==2:
        if parts[1].startswith('0x') or parts[1].lstrip('-').isdigit():
            return (m, parts[0], int(parts[1], 16) if parts[1].startswith('0x') else int(parts[1]))
        return (m, parts[0], parts[1])   # reg,reg
    if m == 'imul' and len(parts)==2:    # imul reg, imm
        if parts[1].startswith('0x') or parts[1].lstrip('-').isdigit():
            return (m, parts[0], int(parts[1], 16) if parts[1].startswith('0x') else int(parts[1]))
    if m == 'lea' and len(parts)==2:
        return (m, parts[0], parts[1])   # lea reg,[expr] — ayrı işlenir
    return None

def lea_analiz(expr):
    """lea reg,[reg+disp] → add; lea reg,[reg*s+disp] → shift+add."""
    mm = re.match(r'\[(\w+)(?:\*(\d))?(?:\s*([+-])\s*(0x[0-9a-f]+|\d+))?\]', expr.replace(' ',''))
    if not mm: return None
    taban, sc, isrt, disp = mm.group(1), mm.group(2), mm.group(3), mm.group(4)
    ops = []
    if sc:
        sh = {2:1,4:2,8:3}.get(int(sc))
        if sh is None: return None
        ops.append(('shl', taban, sh))
    if disp:
        d = int(disp, 16) if disp.startswith('0x') else int(disp)
        if isrt == '-': d = (-d) & M32
        ops.append(('add', taban, d & M32))
    return ops

# ---------- geriye tiling ----------
def geri_tiling(eip, delta_reg, derinlik=40):
    """eip'e TAM ulaşan en uzun düzgün decoding zincirini bul (başlangıçları dene)."""
    blob = mob.bayt(eip - derinlik, derinlik + 12)
    if blob is None or len(blob) < derinlik:
        blob = mob.bayt(eip - derinlik, derinlik) or b''
        if not blob: return None
        derinlik = len(blob)
    en_iyi = None
    for start in range(derinlik):
        off = start; zincir = []
        ok = True
        while off < derinlik:
            sub = blob[off:derinlik+12]
            try:
                insn = next(md.disasm(sub, eip - derinlik + off))
            except StopIteration:
                ok = False; break
            zincir.append(insn)
            off += insn.size
            if off == derinlik:
                break
        if ok and off == derinlik and zincir:
            if en_iyi is None or len(zincir) > len(en_iyi):
                en_iyi = zincir
    return en_iyi

# ---------- ana döngü ----------
tablo = {}
istatistik = Counter()
for eip in sorted(yazar_sayac):
    b = mob.bayt(eip, 10)
    if b is None:
        tablo[eip] = {'sinif': 'IMAJ-DIŞI', 'adet': yazar_sayac[eip]}; istatistik['imaj-dışı'] += 1; continue
    try:
        yaz = next(md.disasm(b, eip))
    except StopIteration:
        tablo[eip] = {'sinif': 'ÇÖZÜLEMEDİ', 'adet': yazar_sayac[eip]}; istatistik['çözülemedi'] += 1; continue
    m, op = yaz.mnemonic, yaz.op_str
    parts = [p.strip() for p in op.split(',')]
    kayit = {'adet': yazar_sayac[eip], 'insn': f"{m} {op}"}

    # --- yazıcı sınıfı ---
    delta_reg = None
    if m == 'xor' and parts[0] == 'ebx' and parts[1] not in ('ebx',):
        delta_reg = parts[1]
        kayit['sinif'] = 'xor-temiz'
    elif m == 'mov' and parts[0] == 'ebx' and len(parts) == 2 and not parts[1].startswith('0x'):
        kayit['sinif'] = 'mov-reset'
    elif m == 'mov' and parts[0] == 'ebx':
        kayit['sinif'] = 'mov-imm'
    elif m in ('not','neg') and parts[0] == 'ebx':
        kayit['sinif'] = f'{m}-ebx'
    elif 'ebx' in op:
        kayit['sinif'] = 'kısmi'
    else:
        kayit['sinif'] = 'dolaylı'   # ebx yazmaç değil ama EBX değişti (ör. bellek üzerinden)

    # --- boru hattı çıkarımı (xor-temiz için) ---
    if delta_reg:
        zincir = geri_tiling(eip, delta_reg)
        boru = []
        kaynak = None
        if zincir:
            for insn in zincir[:-1]:   # son talimat = yazıcının kendisi
                t, o = insn.mnemonic, insn.op_str
                ps = [p.strip() for p in o.split(',')]
                # sadece delta_reg'i etkileyen op'lar
                hedef_reg = ps[0] if ps else ''
                if hedef_reg != delta_reg: 
                    # kaynak yükleme? mov delta_reg,[esi] / movzx vb.
                    if t in ('mov','movzx','movsx') and ps and ps[0] == delta_reg:
                        kaynak = f"{t} {o}"
                    continue
                if t == 'lea':
                    ao = lea_analiz(o)
                    if ao: boru.extend(ao)
                    continue
                a = op_ayristir(insn)
                if a and (a[2] is not None or a[0] in ('not','neg','bswap')):
                    if a[0] in ('inc','dec'):  # inc/dec → add ±1
                        boru.append(('add', delta_reg, 1 if a[0]=='inc' else M32))
                    else:
                        boru.append(a)
                elif a and a[2] is None:
                    boru.append(('BİLİNMEYEN-ROT', t, o))
        kayit['boru'] = boru
        kayit['kaynak'] = kaynak
        if boru:
            istatistik['boru-çıkarıldı'] += 1
        else:
            istatistik['boru-yok(düz-xor)'] += 1
    istatistik[kayit['sinif']] += 1
    tablo[eip] = kayit

# ---------- rapor ----------
print("\n=== YAZICI SINIFLARI ===")
for s, n in istatistik.most_common():
    print(f"  {n:5d}× {s}")

# boru hattı uzunluk ve op dağılımı
uzunluk = Counter()
op_hist = Counter()
tam_boru = 0
for eip, k in tablo.items():
    if k.get('boru') is not None and len(k['boru'])>0:
        uzunluk[len(k['boru'])] += 1
        tam_boru += 1
        for op in k['boru']:
            op_hist[op[0]] += 1
print(f"\n=== BORU HATTI (tam çıkarılan: {tam_boru}) ===")
print("uzunluk dağılımı:", dict(sorted(uzunluk.items())))
print("op histogramı:", dict(op_hist.most_common()))

# tam çevrilebilir mi (her op sayısal argümanlı)?
cevrilebilir = 0
ornekler = []
for eip, k in sorted(tablo.items()):
    if not k.get('boru'): continue
    ok = all(op[0] in ('rol','ror','shl','shr','sar','add','sub','xor','and','or','not','neg','bswap','imul') and
             (op[0] in ('not','neg','bswap') or (op[2] is not None and not isinstance(op[2], str)))
             for op in k['boru'])
    if ok:
        cevrilebilir += 1
        if len(ornekler) < 8 and len(k['boru']) >= 2:
            ornekler.append((eip, k['insn'], k['boru'], k.get('kaynak')))
print(f"\nTAM ÇEVRİLEBİLİR (mutate_site lambda üretilebilir): {cevrilebilir}")
print("\nörnekler:")
for eip, insn, boru, kaynak in ornekler:
    print(f"  0x{eip:08x}: {insn}  ← boru {boru}  kaynak={kaynak}")

json.dump({'tablo': {str(k): v for k, v in tablo.items()},
           'istatistik': dict(istatistik),
           'op_histogram': dict(op_hist),
           'cevrilebilir': cevrilebilir},
          open(f'{WORK}/v379/v379_mutasyon_tablosu.json', 'w'))
print(f"\n→ v379/v379_mutasyon_tablosu.json yazıldı")
