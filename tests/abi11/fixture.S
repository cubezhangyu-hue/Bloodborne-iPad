// SPDX-License-Identifier: GPL-3.0-or-later
// Test receiver: capture x0-x7, the 14 remaining stack slots, and q0-q7.
// Inject distinct integer and floating point return registers.
.text
.p2align 2
.globl _mini_fixture
_mini_fixture:
    stp x0,x1,[x0,#0]
    stp x2,x3,[x0,#16]
    stp x4,x5,[x0,#32]
    stp x6,x7,[x0,#48]
    stp q0,q1,[x0,#64]
    stp q2,q3,[x0,#96]
    stp q4,q5,[x0,#128]
    stp q6,q7,[x0,#160]
    ldp q16,q17,[sp,#0]
    ldp q18,q19,[sp,#32]
    ldp q20,q21,[sp,#64]
    ldr q22,[sp,#96]
    stp q16,q17,[x0,#192]
    stp q18,q19,[x0,#224]
    stp q20,q21,[x0,#256]
    str q22,[x0,#288]
    eor x0,x5,x7
    sub x1,x4,x2
    eor v0.16b,v3.16b,v6.16b
    add v1.16b,v2.16b,v7.16b
    ret
.globl _mini_empty
_mini_empty:
    add x0,x0,x2
    ret
