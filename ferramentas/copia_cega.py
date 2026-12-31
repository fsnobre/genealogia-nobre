"""Copia imagens com nome neutro e sem metadados, para uma leitura realmente às cegas.

    python ferramentas/copia_cega.py PASTA_DE_SAÍDA imagem1 [imagem2 ...] [--key chave.json]

O nome do arquivo e os metadados podem entregar a resposta a quem relê. As cópias saem como 01.jpg, 02.png…,
sem recodificar os pixels. Guarde a chave fora da pasta de saída.

PNG/JPEG metadata stripping adapted from starl3xx/ethical-genealogy-agent-kit (MIT License).
"""
from __future__ import annotations

import argparse
import json
import struct
import sys
from pathlib import Path


def is_valid_image_bytes(header: bytes) -> bool:
    """Validate image magic bytes so HTML block/error pages never pollute the cache.

    Adapted from starl3xx/ethical-genealogy-agent-kit (MIT License).
    """
    return (
        header.startswith(b'\xff\xd8\xff')
        or header.startswith(b'\x89PNG\r\n\x1a\n')
        or header.startswith((b'GIF87a', b'GIF89a'))
        or (len(header) >= 12 and header.startswith(b'RIFF') and header[8:12] == b'WEBP')
        or header.startswith((b'II*\x00', b'MM\x00*'))
    )

PNG_KEEP_CHUNKS = {
    b'IHDR', b'PLTE', b'IDAT', b'IEND',
    b'tRNS', b'gAMA', b'sRGB', b'cHRM', b'bKGD', b'pHYs',
}


def strip_image_metadata(src: Path, dest: Path) -> None:
    """Copy an image to dest stripping PNG text/EXIF chunks or JPEG APP1-APP15/COM segments."""
    raw = src.read_bytes()
    if not is_valid_image_bytes(raw[:16]):
        raise ValueError(f'Not a valid image file (bad magic bytes): {src}')

    # PNG: retain only critical + color/transparency chunks (drops tEXt/iTXt/zTXt/eXIf/etc.)
    if raw.startswith(b'\x89PNG\r\n\x1a\n'):
        out = bytearray(raw[:8])
        pos = 8
        while pos + 8 <= len(raw):
            length = struct.unpack('>I', raw[pos:pos + 4])[0]
            ctype = raw[pos + 4:pos + 8]
            chunk_end = pos + 12 + length
            if chunk_end > len(raw):
                break
            if ctype in PNG_KEEP_CHUNKS:
                out.extend(raw[pos:chunk_end])
            pos = chunk_end
            if ctype == b'IEND':
                break
        dest.write_bytes(bytes(out))
        return

    # JPEG: drop APP1..APP15 (0xE1..0xEF: EXIF/XMP/IPTC/ICC) and COM (0xFE) without re-encoding
    if raw.startswith(b'\xff\xd8'):
        out = bytearray(b'\xff\xd8')
        pos = 2
        n = len(raw)
        while pos < n:
            if raw[pos] != 0xFF:
                out.extend(raw[pos:])
                break
            while pos < n and raw[pos] == 0xFF:
                pos += 1
            if pos >= n:
                break
            marker = raw[pos]
            pos += 1
            if marker == 0xDA:  # Start of Scan -> copy remainder verbatim
                out.extend(b'\xff\xda')
                out.extend(raw[pos:])
                break
            if marker in (0xD8, 0xD9) or (0xD0 <= marker <= 0xD7) or marker == 0x01:
                out.extend(bytes([0xFF, marker]))
                continue
            if pos + 2 > n:
                break
            seg_len = struct.unpack('>H', raw[pos:pos + 2])[0]
            seg_end = pos + seg_len
            if not (0xE1 <= marker <= 0xEF or marker == 0xFE):
                out.extend(bytes([0xFF, marker]))
                out.extend(raw[pos:seg_end])
            pos = seg_end
        dest.write_bytes(bytes(out))
        return

    dest.write_bytes(raw)


def prepare_blind(images: list[Path], out_dir: Path, key_path: Path | None = None) -> list[dict[str, str]]:
    """Copy images into out_dir with neutral names and stripped metadata."""
    out = out_dir.expanduser().resolve()
    out.mkdir(parents=True, exist_ok=True)
    if key_path is not None:
        kp = key_path.expanduser().resolve()
        if out == kp.parent or out in kp.parents:
            raise ValueError('key_path must be outside out_dir so the blind reviewer cannot see it')

    mapping: list[dict[str, str]] = []
    for idx, src in enumerate(images, 1):
        src_p = src.expanduser().resolve()
        if not src_p.is_file():
            raise FileNotFoundError(f'Image not found: {src_p}')
        ext = src_p.suffix.lower() or '.jpg'
        neutral = out / f'{idx:02d}{ext}'
        strip_image_metadata(src_p, neutral)
        mapping.append({
            'neutral': str(neutral),
            'neutral_name': neutral.name,
            'original': str(src_p),
        })

    if key_path is not None:
        kp = key_path.expanduser().resolve()
        kp.parent.mkdir(parents=True, exist_ok=True)
        kp.write_text(json.dumps(mapping, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return mapping


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description='Prepara cópias neutras e sem metadados para leitura às cegas.')
    ap.add_argument('out_dir', type=Path, help='pasta de saída (fora do Git, ex.: scratchpad)')
    ap.add_argument('images', nargs='+', type=Path, help='uma ou mais imagens originais')
    ap.add_argument('--key', type=Path, default=None, help='arquivo JSON (fora de out_dir) com o mapa original -> neutro')
    args = ap.parse_args(argv)
    try:
        mapping = prepare_blind(args.images, args.out_dir, args.key)
    except (FileNotFoundError, ValueError) as exc:
        print(f'ERRO: {exc}', file=sys.stderr)
        return 1
    for item in mapping:
        print(f"{item['neutral_name']} -> {item['neutral']}")
    if args.key:
        print(f'Mapa salvo em {args.key.expanduser().resolve()}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
