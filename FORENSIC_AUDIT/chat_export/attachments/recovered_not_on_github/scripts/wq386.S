# wq386.S v4 — Cennetin Kapısı — SAF i386 versiyonu (qemu -L + host kernel yolları)
# Zincir: kernel(interp=wq, 32-bit) → wq → execve("/bin/bash", w32q.sh, ...) → qemu -L R
# i386 syscall'ları: readlink=85, execve=11, write=4, exit=1
    .code32
    .text
    .globl _start
_start:
    # ---- readlink("/proc/self/exe", BUF, 500) ----
    push    $PATH_PROC
    push    $BUF
    push    $500
    mov     $85, %eax
    int     $0x80
    add     $12, %esp
    test    %eax, %eax
    js      fail
    # NUL sonlandır: BUF[eax]=0
    mov     $BUF, %ecx
    movb    $0, (%ecx,%eax,1)

    # ---- argc, argv ----
    mov     (%esp), %ebx              # argc
    mov     %esp, %esi
    lea     4(%esp), %edi             # &argv[0]

    # ---- ARGV2 = ["/bin/bash", "/home/z/w32q.sh", BUF, argv[1..argc-1], NULL]
    mov     $ARGV2, %edx
    mov     $BASH_STR, %eax
    mov     %eax, (%edx)
    mov     $SCRIPT_STR, %eax
    mov     %eax, 4(%edx)
    mov     $BUF, %eax
    mov     %eax, 8(%edx)
    mov     $3, %ecx                  # ARGV2 dizini
    mov     $1, %ebp                  # argv dizini
argv_kopya:
    cmp     %ebx, %ebp
    jae     argv_bitti
    mov     (%edi,%ebp,4), %eax
    mov     %eax, (%edx,%ecx,4)
    inc     %ecx
    inc     %ebp
    jmp     argv_kopya
argv_bitti:
    movl    $0, (%edx,%ecx,4)         # NULL

    # ---- ENVP2 = orijinal envp (esp+4+4*argc'den itibaren) ----
    mov     $ENVP2, %edx
    mov     $8, %ecx
    shl     $2, %ecx                   # 4*argc
    add     %ecx, %esi
    add     $4, %esi                   # esp+4+4*argc
    xor     %ecx, %ecx
env_kopya:
    mov     (%esi,%ecx,4), %eax
    test    %eax, %eax
    jz      env_bitti
    mov     %eax, (%edx,%ecx,4)
    inc     %ecx
    cmp     $1000, %ecx
    jae     fail
    jmp     env_kopya
env_bitti:
    movl    $0, (%edx,%ecx,4)

    # ---- execve("/bin/bash", ARGV2, ENVP2) ----
    push    $ENVP2
    push    $ARGV2
    push    $BASH_STR
    mov     $11, %eax
    int     $0x80
    add     $12, %esp

fail:
    # hata harfi yaz (stderr'ye) ve çık
    mov     $CHAR_Q, %ecx
    push    %ecx
    mov     %esp, %ecx
    mov     $4, %eax                  # write(2, &c, 1)
    mov     $2, %ebx
    push    $1
    mov    %esp, %edx
    int     $0x80
    mov     $1, %eax                  # _exit(42)
    mov     $42, %ebx
    int     $0x80
    hlt

    .data
PATH_PROC:   .asciz "/proc/self/exe"
BASH_STR:    .asciz "/bin/bash"
SCRIPT_STR:  .asciz "/home/z/w32q.sh"
CHAR_Q:      .ascii "?"

    .bss
    .lcomm BUF, 512
    .lcomm ARGV2, 4*4096
    .lcomm ENVP2, 4*1024
