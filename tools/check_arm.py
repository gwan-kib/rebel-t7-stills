"""Run linked lab image on a synthetic ARM CPU. Audit the separate target object."""

from pathlib import Path
from elftools.elf.elffile import ELFFile
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM
from unicorn.arm_const import UC_ARM_REG_SP, UC_ARM_REG_LR, UC_ARM_REG_R0, UC_ARM_REG_PC


def execute():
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
    for image, source in [("target-test", "target"), ("arm-test", "contracts")]:
        run(image, source)


def run(image, source):
    cpu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    cpu.mem_map(0x10000, 0x70000)
    with Path(f"build/{image}.elf").open("rb") as f:
        elf = ELFFile(f)
        for seg in elf.iter_segments():
            if seg.header.p_type == "PT_LOAD":
                cpu.mem_write(seg.header.p_vaddr, seg.data())

        def call(name):
            pc = elf.get_section_by_name(".symtab").get_symbol_by_name(name)[0][
                "st_value"
            ]
            cpu.reg_write(UC_ARM_REG_SP, 0x7FFF0)
            cpu.reg_write(UC_ARM_REG_LR, 0x70000)
            cpu.emu_start(pc, 0x70000, timeout=5_000_000, count=10_000_000)
            assert cpu.reg_read(UC_ARM_REG_PC) == 0x70000, "ARM timeout"
            return cpu.reg_read(UC_ARM_REG_R0)

        failure = call("contracts")
        assert not failure, f"ARM contract failed at tests/{source}.c:{failure}"
        print(f"Unicorn ARM {image}: {call('result_count')} assertions passed")


if __name__ == "__main__":
    execute()
