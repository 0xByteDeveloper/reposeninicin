#!/usr/bin/env python3
# v503b — yazar stringlerinin BAĞLAM dökümü (menü başlığı, sekmeler, hook isimleri)
import re

def baglam(yol, etiket, kalıplar, pencere=1400, maks_hit=40):
    veri = open(yol, "rb").read()
    print("=" * 92)
    print(f"### {etiket} — bağlam dökümü ({yol.split('/')[-1]})")
    for pat in kalıplar:
        for m in re.finditer(pat.encode(), veri):
            if maks_hit <= 0:
                break
            bas = max(0, m.start() - pencere // 2)
            parca = veri[bas:bas + pencere]
            # stringleri ayıkla bağlamdan
            strs = [s.decode("ascii", "ignore") for s in re.findall(rb"[\x20-\x7e]{4,}", parca)]
            print(f"\n  >>> {pat} @ dosya_ofseti {m.start():#x} (RVA {m.start()+0x1000:#x} yakınsı):")
            print("     " + " | ".join(strs))
            maks_hit -= 1

LOADER = "/home/z/my-project/download/metin2-mobware-v3-loader.UNPACKED.exe"
DLL = "/home/z/my-project/download/metin2-mobware-v3.dll.UNPACKED.dll"

baglam(LOADER, "LOADER", [
    r"Dear ImGui 1\.90\.0",
    r"VK_INSERT",
    r" metin2client\.exe",
    r"metin2client\.bin",
    r"metin2-mobware-v3\.dll",
    r"xinput1_3\.dll",
    r"C:\\mobware_mt2",
    r"saved_items",
    r"\.route",
    r"D3D11CreateDeviceAndSwapChain",
    r"D3DX11CreateShaderResourceViewFromFileA",
    r"WTSSendMessageW",
])

baglam(DLL, "DLL", [
    r"PythonNetworkStreamConnectGameServer_FUNCTION",
    r"NetworkStreamConnect_FUNCTION",
    r"\[ HOOKS \]",
    r"mapsinfo",
    r"dumped_ip\.ini",
    r"item_protos\.txt",
    r"\.detour",
    r"sbiedll",
    r"test 1",
    r"test crash",
    r"metin2-mobware-v3\.dll",
    r"xinput1_3\.dll",
])
print("\nBITTI")
