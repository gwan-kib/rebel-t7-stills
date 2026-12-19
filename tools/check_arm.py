"""Run two ROM-free ARM contract images on Unicorn or a generic QEMU board."""

import argparse
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import time

from elftools.elf.elffile import ELFFile
from tools.eos2000d.qemu_probe import Gdb, arm_register


def audit():
    with Path("build/2000D.110.o").open("rb") as f:
        obj = ELFFile(f)
        assert obj.header.e_machine == "EM_ARM" and obj.header.e_type == "ET_REL"
        symbols = obj.get_section_by_name(".symtab")
        imports = {
            s.name
            for s in symbols.iter_symbols()
            if s.name and s["st_shndx"] == "SHN_UNDEF"
        }
        assert {s for s in imports if not s.startswith("__aeabi_")} == {
            "menu_add",
            "menu_remove",
            "is_camera",
            "snprintf",
        }
        for key in ("info", "config", "cbr", "prophandlers"):
            assert symbols.get_symbol_by_name(f"__module_{key}_t7still")
        assert not symbols.get_symbol_by_name("t7_connect")
        print("2000D.110 ARM object: API tables present, lab driver absent")


def unicorn_run(path, entry, done):
    from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM
    from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_PC

    cpu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    cpu.mem_map(0x10000, 0x70000)
    with path.open("rb") as stream:
        for seg in ELFFile(stream).iter_segments():
            if seg.header.p_type == "PT_LOAD":
                assert seg.header.p_vaddr == seg.header.p_paddr
                assert 0x10000 <= seg.header.p_vaddr
                assert seg.header.p_vaddr + seg.header.p_memsz <= 0x70000
                cpu.mem_write(seg.header.p_vaddr, seg.data())
    cpu.emu_start(entry, done, timeout=5_000_000, count=10_000_000)
    assert cpu.reg_read(UC_ARM_REG_PC) == done, "ARM timeout"
    return cpu.reg_read(UC_ARM_REG_R0), cpu.reg_read(UC_ARM_REG_R1)


def qemu_run(path, entry, done):
    """Boot our test ELF on Versatile/PB. Read only test registers."""
    binary = Path(os.environ["QEMU_DEBUGGER_TEST_BINARY"]).resolve(strict=True)
    with TemporaryDirectory(prefix="still-cpu-") as tmp:
        sock = Path(tmp) / "gdb.sock"
        command = [
            str(binary),
            "-M",
            "versatilepb",
            "-m",
            "16M",
            "-S",
            "-nodefaults",
            "-display",
            "none",
            "-monitor",
            "none",
            "-serial",
            "none",
            "-gdb",
            f"unix:{sock},server,nowait",
            "-kernel",
            str(path.resolve()),
        ]
        proc = subprocess.Popen(
            command, cwd=tmp, env=dict(os.environ, QEMU_AUDIO_DRV="none")
        )
        try:
            deadline = time.monotonic() + 6
            while not sock.exists():
                if proc.poll() is not None or time.monotonic() >= deadline:
                    raise RuntimeError("QEMU failed to open test socket")
                time.sleep(0.02)
            debugger = Gdb(sock)
            try:
                assert debugger.command("?")[0] in "ST"
                initial = arm_register(debugger.command("g"), 15)
                assert (
                    initial == entry
                ), f"Unexpected ELF start {initial:#x}, expected {entry:#x}"
                assert debugger.command(f"Z1,{done:x},4") == "OK"
                debugger.resume()
                assert debugger.receive(time.monotonic() + 8)[0] in "ST"
                regs = debugger.command("g")
                assert arm_register(regs, 15) == done, "Unexpected test stop"
                return arm_register(regs, 0), arm_register(regs, 1)
            finally:
                debugger.sock.close()
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=3)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=3)


def execute():
    if not __debug__:
        raise RuntimeError("Run tests with Python assertions enabled")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--qemu", action="store_true", help="use QEMU_DEBUGGER_TEST_BINARY"
    )
    use_qemu = parser.parse_args().qemu
    audit()
    runner, engine = (
        (qemu_run, "qemu-eos Versatile/PB")
        if use_qemu
        else (unicorn_run, "Unicorn ARM")
    )
    for image, source, expected in (
        ("target-test", "target", 68),
        ("arm-test", "contracts", 224),
    ):
        path = Path("build") / (image + ".elf")
        with path.open("rb") as stream:
            elf = ELFFile(stream)
            sym = elf.get_section_by_name(".symtab")
            entry = elf.header.e_entry
            assert entry == sym.get_symbol_by_name("test_entry")[0]["st_value"]
            done = sym.get_symbol_by_name("test_done")[0]["st_value"]
        count, failure = runner(path, entry, done)
        assert not failure, f"ARM contract failed at tests/{source}.c:{failure}"
        assert count == expected, f"Executed {count} of {expected} checks"
        print(f"{engine} {image}: {count} assertions passed")


if __name__ == "__main__":
    execute()
