# Diagnostic coverage and interpretation

Version 2.0, 21 December 2026. The initial build passed offline checks. A later Windows USB run on one Rebel T7 read four selected JPEGs. See the [physical test results](../../../docs/2000D-110/usb-observations.md) for scope and limitations.

| Diagnostic | Tested here | Requires hardware for ground truth | Project use | What remains |
| --- | --- | --- | --- | --- |
| USB detection and alias checks | Windows empty enumeration, COM value and key round trip, mock aliases, wrong models, multiple targets | Yes | Target separation | Rebel T7 observed. Regional aliases remain untested on hardware. |
| Model and firmware | Missing, conflicting, matching and different mock strings | Yes | Prevent wrong-firmware tests | WPD and WIA returned the unconfirmed prefix in 3-1.1.0 |
| Device protocol, keys, command and image format IDs | Simulated parsing, compiled COM readers | Yes | Driver compatibility | WPD commands describe Windows support, no raw PTP opcode dump |
| Battery, power, storage and object count | Mock readings and one physical USB session | Yes | Interval and burst limits | Card data cannot identify flash or free RAM |
| Still capture settings | 26 WPD keys and 42 WIA entries with mock rows, sparse Windows regression | Yes | Exposure, focus, flash and resolution mapping | Windows can return battery and count only |
| Canon settings and descriptors | Scalar, array, structure, string, alias and missing SDK tests | Yes, licensed SDK | ISO, shutter, aperture, lens, focus, drive, style, bracketing and preview | Actual support, access codes and lens values |
| PC timing | Samples, repeated statistics, timeout, retry and cancel tests | Yes | Poll scheduling, performance budgets | No packet timing, internal latency or guaranteed capture readiness |
| Observe settings | Simulated ISO, focus changes and busy window | Yes, SDK | Exposure and trap-focus behavior | Change brackets include polling delay. No motor start or acquisition time |
| Live View | Synthetic JPEG, one-frame opt-in, mocked route restoration and guards | Yes, SDK | Overlay geometry and delivery budget | Real Canon stream, internal buffers, true dropped-frame count and sensor stride |
| Guided USB detection and transfer | Mock new/old files, disconnect and denied consent | Yes | Sample acquisition, speed | Manual shutter can be blocked. No auto trigger, no request-to-capture timing |
| Existing USB stills | Picker, refusal, approved transfer, stale identifier, changed size, cleanup and privacy with fixtures | Yes | Exposure and RAW evidence without tethered shooting | Four physical JPEG transfers passed. CR2 transfer remains unverified. |
| JPEG, EXIF and Canon MakerNotes | Four USB JPEGs, generated JPEG, privacy and MakerNote fixtures | Original stills suffice | Exposure values, clipping, focus comparison, thermal trend | Lens-specific tags, calibrated temperature and real shooting intervals |
| RAW and sensor analysis | Generated Bayer DNG via LibRaw and synthetic CR2 precision header | Original CR2 suffices | RAW histogram, black/white and colour processing | Real 1.1.0 CR2 needed for qualification |
| HTML, JSON, CSV, ZIP and privacy | Full simulated UI, 19 members, SHA-256, private originals and duplicate export tests | No | Reproducible analysis | Integrity checks do not authenticate provenance |
| Hardware checklist | Project and source review | Independent platform evidence | KI-019, #41, #44 and #45 | All four remain open |

## The 13 photography tests

| Guided test | Evidence to inspect | Limit |
| --- | --- | --- |
| ISO progression | ISO, exposure and channel levels | Lighting must be controlled |
| Exposure bracketing | EV, shutter, aperture and Canon AEB codes | Manual comparison |
| Highlight clipping | Sites at or above white | JPEG clipping is processed |
| Shadow clipping | Sites at or below black | Black-level noise matters |
| Dynamic range | Bracketed active-site counts | No calibrated stop estimate |
| Colour reproduction | Mean RGB, colour matrices and WB | No automatic chart scoring |
| Focus changes | Focus codes and lens metadata | No motor telemetry |
| Sharpness and peaking | Mean absolute horizontal luma difference on a thumbnail | Proxy only |
| Motion detection | JPEG brightness shift and mean residual change against the preceding comparable sample | Movement, focus and framing can all cause change |
| Low light | JPEG local residual spread, RAW black counts and exposure | Texture, JPEG processing and noise all affect the result |
| Continuous stills | EXIF intervals in sample order | No invented subsecond precision |
| RAW and JPEG | Match by test, settings and order | No private filenames or automatic pair claims |
| Long exposure | Exposure and processing times | No internal dark-frame timing |

## Fields

JPEG motion comparison uses a 64 by 48 luminance grid. The median signed difference estimates global brightness drift. The mean absolute difference after subtracting that drift measures remaining change. Low-light MAD is the median absolute deviation of each interior pixel's luminance from its four-neighbour average, centred on the median residual. Both scores are in 8-bit luminance units. Neither is a calibrated sensor measurement. Only scalar results are published.

The reader reports EXIF intervals for increasing timestamps of equal precision within the same batch, test, model, origin and format. Card order and file selection order may differ from capture order. Missing or equal timestamps give no interval. Canon MakerNote and explicitly labelled EXIF Software firmware values remain file-only. A discrepancy between tags needs manual review.

Settings carry source-specific IDs, raw numeric values where readable, type, byte size when known, choices or ranges, access information, timestamp, status and optional interpretation. The timestamp is the host's collection or conversion time. SDK exposure labels are approximations from Canon codes. The codes remain authoritative. Unsupported fields have nulls. A zero is retained. WPD and WIA describe different units and drivers can cache responses. The SDK descriptor access code is retained without guessing write permission. The collector never changes settings to discover more options.

USB delivery FPS counts successful JPEG deliveries across the observation interval. Preview latency measures the SDK download call. Not-ready polls are counted separately from busy responses. A JPEG has no raw sensor stride. Settings observed near the start are not guaranteed per-frame exposure readings. The latest preview run replaces earlier preview metrics in memory. Every successful step has its own ZIP.

LibRaw reports dimensions as width and height. Active coordinates are left, top, width, height. Bayer indices select the channel array, including the second green. White thresholds prefer per-channel values when present. The encoded bit precision is read only from a supported CR2 lossless JPEG header. No precision is inferred from white level. MakerNote codes remain raw except for the labelled temperature estimate. UTC collection time and relative EXIF intervals are kept separately. Sample analysis time includes decoding and host processing. WPD MB/s uses decimal megabytes. The timing summary uses population standard deviation.
