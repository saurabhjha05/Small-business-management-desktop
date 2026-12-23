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
# Package the existing app logo as a PNG-compressed Windows icon.
from playwright.sync_api import sync_playwright
import struct
with sync_playwright() as p:
    browser = p.chromium.launch(channel="msedge")
    page = browser.new_page(viewport={"width":256,"height":256})
    page.set_content('<style>body{margin:0}svg{display:block;width:100vw;height:100vh}</style>' +
                     Path("web/brand.svg").read_text(encoding="utf-8"))
    png = page.screenshot(omit_background=True)
    browser.close()
header = struct.pack("<HHHBBBBHHII",0,1,1,0,0,0,0,1,32,len(png),22)
(target / "shop.ico").write_bytes(header + png)

