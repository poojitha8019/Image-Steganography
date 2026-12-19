# Image Steganography

A complete Flask web app for hiding UTF-8 text inside PNG images and retrieving it later. The app uses least significant bit (LSB) encoding: it replaces the lowest bit of successive RGB color-channel values with the message bits. These tiny color changes are generally not visible.

## Features

- Responsive interface for encoding and decoding.
- PNG upload validation, animated-PNG rejection, and a 16 MB upload limit.
- UTF-8 messages up to 1,000,000 bytes, constrained further by image capacity.
- Downloadable encoded PNG files and in-browser message display/copy.
- Versioned payload marker and length header to detect unsupported or damaged images.
- Uploaded and generated image data is handled in memory; the app does not save uploads.
- Automated tests for the encoding logic, validation, and Flask routes.

## Requirements

- Windows 10 or later
- Python 3.9 or later
- pip (included with current Python installers)

## Install and run on Windows

Open PowerShell and change to the project folder:

```powershell
cd C:\Users\Lenovo\Desktop\stego
```

Create and activate a virtual environment:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
```

If PowerShell prevents activation, allow scripts for this terminal session and activate again:

```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope Process
.\.venv\Scripts\Activate.ps1
```

Install dependencies and start the development server:

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python app.py
```

Open <http://127.0.0.1:5000> in your browser. Press `Ctrl+C` in PowerShell to stop the server. The built-in Flask server is for local development; use a production WSGI server and appropriate deployment settings before exposing the app publicly.

## Run tests

With the virtual environment activated:

```powershell
python -m unittest discover -s tests -v
```

## Using the app

1. Select **Hide a message**, choose a PNG image, and enter text.
2. Select **Hide message in image**. The resulting `encoded.png` downloads to your browser.
3. To read it, select **Reveal a message**, choose that encoded PNG, and select **Reveal hidden message**.

PNG is required because JPEG compression changes pixel values and can destroy the hidden data. Resizing, editing, optimizing, or re-saving the encoded PNG in another tool may also damage the message. Only images written in this app's payload format can be decoded.

## Format and security notes

The image stores a four-byte format marker (`STG1`), a four-byte big-endian message byte length, and the UTF-8 message. The bytes are embedded most-significant-bit first in the least significant bits of RGB channels. Alpha is discarded and the downloaded image is a standard RGB PNG.

Steganography is not encryption: anyone who knows the format can extract the text, and the technique does not provide authentication or integrity protection. Encrypt sensitive text before encoding it. The app does not persist uploaded files, but when run on a network its server operator can access requests while they are being processed. Avoid uploading data you are not permitted to share.

## Project layout

```text
stego/
├── app.py
├── requirements.txt
├── README.md
├── static/
│   ├── app.js
│   └── style.css
├── templates/
│   └── index.html
└── tests/
    └── test_app.py
```
