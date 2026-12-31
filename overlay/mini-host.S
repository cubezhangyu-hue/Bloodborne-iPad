// SPDX-License-Identifier: GPL-3.0-or-later
// iOS arm64. The game has six integer argument registers and eight
// 128-bit vector arguments. Slots 0 and 1 on the guest stack are x6/7.
// The caller has already checked that all 16 slots are available.
// BbCpu and BbVec offsets are checked in mini-host.inc.
#if !defined(__APPLE__) || !defined(__aarch64__)
#error This adapter is only for arm64 on Apple systems
#endif
.text
.p2align 2
.private_extern _bb_mini_host
_bb_mini_host:
    .cfi_startproc
    stp x29,x30,[sp,#-32]!
    .cfi_def_cfa_offset 32
    .cfi_offset w29,-32
    .cfi_offset w30,-24
    mov x29,sp
    .cfi_def_cfa_register w29
    str x19,[sp,#16]
    .cfi_offset w19,-16
    mov x19,x0
    mov x16,x1
    sub sp,sp,#112
    ldp x6,x7,[x2,#0]
    ldp q16,q17,[x2,#16]
    ldp q18,q19,[x2,#48]
    ldp q20,q21,[x2,#80]
    ldr q22,[x2,#112]
    stp q16,q17,[sp,#0]
    stp q18,q19,[sp,#32]
    stp q20,q21,[sp,#64]
    str q22,[sp,#96]
    ldr q0,[x19,#144]
    ldr q1,[x19,#176]
    ldr q2,[x19,#208]
    ldr q3,[x19,#240]
    ldr q4,[x19,#272]
    ldr q5,[x19,#304]
    ldr q6,[x19,#336]
    ldr q7,[x19,#368]
    ldp x1,x0,[x19,#48]
    ldp x3,x2,[x19,#8]
    ldp x4,x5,[x19,#64]
    blr x16
    str x0,[x19,#0]
    str x1,[x19,#16]
    str q0,[x19,#144]
    str q1,[x19,#176]
    add sp,sp,#112
    ldr x19,[sp,#16]
    ldp x29,x30,[sp],#32
    ret
    .cfi_endproc
