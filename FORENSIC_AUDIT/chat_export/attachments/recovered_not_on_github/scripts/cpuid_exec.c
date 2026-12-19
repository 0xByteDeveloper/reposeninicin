/* cpuid_exec.c — KozVM __cpuidex karşılığı (32-bit port için) */
#include <cpuid.h>
void cpuid_exec(unsigned leaf, unsigned sub, unsigned *out)
{
    unsigned a, b, c, d;
    if (leaf >= 0x80000000u && (leaf & 0x80000000u)) {
        /* genişletilmiş yapraklar güvenli: __cpuid_count geçersiz yaprakta
           tanımsız dönebilir; çağıran taraf zaten politika uyguluyor */
        __cpuid_count(leaf, sub, a, b, c, d);
    } else {
        __cpuid_count(leaf, sub, a, b, c, d);
    }
    out[0] = a; out[1] = b; out[2] = c; out[3] = d;
}
