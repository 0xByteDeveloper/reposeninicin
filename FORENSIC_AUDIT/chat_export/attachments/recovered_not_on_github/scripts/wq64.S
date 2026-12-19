# wq64.S — ELF64 PT_INTERP kapsigi (Cennetin Kapisi, 64-bit saf surum)
# Kernel exec(ELF32 wine, PT_INTERP=/home/z/wq) -> bizi (ELF64 interp) yukler.
# Gorev: execve("/bin/bash", ["/bin/bash", "/home/z/w32q.sh", argv0, argv1..., NULL], envp)
# w32q.sh da: qemu -L R <wine> <app argumanlari>
    .text
    .globl _start
_start:
    mov (%rsp), %rbx                 # argc
    lea 8(%rsp), %r12                # argv
    lea 16(%rsp,%rbx,8), %r13        # envp (argv NULL'undan sonrasi)

    lea newargv(%rip), %rdi
    lea bashstr(%rip), %rax
    mov %rax, 0(%rdi)
    lea scriptstr(%rip), %rax
    mov %rax, 8(%rdi)
    mov (%r12), %rax
    mov %rax, 16(%rdi)               # newargv[2] = argv[0] (wine yolu)

    mov $3, %rcx                     # newargv indeksi
    mov $1, %r8                      # argv indeksi (argv[1]'den itibaren)
1:  cmp %rbx, %r8
    jge 2f
    mov (%r12,%r8,8), %rax
    mov %rax, (%rdi,%rcx,8)
    inc %rcx
    inc %r8
    jmp 1b
2:  movq $0, (%rdi,%rcx,8)           # NULL sonlandirici

    mov $59, %eax                     # execve
    lea bashstr(%rip), %rdi
    mov %r12, %rsi                    # (r12 degisti mi? hayir - argv hala gecerli, ama yeni argv kullanacagiz)
    lea newargv(%rip), %rsi
    mov %r13, %rdx                    # envp
    syscall

    mov $60, %eax                     # exit(127) fallback
    mov $127, %edi
    syscall

    .section .rodata
bashstr:    .asciz "/bin/bash"
scriptstr:  .asciz "/home/z/w32q.sh"
    .bss
    .align 32
newargv:    .space 8*256
