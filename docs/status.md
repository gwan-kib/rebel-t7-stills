# Feature status and evidence

**No feature here has been physically tested or installed.** The sole target `2000D.110` produces a real relocatable ML API 8 ARM object. It has no boot path or live driver. All GUI, card, lens and release connections require a verified ML host and continued Canon operation. The table lists additional dependencies. A plus in a feature name does not indicate hardware validation.

- **Source** means inspected or implemented code. **Host** runs compiled or Python code on a computer. **ARM lab** executes a build with simulated events on a generic CPU. **Object** executes the unchanged target linked to four service substitutes. **Historical QEMU** describes earlier Canon firmware experiments. No simulated result proves an installed feature.
- [Assumptions](assumptions.md) covers estimates. [Testing](testing.md) gives results and [reuse](reuse.md) pins revisions. Most display and sequence contracts run on both host and ARM lab. Formatted menu strings and file I/O run on host only.

| Feature | Implemented and integrated | Evidence | Additional camera dependency |
|---|---|---|---|
| [Still menu](features/menu.md) | 23 options plus four action/readout rows, help and errors | Host menu and object lifecycle | GUI task, fonts and display ownership |
| [Buttons](features/buttons.md) | Pass-through and deferred cancel | Object 39 portable codes, host/ARM Menu cancellation | Key translation, dispatch order and concurrency |
| [Module support](features/modules.md) | API tables and loader callbacks | Object symbols and init/remove tests | Real ML loader, relocations and service ABI |
| [Settings](features/settings.md) | ML descriptors and checked host save/reload | Host config round-trip, invalid input and no auto-arm | Card mount, config load/save and power-loss behaviour |
| [ISO and shutter](features/exposure.md) | Read-only property adapters, code lookup, readout and HUD | Host/ARM event series, synthetic formatting | 1.1.0 property width, timing and exposure correlation |
| [RAW histogram](features/raw-histogram.md) | Review-only RGB counts, graph, CR2 export | Known bins and full-size generated CR2 | Stable post-shot RAW ownership, geometry, levels and review timing |
| [RAW clip](features/raw-clipping.md) | High/low markers and exact counters | Host/ARM boundary cases and PPM | CFA origin and validation against actual exposure |
| [Peaking](features/peaking.md) | Adjustable luma Laplacian | Sharp step and blurred/ramp input | Live View buffer and cadence |
| [Highlight zebras](features/highlight-zebras.md) | Red diagonal threshold | Known bright ramp position | Luma scale and display mapping |
| [Shadow zebras](features/shadow-zebras.md) | Independent blue threshold | Dark ramp and conflicting controls | Luma scale and display mapping |
| [False colour](features/false-colour.md) | Five zones and labelled key | Exported legend pixel checks | Correct bitmap palette and fit |
| [Cropmarks](features/cropmarks.md) | Thirds, square, 16:9 | Known coordinates, immutable source | Sensor framing relative to display |
| [Intervalometer](features/intervalometer.md) | Delay, count, interval, cancel | Deadlines, wraparound and restore | Ready, capture completion and free-space signals |
| [Motion](features/motion.md) | Grid, sensitivity, cooldown and count | Synthetic change, static, cooldown and re-arm | Preview cadence and release permission |
| [Trap](features/trap-focus.md) | Confirmation edges and lens gate | Held focus, reacquisition, busy and review gaps, incompatible lens | Valid confirmation source and compatible lens |
| [Focus stack](features/focus-stack.md) | Relative steps and group IDs in simulation. Desktop grouping, alignment and sharp fusion | Cancel, motor failure, shifted pairs and 24 MP merge | Motor acknowledgments, endpoints, settling, recovery, actual file IDs |
| [Dual ISO](features/dual-iso.md) | Fixed/automatic recovery policy and single-shot request only | Host/ARM pair, HTP, metering, clipping and restore checks | Sensor table, data coherency, polarity, reversible application and real artifact testing |
| [CR2 to DNG](features/conversion.md) | Desktop ML reconstruction, model check, CFA, D65, WB and batch skips | Synthetic full-size CR2, two phases, four gain cases, decoder, pixels and eight synthetic colour patches | Desktop independent of boot. Real interleaved colour and exposure references absent |
| [HDR](features/hdr.md) | Shutter-offset bracket simulation and desktop alignment, masking and fusion | Range, shutter change and storage failures, colour motion, single-channel highlight recovery and 24 MP bracket | Manual aperture stability, shutter override/readback and file binding |
| [Night](features/night.md) | Fixed-exposure requests and desktop burst processing | Noise reduction, misalignment, equal-luminance motion and single-frame fallback | Sustained readiness, buffer and exposure feedback |
| [Diagnostics](features/diagnostics.md) | Memory, frame duration, errors and host profiling | Simulated readings, low-memory and full-storage checks | Trustworthy telemetry and nonblocking time source |
| [Temperature](features/temperature.md) | Unavailable/uncalibrated/calibrated distinction, thermal stop | Missing and raw labels plus simulated protection | Calibrated source and thermal events |

## Where the ARM tests ran

The revised lab adds eight Bayer-site checks for a total of 232. The module still has 68 checks with substitute services. [USB observations](2000D-110/usb-observations.md) describe the separate photo transfer test. No on-camera feature has been enabled.

The [Unicorn run](https://github.com/gwan-kib/rebel-t7-stills/actions/runs/50522461508) and [qemu-eos run](https://github.com/gwan-kib/rebel-t7-stills/actions/runs/50522110099) each passed the same 68 object checks and 224 lab assertions. These use simulated ML services and synthetic inputs. The QEMU job also exercised four debugger tests. Its 2000D machine-list check verifies registration only.

## Startup dependency

The original direct-entry experiment stopped at the initial Intercom request. The [ROM1 reset-window experiment](emulation.md) runs Canon's own earlier initialization. Two runs of the stills emulator reached GUI and playback task entries and the Startup epilogue. These are experimental Canon milestones. The ARM stills tests use substitute ML services. No ML handoff, installable package, physical capture, visible Canon menu, thermal measurement or hardware rollback is verified.
