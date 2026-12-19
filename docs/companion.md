# Working with photos offline

Start from a [built checkout](building.md) with the virtual environment active. Copy originals to your computer first. Run the commands from the project root. All the examples below use new files. Skip `examples` if you already created `build/samples` in the quick start. Choose fresh names for existing outputs.

## Open the right terminal

On Windows launch [Ubuntu from PowerShell](windows.md). On Linux open Terminal. If you see the `T7 lab` banner, type `quit` first. Run all photo commands in **Bash**. The JSON example further down is file content.

**Bash · start in any folder · after setup**

```bash
cd ~/rebel-t7-stills
source .venv/bin/activate
pwd
ls Makefile build/render build/cr2hdr
```

Expect the project folder and all three filenames. If a built tool is missing, use `make host` here. Keep this window open. The paths below start in this folder. In Ubuntu on Windows, type `explorer.exe .` here to open the same folder in File Explorer.

## Try a complete batch

**Bash · project folder · `.venv` active**

If `build/samples` exists, skip the generator. If `build/results` exists, choose a new destination such as `build/results-2`.

```bash
python3 -m companion examples build/samples
python3 -m companion batch build/samples/*.json -o build/results
```

This generates two focus planes, three exposures and six night frames with known shifts. Inspect the `used` number and `decision` printed per group. The supplied groups should use 2, 3 and 6 frames respectively. Each output is an RGB 16-bit display TIFF with its JSON report in ImageDescription. Report indices start at zero. `shift_yx` is the vertical then horizontal translation applied to the candidate. A rejected frame stays on disk. If the decision is `single frame preferred` the reference image is rendered alone. Keep that original too.

## Make a group from existing pictures

Pass photos in shooting order. The following commands work with the examples. Replace the file list with quoted names of your local copies for your own group. No images are moved. A manifest stores paths relative to itself and can be moved with the directory tree intact. Use only your own trusted group files.

**Bash · project folder · after creating the samples**

```bash
python3 -m companion group hdr build/samples/hdr-*.png --ev=-2,0,2 -o build/grouped/tripod.json
python3 -m companion batch build/grouped/tripod.json -o build/grouped/processed
```

**JSON file · example only · do not paste into a terminal**

The `group` command already creates a manifest. If writing one yourself, use a text editor and save this example beside the three photos. Each path is relative to the JSON file.

```json
{"kind":"hdr","files":["hdr-0.png","hdr-1.png","hdr-2.png"],"ev":[-2,0,2]}
```

For `focus` or `night` omit `ev` entirely. The first image anchors those groups. For `hdr` include one EV per file in relative stops, always including zero as the reference. Shorter exposures have negative values. An ordered file list is safer than a wildcard with unpadded numbers. Use one unique manifest basename per batch.

## Run individual jobs

**Bash · project folder · after creating the samples**

```bash
python3 -m companion hdr build/samples/hdr-*.png --ev=-2,0,2 -o build/scene.tif
python3 -m companion focus build/samples/focus-*.png -o build/detail.tif
python3 -m companion night build/samples/night-*.png -o build/dusk.tif
python3 -m companion preview build/samples/focus-0.png --high 245 --low 12 --false --crop 2 -o build/legend.png
```

Merges take 2–40 distinct, equally oriented images of equal size, at least 32 pixels per side, at most 8192 per side and 32 MP. Use standard sRGB JPEG/PNG, already rotated 8/16-bit sRGB RGB TIFF, or compatible CR2/DNG. Rendered files assume sRGB without ICC transformation. JPEG/PNG are converted through 8-bit RGB with EXIF transpose. LibRaw develops RAW files using camera white balance with linear output and automatic brightness off. Keep colour and exposure processing consistent. Develop Dual ISO first. A tripod helps. Rotation, parallax, zoom, large motion and focus breathing remain limitations.

## Rehearse RAW review and conversion

The synthetic generator requires the development pins. It makes two full-size CR2 containers with generated sensor values. These contain no Canon firmware, real photo, serial number or user metadata.

**Bash · project folder · development packages installed**

Skip the first line if you already generated `build/raw`. The next line creates a temporary checksum list for the generated inputs.

```bash
python3 tests/synthetic.py build/raw
sha256sum build/raw/*.CR2 > build/originals.sha256
python3 -m companion review build/raw/normal.CR2 -o build/raw-review.png
python3 -m companion convert build/raw/*.CR2 -o build/dng
sha256sum -c build/originals.sha256
test -s build/dng/dual.DNG
test ! -e build/dng/normal.DNG
```

Expect `24170300` sites in the review JSON. The converter should report approximately 2 EV, GBRG and 6020 × 4014 for the interleaved file and skip the normal one. The output contains a mosaic, colour matrix, orientation and neutral data. Source EXIF, GPS and preview images are not copied. Reopen the result in a RAW editor and check for row bands, highlight detail, magenta/green casts and neutral balance. [Conversion notes](features/conversion.md) explain the limits of synthetic colour tests.

## Output discipline

The tools reopen each TIFF and DNG, compare pixels and key metadata, then publish a new file by hard link on the same filesystem. PNG and JSON also use the no-overwrite publisher. A failed job makes a batch exit with status 1 after other jobs run. A conservative skip is successful and creates no DNG. Existing files, including symlinks, cause an error at publication. Do not use a removable FAT volume. A power loss can leave a temporary file. No metadata or orientation callback writes to originals. Keep personal inputs, group lists, logs and outputs out of version control.
