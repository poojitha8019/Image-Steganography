import io
import unittest

from PIL import Image

from app import (
    HEADER,
    MAGIC,
    SteganographyError,
    _read_png,
    create_app,
    decode_message,
    encode_message,
)


def make_png(size=(100, 100), color=(96, 142, 113)):
    image = Image.new("RGB", size, color)
    output = io.BytesIO()
    image.save(output, format="PNG")
    return output.getvalue()


class SteganographyTests(unittest.TestCase):
    def test_round_trip_unicode_and_newlines(self):
        original = Image.open(io.BytesIO(make_png()))
        message = "A quiet note: café 🌿\nsecond line"

        encoded = encode_message(original, message)
        decoded_image = Image.open(io.BytesIO(encoded))

        self.assertEqual(decode_message(decoded_image), message)

    def test_decode_rejects_image_without_app_header(self):
        image = Image.open(io.BytesIO(make_png()))

        with self.assertRaisesRegex(SteganographyError, "No hidden message"):
            decode_message(image)

    def test_encode_rejects_message_when_image_is_too_small(self):
        tiny_image = Image.new("RGB", (4, 4))

        with self.assertRaisesRegex(SteganographyError, "too small"):
            encode_message(tiny_image, "This message cannot fit")

    def test_png_reader_rejects_non_png_data(self):
        jpeg = io.BytesIO()
        Image.new("RGB", (20, 20)).save(jpeg, format="JPEG")

        with self.assertRaisesRegex(SteganographyError, "PNG"):
            _read_png(jpeg.getvalue())

    def test_decode_rejects_corrupted_length(self):
        image = Image.new("RGB", (100, 100))
        invalid_header = HEADER.pack(MAGIC, 100_000)
        pixels = bytearray(image.tobytes())
        bit_index = 0
        for byte in invalid_header:
            for shift in range(7, -1, -1):
                pixels[bit_index] = (pixels[bit_index] & 0xFE) | ((byte >> shift) & 1)
                bit_index += 1
        corrupted_image = Image.frombytes("RGB", image.size, bytes(pixels))

        with self.assertRaisesRegex(SteganographyError, "incomplete or corrupted"):
            decode_message(corrupted_image)


class FlaskRouteTests(unittest.TestCase):
    def setUp(self):
        self.client = create_app().test_client()

    def test_homepage_loads(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Image Steganography", response.data)

    def test_encode_download_then_decode(self):
        encoded_response = self.client.post(
            "/encode",
            data={
                "image": (io.BytesIO(make_png()), "cover.png"),
                "message": "round trip from Flask",
            },
            content_type="multipart/form-data",
        )
        self.assertEqual(encoded_response.status_code, 200)
        self.assertEqual(encoded_response.mimetype, "image/png")
        self.assertEqual(encoded_response.headers["Content-Disposition"], 'attachment; filename=encoded.png')

        decoded_response = self.client.post(
            "/decode",
            data={"image": (io.BytesIO(encoded_response.data), "encoded.png")},
            content_type="multipart/form-data",
        )
        self.assertEqual(decoded_response.status_code, 200)
        self.assertEqual(decoded_response.get_json(), {"message": "round trip from Flask"})

    def test_encode_requires_image_and_message(self):
        missing_image = self.client.post("/encode", data={"message": "secret"})
        self.assertEqual(missing_image.status_code, 400)
        self.assertIn("image", missing_image.get_json()["error"].lower())

        missing_message = self.client.post(
            "/encode",
            data={"image": (io.BytesIO(make_png()), "cover.png")},
            content_type="multipart/form-data",
        )
        self.assertEqual(missing_message.status_code, 400)
        self.assertIn("message", missing_message.get_json()["error"].lower())

    def test_decode_reports_missing_message(self):
        response = self.client.post(
            "/decode",
            data={"image": (io.BytesIO(make_png()), "cover.png")},
            content_type="multipart/form-data",
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("No hidden message", response.get_json()["error"])


if __name__ == "__main__":
    unittest.main()
