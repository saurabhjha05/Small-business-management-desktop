"""Full-frame portrait masks. A cloud request always requires a named provider."""
import base64
import hashlib
import io
import json
import os
from pathlib import Path
import secrets
import threading
import urllib.error
import urllib.request

from PIL import Image, ImageChops, ImageOps

MODEL = Path(__file__).parent / "ai" / "modnet.onnx"
MODEL_URL = ("https://huggingface.co/Xenova/modnet/resolve/"
             "7e0f55f28727b43369531f75e0539ecc4912af82/onnx/model.onnx")
DIGEST = "07c308cf0fc7e6e8b2065a12ed7fc07e1de8febb7dc7839d7b7f15dd66584df9"
CUTOUT = "https://api.cutoutlabs.com/v1.0/"
PROVIDERS = {
    "cutout": ("Cutout Labs", "cutout.key", "CUTOUTLABS_API_KEY", CUTOUT + "removebg"),
    "clear": ("Clear Backdrop", "clear.key", "CLEARBACKDROP_API_KEY",
              "https://clearbackdrop.com/api/v1/remove-background"),
}
_lock = threading.Lock()
_session = None


def fetch_model():
    """Only invoked during setup, never by the photo processing path."""
    if MODEL.exists() and hashlib.sha256(MODEL.read_bytes()).hexdigest() == DIGEST:
        return
    with urllib.request.urlopen(MODEL_URL, timeout=120) as response:
        data = response.read(30_000_000)
    if hashlib.sha256(data).hexdigest() != DIGEST:
        raise ValueError("MODNet download failed verification.")
    MODEL.parent.mkdir(exist_ok=True)
    MODEL.write_bytes(data)


def session():
    global _session
    if _session is None:
        if not MODEL.exists() or hashlib.sha256(MODEL.read_bytes()).hexdigest() != DIGEST:
            raise ValueError("MODNet is missing or damaged. Extract the complete app or run portrait.py during setup.")
        try:
            import onnxruntime as ort
            options = ort.SessionOptions()
            options.intra_op_num_threads = min(3, os.cpu_count() or 1)
            options.inter_op_num_threads = 1
            options.enable_cpu_mem_arena = False
            _session = ort.InferenceSession(str(MODEL), options, providers=["CPUExecutionProvider"])
        except Exception as exc:
            raise ValueError("Cannot start offline AI. Check the 64-bit Visual C++ runtime and app files.") from exc
    return _session


def predict(photo, long_side, mirror=False):
    import numpy as np
    net = session()
    input_info = net.get_inputs()[0]
    height, width = input_info.shape[-2:]
    if not isinstance(height, int) or not isinstance(width, int):
        ratio = long_side / max(photo.size)
        width, height = (max(64, round(side * ratio / 32) * 32) for side in photo.size)
    # Preserve aspect and pad to the network grid. Never center-crop a portrait.
    scaled = ImageOps.contain(photo, (width, height), Image.Resampling.LANCZOS)
    x, y = (width - scaled.width) // 2, (height - scaled.height) // 2
    pixels = np.pad(np.asarray(scaled), ((y, height-scaled.height-y),
                                        (x, width-scaled.width-x), (0, 0)), mode="edge")
    if mirror:
        pixels = pixels[:, ::-1]
    tensor = pixels.astype(np.float32) / 127.5 - 1.0
    tensor = np.ascontiguousarray(tensor.transpose(2, 0, 1)[None])
    matte = net.run(None, {input_info.name: tensor})[0].squeeze()
    if mirror:
        matte = matte[:, ::-1]
    mask = Image.fromarray(np.rint(np.clip(matte, 0, 1) * 255).astype(np.uint8))
    mask = mask.resize((width, height), Image.Resampling.BILINEAR)
    return mask.crop((x, y, x + scaled.width, y + scaled.height)).resize(
        photo.size, Image.Resampling.BICUBIC)


def local_mask(photo, fine):
    first = predict(photo, 640)
    if not fine:
        return first
    # Second view at a finer scale. Keep soft strands instead of thresholding.
    second = predict(photo, 896, mirror=True)
    return Image.blend(ImageChops.lighter(first, second), second, 0.45)


def key_status(root):
    return {name: ("environment" if os.getenv(env) else "saved" if (root / file).exists() else "")
            for name, (_, file, env, _) in PROVIDERS.items()}


def clean_key(value):
    value = value.strip()
    if not value or len(value) > 512 or not value.isascii() or any(ord(c) < 33 or ord(c) > 126 for c in value):
        raise ValueError("Paste the API key only, with no spaces or header name.")
    return value


def get_key(root, provider):
    name, file, env, _ = PROVIDERS[provider]
    if os.getenv(env):
        return clean_key(os.environ[env])
    path = root / file
    if not path.exists():
        raise ValueError("Add your " + name + " API key in Settings first.")
    try:
        import win32crypt
        raw = win32crypt.CryptUnprotectData(path.read_bytes(), None, None, None, 1)[1]
        return clean_key(raw.decode())
    except Exception as exc:
        raise ValueError("Re-save the " + name + " key under this Windows login.") from exc


def save_key(root, provider, value, forget=False):
    name, file, env, _ = PROVIDERS[provider]
    if os.getenv(env):
        raise ValueError("This PC uses " + env + ". Change it in Windows first.")
    path = root / file
    if forget:
        path.unlink(missing_ok=True)
        return
    import win32crypt
    protected = win32crypt.CryptProtectData(clean_key(value).encode(), name, None, None, None, 1)
    tmp = root / (file + "." + secrets.token_hex(8) + ".key")
    try:
        tmp.write_bytes(protected)
        tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def request(provider, key, body=None, boundary=None):
    name, _, _, url = PROVIDERS[provider]
    headers = {"X-Api-Key": key, "User-Agent": "Stationery-PhotoStudio/1.0"}
    if body is None:
        if provider != "cutout":
            raise ValueError("Key check is only available for Cutout Labs.")
        url = CUTOUT + "account"
        headers["Accept"] = "application/json"
    else:
        headers["Content-Type"] = "multipart/form-data; boundary=" + boundary
        headers["Accept"] = "image/png"
    req = urllib.request.Request(url, body, headers)
    try:
        with urllib.request.build_opener(NoRedirect).open(req, timeout=180 if body else 20) as response:
            limit = 24_000_000 if body else 65536
            data = response.read(limit + 1)
            if len(data) > limit or response.status != 200:
                raise ValueError(name + " returned an unexpected response.")
            return data
    except urllib.error.HTTPError as exc:
        hint = {400: "Check the photo format and size.", 401: "Key rejected. Replace it in Settings.",
                403: "Key rejected. Check the provider and save a fresh key.",
                402: "Quota exhausted. Switch to offline AI.", 413: "Photo too large.",
                415: "Use a JPEG or PNG photo.", 422: "Try a clearer portrait.",
                429: "Rate limit reached. Wait or use offline AI."}
        raise ValueError(f"{name} ({exc.code}) " + hint.get(exc.code, "Service unavailable. Use offline AI.")) from None
    except OSError:
        raise ValueError(name + " connection failed. Check the internet or use offline AI.") from None


def check_key(key):
    raw = request("cutout", key)
    try:
        info = json.loads(raw)
        if not isinstance(info, dict) or not info or info.get("error") or info.get("errors"):
            raise ValueError
    except ValueError:
        raise ValueError("Could not verify the Cutout Labs account.") from None
    return {"ok": True}


def remote_mask(photo, provider, key):
    image = io.BytesIO()
    photo.save(image, "JPEG", quality=96, subsampling=0)
    boundary = secrets.token_hex(20)
    parts = []
    field = "image"
    if provider == "cutout":
        field = "image_file"
        for param, value in (("format", "png"), ("size", "auto"), ("crop", "false")):
            parts.append((f'--{boundary}\r\nContent-Disposition: form-data; name="{param}"'
                          f'\r\n\r\n{value}\r\n').encode())
    parts.extend([(f'--{boundary}\r\nContent-Disposition: form-data; name="{field}"; '
                   'filename="photo.jpg"\r\nContent-Type: image/jpeg\r\n\r\n').encode(),
                  image.getvalue(), f"\r\n--{boundary}--\r\n".encode()])
    data = request(provider, key, b"".join(parts), boundary)
    try:
        with Image.open(io.BytesIO(data), formats=["PNG"]) as result:
            if (result.width * result.height > 12_000_000 or
                    abs(result.width * photo.height / (photo.width * result.height) - 1) > .01):
                raise ValueError("Provider changed the frame. Original photo kept. Try offline AI.")
            return result.convert("RGBA").getchannel("A").resize(photo.size, Image.Resampling.BICUBIC)
    except OSError:
        raise ValueError("Provider did not return a transparent PNG. Try offline AI.") from None


def run(root, op, d):
    provider = d.get("provider", "clear")
    if op == "photoKeys":
        return key_status(root)
    if op in ("key", "checkKey"):
        if provider not in PROVIDERS:
            raise ValueError("Choose a supported provider.")
        if op == "checkKey":
            if provider != "cutout":
                raise ValueError("Only Cutout Labs supports this check.")
            return check_key(clean_key(d["key"]) if d.get("key") else get_key(root, provider))
        save_key(root, provider, d.get("key", ""), d.get("forget") is True)
        return key_status(root)
    if op != "remove" or provider not in ("detail", "fast", *PROVIDERS):
        raise ValueError("Choose a background removal method.")
    if provider in PROVIDERS and d.get("consent") is not True:
        raise ValueError("Confirm the upload first.")
    if not _lock.acquire(blocking=False):
        raise ValueError("Another portrait is processing. Please wait.")
    try:
        raw = base64.b64decode(d["image"], validate=True)
        with Image.open(io.BytesIO(raw), formats=["JPEG", "PNG"]) as source:
            if min(source.size) < 32 or max(source.size) > 2400:
                raise ValueError("Choose a larger portrait or resize the image.")
            photo = ImageOps.exif_transpose(source).convert("RGB")
        if provider in PROVIDERS:
            mask = remote_mask(photo, provider, get_key(root, provider))
        else:
            mask = local_mask(photo, provider == "detail")
        low, high = mask.getextrema()
        if low > 240 or high < 64:
            raise ValueError("No usable cutout. Try a different method. Your photo is unchanged.")
        # Return just the matte, keeping the original colour pixels on the PC.
        out = io.BytesIO()
        mask.save(out, "PNG")
        return {"mask": base64.b64encode(out.getvalue()).decode()}
    finally:
        _lock.release()


if __name__ == "__main__":
    fetch_model()
