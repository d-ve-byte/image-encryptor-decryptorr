# Image Encryption Tool

Simple reversible image encryption/decryption using key-based pixel permutation plus channel shifting. Includes a desktop GUI (Tkinter) with browse buttons.

## How it works
- Converts the input image to RGB.
- Derives a deterministic shuffle from your key (SHA-256 -> seed).
- Permutes pixel order with that shuffle.
- Adds a user-provided integer shift to each RGB channel (mod 256).
- Decryption subtracts the shift and applies the inverse permutation to restore the image.

## Requirements
- Python 3.8+
- Pillow: `pip install pillow`

## Quick start
```pwsh
cd "c:\Users\davix\Music\ATLAS\Internship project\Image encryption tool"
python image_encryption_tool.py
```
In the window that opens:
- Choose mode Encrypt/Decrypt.
- Click **Browse** to select the input image.
- (Optional) click **Save as** to pick an output file; otherwise a suggested name is used.
- Enter a key (required) and channel shift integer (can be negative).
- Click **Run**.
	- The operation runs in the background; the UI will re-enable when finished.

## Notes
- Non-RGB images are converted to RGB automatically.
- Keep your key and shift; both are required for decryption.
- The shuffle is deterministic per key, so the same key always produces the same permutation.
- CLI fallback still exists via `prompt_user()` if you need terminal usage.
