"""Replay the idle transmit branch from a pinned *source* tree, without a ROM."""

import hashlib
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

PIN = "b2410681a98033aef6563f04604e9a19790a4f1a663e851eb1ddfd58786d3a01"


def compare(tree):
    data = (Path(tree) / "hw/eos/mpu.c").read_bytes()
    if hashlib.sha256(data).hexdigest() != PIN:
        raise ValueError("Use the pinned qemu-eos v4.2.1 mpu.c")
    text = data.decode()
    a = text.index("int prev_value = eos_state->mpu.status;")
    b = text.index("\n    }\n    else", a)
    return "\n".join(line.rstrip() for line in text[a:b].splitlines())


def check(tree=None):
    fragment = Path(__file__).resolve().parents[1] / "vendor/qemu/mpu-request.inc"
    branch = fragment.read_text().split("\n", 1)[1].rstrip("\n")
    if tree and compare(tree) != branch:
        raise ValueError("Vendored QEMU branch mismatch")
    # Only the hardware and IRQ counter are doubles. Execute the upstream branch.
    program = (
        """
#include <stdint.h>
#include <assert.h>
struct state {
    struct { int status, receiving, sending, recv_index, recv_buffer[2]; } mpu;
    struct model { int mpu_request_bitmask, mpu_mreq_interrupt; } *model;
};
static int interrupts;
static void eos_trigger_int(int irq, int delay) { assert(irq==1 && !delay); interrupts++; }
static void write_port(struct state *eos_state, int value) {
    const char *msg; intptr_t msg_arg1; int receive_finished;
"""
        + branch
        + """
}
int main(void) {
    struct model m = {0x00100000, 1};
    struct state s = {.model=&m};
    write_port(&s, 0x0083dc00);
    assert(!interrupts && !s.mpu.receiving);
    /* Counterfactual initial level, not a proposed firmware change. */
    s.mpu.status = m.mpu_request_bitmask;
    write_port(&s, 0x0083dc00);
    assert(interrupts==1 && s.mpu.receiving);
    write_port(&s, 0x0083dc00);
    assert(interrupts==1);
}
"""
    )
    with TemporaryDirectory() as d:
        exe = Path(d) / "probe"
        subprocess.run(
            ["cc", "-x", "c", "-", "-o", exe],
            input=program,
            text=True,
            check=True,
            timeout=10,
        )
        subprocess.run([exe], check=True, timeout=2)
    print("mpu.c branch replay: baseline 0 IRQ, hypothetical previous high 1 IRQ")


if __name__ == "__main__":
    check(sys.argv[1] if len(sys.argv) > 1 else None)
