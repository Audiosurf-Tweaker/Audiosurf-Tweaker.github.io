"""Probe TweakerNative's read_metadata with the stand's fake audio files.

The UiStand writes a one-frame MP3 with a Xing header and a FLAC with a lone
STREAMINFO block. This script builds the same bytes in Python and calls the
native reader directly, so a failure can be attributed to a format and to a
specific header field instead of to the screenshot harness.

    python tools/probe-metadata.py
"""

from __future__ import annotations

import ctypes
import pathlib
import struct
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
DLL = (
    ROOT
    / "_src/tweaker/TweakerUI/bin/x64/Debug/net10.0-windows10.0.19041.0/TweakerNative.dll"
)
OUT = ROOT / ".preview/metadata-probe"


class Metadata(ctypes.Structure):
    _fields_ = [
        ("Title", ctypes.c_void_p),
        ("Artist", ctypes.c_void_p),
        ("Album", ctypes.c_void_p),
        ("DurationMilliseconds", ctypes.c_longlong),
        ("BitDepth", ctypes.c_int),
        ("SampleRate", ctypes.c_int),
        ("Bitrate", ctypes.c_int),
    ]


def mp3(seconds: int, flags: int, byte_count: int | None, xing_offset: int = 36, frames_written: int = 1,
        bitrate_index: int = 14) -> bytes:
    frame = bytearray(1044)
    frame[0], frame[1], frame[2], frame[3] = 0xFF, 0xFB, (bitrate_index << 4) | 0x00, 0x40
    frames = seconds * 44100 // 1152
    frame[xing_offset : xing_offset + 4] = b"Xing"
    struct.pack_into(">I", frame, xing_offset + 4, flags)
    struct.pack_into(">I", frame, xing_offset + 8, frames)  # frames
    if flags & 2:
        value = len(frame) if byte_count is None else byte_count
        struct.pack_into(">I", frame, xing_offset + 12, value)
    return bytes(frame) * frames_written


def cbr(seconds: int, bitrate_index: int, frame_len: int) -> bytes:
    frames = seconds * 44100 // 1152
    frame = bytearray(frame_len)
    frame[0], frame[1], frame[2], frame[3] = 0xFF, 0xFB, (bitrate_index << 4), 0x40
    return bytes(frame) * frames


def flac(seconds: int) -> bytes:
    data = bytearray(4 + 4 + 34)
    data[0:4] = b"fLaC"
    data[4] = 0x80
    data[7] = 34
    samples = seconds * 44100
    packed = (44100 << 44) | (1 << 41) | (15 << 36) | samples
    info = memoryview(data)[8:]
    info[0] = 0x10
    info[2] = 0x10
    for i in range(8):
        info[10 + i] = (packed >> (56 - 8 * i)) & 0xFF
    return bytes(data) + b"\0" * 1024


def probe(lib, path: pathlib.Path) -> str:
    metadata = Metadata()
    snapshot = ctypes.c_void_p()
    status = lib.read_metadata(str(path), ctypes.byref(metadata), ctypes.byref(snapshot))
    if status != 0:
        return f"status {status}"
    result = (
        f"ok  {metadata.DurationMilliseconds / 1000:6.1f}s  "
        f"{metadata.SampleRate} Hz  {metadata.BitDepth} bit  {metadata.Bitrate} kbps"
    )
    lib.free_metadata(snapshot)
    return result


def main() -> int:
    if not DLL.exists():
        print(f"missing {DLL}")
        return 1

    OUT.mkdir(parents=True, exist_ok=True)
    lib = ctypes.CDLL(str(DLL))
    lib.read_metadata.argtypes = [
        ctypes.c_wchar_p,
        ctypes.POINTER(Metadata),
        ctypes.POINTER(ctypes.c_void_p),
    ]
    lib.free_metadata.argtypes = [ctypes.c_void_p]

    cases = {
        "flac": flac(221),
        "mp3-xing-frames-only": mp3(254, flags=1, byte_count=None),
        "mp3-xing-frames-bytes-real": mp3(254, flags=3, byte_count=1044),
        "mp3-xing-frames-bytes-bogus": mp3(254, flags=3, byte_count=254 * 40000),
        "mp3-no-xing": b"\xFF\xFB\xE0\x40" + b"\0" * 1040,
        "mp3-10frames-xing": mp3(254, flags=1, byte_count=None, frames_written=10),
        "mp3-10frames-no-xing": mp3(254, flags=0, byte_count=None, frames_written=10),
        "mp3-10frames-128k": mp3(254, flags=1, byte_count=None, frames_written=10, bitrate_index=11),
        "mp3-1frame-id3": b"ID3\x03\0\0\0\0\0\0" + mp3(254, flags=1, byte_count=None),
        "mp3-cbr-128k": cbr(254, 11, 417),
        "mp3-cbr-320k": cbr(254, 14, 1044),
    }

    for name, data in cases.items():
        path = OUT / f"{name}.mp3" if name.startswith("mp3") else OUT / f"{name}.flac"
        path.write_bytes(data)
        print(f"{name:32} {probe(lib, path)}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
