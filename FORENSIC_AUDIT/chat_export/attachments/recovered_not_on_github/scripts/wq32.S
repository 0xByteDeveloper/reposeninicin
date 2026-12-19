# wq32.S v3 — Cennetin Kapısı PT_INTERP köprüsü — DÜZELTİLMİŞ (execve=59!)
# x86-64 syscall tablosu: mmap=9, readlink=89, write=1, exit=60, EXECVE=59
# (57=fork'tu — bu yüzden pozitif pid döndürüp zinciri bozuyordu!)
# Zincir: kernel(interp=wq) → wq → execve("/bin/bash", argv2, envp) →
#          bash /home/z/w32q.sh <gerçek_bin> <args> → qemu -L R <bin> <args>
# Not: marker syscall'ları rcx/r11'i bozar — argc her kullanımdan ÖNCE yeniden okunur.

    .text
    .globl _start
_start:
    .byte 0xEA
    .long code64
    .word 0x33

.code64
code64:
    # ---- readlink("/proc/self/exe", BUF, 500) ---- syscall 89
    mov     $PATH_PROC, %edi
    mov     $BUF, %esi
    mov     $500, %edx
    mov     $89, %eax
    syscall
    test    %eax, %eax
    js      fail
    xor     %ecx, %ecx
    mov     %cl, (%rsi,%rax,1)         # NUL sonlandır

    # ---- argc (syscall öncesi oku — aşağıdaki marker'lar rcx'i bozar)
    mov     (%rsp), %ebx               # argc → rbx (syscall'lardan etkilenmez)

    # ---- ARGV2 = ["/bin/bash", "/home/z/w32q.sh", BUF, argv[1..argc-1], NULL]
    mov     $ARGV2, %edi
    mov     $BASH_STR, %eax
    mov     %eax, (%rdi)               # argv2[0] (4 bayt yazar, üst sıfırlı)
    mov     $SCRIPT_STR, %eax
    mov     %eax, 8(%rdi)              # argv2[1]
    mov     $BUF, %eax
    mov     %eax, 16(%rdi)             # argv2[2] = gerçek binary yolu
    # ---- doldurma döngüsü (temiz)
    mov     $3, %r8d
    mov     $1, %r9d
    lea     4(%rsp), %r10
L1: cmp     %ebx, %r9d
    jae     L2
    mov     (%r10,%r9,4), %eax
    mov     %eax, (%rdi,%r8,8)
    inc     %r9d
    inc     %r8d
    jmp     L1
L2: movq    $0, (%rdi,%r8,8)           # NULL

    # ---- ENVP2 (orijinal envp'den; taban = rsp+8+4*argc)
    lea     8(%rsp,%rbx,4), %r11
    mov     $ENVP2, %rdi
    xor     %r8d, %r8d
L3: mov     (%r11,%r8,4), %eax
    test    %eax, %eax
    jz      L4
    mov     %eax, (%rdi,%r8,8)
    inc     %r8d
    cmp     $1000, %r8d
    jae     fail                        # emniyet
    jmp     L3
L4: movq    $0, (%rdi,%r8,8)

    # ---- execve("/bin/bash", ARGV2, ENVP2) ---- syscall 59 (doğru numara!)
    mov     $BASH_STR, %edi
    mov     $ARGV2, %esi
    mov     $ENVP2, %edx
    mov     $59, %eax
    syscall
    # döndüyse hata — errno harfi: P=EPERM N=ENOENT A=EACCES F=EFAULT S=ENOSYS ?=diğer
    test    %eax, %eax
    jns     fail
    neg     %eax
    cmp     $1, %eax
    jne     C2
    mov     $CHAR_P, %esi
    jmp     WR
C2: cmp     $2, %eax
    jne     C13
    mov     $CHAR_N, %esi
    jmp     WR
C13: cmp    $13, %eax
    jne     C14
    mov     $CHAR_A, %esi
    jmp     WR
C14: cmp    $14, %eax
    jne     C38
    mov     $CHAR_F, %esi
    jmp     WR
C38: cmp    $38, %rax
    jne     CQ
    mov     $CHAR_S, %esi
    jmp     WR
CQ: mov     $CHAR_Q, %esi
WR: mov     $1, %edx
    mov     $2, %edi
    mov     $1, %eax
    syscall

fail:
    mov     $42, %edi
    mov     $60, %eax
    syscall
    hlt

    .data
PATH_PROC:   .asciz "/proc/self/exe"
BASH_STR:    .asciz "/bin/bash"
SCRIPT_STR:  .asciz "/home/z/w32q.sh"
CHAR_P:      .ascii "P"
CHAR_N:      .ascii "N"
CHAR_A:      .ascii "A"
CHAR_F:      .ascii "F"
CHAR_S:      .ascii "S"
CHAR_Q:      .ascii "?"

    .bss
    .lcomm BUF, 512
    .lcomm ARGV2, 8*4096
    .lcomm ENVP2, 8*1024
