rule VMProtect_394_Ailesi_Yapisal
{
    meta:
        author      = "MOB/SING RE projesi (V467)"
        date        = "2026-12-09"
        description = "VMProtect 3.9.4 ailesi yapısal tespit — RSZ=0 bölüm deseni + başlıksız LZMA props + EP konumu"
        reference   = "KAPASITE_ENVANTERI.md B1 (V466-1 dört-ikili ölçümü)"
        // Not: stub baytları dosyadan dosyaya değişir (3/4033 ortak — V466-1);
        // bu yüzden imza YAPI üzerinedir, bayt dizisi üzerinden değil.

    condition:
        uint16(0) == 0x5A4D
        and filesize > 1MB
        // başlıksız LZMA akışı props (5D 00 00 00 01) dosyada mevcut
        and uint8(0) == 0x4D and $lzma_props
        // bölüm ad ailesi: .retard* / .UzA* / .vmp*
        and (uint32(0) == 0x00905A4D)
        and (
            pe.characteristics & pe.DLL
            and pe.machine == pe.MACHINE_I386
            and for any i in (0 .. pe.number_of_sections - 1) :
                (pe.sections[i].name matches /(\.retard|\.UzA|\.vmp)/
                 or (pe.sections[i].virtual_size > 0
                     and pe.sections[i].raw_size == 0))
        )

    strings:
        $lzma_props = { 5D 00 00 00 01 }
}
