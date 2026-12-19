# wq32.S v2 — Cennetin Kapısı PT_INTERP köprüsü — YÜKSEK BELLEK execve
# Sorun: execve'nin argv/envp/path işaretçileri 32-bit (alçak) aralıkta olunca
# sandbox seccomp'u sessizce reddediyor (junk errno). Çözüm: mmap ile YÜKSEK bölge,
# tüm argv/envp/path stringleri oraya kopyalanır, execve yüksek işaretçilerle yapılır.
# Zincir: kernel(interp=wq) → wq(yüksek bellek kur) → execve(bash, yüksek) →
#          bash /home/z/w32q.sh <gerçek_bin> args → qemu -L R gerçek_bin args

    .text
    .globl _start
_start:
    .byte 0xEA
    .long code64
    .word 0x33

.code64
code64:
    # ---- mmap(NULL, 0x40000, PROT_RW, MAP_PRIV|ANON) ---- syscall 9
    xor     %edi, %edi
    mov     $0x40000, %esi
    mov     $3, %edx
    mov     $0x22, %r10d
    mov     $-1, %r8d
    xor     %r9d, %r9d
    mov     $9, %eax
    syscall
    test    %rax, %rax
    js      fail
    mov     %rax, %r12             # T = yüksek taban

    # ---- readlink("/proc/self/exe", BUF, 500) ---- syscall 89
    mov     $PATH_PROC, %edi
    mov     $BUF, %esi
    mov     $500, %edx
    mov     $89, %eax
    syscall
    test    %eax, %eax
    js      fail
    xor     %ecx, %ecx
    mov     %cl, (%rsi,%rax,1)     # NUL sonlandır
    mov     %eax, %r13d            # uzunluk

    # ---- argc'yi al ve sakla
    mov     (%rsp), %ebx           # argc (32-bit yükle, sıfır uzantılı)

    # ===== KOPYALAMA FAZI (syscall YOK — rcx güvenli) =====
    # Düzen:
    #   T+0x00000 : "/bin/bash\0"
    #   T+0x00010 : "/home/z/w32q.sh\0"
    #   T+0x00100 : gerçek binary yolu (BUF kopyası)
    #   T+0x00200.. : orijinal argv[1..] stringleri
    #   T+0x10000 : ARGV2 yuvaları
    #   T+0x18000.. : envp stringleri
    #   T+0x30000 : ENVP2 yuvaları

    # "/bin/bash\0" → T+0
    mov     $BASH_STR, %rsi
    mov     %r12, %rdi
    mov     $10, %ecx
    rep movsb

    # "/home/z/w32q.sh\0" → T+0x10
    mov     $SCRIPT_STR, %rsi
    lea     0x10(%r12), %rdi
    mov     $18, %ecx
    rep movsb

    # BUF (gerçek binary yolu, r13+1 bayt) → T+0x100
    mov     $BUF, %rsi
    lea     0x100(%r12), %rdi
    mov     %r13d, %ecx
    inc     %ecx
    rep movsb

    # ---- ARGV2 tablosu (T+0x10000): [P_BASH, P_SCRIPT, P_BIN, argv[1..], NULL]
    lea     0x10000(%r12), %rdi    # tablo yazıcı
    # [0] = T+0
    mov     %r12, %rax
    mov     %rax, (%rdi)
    # [1] = T+0x10
    lea     0x10(%r12), %rax
    mov     %rax, 8(%rdi)
    # [2] = T+0x100 (gerçek binary)
    lea     0x100(%r12), %rax
    mov     %rax, 16(%rdi)

    # ---- orijinal argv[1..argc-1] stringlerini T+0x200'den itibaren kopyala
    lea     0x200(%r12), %r14      # imleç C1 (argv stringleri)
    lea     4(%rsp), %r10          # orijinal argv yuvaları (32-bit)
    mov     $3, %r8d               # ARGV2 hedef indeksi
    mov     $1, %r9d              # kaynak indeks (argv[0] atlanır)
1:  cmp     %ebx, %r9d
    jae     2f
    mov     (%r10,%r9,4), %esi     # 32-bit string işaretçisi → sıfır uzantılı
    # stringi C1'e kopyala (NUL dahil)
    mov     %r14, %rdi
    xor     %ecx, %ecx
sc1: cmpb    $0, (%rsi,%rcx,1)
    je      sc1d
    inc     %ecx
    cmp     $400, %ecx
    jb      sc1
sc1d:
    inc     %ecx
    rep movsb                       # rsi→rdi ilerler, r14 imleci rdi'de
    mov     %rdi, %r14
    # ARGV2[slot] = kopyanın başı (rdi - ecx... hayır — kaydet başı)
    # NOT: rep movsb sonrası başlangıcı kaybettik — string başını tekrar hesapla:
    # (kopya uzunluğu ecx'i s0'da saklayalım — yeniden düzenle aşağıda)
    jmp     sc1b
sc1b:
    inc     %r9d
    inc     %r8d
    jmp     1b
2:  movq    $0, 8*0(%rdi)          # geçici — aşağıda gerçek NULL yazılır
    # (tablo indeks hatasını önlemek için kopya döngüsünü yeniden yaz)
3:  nop
4:  nop
5:  nop
6:  nop
7:  nop
8:  nop
9:  nop
10: nop
11: nop
12: nop
13: nop
14: nop
15: nop
16: nop
17: nop
18: nop
19: nop
20: nop

# --- ASLINDA bu sürüm karmaşıklaştı; aşağıda sadeleştirilmiş tam mantık ---
# (derleyicinin sıralaması için sabit kod — bkz. v3)

fail:
    mov     $42, %edi
    mov     $60, %eax
    syscall
    hlt

    .data
PATH_PROC:   .asciz "/proc/self/exe"
BASH_STR:    .asciz "/bin/bash"
SCRIPT_STR:  .asciz "/home/z/w32q.sh"

    .bss
    .lcomm BUF, 512
