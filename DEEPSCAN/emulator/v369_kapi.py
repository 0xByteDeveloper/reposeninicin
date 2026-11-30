#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
V369 — BÜTÜNLÜK KAPISINA NOKTA ATIŞI (mobware)
=============================================
Kalan son duvar: "File corrupted!" kapısı (WTSSendMessageW ile mesaj + FALSE).

Faz 0  — GERÇEK DÜNYA bellek modeliyle TAM KOŞU:
          · VirtualAlloc gerçek bölge açar (muhasebe+hasat), VirtualFree gerçekten kapatır
          · 120M insn'de TAM SNAPSHOT diske → sonraki denemeler saniyeler sürer
          · WTSSendMessageW çağrısı anında: yığın dökümü + ret-addr + insn numarası
Faz 1  — restore(120M) → WTS anına kadar koş → koşulan TÜM jcc'leri katalogla
          (V368'in 34 dallık sabit penceresi yerine DİNAMİK pencere: 120M → WTS)
Faz 2  — her jcc için bayrak-ters-flip (jcc türüne göre OF/CF/ZF/SF/PF) →
          WTS kaybolursa koşuyu UZAT → bölüm yazma + yeni alloc + OEP analizi

Kullanım:
  python3 v369_kapi.py test                     # hız/smoke
  nohup python3 v369_kapi.py faz0 &              # tam koşu (~10-30dk)
  python3 v369_kapi.py faz1                      # katalog (hızlı)
  nohup python3 v369_kapi.py faz2 &              # flip taraması
"""
import sys, os, json, struct, time, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from unicorn import *
from unicorn.x86_const import *
from v369_gercek_dunya import KHarnessReal
from v369_snap import save_snapshot, load_snapshot

DLL    = '/home/z/my-project/work/binaries/metin2-mobware-v3.dll'
OUTDIR = '/home/z/my-project/work/v369'
SNAP120 = os.path.join(OUTDIR, 'snap120M.bin')
CKPT_AT = 120_000_000
WTS_STOP_MARGIN = 60          # WTS insn'inden bu kadar sonra dur

# imaj bölüm aralıkları (mobware) — yazma izleme için
SECS = [('.text', 0x1000, 0x10b000), ('.rdata', 0x10b000, 0x133000),
        ('.data', 0x133000, 0x154000), ('.retard0', 0x154000, 0x550000),
        ('.retard1', 0x550000, 0xc01000)]
BASE = 0x10000000

def sec_of(addr):
    if not (BASE <= addr < BASE + 0xc01000):
        return None
    r = addr - BASE
    for n, lo, hi in SECS:
        if lo <= r < hi:
            return n
    return 'header'

def logprint(*a):
    print(*a, flush=True)

# ---------------------------------------------------------------- FAZ 0
def faz0(budget=140_000_000, ckpt=CKPT_AT):
    os.makedirs(OUTDIR, exist_ok=True)
    h = KHarnessReal(DLL, verbose=False, harvest_dir=OUTDIR)
    st = dict(wts=None, ckpt_saved=False, sec_writes={}, insn_at_ckpt=0)

    # --- bölge + bölüm yazma izleyici ---
    def on_write(uc, access, address, size, value, ud):
        s = sec_of(address)
        if s:
            st['sec_writes'][s] = st['sec_writes'].get(s, 0) + size
        for b, r in h.regions.items():
            if b <= address < b + r['size']:
                r['writes'] += size
                r['last_write_insn'] = h.insn
                break
        return True
    h.uc.hook_add(UC_HOOK_MEM_WRITE, on_write)

    # --- WTS yakalama (dispatch sarması) ---
    orig_disp = h._dispatch_api
    def disp(uc, addr):
        ent = h.shim_map.get(addr)
        if ent and 'wtssendmessage' in ent[0].lower():
            esp = uc.reg_read(UC_X86_REG_ESP)
            ret = struct.unpack('<I', uc.mem_read(esp, 4))[0]
            stack = [struct.unpack('<I', uc.mem_read(esp + i * 4, 4))[0] for i in range(64)]
            st['wts'] = dict(insn=h.insn, ret=ret, esp=esp, eax=uc.reg_read(UC_X86_REG_EAX),
                             stack=stack,
                             args=[struct.unpack('<I', uc.mem_read(esp + 4 + i * 4, 4))[0] for i in range(10)])
            logprint(f"[WTS] ÇAĞRILDI! insn #{h.insn:,} ret=0x{ret:08x}")
        return orig_disp(uc, addr)
    h._dispatch_api = disp

    # --- checkpoint sarması ---
    orig = h._on_code
    def cb(uc, addr, size, ud):
        if not st['ckpt_saved'] and h.insn >= ckpt:
            st['ckpt_saved'] = True
            st['insn_at_ckpt'] = h.insn
            save_snapshot(h, SNAP120, note=f'ckpt@{h.insn}')
            logprint(f"[CKPT] #{h.insn:,}: snapshot → {SNAP120}")
        return orig(uc, addr, size, ud)
    h.uc.hook_del(h.hook_code)
    h.uc.hook_add(UC_HOOK_CODE, cb)

    logprint(f"[FAZ0] gerçek-dünya bellek modeliyle tam koşu (bütçe {budget:,})")
    t0 = time.time()
    h.run(h.pe.entry_rva, max_insn=budget)
    dt = time.time() - t0
    logprint(f"[FAZ0] bitti: {h.insn:,} insn, {dt:.0f}s ({h.insn/max(dt,1):,.0f} insn/sn), crash={h.crash}")

    # hasat + rapor
    man = h.dump_regions(os.path.join(OUTDIR, 'hasat_faz0'))
    wts = st['wts']
    # WTS mesaj metinleri (UTF-16)
    mesaj = ''
    if wts:
        try:
            a = wts['args'][7]
            mesaj = bytes(h.uc.mem_read(a, 400)).decode('utf-16-le', 'replace').split('\0')[0]
        except Exception:
            pass
    rapor = dict(
        insn_total=h.insn, sure_sn=int(dt), crash=h.crash, eax=h.uc.reg_read(UC_X86_REG_EAX),
        wts=wts, wts_mesaj=mesaj, sec_writes=st['sec_writes'],
        api_son=[f"{d}!{f}" for f, d, a, r in h.api_log[-25:]],
        regions=[dict(base=b, **{k: v for k, v in r.items()}) for b, r in h.regions.items()],
        harvested=len(h.harvested), insn_at_ckpt=st['insn_at_ckpt'])
    with open(os.path.join(OUTDIR, 'faz0.json'), 'w') as f:
        json.dump(rapor, f, indent=1, default=str)
    logprint(f"[FAZ0] WTS mesajı: {mesaj[:80]!r}")
    logprint(f"[FAZ0] bölge sayısı: {len(h.regions)}, hasat: {len(h.harvested)}, bölüm yazmaları: {st['sec_writes']}")
    logprint(f"[FAZ0] rapor → {OUTDIR}/faz0.json")

# ---------------------------------------------------------------- ortak
def make_harness():
    h = KHarnessReal(DLL, verbose=False)
    return h

def wrap_code_hook(h, extra_cb):
    orig = h._on_code
    def cb(uc, addr, size, ud):
        r = extra_cb(uc, addr, size)
        if r is False:
            return
        return orig(uc, addr, size, ud)
    h.uc.hook_del(h.hook_code)
    hk = h.uc.hook_add(UC_HOOK_CODE, cb)
    return hk

# ---------------------------------------------------------------- FAZ 1
def faz1():
    with open(os.path.join(OUTDIR, 'faz0.json')) as f:
        f0 = json.load(f)
    wts = f0['wts']
    assert wts, "faz0'da WTS yakalanmamış — kapı koşulmamış!"
    wts_insn = wts['insn']
    restore_insn = f0['insn_at_ckpt']
    h = make_harness()
    note = load_snapshot(h, SNAP120)
    logprint(f"[FAZ1] restore: {note}, insn={h.insn:,} → WTS #{wts_insn:,} ({wts_insn - h.insn:,} talimat penceresi)")

    katalog = {}
    def cb(uc, addr, size, ud):
        if h.insn <= wts_insn + WTS_STOP_MARGIN:
            if addr not in katalog:
                try:
                    b0 = bytes(uc.mem_read(addr, 1))[0]
                    if 0x70 <= b0 <= 0x7F:
                        katalog[addr] = dict(insn=h.insn, op=b0, uzun=False)
                    elif b0 == 0x0F and size >= 6:
                        b1 = bytes(uc.mem_read(addr + 1, 1))[0]
                        if 0x80 <= b1 <= 0x8F:
                            katalog[addr] = dict(insn=h.insn, op=b1, uzun=True)
                except Exception:
                    pass
        return orig_cb(uc, addr, size, ud)
    orig_cb = h._on_code
    h.uc.hook_del(h.hook_code)
    h.uc.hook_add(UC_HOOK_CODE, cb)

    budget = (wts_insn - restore_insn) + WTS_STOP_MARGIN
    t0 = time.time()
    try:
        h.uc.emu_start(h.uc.reg_read(UC_X86_REG_EIP), 0, 0, budget)
    except UcError as e:
        logprint(f"[FAZ1] UcError: {e}")
    logprint(f"[FAZ1] {h.insn:,} insn ({time.time()-t0:.0f}s), katalog: {len(katalog)} benzersiz jcc")
    wts_seen = any('WTSSend' in f for f, d, a, r in h.api_log)
    logprint(f"[FAZ1] WTS tekrarlandı mı: {wts_seen} (determinizm testi)")

    # kapı fonksiyonu tahmini: WTS ret-addr'ın üstündeki prologue
    ret = wts['ret']
    fonk = None
    try:
        blob = bytes(h.uc.mem_read(ret - 0x800, 0x800))
        i = blob.rfind(b'\x55\x8b\xec')
        if i >= 0:
            fonk = ret - 0x800 + i
    except Exception:
        pass
    # yığındaki imaj-içi ret adresleri (çağrı zinciri)
    zincir = [hex(x) for x in wts['stack'] if BASE <= x < BASE + 0xc01000][:12]
    out = dict(wts_insn=wts_insn, katalog={hex(a): k for a, k in katalog.items()},
               katalog_adet=len(katalog), kapi_fonk_tahmin=hex(fonk) if fonk else None,
               cagri_zinciri=zincir, wts_ret=hex(ret), deterministik=wts_seen,
               insn_son=h.insn)
    with open(os.path.join(OUTDIR, 'faz1.json'), 'w') as f:
        json.dump(out, f, indent=1)
    logprint(f"[FAZ1] kapı fonksiyon tahmini: {hex(fonk) if fonk else '?'}  zincir: {zincir[:6]}")
    logprint(f"[FAZ1] rapor → {OUTDIR}/faz1.json")

# ---------------------------------------------------------------- FAZ 2
# jcc türü → ters çevrilecek bayrak biti (koşulun ANLAMINI tersine çevirir)
FLAGBIT = {0: 0x800, 1: 0x800,      # JO/JNO → OF
           2: 0x1, 3: 0x1,           # JB/JAE → CF
           4: 0x40, 5: 0x40,         # JZ/JNZ → ZF
           6: 0x1, 7: 0x1,           # JBE/JA → CF (CF|ZF)
           8: 0x80, 9: 0x80,         # JS/JNS → SF
           10: 0x4, 11: 0x4,         # JP/JNP → PF
           12: 0x800, 13: 0x800,     # JL/JGE → (SF^OF) → OF
           14: 0x40, 15: 0x40}       # JLE/JG → (ZF|SF^OF) → ZF

def faz2(max_deneme=None, uzat=25_000_000):
    with open(os.path.join(OUTDIR, 'faz0.json')) as f:
        f0 = json.load(f)
    with open(os.path.join(OUTDIR, 'faz1.json')) as f:
        f1 = json.load(f)
    wts_insn = f0['wts']['insn']
    restore_insn = f0['insn_at_ckpt']
    katalog = sorted(((int(a, 16), k) for a, k in f1['katalog'].items()), key=lambda x: x[1]['insn'])
    if max_deneme:
        katalog = katalog[:max_deneme]
    h = make_harness()
    st = dict(target=None, flipped=False, sec_writes={}, new_allocs=0, wts=False)

    def on_write(uc, access, address, size, value, ud):
        s = sec_of(address)
        if s:
            st['sec_writes'][s] = st['sec_writes'].get(s, 0) + size
        return True
    h.uc.hook_add(UC_HOOK_MEM_WRITE, on_write)

    orig = h._on_code
    def cb(uc, addr, size, ud):
        if st['target'] is not None and addr == st['target'] and not st['flipped']:
            st['flipped'] = True
            efl = uc.reg_read(UC_X86_REG_EFLAGS)
            bit = FLAGBIT[st['target_op'] & 0xF]
            uc.reg_write(UC_X86_REG_EFLAGS, efl ^ bit)
        if any('WTSSend' in f for f, d, a, r in h.api_log[-3:]):
            st['wts'] = True
            uc.emu_stop()
            return
        return orig(uc, addr, size, ud)
    h.uc.hook_del(h.hook_code)
    h.uc.hook_add(UC_HOOK_CODE, cb)

    base_regions = None
    results = []
    logprint(f"[FAZ2] {len(katalog)} dal taranacak (bayrak-ters-flip); bütçe/deneme: WTS penceresi + {uzat:,}")
    t00 = time.time()
    for i, (addr, k) in enumerate(katalog):
        load_snapshot(h, SNAP120)          # hızlı restore
        st.update(target=addr, target_op=k['op'], flipped=False, sec_writes={}, new_allocs=0, wts=False)
        n0 = len(h.regions)
        budget = (wts_insn - restore_insn) + WTS_STOP_MARGIN
        try:
            h.uc.emu_start(h.uc.reg_read(UC_X86_REG_EIP), 0, 0, budget)
        except UcError:
            pass
        wts_seen = any('WTSSend' in f for f, d, a, r in h.api_log)
        r = dict(addr=hex(addr), op=k['op'], insn=k['insn'], flipped=st['flipped'],
                 wts=wts_seen, crash=h.crash, insn_son=h.insn,
                 sec_writes=st['sec_writes'], eax=None, eip=None)
        if not wts_seen:
            # WTS YOK → kapı AÇILMIŞ OLABİLİR → koşuyu uzat!
            logprint(f"[FAZ2] #{i} 0x{addr:08x} op={k['op']:02x} → WTS YOK! uzatılıyor...")
            try:
                h.uc.emu_start(h.uc.reg_read(UC_X86_REG_EIP), 0, 0, uzat)
            except UcError:
                pass
            wts2 = any('WTSSend' in f for f, d, a, r in h.api_log)
            r.update(wts=wts2, insn_son=h.insn, crash=h.crash,
                     sec_writes=st['sec_writes'],
                     eax=h.uc.reg_read(UC_X86_REG_EAX),
                     eip=h.uc.reg_read(UC_X86_REG_EIP),
                     apis=[f"{d}!{f}" for f, d, a, rr in h.api_log[-12:]],
                     yeni_bolgeler=len(h.regions) - n0)
            verdict = 'AŞILDI?' if (st['sec_writes'] or len(h.regions) > n0) else 'SAPTI'
            r['verdict'] = verdict
            if st['sec_writes']:
                # BÖLÜME YAZILDI = runtime deşifre! bölge dökümü
                h.dump_regions(os.path.join(OUTDIR, f'hasat_flip_{addr:08x}'))
        results.append(r)
        if i % 5 == 0 or not r['wts']:
            logprint(f"[FAZ2] #{i}/{len(katalog)} 0x{addr:08x} op={k['op']:02x} wts={r['wts']} "
                     f"verdict={r.get('verdict','kapalı')} ({time.time()-t00:.0f}s)")
    with open(os.path.join(OUTDIR, 'faz2.json'), 'w') as f:
        json.dump(results, f, indent=1, default=str)
    asilan = [r for r in results if r.get('verdict') in ('AŞILDI?', 'SAPTI')]
    logprint(f"[FAZ2] tamam: {len(results)} deneme, aşılma adayı: {len(asilan)}")
    for r in asilan[:10]:
        logprint(f"    ADAY: {r['addr']} op={r['op']:02x} → {r.get('verdict')} sec_writes={r.get('sec_writes')} apis={r.get('apis', [])[:4]}")
    logprint(f"[FAZ2] rapor → {OUTDIR}/faz2.json")

# ---------------------------------------------------------------- TEST
def test(budget=300_000):
    """Smoke: gerçek bellek modeli + snapshot/restore hız testi."""
    os.makedirs(OUTDIR, exist_ok=True)
    h = KHarnessReal(DLL, verbose=False)
    logprint("[TEST] harness kurulu; 300k insn koşusu...")
    t0 = time.time()
    try:
        h.uc.emu_start(BASE + h.pe.entry_rva, 0, 0, budget)
    except UcError as e:
        logprint(f"[TEST] UcError: {e} @EIP {h.uc.reg_read(UC_X86_REG_EIP):08x}")
    dt = time.time() - t0
    logprint(f"[TEST] {h.insn:,} insn / {dt:.1f}s = {h.insn/max(dt,.1):,.0f} insn/sn → 122M tahmini {122_500_000/(h.insn/max(dt,.1))/60:.0f} dk")
    logprint(f"[TEST] bölgeler: {list(h.regions)[:8]}")
    save_snapshot(h, SNAP120 + '.test', note='test')
    load_snapshot(h, SNAP120 + '.test')
    logprint("[TEST] snapshot kaydet/geri-yükle OK")
    man = h.dump_regions(os.path.join(OUTDIR, 'hasat_test'))
    logprint(f"[TEST] hasat: {len(man)} bölge")

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('faz', choices=['test', 'faz0', 'faz1', 'faz2'])
    ap.add_argument('--budget', type=int, default=140_000_000)
    ap.add_argument('--max', type=int, default=None)
    ap.add_argument('--uzat', type=int, default=25_000_000)
    a = ap.parse_args()
    if a.faz == 'test': test()
    elif a.faz == 'faz0': faz0(a.budget)
    elif a.faz == 'faz1': faz1()
    elif a.faz == 'faz2': faz2(a.max, a.uzat)
