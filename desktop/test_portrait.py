import base64
import io
import os
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest.mock import patch, MagicMock

from PIL import Image
import portrait


def encode(im):
    f = io.BytesIO()
    im.save(f, "PNG")
    return f.getvalue()


class TestStudio(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.photo = Image.new("RGB", (108, 192), "navy")
        self.input = base64.b64encode(encode(self.photo)).decode()
        self.output = self.photo.convert("RGBA")
        self.output.putpixel((0, 0), (0, 0, 0, 0))

    def test_cloud(self):
        for name, field in (("cutout", "image_file"), ("clear", "image")):
            with patch.object(portrait, "get_key", return_value="mock"), patch.object(
                    portrait.urllib.request, "build_opener") as opener:
                reply = opener.return_value.open.return_value.__enter__.return_value
                reply.status = 200
                reply.read.return_value = encode(self.output)
                result = portrait.run(self.root, "remove", dict(provider=name, consent=True, image=self.input))
                req = opener.return_value.open.call_args.args[0]
                self.assertEqual(req.full_url, portrait.PROVIDERS[name][3])
                self.assertEqual(req.get_header("X-api-key"), "mock")
                self.assertIn(f'name="{field}"; filename="photo.jpg"'.encode(), req.data)
                if name == "cutout":
                    self.assertIn(b'name="crop"\r\n\r\nfalse', req.data)
                mask = Image.open(io.BytesIO(base64.b64decode(result["mask"])))
                self.assertEqual(mask.size, self.photo.size)
                self.assertEqual(mask.getpixel((54, 0)), 255)

    def test_reject_bad_cloud_responses(self):
        for raw in (b"oops", encode(self.output.crop((0, 20, 108, 192))), encode(self.photo)):
            with patch.object(portrait, "request", return_value=raw), patch.object(
                    portrait, "get_key", return_value="mock"), self.assertRaises(ValueError):
                portrait.run(self.root, "remove", dict(provider="cutout", consent=True, image=self.input))

    def test_consent_and_keys(self):
        with patch.object(portrait, "request") as send:
            for provider in ("cutout", "clear", "invalid"):
                with self.assertRaises(ValueError):
                    portrait.run(self.root, "remove", dict(provider=provider, image=self.input))
            send.assert_not_called()
        for key in ("", "ab\ncd", "X-Api-Key: abc"):
            with self.assertRaises(ValueError):
                portrait.clean_key(key)
        with patch.object(portrait.urllib.request, "build_opener") as opener:
            reply = opener.return_value.open.return_value.__enter__.return_value
            reply.status = 200
            reply.read.return_value = b'{"data":{"attributes":{"free_calls":150}}}'
            self.assertTrue(portrait.check_key("mock")["ok"])
            req = opener.return_value.open.call_args.args[0]
            self.assertIsNone(req.data)
            self.assertEqual(req.full_url, portrait.CUTOUT + "account")
            for status in (402, 403, 429, 500):
                opener.return_value.open.side_effect = urllib.error.HTTPError(
                    req.full_url, status, "mock", {}, None)
                with self.assertRaisesRegex(ValueError, str(status)) as error:
                    portrait.check_key("mock")
                self.assertNotIn("mock", str(error.exception))

    @unittest.skipUnless(os.name == "nt", "Windows credential storage")
    def test_windows_keys(self):
        for provider in ("clear", "cutout"):
            portrait.save_key(self.root, provider, "  example-" + provider + "  ")
        for provider in ("clear", "cutout"):
            self.assertEqual(portrait.get_key(self.root, provider), "example-" + provider)
            self.assertNotIn(b"example-", (self.root / portrait.PROVIDERS[provider][1]).read_bytes())
            portrait.save_key(self.root, provider, "", True)

    @unittest.skipUnless(os.getenv("TEST_PORTRAIT"), "Needs the public astronaut fixture")
    def test_real_portrait(self):
        # Public domain NASA portrait from scikit-image. The crown is at about y=15.
        photo = Image.open(os.environ["TEST_PORTRAIT"]).convert("RGB")
        for top, mode in ((0, "fast"), (12, "detail")):
            src = photo.crop((94, top, 360, 404))
            with patch.object(portrait, "request", side_effect=AssertionError("unexpected upload")):
                result = portrait.run(self.root, "remove", dict(
                    provider=mode, image=base64.b64encode(encode(src)).decode()))
            mask = Image.open(io.BytesIO(base64.b64decode(result["mask"])))
            self.assertEqual(mask.size, src.size)
            def score(box):
                pixels = mask.crop(box).tobytes()
                return round(sum(pixels) / (255 * len(pixels)), 3)
            crown = score((111, 25-top, 150, 42-top))
            face = score((105, 76-top, 155, 138-top))
            wall = score((0, 0, 28, 60))
            print(mode, "mean alpha: crown", crown, "face", face, "wall", wall, flush=True)
            self.assertGreater(crown, .80)
            self.assertGreater(face, .95)
            self.assertLess(wall, .20)


if __name__ == "__main__":
    unittest.main()
