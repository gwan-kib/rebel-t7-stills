"""Local launcher for the Windows desktop build."""
from datetime import datetime
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
BUILD = ROOT / "build"
OUT = ROOT / "My Results"

def new_folder(label):
    dest = OUT / (label + datetime.now().strftime(" %Y-%m-%d %H-%M-%S-%f"))
    dest.mkdir(parents=True)
    return dest

def simulator():
    folder = new_folder("Simulator")
    settings = OUT / "t7still.cfg"
    if settings.exists():
        shutil.copyfile(settings, folder / settings.name)
    print(f"Session folder: {folder}")
    print("Type show to see the menu. Type quit to return here.", flush=True)
    subprocess.run([BUILD / "stilllab.exe"], cwd=folder)
    saved = folder / settings.name
    if saved.exists() and (not settings.exists() or saved.read_bytes() != settings.read_bytes()):
        shutil.copyfile(saved, settings)
    from PIL import Image
    for image in folder.glob("*.ppm"):
        with Image.open(image) as frame:
            frame.save(image.with_suffix(".png"))
        print("Saved", image.with_suffix(".png"))

def photo():
    name = input("Drag a JPG, PNG or T7 CR2 copy here and press Enter: ").strip().strip('"')
    if not name:
        return
    src = Path(name).expanduser().resolve(strict=True)
    dest = new_folder("Preview") / (src.stem + ".png")
    args = ["review", src] if src.suffix.lower() == ".cr2" else ["preview", src, "--peak", "48", "--crop", "1"]
    result = subprocess.run([sys.executable, "-m", "companion", *args, "-o", dest], cwd=ROOT)
    if result.returncode == 0:
        print("Saved", dest)
        os.startfile(dest)

def main():
    while True:
        print("""
  Rebel T7 Stills   |   Windows desktop
  1   Open sample preview with focus peaking and thirds
  2   Run the camera simulator
  3   Preview a photo or review a T7 RAW file
  4   See sample focus, HDR and night merges
  5   Open My Results
  0   Exit
""")
        try:
            key = input("Choose a number and press Enter: ").strip()
            if key in ("0", "q", "quit"):
                return
            if key == "1":
                os.startfile(BUILD / "preview.png")
            elif key == "2":
                simulator()
            elif key == "3":
                photo()
            elif key == "4":
                os.startfile(BUILD / "results")
            elif key == "5":
                OUT.mkdir(exist_ok=True)
                os.startfile(OUT)
        except (EOFError, KeyboardInterrupt):
            return
        except (OSError, ValueError) as exc:
            print(exc)

if __name__ == "__main__":
    main()
