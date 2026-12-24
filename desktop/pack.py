"""Build a Windows x64 shop in a fresh staging folder on Windows."""
from pathlib import Path
import shutil
import subprocess
import sys
import urllib.request
import zipfile

import portrait

target = Path("dist")
target.mkdir()
runtime = target / "runtime"
url = "https://www.python.org/ftp/python/3.12.10/python-3.12.10-embed-amd64.zip"
urllib.request.urlretrieve(url, "embed.zip")
with zipfile.ZipFile("embed.zip") as bundle:
    bundle.extractall(runtime)
(runtime / "python312._pth").write_text("python312.zip\n.\n..\n../deps\nimport site\n")
subprocess.run([sys.executable, "-m", "pip", "install", "--only-binary=:all:",
                "--no-compile", "-r", "requirements.txt", "-t", str(target / "deps")], check=True)
shutil.copytree("web", target / "web")
for file in ("shop.py", "counter.py", "Growth-tips.md", "portrait.py", "studio.py", "launcher.pyw", "requirements.txt", "Photos.txt"):
    shutil.copy2(file, target)
portrait.fetch_model()
(target / "ai").mkdir()
shutil.copy2(portrait.MODEL, target / "ai")
urllib.request.urlretrieve("https://www.apache.org/licenses/LICENSE-2.0.txt", target / "ai" / "LICENSE.txt")
from PIL import Image
logo = Path('Saurabh-Stationery.ico')
with Image.open(logo) as icon:
    if icon.format != 'ICO':
        raise ValueError('Missing original Windows icon')
    icon.load()
shutil.copyfile(logo, target / 'shop.ico')
