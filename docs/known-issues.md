# Known issues and troubleshooting

| Symptom | Explanation and response |
|---|---|
| `sudo`, `source` or `make` unrecognized in PowerShell | Open [Ubuntu on Windows](windows.md) and wait for the Bash prompt ending in `$` |
| `No module named companion` or missing Makefile | In Bash, enter `cd ~/rebel-t7-stills` and then `source .venv/bin/activate`. Check `pwd`. See [build setup](building.md) if the files are missing |
| Simulator says `Invalid or unavailable operation` after a shell command | Type `quit`. When the Bash prompt returns, run the shell command there |
| No boot file or physical Still menu | Expected. This is an ARM research module. There is no working 1.1.0 ML host. Follow the [installation stopping point](installation.md) |
| The Canon startup check passes but there is no Still menu | Expected. The private check observes Canon task entry. The ML stills module runs only in separate test programs. See [emulation](emulation.md) |
| Reset, flash assertion or Intercom wait under QEMU | These are distinct historical stages. Review [emulation](emulation.md). Never inject a response to obtain a passing result |
| Windows reports `3-1.1.0` | The prefix is unresolved. Leave controls locked. [Offline analysis](2000D-110/usb-observations.md#offline-regression) still works |
| The ISO test has four photos but remains incomplete | The test checks ISO values, fixed aperture and shutter, and consistent dimensions within one selection. Four ISO 100 photos cannot establish an ISO progression |
| Unavailable driver or no current value | Physical inputs are blocked. In the lab turn on EXPO or DIAG. Unknown meter, clock and sensor values must stay unknown |
| Invalid settings | Check option ranges, step increments and LOW below HIGH when both are on. Restart the lab in an empty directory for corrupt saved preferences |
| No review graph or misleading exposure | Enable HIST and issue `review`. Preview uses processed luma. The lab's black and white levels are synthetic. Auto values await events |
| Motion keeps firing or misses a subject | Camera movement, flicker and grid spacing matter. Lower sensitivity or increase cooldown. Trigger edges during cooldown are discarded |
| Sequence refuses, pauses or stops | Check manual exposure, frame count, lens capability, mode, space, 64 KiB guard, ready state, thermal stop or restoration failure. The manual signal is a proxy for stable aperture. No separate iris feedback exists |
| Focus fringes, double edges or soft stack | Use fixed framing and light with small steps. Registration is integer translation only. Focus breathing and subject motion can leave seams |
| Night output chooses one photo | The merge rejected all other frames. Look for large masked areas, correlation below threshold or image-wide changes. The first frame must be a good anchor |
| Flat or clipped HDR | Verify ordered EV values and linear exposure ratios. A rendered JPEG may have a tone curve that differs between frames. Extreme clipped areas have limited motion evidence |
| Conversion skips a file or shows coloured lines | Regular CR2s should skip. Low signal, repeating texture, unsupported patterns or gain mismatches can be ambiguous. Retain the original. No real colour-chart qualification is available |
| Memory error or stalled desktop export | Use one batch job at a time with adequate free RAM and temporary space. The converter and C viewer time out after 180 and 30 seconds respectively. A force-kill can leave an unpublished temporary file |
| Missing binary, `FileExistsError` or hard-link failure | Run `make host` in the project root, choose a new name and write to a local Linux filesystem. The lab also refuses repeated PPM names |

The lab is serialized. Thread safety, real buffer locks, lens endpoints, scheduling during shutter actuation, card atomicity, physical diagnostics and crash logging are unqualified. No tested on-body rollback exists. See [recovery](recovery.md).
