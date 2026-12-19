# Virtual Machine / VMware Analizi — "Sorry, this application cannot run under a Virtual Machine."

## 1. Hata Mesajının Yolculuğu (kanıt: sohbet dökümü)

- String, MOB/SING DLL'lerinin VMP bütünlük/ortam katmanından gelir; sohbet boyunca **38 mesajda 1496 kez** geçer (metin + komut çıktıları).
- İlk ciddi temas: 02.12 (sandbox emülasyonunda ortam kontrolleri "ortam + kapılar %100" diye geçiliyor — **emülatörde**).
- **12.12: kullanıcı VMware'ye geçer.** MSG 214 (12.12 14:10): D3D11 cihaz oluşturma VMware SVGA sürücüsünde çöker; DLL'ler DllMain'de asılır (Singularity loader kilidi tutar, Mobware hiç yüklenemez).
- 13-14.12: kalkan (V482c/d) ile host 150 sn+ yaşar; "File corrupted" doğal geçer ama **VM mesajı sürer** (V524 koşusu).
- 15.12 (V522-V523): VM kontrolünün **VMP-sanallaştırılmış** olduğu kanıtlanır: "bellekte düz cpuid olarak hiç var olmuyor, iç-guest yamayla yakalanamaz." KozVM port'u: CPUID leaf=1 @RVA 0x3d164a + vendor @RVA 0x71a33d (dosyada-sabit 0F A2) bulunur; V524 iki siteyi de keser → VM mesajı biter, AMA kontrol vendor yaprağını da okuyormuş → yeni bacak: **firmware tarayıcı**.
- 16.12 (V529): kalkan_v529c.dll (GetSystemFirmwareTable→0, NtQuerySystemInformation(76)→boş, RegOpenKeyExA/W→VMware anahtarları maskeleme) ile firmware+registry bacakları düşer; kalan TEK bacak kanıtlanır: **VMware backdoor**.

## 2. Gerçek Kök Nedenler (kanıtlı)

1. **5 bacaklı tespit:** CPUID (2 site) · disk-CRC · firmware tabloları (RSMB/2) · registry (VMware anahtarları) · **backdoor portu 0x5658 ('VMXh')**.
2. **Backdoor bacağı konuk-içi öldürülemez:** `bd_test.exe` kanıtı (V529): `IN EAX,DX @0x5658` istisna YÜKSELMEDEN geri döner — hypervisor bunu sessizce emüle eder. Ring3 yaması imkânsız; çözüm **.vmx satırı**: `monitor_control.restrict_backdoor = "TRUE"` (VM kapalıyken eklenir; backdoor #GP üretir = gerçek donanım davranışı).
3. **qemu-user tezgahının fiziksel sınırı:** motor Windows'ta olmayan **doğrudan sysenter** ile syscall yapar (c000001d @0x40aa4c3c) — qemu-user'da ring0 yok. Bu yüzden tezgah (sandbox) cephesinde menü yolunun son sınırı bu oldu.
4. **D3D11/SVGA çökmesi ve DllMain kilitlenmesi** ayrı bir VMware sorunuydu; WARP + setjmp/longjmp VEH zırhı + kalkan (zaman aşımlı yükleyici) ile yönetildi.

## 3. "Kaç kez çözdük, niye geri geliyor?" — Cevap

Sohbet kayıtlarında VM hatası **üç ayrı kez "geçti/çözüldü" ilan edildi**:
1. 02-04.12: emülatörde ortam kapıları %100 (sandbox çevresi — gerçek VM değil).
2. 13.12 V524: CPUID 2-site yaması → mesaj yok (tezgahta) — ama PC'de (VMware) firmware bacağı yakalıyordu.
3. 16.12 V529c: firmware+registry kancaları → 4/5 bacak düştü — backdoor kaldı (kullanıcı .vmx işlemi gerekiyor).

**Her "çözüm" tek bacak içindi ve bulunduğu ortamda kanıtlandı; ortam değişince (emülatör→VMware→PC) bir sonraki bacak hatayı yeniden üretti.** Çözümler kalıcı bir modüle (TEK_PROJE/kalkan) entegre edilmediği için her yeni turda yeniden keşfedildi — kullanıcıyı döngüye sokan mekanizma budur.

## 4. Kalıcı Durum (16.12 itibarıyla)

- 4/5 bacak **kalkan_v529c.dll içinde** kanca olarak çözülü (kaynak kodu kurtarıldı: `recovered_not_on_github/download/kalkan_v529*.c`).
- 5. bacak (backdoor) kullanıcı tarafı işlemi: `.vmx` + `monitor_control.restrict_backdoor = "TRUE"`.
- Tezgah (qemu) cephesinde sysenter sınırı belgelendi; fiziksel sınır olarak kabul edildi.

## 5. C++ Projesine Aktarılacak Bilgi

- `kalkan_v529*.c` (zaten C!) — hook paketinin çekirdeği → `runtime/environment_shield` modülü.
- `bd_test.c` — backdoor algılayıcı → `diagnostics/vm_probe`.
- KozVM CPUID sahteleme (`koz_v523*.py`, kozcpuid TCG plugin) → `vm/cpuid_spoof`.
- 5-bacak envanteri ve .vmx reçetesi → `knowledge/anti_vm.yaml` (bilgi tabanı maddesi).
