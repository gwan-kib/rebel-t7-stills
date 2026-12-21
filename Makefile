SHELL := /bin/bash
override TARGET := 2000D.110
PY := python3
CORE := $(wildcard core/*.c) $(wildcard platform/$(TARGET)/*.c)
HEADERS := core/*.h core/*.inc platform/$(TARGET)/*.h vendor/ml/src/*.h vendor/ml/src/*.inc
WARN := -std=c11 -Wall -Wextra -Werror -Icore -Iplatform/$(TARGET) -Ivendor/ml/src
ARM := $(PY) -m ziglang cc -target arm-freestanding-eabi -mcpu=arm946e_s -marm -ffreestanding -Os $(WARN)
RAW := vendor/ml/modules/dual_iso
.PHONY: all host 2000D.110 arm-test test check sanitize clean
all: host 2000D.110
build:
	mkdir -p $@
host: build/render build/contracts build/cr2hdr build/stilllab
2000D.110: build/2000D.110.o
build/2000D.110.o: $(CORE) $(HEADERS) | build
	$(ARM) -r $(CORE) -o $@
build/contracts: tests/contracts.c tests/rig.h $(CORE) $(HEADERS) | build
	$(CC) $(WARN) -DT7_LAB -O2 $(CORE) $< -o $@
build/arm-test.elf: tests/contracts.c tests/arm_start.S tests/rig.h $(CORE) $(HEADERS) | build
	$(ARM) -g -DT7_LAB -DARM_LAB $(CORE) $< tests/arm_start.S -Wl,-e,test_entry -o $@
build/cr2hdr: $(wildcard $(RAW)/*) $(HEADERS) | build
	$(CC) -Wall -Wextra -Werror -std=gnu11 -DCR2HDR_HOST64 -fno-strict-aliasing -O2 $(RAW)/{cr2hdr,dither}.c -lm -o $@
sanitize: | build
	$(CC) $(WARN) -DT7_LAB -fsanitize=address,undefined -fno-omit-frame-pointer -no-pie -g $(CORE) tests/contracts.c -o build/checked
	ASAN_OPTIONS=detect_leaks=0 UBSAN_OPTIONS=halt_on_error=1 timeout 15 ./build/checked
build/target-test.elf: tests/target.c tests/arm_start.S build/2000D.110.o
	$(ARM) -g $^ -Wl,-e,test_entry -o $@
arm-test: build/arm-test.elf build/target-test.elf
	timeout 30 $(PY) -m tools.check_arm
.PHONY: qemu-test qemu-connected-test
qemu-connected-test: build/arm-test.elf build/target-test.elf
	timeout 90 $(PY) -m unittest tools.eos2000d.integration.DebuggerIntegrationTests tools.eos2000d.storage_integration -v
	timeout 45 $(PY) -m tools.check_arm --qemu
qemu-test: qemu-connected-test
	timeout 45 $(PY) -m unittest tools.eos2000d.integration.NamedDebuggerIntegrationTests -v
test: host
	timeout 10 ./build/contracts
	timeout 60 $(PY) -m unittest discover -s tools/eos2000d -t .
	timeout 180 $(PY) -m unittest discover -s tests
check: test arm-test sanitize raw-sanitize evidence docs-test
.PHONY: evidence
evidence:
	timeout 10 $(PY) tools/check_evidence.py
	timeout 15 $(PY) tools/check_mreq.py
clean:
	rm -rf build
build/stilllab: tools/stilllab.c tests/rig.h $(CORE) $(HEADERS) | build
	$(CC) $(WARN) -DT7_LAB -Itests -O2 $(CORE) $< -o $@
.PHONY: raw-sanitize
raw-sanitize: | build
	$(CC) -Wall -Wextra -Werror -std=gnu11 -DCR2HDR_HOST64 -fno-strict-aliasing -fsanitize=address,undefined -fno-omit-frame-pointer -no-pie -g -O1 $(RAW)/{cr2hdr,dither}.c -lm -o build/checked-raw
	ASAN_OPTIONS=detect_leaks=0 UBSAN_OPTIONS=halt_on_error=1 timeout 45 $(PY) tools/check_raw.py
.PHONY: bench
bench: | build
	$(CC) $(WARN) -O2 core/*.c tools/benchmark.c -o build/bench
	timeout 15 ./build/bench
build/render: tools/render.c $(CORE) $(HEADERS) | build
	$(CC) $(WARN) -O2 core/*.c $< -o $@
.PHONY: bench-photos
bench-photos:
	for kind in night focus hdr correlated; do timeout 240 $(PY) tools/bench_photos.py $$kind || exit 1; done
.PHONY: docs-test examples-test
docs-test: host
	timeout 45 $(PY) tools/check_docs.py
examples-test: host
	timeout 300 $(PY) tools/check_examples.py
