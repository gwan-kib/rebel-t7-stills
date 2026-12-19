# Architecture and safety boundaries

The desktop and ARM implementations share a portable stills core. The ARM tests run on two emulators.

1. **Desktop** runs the [companion](../companion/__main__.py) and a host version of the [module](../platform/2000D.110/module.c). A simulated ML runtime registers the actual menu and supplies synthetic states, events and buffers. Real files can be processed separately.
2. **ARM** compiles the same portable C and the single `2000D.110` adapter into an object. One test links that exact object to simulated imports. Another recompiles with `T7_LAB` to connect an event rig. Both run on Unicorn. Neither executes Canon firmware.
3. **qemu-eos** development uses historical startup evidence, validation code and an isolated replay of the pinned MPU request branch. The generic QEMU test target uses the [same test entry](../tests/arm_start.S) as Unicorn. No ML code is injected into a Canon firmware image. See [emulation](emulation.md).

## Module lifecycle

[Upstream API 8](../vendor/ml/src/module.h) describes metadata, callbacks, property handlers and config arrays. The loader would resolve `is_camera`, `menu_add`, `menu_remove`, `snprintf` and compiler runtime helpers. `init` rejects mismatched identity, validates settings, enters BLOCKED and registers 27 Still entries. Configuration descriptors expose preferences only. `deinit` cancels a run and removes the same entries. No physical key mapping is installed. Portable key callbacks always pass events onwards. A cancellation request is serviced at a frame or shoot-task boundary.

There is no Canon startup trampoline, camera-side file service, authenticated buffer provider or capture driver. The simulation connector is compiled out of `build/2000D.110.o`. The non-lab module drops exposure events while blocked. This protects unconfirmed controls without treating user preferences as permissions. [Object and CPU checks](../tools/check_arm.py) inspect imports, callback tables and connector absence. These checks do not validate a real ML loader or its memory layout.

## Pixels

[Frames](../platform/2000D.110/frames.c) validates copies, stride, capacity and non-overlap. The RAW14 reader expands seven little-endian words per eight samples using the upstream packing model, preserving Bayer phase when subsampling complete 2 × 2 tiles. The UYVY reader extracts luma. Actual layouts, active areas, lifetime and buffer locks on 1.1.0 remain unknown.

[Analysis](../core/imaging.c) reads immutable preview luma or unpacked RAW sites and writes a separate one-byte indexed canvas. The [HUD](../core/hud.c) labels each mode. The caller must discard failed output. Display order is base false colour, zebra stripes, green edges, guides, the legend and labels. RAW clip markers sit below the graph. The [desktop viewer](../companion/view.py) feeds read-only image copies to [the C renderer](../tools/render.c), with a 30-second process bound. No rendering path has a file-writing camera API.

## Capture contract

[Sequence](../core/sequence.c) is a serialized, clock-driven state machine. `possible` checks program, capabilities, mode, lens, storage, memory, temperature and relevant exposure. `start` requires a nonzero group and a complete [driver](../core/stills.h). Failed begin must leave state unchanged. Success snapshots the preferences and the driver snapshots transient controls. No automatic start on load. Every acknowledged exposure carries group, zero-based index, length, program, EV offset and recovery ISO. There is no real file-number binding yet.

Each tick performs at most one release or lens step. Readiness and resource checks repeat. Review/busy can wait up to 60 seconds. Unsigned clock differences tolerate wrap when successive relevant deadlines are within half a 32-bit millisecond range. A step requires acknowledgment before settling. Cancellation, unload, exhausted storage, thermal stop, errors and normal completion use one restore path. Failed restoration retains the cause and prevents restarting the instance. The [rig](../tests/rig.h) models shutter, recovery ISO and focus position. It cannot prove a lens can return or an in-flight shutter can be interrupted. A future real backend must serialize events across tasks, acknowledge writes and completions, enforce finite waits, preserve Canon controls and stop if recovery is uncertain.

## Desktop pipeline and cost

[Registration and fusion](../companion/merge.py) develops one candidate at a time, estimates integer offsets from windowed bandpass thumbnails, compares two spectral weightings on two scales, then checks a spatial grid within the observable exposure range. It accumulates weighted linear RGB over the overlap. Large shifts and poor matches are rejected. Night and HDR compare both predicted luminance and individual RGB channels. They expand motion masks before fusion. Focus uses local detail as weight. See [benchmarks](testing.md).

For P pixels, K frames and bounded thumbnails of T pixels, image processing costs roughly O(K(P + T log T)) plus bounded spatial refinement. Peak working memory is O(P), with large float32 temporaries. Tracking state, motion grid and histogram have fixed size. Preview is O(display pixels). Review is O(sensor samples + display pixels). These budgets favour desktop merging. The [converter](../companion/dual.py) delegates one mosaic at a time to the vendored reconstruction process with a 180-second timeout. No companion process contacts the camera.
