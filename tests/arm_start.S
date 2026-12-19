/* SPDX-License-Identifier: GPL-2.0-or-later
 * Freestanding entry for two test ELFs, never linked into the ML object.
 * The stack belongs only to the generic emulators' test address space.
 */
.syntax unified
.arm
.text
.global test_entry
.type test_entry, %function
test_entry:
    ldr sp, =0x7fff0
    bl contracts
    mov r4, r0
    bl result_count
    mov r1, r4
.global test_done
test_done:
    b test_done
.size test_entry, .-test_entry
