# T7 USB collector

- Work in this independent folder. Keep both camera firmware trees untouched. Do not commit data, SDK files, serials, ROMs, private images or exports.
- Keep the read-only client access and STGM_READ. Do not add driver changes, service commands, direct PTP writes, capture, firmware, boot changes, card mutation or recording. The sole temporary control is the explicitly selected Live View route with snapshot, restoration and verification. Stop when identity conflicts.
- Require a matched model and 1.1.0 immediately before any temporary control. USB VID/PID alone identifies a candidate. Never convert public constants or simulation into device measurements.
- Read docs/remaining_blockers.md before interpreting results. A report is evidence of the interface, not an internal state trace. Check mode, version, source, statuses, units and hashes. Do not pool simulated and physical timings.
- Maintain the approved fields in the readers and the explicit report member list. Treat names, EXIF blobs, path strings, raw exception details and object identifiers as private. Never upload automatically.
- Use the bundled Python with -I -B and run tests/test_all.py. Rebuild C# after edits. Test with simulation first. Do not package any local CanonSDK folder or personal data. Follow docs/development.md.
- Keep USB listing separate from ordinary collection. An existing card still requires explicit selection. A new still requires its own prompt. Never include session tokens, frame numbers from names, comparison grids or absolute capture times in reports. Photo firmware is file evidence only.
