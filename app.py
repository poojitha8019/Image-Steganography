from __future__ import annotations

import io
import struct
import warnings

from flask import Flask, jsonify, render_template, request, send_file
from PIL import Image, UnidentifiedImageError
from werkzeug.exceptions import HTTPException


MAGIC = b"STG1"
HEADER = struct.Struct(">4sI")
MAX_MESSAGE_BYTES = 1_000_000
MAX_UPLOAD_BYTES = 16 * 1024 * 1024


class SteganographyError(ValueError):
    """Raised when an image cannot safely encode or decode a message."""


def _read_png(file_bytes: bytes) -> Image.Image:
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            image = Image.open(io.BytesIO(file_bytes))
            if image.format != "PNG":
                raise SteganographyError("Please upload a PNG image.")
            if getattr(image, "is_animated", False):
                raise SteganographyError("Animated PNG images are not supported.")
            image.load()
            return image.convert("RGB")
    except SteganographyError:
        raise
    except (
        Image.DecompressionBombError,
        Image.DecompressionBombWarning,
        UnidentifiedImageError,
        OSError,
    ) as exc:
        raise SteganographyError("The uploaded file is not a valid, readable PNG image.") from exc


def encode_message(image: Image.Image, message: str) -> bytes:
    message_bytes = message.encode("utf-8")
    if not message_bytes:
        raise SteganographyError("Enter a message before encoding.")
    if len(message_bytes) > MAX_MESSAGE_BYTES:
        raise SteganographyError("Messages must be 1 MB or smaller when encoded as UTF-8.")

    pixel_bytes = bytearray(image.convert("RGB").tobytes())
    payload = HEADER.pack(MAGIC, len(message_bytes)) + message_bytes
    required_bits = len(payload) * 8
    if required_bits > len(pixel_bytes):
        capacity = max(0, (len(pixel_bytes) // 8) - HEADER.size)
        raise SteganographyError(
            f"This image is too small for the message. It can hold up to {capacity} bytes."
        )

    bit_index = 0
    for byte in payload:
        for shift in range(7, -1, -1):
            pixel_bytes[bit_index] = (pixel_bytes[bit_index] & 0xFE) | ((byte >> shift) & 1)
            bit_index += 1

    encoded = Image.frombytes("RGB", image.size, bytes(pixel_bytes))
    output = io.BytesIO()
    encoded.save(output, format="PNG")
    output.seek(0)
    return output.getvalue()


def _read_lsb_bytes(pixel_bytes: bytes, byte_count: int, bit_offset: int = 0) -> bytes:
    result = bytearray(byte_count)
    for byte_index in range(byte_count):
        value = 0
        for bit_index in range(8):
            value = (value << 1) | (pixel_bytes[bit_offset] & 1)
            bit_offset += 1
        result[byte_index] = value
    return bytes(result)


def decode_message(image: Image.Image) -> str:
    pixel_bytes = image.convert("RGB").tobytes()
    if len(pixel_bytes) < HEADER.size * 8:
        raise SteganographyError("No hidden message was found in this image.")

    magic, message_length = HEADER.unpack(_read_lsb_bytes(pixel_bytes, HEADER.size))
    if magic != MAGIC:
        raise SteganographyError("No hidden message was found in this image.")
    if message_length == 0 or message_length > MAX_MESSAGE_BYTES:
        raise SteganographyError("The hidden message header is invalid or corrupted.")
    if (HEADER.size + message_length) * 8 > len(pixel_bytes):
        raise SteganographyError("The hidden message appears to be incomplete or corrupted.")

    message_bytes = _read_lsb_bytes(
        pixel_bytes, message_length, bit_offset=HEADER.size * 8
    )
    try:
        return message_bytes.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise SteganographyError("The hidden message is corrupted and cannot be decoded.") from exc


def create_app() -> Flask:
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = MAX_UPLOAD_BYTES

    @app.errorhandler(HTTPException)
    def handle_http_error(error: HTTPException):
        return jsonify(error=error.description), error.code

    @app.get("/")
    def index():
        return render_template("index.html")

    @app.post("/encode")
    def encode():
        uploaded_file = request.files.get("image")
        message = request.form.get("message")
        if uploaded_file is None or not uploaded_file.filename:
            return jsonify(error="Choose a PNG image to encode."), 400
        if message is None or message == "":
            return jsonify(error="Enter a message before encoding."), 400

        try:
            image = _read_png(uploaded_file.read())
            encoded_image = encode_message(image, message)
        except SteganographyError as exc:
            return jsonify(error=str(exc)), 400

        return send_file(
            io.BytesIO(encoded_image),
            mimetype="image/png",
            as_attachment=True,
            download_name="encoded.png",
        )

    @app.post("/decode")
    def decode():
        uploaded_file = request.files.get("image")
        if uploaded_file is None or not uploaded_file.filename:
            return jsonify(error="Choose a PNG image to decode."), 400

        try:
            image = _read_png(uploaded_file.read())
            message = decode_message(image)
        except SteganographyError as exc:
            return jsonify(error=str(exc)), 400

        return jsonify(message=message)

    return app


app = create_app()


if __name__ == "__main__":
    app.run()
