import sys, threading, json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import camera, sdk
r=camera.initial(False)
sdk.snapshot(r,False,threading.Event())
print(json.dumps(r))
