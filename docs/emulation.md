# What the emulators establish

`2000D.110` is the only active profile. The [manifest](2000D-110/rom-manifest.json) and [evidence snapshot](2000D-110/stub-evidence.json) reproduce public metadata from the old dev history. Narrative references inside those two JSON snapshots are relative to the [original research directory](https://github.com/gwan-kib/magiclantern_simplified_2000D_130/tree/6d08a448a52ce92cb09fe70a924c8d1675e98c69/docs/2000D-110). They contain no ROM images. No authorized ROM1 was present in the accessible workspace or supplied files. The unusable ROM0 consists of a repeated word and is explicitly rejected.

## Results from this project

- `make evidence` checks the agreement of the manifest, recorded RAM-copy boundaries and hash, historical startup PCs and negative evidence. It compiles and executes the [request branch](../vendor/qemu/mpu-request.inc) with a test state and IRQ counter. At initial zero, writing `0x0083DC00` gives no IRQ. Starting the request bit high gives one IRQ, and repeating the write gives none. The earlier high level is a counterfactual only. We did not change the emulated camera's default behaviour.
- The branch was also compared against the full pinned `hw/eos/mpu.c` by SHA-256 and fragment comparison. The profile patcher and `--check` were run on a disposable source subset. Seventy-nine public tests exercised emulated FlashIF behaviour, ROM checks, observer parsing, debugger deadlines and startup evidence validation.
- `make arm-test` separately executes the object and the simulated program in Unicorn. The four ML service substitutes do not run Canon, load a card or establish a usable ML menu on a body.
- No patched QEMU executable was available locally. The Linux package route failed and the available source subset was insufficient for a full emulator build. The source-build workflow and four stopped-machine GDB/QMP transport tests were not executed locally. The connected GitHub source history records earlier work. No current private firmware replay, Canon boot, on-camera ML execution or continued Canon operation was observed.

## Earlier Canon execution, all historical

| Earlier experiment | What was observed | Remaining boundary |
|---|---|---|
| Normal reset | Filler at the high reset address and undefined-vector loop | Main never reached |
| Explicit direct entry with ROM1 | Nine ordered breakpoint stops through init-task entry and 315,804 bytes copied to RAM with matching hash | First timer IRQ hits high-vector filler |
| Direct entry with low vectors | IRQ handler reached, later Startup line 220 assertion | Flash identification unsuccessful |
| Above plus provisional `c22539` | Later tasks run. Two 120-second traces each show ten task entries, 11 PropMgr dispatches and one queued Intercom request. PowerMgr and HotPlug continue scheduling | Initial callback missing, mask 2 remains. No confirmed filesystem mount, GUI loop, display or full startup |

The [startup validator](../tools/eos2000d/qemu_smoke.py) requires ROM identity, ordered execution and the full copy. The literal at `FE0C3B34` is excluded from executable checkpoints. The provisional flash ID is one of several accepted tuples. KI-019 remains open. The Intercom observation is KI-020 and [issue 41](https://github.com/gwan-kib/magiclantern_simplified_2000D_130/issues/41). Both the previous zero and the first request have mask `0x00100000` clear. The model expects a falling edge. Even delivery of that interrupt would leave a generic response table and the T7 exchange unresolved. A queued message alone cannot demonstrate a wire transfer. Do not equate a scheduled power wait with a halt.

[PR 42](https://github.com/gwan-kib/magiclantern_simplified_2000D_130/pull/42) is merged. The newer [PR 43 continuation](https://github.com/gwan-kib/magiclantern_simplified_2000D_130/blob/58470f49b59fdc28cb8e1a66225cb330c158b9e1/docs/2000D-110/software-continuation.md) tightens integrity and debugger handling. It supplies no replacement proof of GUI startup. Raw traces and personal logs remain excluded.

## Optional reproduction tiers

For public checks use `make -j2 check`. For a full emulator use the [pinned source workflow](../.github/workflows/qemu-source-build.yml) in an isolated build directory. It exports qemu-eos, dtc and keycodemapdb, checks revisions, compares and applies the patch to an exported copy, and builds only ARM softmmu. Never apply the patch to a working source repository. With `QEMU` set to that executable the separate transport check is

```sh
QEMU_DEBUGGER_TEST_BINARY="$QEMU" timeout 90 python3 -m unittest tools.eos2000d.integration -v
```

**Private optional procedure, skipped here.** It is solely for an existing authorized offline archive and a locally built emulator. The workdir and private output parent must be absolute paths outside Git and cloud sync, with the existing matching `2000D/110/ROM1.BIN` beneath the workdir and no ROM0. The validator requires 33,554,432 bytes and the exact manifest SHA-256. Stop on any mismatch. No new dump is requested. The following is the historical experiment with explicit assumptions and bounded times. It uses only virtual disk files.

```sh
set -eu
test -x "$QEMU"
test -d "$WORKDIR"
test -d "$PRIVATE"
python3 -m tools.eos2000d.qemu_workdir "$WORKDIR" --firmware 110
python3 -m tools.eos2000d.qemu_workdir "$WORKDIR" --firmware 110 --create-disks
timeout 330 python3 -m tools.eos2000d.qemu_probe "$WORKDIR" --binary "$QEMU" \
  --log-dir "$PRIVATE/handshake-120" --start-main --low-vectors \
  --flash-id c22539 --repeat 2 --timeout 120 --flashif-trace --task-trace --sample-interval 5
python3 -m tools.eos2000d.qemu_task_report "$PRIVATE/handshake-120/low-vectors-1"
```

Keep all results private. An outer timeout, incomplete packet stream or missing RAM proof cannot count as success. No firmware images, private disk files or logs are inputs to the public workflows.
