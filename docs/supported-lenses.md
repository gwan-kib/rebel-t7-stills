# Lens support

**No physical lens is qualified for capture or focus commands.** The ML host and Canon event paths are unresolved. Image processing works with copied pixels regardless of lens.

| Feature | Required signal | When missing |
|---|---|---|
| Peaking, zebras, false colour, crop guides | Usable Live View luma and display layer | No preview. A focus motor is unnecessary |
| RAW review | Valid CFA, levels, active buffer and timing | No RAW graph or warnings |
| Timer, burst and brackets | Ready camera and permitted release, plus stable manual exposure for HDR/night | Wait or refuse. Focus must be set independently |
| Motion | Live View and permitted release | No trigger |
| Trap | Reliable focus confirmation, including loss and reacquisition | `NO_LENS` or no edge |
| Stack | Live View, acknowledged directional motor steps, repeatable limits and recovery | `NO_LENS` or stop and request restore |

Mechanical manual focus, missing contacts or an adapter cannot establish electronic drive support. An AF-capable lens or a visible Canon focus indicator alone cannot establish reliable control either. Neither near/far unit size nor return to the same distance is universal. Focus breathing changes magnification and can defeat desktop alignment.

In the simulator `lens 0` removes both capabilities and `lens 1` restores both. The C interface tests them separately. A future qualification record would need exact lens and mode, drive or confirmation evidence, endpoint handling, missed events, timeout, cancellation and recovery. See [trap focus](features/trap-focus.md) and [focus stacks](features/focus-stack.md).
