# wq386b.S v5 — Cennetin Kapısı — ELF32 konteyner + far-jump(0x33) + code64 gövde
# (orijinal zig tasarımının birebir kopyası; reloc'lar literal adrese çözülür)
# Zincir: kernel(interp=wq) → [ljmp 0x33 → 64-bit mod] → execve("/bin/bash", w32q.sh, bin, args) → qemu -L R
# Adres planı (linker betiğiyle sabit):
#   .text 0x08048000 (code64 @ +7), .data 0x08049000, .bss 0x0804A000
#   PATH_PROC=0x08049000, BASH_STR=0x08049010, SCRIPT_STR=0x08049020, CHAR_Q=0x08049030
#   BUF=0x0804A000, ARGV2=0x0804A200, ENVP2=0x0804E200
# x86-64 syscall'lar: readlink=89, execve=59, write=1, exit=60
    .code32
    .text
    .globl _start
_start:
    .byte 0xEA                      # ljmp 0x33:0x08048007 (7 bayt ileri)
    .long 0x08048007
    .word 0x33

.code64
code64:                              # @ 0x08048007
    # ---- argc → rbx (syscall'lar rcx/r11 bozar; şimdi oku) ----
    mov     (%rsp), %ebx

    # ---- readlink("/proc/self/exe", BUF, 500) ----
    mov     $0x08049000, %edi        # PATH_PROC
    mov     $0x0804A000, %esi        # BUF
    mov     $500, %edx
    mov     $89, %eax
    syscall
    test    %eax, %eax
    js      fail
    # NUL sonlandır
    mov     $0x0804A000, %edi
    movb    $0, (%rdi,%rax,1)

    # ---- ARGV2 = ["/bin/bash", "/home/z/w32q.sh", BUF, argv[1..argc-1], NULL] ----
    mov     $0x0804A200, %edi        # ARGV2
    mov     $0x08049010, %eax        # BASH_STR ilk 4 baytı
    mov     %eax, (%rdi)
    mov     $0x08049020, %eax        # SCRIPT_STR ilk 4 baytı
    mov     %eax, 8(%rdi)
    mov     $0x0804A000, %eax        # BUF
    mov     %eax, 16(%rdi)
    mov     $3, %r8d                 # ARGV2 dizini
    mov     $1, %r9d                 # argv dizini
    lea     4(%rsp), %r10
L1: cmp     %ebx, %r9d
    jae     L2
    mov     (%r10,%r9,4), %eax
    mov     %eax, (%rdi,%r8,8)
    inc     %r9d
    inc     %r8d
    jmp     L1
L2: movq    $0, (%rdi,%r8,8)         # NULL

    # ---- ENVP2 = orijinal envp; taban = rsp+8+4*argc ----
    lea     8(%rsp,%rbx,4), %r11
    mov     $0x0804E200, %edi        # ENVP2
    xor     %r8d, %r8d
L3: mov     (%r11,%r8,4), %eax
    test    %eax, %eax
    jz      L4
    mov     %eax, (%rdi,%r8,8)
    inc     %r8d
    cmp     $1000, %r8d
    jae     fail                      # emniyet
    jmp     L3
L4: movq    $0, (%rdi,%r8,8)

    # ---- execve("/bin/bash", ARGV2, ENVP2) ---- syscall 59
    mov     $0x08049010, %edi        # BASH_STR
    mov     $0x0804A200, %esi         # ARGV2
    mov     $0x0804E200, %edx        # ENVP2
    mov     $59, %eax
    syscall

fail:                                 # hata harfi '?' stderr'ye + exit(42)
    mov     $0x08049030, %esi        # CHAR_Q
    mov     $1, %edx
    mov     $2, %edi
    mov     $1, %eax                 # write
    syscall
    mov     $42, %edi
    mov     $60, %eax                # exit
    syscall
    hlt

    .data
    .org 0x0                          # bölüm başından itibaren
PATH_PROC_PAD: .skip 0
    # .data 0x08049000'e yerleşecek (linker betiği) — sıra sabit:
PATH_PROC:   .asciz "/proc/self/exe"      # +0x09000
    .skip 1                              # 16 hizala
BASH_STR:    .asciz "/bin/bash"           # +0x09010
    .skip 6
SCRIPT_STR:  .asciz "/home/z/w32q.sh"     # +0x09020
    .skip 0
CHAR_Q:      .ascii "?"                  # +0x09030

    .bss
    .skip 0x200                         # BUF @ 0x0804A000 (512)
    .skip 0x4000                        # ARGV2 @ 0x0804A200 (16KB = 4*4096)
    .skip 0x1000                        # ENVP2 @ 0x0804E200 (4KB)
