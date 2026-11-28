import subprocess, sys
from pathlib import Path
python = Path(sys.executable)
script = Path(__file__).parent / 'TGAImagetoPNG.py'
subprocess.Popen([str(python), str(script)])
