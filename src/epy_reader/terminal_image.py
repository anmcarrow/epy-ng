import base64
import io
from typing import BinaryIO, List, Mapping

from PIL import Image, UnidentifiedImageError

from epy_reader.ebooks.base import MAX_IMAGE_BYTES

MAX_IMAGE_PIXELS = 16_000_000
SYMBOLS = " .:-=+*#%@"


def supports_iterm_preview(env: Mapping[str, str], is_tty: bool) -> bool:
    return (
        is_tty
        and env.get("TERM_PROGRAM") == "iTerm.app"
        and not env.get("TMUX")
        and not env.get("STY")
    )


def is_supported_image(data: bytes) -> bool:
    return 0 < len(data) <= MAX_IMAGE_BYTES and (
        data.startswith(b"\x89PNG\r\n\x1a\n")
        or data.startswith(b"\xff\xd8\xff")
        or data.startswith((b"GIF87a", b"GIF89a"))
    )


def write_iterm_image(stream: BinaryIO, data: bytes, rows: int, cols: int) -> None:
    if not is_supported_image(data) or rows < 1 or cols < 1:
        raise ValueError("Unsupported image or terminal dimensions.")
    header = f"\x1b[H\x1b]1337;File=inline=1;width={cols};height={rows}:".encode("ascii")
    stream.write(header)
    stream.write(base64.b64encode(data))
    stream.write(b"\x07")
    stream.flush()


def image_to_symbols(data: bytes, rows: int, cols: int) -> List[str]:
    if not is_supported_image(data) or rows < 1 or cols < 1:
        raise ValueError("Unsupported image or terminal dimensions.")
    try:
        with Image.open(io.BytesIO(data), formats=("PNG", "JPEG", "GIF")) as image:
            if image.width * image.height > MAX_IMAGE_PIXELS:
                raise ValueError("Image dimensions exceed the preview limit.")
            image.thumbnail((cols, rows * 2))
            width, height = image.size
            image = image.convert("RGBA")
            background = Image.new("RGBA", image.size, (0, 0, 0, 255))
            background.alpha_composite(image)
            grayscale = background.convert("L").resize((width, max(1, (height + 1) // 2)))
            pixels = grayscale.tobytes()
    except (OSError, Image.DecompressionBombError, UnidentifiedImageError) as exc:
        raise ValueError("Unable to decode image for symbol preview.") from exc
    return [
        "".join(SYMBOLS[value * (len(SYMBOLS) - 1) // 255] for value in pixels[y : y + width])
        for y in range(0, len(pixels), width)
    ]
