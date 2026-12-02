#!/usr/bin/env python3
"""V380 Analiz A (YENİDEN YAPILIYOR — yarıda kesilen oturumun doğrulaması):
Ring tabanlı AKIŞ analizi:
  A1) Yazarlar-arası glue kodu sınıflandırma (dispatch = jmp ebp / push ebp;ret / statik jmp / ja)
  A2) EBP→site determinizmi (V379'un '232 çakışma' bulgusunun artifakt olup olmadığı)
  A3) pushret hedef doğrulaması (hedef = EBP değeri, ret-sonrası ilk EIP)
  A4) ja talimatlarının envanteri + alınma oranları
Birincil veri: v378b ring (120k talimat) + v378b keylog. HİÇBİR eski türetim kullanılmıyor.
"""
import re, json
from collections import Counter, defaultdict

WORK = '/home/z/my-project/work'

def ring_oku(yol):
    kayit = []
    for l in open(yol, errors='replace'):
        m = re.match(r'#(\d+) (0x[0-9a-f]+): (.*)', l.strip())
        if m:
            kayit.append((int(m.group(1)), int(m.group(2), 16), m.group(3).strip()))
    return kayit

ring = ring_oku(f'{WORK}/v378/v378b_olay_ring.txt')
print(f"A0) ring: {len(ring)} talimat, #{ring[0][0]} → #{ring[-1][0]}")

kl = json.load(open(f'{WORK}/v378/v378b_keylog.json'))
print(f"A0) keylog: {len(kl)} yazar kaydı, #{kl[0][0]} → #{kl[-1][0]}")
print(f"     keylog kayıt formatı: [insn, writer_EIP, yeni_EBX, ESI, EBP]")
print(f"     ilk: {kl[0]}")
print(f"     EIP'ler: {hex(kl[0][1])} .. {hex(kl[-1][1])}")

# ---- A1: yazarlar-arası glue sınıflandırma ----
# ring'de yazar insn#'larını indeksle
ridx = {n: i for i, (n, a, t) in enumerate(ring)}
# keylog'daki yazarların ring'deki konumları (yalnız ring kapsamındakiler)
pos = []
for r in kl:
    if r[0] in ridx:
        pos.append((ridx[r[0]], r))
print(f"\nA1) ring kapsamındaki yazar sayısı: {len(pos)} / {len(kl)}")

# ardışık yazar çiftleri arasındaki glue kodu
glue_sekiller = Counter()
glue_ornekler = defaultdict(list)
ebp_hedef = {}     # ebp değeri -> [(handler_girişi, sonraki yazar EIP, insn#)]
ceb_atlamalar = []
for k in range(len(pos) - 1):
    i0, r0 = pos[k]
    i1, r1 = pos[k + 1]
    if i1 <= i0:
        continue
    aradaki = ring[i0 + 1:i1]
    # şekil imzası: mnemonic dizisi
    imza = tuple(t.split()[0] if t.split() else '?' for (_, _, t) in aradaki)
    glue_sekiller[imza] += 1
    if len(glue_ornekler[imza]) < 2:
        glue_ornekler[imza].append((r0[0], [f'{a:x}: {t}' for (n, a, t) in aradaki], r1[0]))
    # dispatch tespiti: son talimat jmp ebp / ret (push ebp; ret) / ja / jmp sabit
    ebp_val = r0[4]
    son = aradaki[-1] if aradaki else None
    if son:
        n_s, a_s, t_s = son
        m_jmp_ebp = (t_s == 'jmp ebp')
        m_ret = (t_s.startswith('ret'))
        m_ja = re.match(r'ja\b', t_s)
        m_jmp = re.match(r'jmp\s+(0x[0-9a-f]+)', t_s)
        hedef = None
        if m_jmp_ebp:
            hedef = ('jmp_ebp', ebp_val)
        elif m_ret and len(aradaki) >= 2 and aradaki[-2][2] == 'push ebp':
            hedef = ('pushret', ebp_val)
        elif m_ja:
            ceb_atlamalar.append((r0[0], a_s, t_s, aradaki[-2][2] if len(aradaki) >= 2 else ''))
            hedef = ('ja', None)
        elif m_jmp:
            hedef = ('jmp_sabit', int(m_jmp.group(1), 16))
        if hedef and hedef[0] in ('jmp_ebp', 'pushret'):
            # handler girişi = dispatch SONRASI ilk EIP (ring'de sonraki giriş)
            giris = ring[i1 - 1]  # sonraki yazardan hemen önce değil — dikkat
            # doğru: dispatch sonrası ilk EIP = ring[i0+1+len(aradaki)] konumundaki EIP
            idx_sonraki = i0 + 1 + len(aradaki)
            if idx_sonraki < len(ring):
                eip_giris = ring[idx_sonraki][1]
                ebp_hedef.setdefault(ebp_val, []).append((eip_giris, r1[1], r0[0]))

print(f"\nA1) glue şekil sayısı: {len(glue_sekiller)}")
for imza, c in glue_sekiller.most_common(12):
    print(f"   {c:5d}× {' ; '.join(imza) if imza else '(BOŞ)'}")

# ---- A2: EBP→site determinizmi ----
# EBP değeri -> handler girişi eşleşmesi (injective mi?) ve EBP -> sonraki-yazar-site
ebp_giris_cakisma = [v for v, lst in ebp_hedef.items() if len({x[0] for x in lst}) > 1]
ebp_site_cakisma = [v for v, lst in ebp_hedef.items() if len({x[1] for x in lst}) > 1]
print(f"\nA2) EBP→handler-girişi eşlemesi: {len(ebp_hedef)} benzersiz EBP değeri")
print(f"    EBP→giriş çakışan: {len(ebp_giris_cakisma)}")
print(f"    EBP→yazar-site çakışan: {len(ebp_site_cakisma)}")
for v in ebp_site_cakisma[:6]:
    print(f"      EBP={v:#x}: {[(hex(a), hex(b), n) for a, b, n in ebp_hedef[v]]}")

# invariant: EBP == handler girişi mi?
inv_ok = sum(1 for v, lst in ebp_hedef.items() if all(x[0] == v for x in lst))
print(f"\nA3) DEĞİŞMEZ 'EBP değeri = dispatch hedefi (handler girişi)': {inv_ok}/{len(ebp_hedef)}")
istisna = [(hex(v), [(hex(a), hex(b), n) for a, b, n in lst]) for v, lst in ebp_hedef.items() if not all(x[0] == v for x in lst)]
for v, lst in istisna[:8]:
    print(f"    İSTİSNA EBP={v}: {lst}")

# ---- A4: ja envanteri (ring geneli) ----
ja_kayit = [(n, a, t) for (n, a, t) in ring if re.match(r'ja\b', t)]
ja_siteler = Counter(a for (_, a, _) in ja_kayit)
print(f"\nA4) ring'deki ja talimatları: {len(ja_kayit)} adet, {len(ja_siteler)} benzersiz EIP")
for a, c in ja_siteler.most_common(10):
    ornek = next(t for (n, aa, t) in ja_kayit if aa == a)
    print(f"    {a:#x}: {c}×  {ornek}")

# ja hedefleri ve bağlam (öncesindeki cmp)
print(f"\nA4b) ja bağlamları (ja'dan önceki 2 talimat):")
gorulen = set()
for i, (n, a, t) in enumerate(ring):
    if re.match(r'ja\b', t) and a not in gorulen:
        gorulen.add(a)
        onceki = [f'{ring[j][1]:x}: {ring[j][2]}' for j in range(max(0, i - 3), i)]
        print(f"    {a:#x}: {t}")
        for s in onceki:
            print(f"        {s}")
        if len(gorulen) >= 12: break

# ---- ja alınma analizi: hedefe gidildi mi? ----
m = re.compile(r'ja\s+(0x[0-9a-f]+)')
alindi, alinmadi = 0, 0
ja_atlmayanlar = []
for i, (n, a, t) in enumerate(ring):
    mm = m.match(t)
    if mm and i + 1 < len(ring):
        hedef = int(mm.group(1), 16)
        if ring[i + 1][1] == hedef:
            alindi += 1
        else:
            alinmadi += 1
            ja_atlmayanlar.append((n, a, t, hex(ring[i + 1][1])))
print(f"\nA4c) ja alınma: {alindi} alındı / {alinmadi} alınmadı")
for x in ja_atlmayanlar[:10]:
    print(f"    ALINMADI #{x[0]} {x[1]:#x}: {x[2]} → sonraki EIP {x[3]}")

json.dump({
    'glue_sekiller': [{'imza': list(k), 'sayi': v} for k, v in glue_sekiller.most_common()],
    'ebp_benzersiz': len(ebp_hedef),
    'ebp_giris_cakisma': len(ebp_giris_cakisma),
    'ebp_site_cakisma': len(ebp_site_cakisma),
    'invariant_ok': inv_ok,
    'istisnalar': istisna[:10],
    'ja_siteler': {hex(a): c for a, c in ja_siteler.most_common()},
    'ja_alindi': alindi, 'ja_alinmadi': alinmadi,
}, open(f'{WORK}/v380/v380_a_akis_analiz.json', 'w'), indent=1)
print(f"\n→ v380/v380_a_akis_analiz.json yazıldı")
