"""A Simple image encryption/decryption via pixel permutation"""

from __future__ import annotations

import hashlib
import random
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox
from typing import List, Sequence, Tuple

from PIL import Image

Pixel = Tuple[int, int, int]


def _derive_seed(key: str) -> int:
    """Convert an arbitrary key string into a repeatable integer seed."""
    digest = hashlib.sha256(key.encode("utf-8")).digest()
    return int.from_bytes(digest[:8], "big", signed=False)


def _generate_permutation(length: int, seed: int) -> List[int]:
    rng = random.Random(seed)
    perm = list(range(length))
    rng.shuffle(perm)
    return perm


def _invert_permutation(perm: Sequence[int]) -> List[int]:
    inv = [0] * len(perm)
    for i, p in enumerate(perm):
        inv[p] = i
    return inv


def _shift_pixels(pixels: Sequence[Pixel], shift: int) -> List[Pixel]:
    return [((r + shift) % 256, (g + shift) % 256, (b + shift) % 256) for r, g, b in pixels]


def encrypt_image(src: Path, dst: Path, shift: int, key: str) -> None:
    src = Path(src)
    dst = Path(dst)

    img = Image.open(src).convert("RGB")
    pixels = list(img.getdata())

    seed = _derive_seed(key)
    perm = _generate_permutation(len(pixels), seed)
    permuted = [pixels[i] for i in perm]

    shifted = _shift_pixels(permuted, shift)

    out = Image.new("RGB", img.size)
    out.putdata(shifted)
    dst.parent.mkdir(parents=True, exist_ok=True)
    out.save(dst)


def decrypt_image(src: Path, dst: Path, shift: int, key: str) -> None:
    src = Path(src)
    dst = Path(dst)

    img = Image.open(src).convert("RGB")
    pixels = list(img.getdata())

    seed = _derive_seed(key)
    perm = _generate_permutation(len(pixels), seed)
    inv_perm = _invert_permutation(perm)

    unshifted = _shift_pixels(pixels, -shift)
    reordered = [None] * len(unshifted)
    for i, p in enumerate(inv_perm):
        reordered[p] = unshifted[i]

    out = Image.new("RGB", img.size)
    out.putdata(reordered)  # type: ignore[arg-type]
    dst.parent.mkdir(parents=True, exist_ok=True)
    out.save(dst)


def prompt_user() -> None:
    print("Image Encryption Tool (pixel permutation + channel shift)")

    mode = input("Choose mode [E]ncrypt / [D]ecrypt: ").strip().lower()
    if mode not in {"e", "encrypt", "d", "decrypt"}:
        print("Invalid mode.")
        return

    src_path = Path(input("Input image path: ").strip())
    if not src_path.exists():
        print("Input file does not exist.")
        return

    dst_path = Path(input("Output image path: ").strip())

    key = input("Key (any text, used for pixel shuffling): ")

    while True:
        try:
            shift = int(input("Channel shift (integer, can be negative): "))
            break
        except ValueError:
            print("Please enter a valid integer.")

    if mode in {"e", "encrypt"}:
        encrypt_image(src_path, dst_path, shift, key)
        print(f"Encrypted image saved to {dst_path}")
    else:
        decrypt_image(src_path, dst_path, shift, key)
        print(f"Decrypted image saved to {dst_path}")


def launch_gui() -> None:
    root = tk.Tk()
    root.title("Image Encryption Tool")
    root.geometry("520x320")

    mode_var = tk.StringVar(value="encrypt")
    input_var = tk.StringVar()
    output_var = tk.StringVar()
    key_var = tk.StringVar()
    shift_var = tk.StringVar(value="3")

    def set_busy(is_busy: bool) -> None:
        state = "disabled" if is_busy else "normal"
        for widget in (browse_in_btn, browse_out_btn, run_btn, quit_btn):
            widget.config(state=state)
        root.config(cursor="wait" if is_busy else "")

    def browse_input() -> None:
        path = filedialog.askopenfilename(
            title="Select image",
            filetypes=[("Images", "*.png;*.jpg;*.jpeg;*.bmp;*.gif"), ("All files", "*.*")],
        )
        if path:
            input_var.set(path)
            if not output_var.get():
                out = _suggest_output(Path(path), mode_var.get())
                output_var.set(str(out))

    def browse_output() -> None:
        initial = output_var.get() or str(_suggest_output(Path(input_var.get() or "output"), mode_var.get()))
        path = filedialog.asksaveasfilename(
            title="Select output file",
            defaultextension=".png",
            initialfile=Path(initial).name,
            filetypes=[("PNG", "*.png"), ("JPEG", "*.jpg;*.jpeg"), ("All files", "*.*")],
        )
        if path:
            output_var.set(path)

    def run_action() -> None:
        src = Path(input_var.get())
        if not src.exists():
            messagebox.showerror("Error", "Input image does not exist.")
            return

        try:
            shift_val = int(shift_var.get())
        except ValueError:
            messagebox.showerror("Error", "Channel shift must be an integer.")
            return

        key = key_var.get()
        if not key:
            messagebox.showerror("Error", "Key cannot be empty.")
            return

        dst = Path(output_var.get() or _suggest_output(src, mode_var.get()))
        set_busy(True)

        def worker() -> None:
            try:
                if mode_var.get() == "encrypt":
                    encrypt_image(src, dst, shift_val, key)
                    root.after(0, lambda: messagebox.showinfo("Done", f"Encrypted image saved to:\n{dst}"))
                else:
                    decrypt_image(src, dst, shift_val, key)
                    root.after(0, lambda: messagebox.showinfo("Done", f"Decrypted image saved to:\n{dst}"))
            except Exception as exc:  # pragma: no cover - GUI runtime surface
                root.after(0, lambda: messagebox.showerror("Error", f"Operation failed: {exc}"))
            finally:
                root.after(0, lambda: set_busy(False))

        threading.Thread(target=worker, daemon=True).start()

    def _suggest_output(src: Path, mode: str) -> Path:
        stem = src.stem
        suffix = src.suffix or ".png"
        if mode == "encrypt":
            return src.with_name(f"{stem}_encrypted{suffix}")
        return src.with_name(f"{stem}_decrypted{suffix}")

    # Layout
    pad = {"padx": 8, "pady": 6}

    tk.Label(root, text="Mode:").grid(row=0, column=0, sticky="w", **pad)
    tk.Radiobutton(root, text="Encrypt", variable=mode_var, value="encrypt",
                   command=lambda: output_var.set(str(_suggest_output(Path(input_var.get() or "output"), "encrypt"))))\
        .grid(row=0, column=1, sticky="w", **pad)
    tk.Radiobutton(root, text="Decrypt", variable=mode_var, value="decrypt",
                   command=lambda: output_var.set(str(_suggest_output(Path(input_var.get() or "output"), "decrypt"))))\
        .grid(row=0, column=2, sticky="w", **pad)

    tk.Label(root, text="Input image:").grid(row=1, column=0, sticky="w", **pad)
    tk.Entry(root, textvariable=input_var, width=45).grid(row=1, column=1, columnspan=2, sticky="we", **pad)
    browse_in_btn = tk.Button(root, text="Browse", command=browse_input)
    browse_in_btn.grid(row=1, column=3, sticky="e", **pad)

    tk.Label(root, text="Output image:").grid(row=2, column=0, sticky="w", **pad)
    tk.Entry(root, textvariable=output_var, width=45).grid(row=2, column=1, columnspan=2, sticky="we", **pad)
    browse_out_btn = tk.Button(root, text="Save as", command=browse_output)
    browse_out_btn.grid(row=2, column=3, sticky="e", **pad)

    tk.Label(root, text="Key:").grid(row=3, column=0, sticky="w", **pad)
    tk.Entry(root, textvariable=key_var, width=45).grid(row=3, column=1, columnspan=2, sticky="we", **pad)

    tk.Label(root, text="Channel shift:").grid(row=4, column=0, sticky="w", **pad)
    tk.Entry(root, textvariable=shift_var, width=10).grid(row=4, column=1, sticky="w", **pad)

    run_btn = tk.Button(root, text="Run", width=12, command=run_action)
    run_btn.grid(row=5, column=1, sticky="w", **pad)
    quit_btn = tk.Button(root, text="Quit", width=12, command=root.destroy)
    quit_btn.grid(row=5, column=2, sticky="e", **pad)

    root.columnconfigure(1, weight=1)
    root.columnconfigure(2, weight=1)
    root.mainloop()


if __name__ == "__main__":
    launch_gui()
