"""Generate Mayek AI adaptive & legacy Android launcher icons, Windows .ico, and Web favicon
using 4x supersampled rendering with Noto Sans Meetei Mayek (.work/mayek.ttf).
"""
from __future__ import annotations

import math
from pathlib import Path
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
FONT_PATH = ROOT / ".work" / "mayek.ttf"
ANDROID_RES = ROOT / "android" / "res"
WIN_ICO = ROOT / "windows" / "mayek.ico"
PREVIEW_PNG = ROOT / ".work" / "mayek-icon-512.png"


def _radial_background(size: int) -> Image.Image:
    """Deep sapphire-obsidian base with emerald-teal and cyan aurora glow."""
    img = Image.new("RGBA", (size, size), (7, 15, 34, 255))
    px = img.load()
    cx, cy = size * 0.5, size * 0.46
    gx, gy = size * 0.28, size * 0.22
    hx, hy = size * 0.76, size * 0.80
    inv = 1.0 / size
    for y in range(size):
        for x in range(size):
            # Primary center glow (emerald-teal)
            d1 = math.hypot((x - cx) * inv, (y - cy) * inv)
            t1 = max(0.0, 1.0 - d1 * 1.45) ** 1.8
            # Top-left sky-cyan highlight
            d2 = math.hypot((x - gx) * inv, (y - gy) * inv)
            t2 = max(0.0, 1.0 - d2 * 1.65) ** 2.1
            # Bottom-right deep indigo-teal glow
            d3 = math.hypot((x - hx) * inv, (y - hy) * inv)
            t3 = max(0.0, 1.0 - d3 * 1.75) ** 2.0

            r = int(min(255, 7 + 16 * t1 + 28 * t2 + 10 * t3))
            g = int(min(255, 16 + 112 * t1 + 130 * t2 + 65 * t3))
            b = int(min(255, 34 + 118 * t1 + 175 * t2 + 110 * t3))
            px[x, y] = (r, g, b, 255)
    return img


def _render_glyph_layer(canvas_size: int, glyph_scale: float = 0.54) -> Image.Image:
    """Render crisp Meitei Mayek 'ꯃ' emblem with luminous teal-gold badge accents at 2x supersampling."""
    ss = canvas_size * 2
    layer = Image.new("RGBA", (ss, ss), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)

    # Subtle glowing inner ring / glass tile
    pad = int(ss * 0.18)
    rad = int(ss * 0.19)
    tile = Image.new("RGBA", (ss, ss), (0, 0, 0, 0))
    tdraw = ImageDraw.Draw(tile)
    tdraw.rounded_rectangle(
        [pad, pad, ss - pad, ss - pad],
        radius=rad,
        fill=(20, 184, 166, 36),
        outline=(94, 234, 212, 135),
        width=max(2, ss // 110),
    )
    layer = Image.alpha_composite(layer, tile)

    # Golden accent spark dot (top-right inside badge, representing Meitei heritage gold)
    dot_r = max(4, int(ss * 0.026))
    dot_cx = ss - pad - int(ss * 0.085)
    dot_cy = pad + int(ss * 0.085)
    glow = Image.new("RGBA", (ss, ss), (0, 0, 0, 0))
    gdraw = ImageDraw.Draw(glow)
    gdraw.ellipse(
        [dot_cx - dot_r * 2, dot_cy - dot_r * 2, dot_cx + dot_r * 2, dot_cy + dot_r * 2],
        fill=(251, 191, 36, 95),
    )
    glow = glow.filter(ImageFilter.GaussianBlur(radius=max(2, dot_r)))
    gdraw2 = ImageDraw.Draw(glow)
    gdraw2.ellipse(
        [dot_cx - dot_r, dot_cy - dot_r, dot_cx + dot_r, dot_cy + dot_r],
        fill=(253, 224, 71, 255),
    )
    layer = Image.alpha_composite(layer, glow)

    # Load Noto Sans Meetei Mayek glyph 'ꯃ'
    font_px = int(ss * glyph_scale)
    font = ImageFont.truetype(str(FONT_PATH), font_px)
    glyph = "ꯃ"
    bbox = font.getbbox(glyph)
    gw, gh = bbox[2] - bbox[0], bbox[3] - bbox[1]
    gx = (ss - gw) // 2 - bbox[0]
    gy = (ss - gh) // 2 - bbox[1] - int(ss * 0.01)

    # Soft dark elevation shadow + cyan outer halo under glyph
    shadow = Image.new("RGBA", (ss, ss), (0, 0, 0, 0))
    sdraw = ImageDraw.Draw(shadow)
    sdraw.text((gx, gy + int(ss * 0.018)), glyph, font=font, fill=(2, 8, 20, 190))
    shadow = shadow.filter(ImageFilter.GaussianBlur(radius=max(3, ss // 48)))
    layer = Image.alpha_composite(layer, shadow)

    halo = Image.new("RGBA", (ss, ss), (0, 0, 0, 0))
    hdraw = ImageDraw.Draw(halo)
    hdraw.text((gx, gy), glyph, font=font, fill=(45, 212, 191, 90))
    halo = halo.filter(ImageFilter.GaussianBlur(radius=max(3, ss // 36)))
    layer = Image.alpha_composite(layer, halo)

    # Crisp gradient-tinted white->mint glyph fill
    mask = Image.new("L", (ss, ss), 0)
    ImageDraw.Draw(mask).text((gx, gy), glyph, font=font, fill=255)
    grad = Image.new("RGBA", (ss, ss), (255, 255, 255, 255))
    gpx = grad.load()
    top_y = max(0, gy + bbox[1])
    bot_y = min(ss - 1, top_y + max(1, gh))
    for y in range(top_y, bot_y + 1):
        t = (y - top_y) / max(1, bot_y - top_y)
        r = int(255 - 35 * t)
        g = int(255 - 6 * t)
        b = int(255 - 12 * t)
        for x in range(max(0, gx + bbox[0] - 4), min(ss, gx + bbox[2] + 4)):
            gpx[x, y] = (r, g, b, 255)
    grad.putalpha(mask)
    layer = Image.alpha_composite(layer, grad)

    return layer.resize((canvas_size, canvas_size), Image.Resampling.LANCZOS)


def _rounded_icon(base_bg: Image.Image, fg: Image.Image, size: int, circle: bool = False) -> Image.Image:
    ss = size * 2
    bg_resized = base_bg.resize((ss, ss), Image.Resampling.LANCZOS)
    fg_resized = fg.resize((ss, ss), Image.Resampling.LANCZOS)
    comp = Image.alpha_composite(bg_resized, fg_resized)

    mask = Image.new("L", (ss, ss), 0)
    mdraw = ImageDraw.Draw(mask)
    inset = max(2, int(ss * 0.03))
    radius = (ss - 2 * inset) // 2 if circle else int(ss * 0.225)
    mdraw.rounded_rectangle([inset, inset, ss - inset, ss - inset], radius=radius, fill=255)

    # Subtle inner specular rim border (kept strictly inside mask so zero pale outer fringe)
    rim_w = max(2, ss // 72)
    rim_in = inset + rim_w // 2
    rim = Image.new("RGBA", (ss, ss), (0, 0, 0, 0))
    ImageDraw.Draw(rim).rounded_rectangle(
        [rim_in, rim_in, ss - rim_in, ss - rim_in],
        radius=max(2, radius - rim_w // 2),
        outline=(94, 234, 212, 110),
        width=rim_w,
    )
    comp = Image.alpha_composite(comp, rim)
    out = Image.new("RGBA", (ss, ss), (0, 0, 0, 0))
    out.paste(comp, (0, 0), mask)
    return out.resize((size, size), Image.Resampling.LANCZOS)


def generate_all() -> None:
    if not FONT_PATH.is_file():
        raise FileNotFoundError(f"Missing Meitei Mayek font: {FONT_PATH}")

    master_bg = _radial_background(512)
    master_fg_full = _render_glyph_layer(512, glyph_scale=0.52)

    # Save 512x512 preview
    preview = _rounded_icon(master_bg, master_fg_full, 512, circle=False)
    PREVIEW_PNG.parent.mkdir(parents=True, exist_ok=True)
    preview.save(PREVIEW_PNG, format="PNG")

    # Android Adaptive Icon layers (108dp @ xxxhdpi = 432x432; safe zone = inner 66dp = 61%)
    drawable_dir = ANDROID_RES / "drawable-xxxhdpi"
    drawable_dir.mkdir(parents=True, exist_ok=True)
    adapt_bg = _radial_background(432)
    adapt_fg = _render_glyph_layer(432, glyph_scale=0.36)
    adapt_bg.save(drawable_dir / "ic_launcher_background.png", format="PNG")
    adapt_fg.save(drawable_dir / "ic_launcher_foreground.png", format="PNG")

    anydpi = ANDROID_RES / "mipmap-anydpi-v26"
    anydpi.mkdir(parents=True, exist_ok=True)
    adaptive_xml = """<?xml version="1.0" encoding="utf-8"?>
<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">
    <background android:drawable="@drawable/ic_launcher_background"/>
    <foreground android:drawable="@drawable/ic_launcher_foreground"/>
</adaptive-icon>
"""
    (anydpi / "ic_launcher.xml").write_text(adaptive_xml, encoding="utf-8")
    (anydpi / "ic_launcher_round.xml").write_text(adaptive_xml, encoding="utf-8")

    values_dir = ANDROID_RES / "values"
    values_dir.mkdir(parents=True, exist_ok=True)
    (values_dir / "strings.xml").write_text(
        '<?xml version="1.0" encoding="utf-8"?>\n'
        "<resources>\n"
        '    <string name="app_name">Mayek AI</string>\n'
        "</resources>\n",
        encoding="utf-8",
    )

    densities = {
        "mipmap-mdpi": 48,
        "mipmap-hdpi": 72,
        "mipmap-xhdpi": 96,
        "mipmap-xxhdpi": 144,
        "mipmap-xxxhdpi": 192,
    }
    for folder, px in densities.items():
        d = ANDROID_RES / folder
        d.mkdir(parents=True, exist_ok=True)
        _rounded_icon(master_bg, master_fg_full, px, circle=False).save(d / "ic_launcher.png", format="PNG")
        _rounded_icon(master_bg, master_fg_full, px, circle=True).save(d / "ic_launcher_round.png", format="PNG")

    # Windows multi-resolution .ico (16, 32, 48, 64, 128, 256) + Win32 .res for rustc linker
    WIN_ICO.parent.mkdir(parents=True, exist_ok=True)
    ico_base = _rounded_icon(master_bg, master_fg_full, 256, circle=False)
    ico_base.save(
        WIN_ICO,
        format="ICO",
        sizes=[(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)],
    )
    obj_path = WIN_ICO.with_name("mayek_icon.o")
    _write_win64_icon_coff(WIN_ICO.read_bytes(), obj_path)
    print(f"Generated Android icons in {ANDROID_RES}, Windows icon {WIN_ICO} + {obj_path}, and preview {PREVIEW_PNG}")


def _write_win64_icon_coff(ico_bytes: bytes, obj_path: Path) -> None:
    """Emit a self-contained x86_64 COFF .o with .rsrc RT_ICON + RT_GROUP_ICON for MinGW/MSVC linkers."""
    import struct

    reserved, typ, count = struct.unpack_from("<HHH", ico_bytes, 0)
    if reserved != 0 or typ != 1:
        raise ValueError("Invalid ICO file")

    payloads: list[bytes] = []
    grp = bytearray(struct.pack("<HHH", 0, 1, count))
    for i in range(count):
        w, h, colors, rsv, planes, bpp, size, data_off = struct.unpack_from(
            "<BBBBHHII", ico_bytes, 6 + i * 16
        )
        icon_id = i + 1
        payloads.append(ico_bytes[data_off : data_off + size])
        grp.extend(
            struct.pack("<BBBBHHIH", w, h, colors, rsv, planes or 1, bpp or 32, size, icon_id)
        )
    payloads.append(bytes(grp))  # index `count` is RT_GROUP_ICON

    sec = bytearray()
    # Level 1 root dir: 2 ID entries (3 = RT_ICON, 14 = RT_GROUP_ICON)
    off_root = 0
    off_dir3 = 16 + 2 * 8
    off_dir14 = off_dir3 + 16 + count * 8
    off_langs = off_dir14 + 16 + 1 * 8
    off_data_entries = off_langs + (count + 1) * 24
    off_blobs = off_data_entries + (count + 1) * 16

    sec.extend(struct.pack("<IIHHHH", 0, 0, 0, 0, 0, 2))
    sec.extend(struct.pack("<II", 3, 0x80000000 | off_dir3))
    sec.extend(struct.pack("<II", 14, 0x80000000 | off_dir14))

    # Level 2 dir for RT_ICON (IDs 1..count)
    sec.extend(struct.pack("<IIHHHH", 0, 0, 0, 0, 0, count))
    for i in range(count):
        sec.extend(struct.pack("<II", i + 1, 0x80000000 | (off_langs + i * 24)))

    # Level 2 dir for RT_GROUP_ICON (ID 1)
    sec.extend(struct.pack("<IIHHHH", 0, 0, 0, 0, 0, 1))
    sec.extend(struct.pack("<II", 1, 0x80000000 | (off_langs + count * 24)))

    # Level 3 language dirs (0x0409)
    for k in range(count + 1):
        sec.extend(struct.pack("<IIHHHH", 0, 0, 0, 0, 0, 1))
        sec.extend(struct.pack("<II", 0x0409, off_data_entries + k * 16))

    assert len(sec) == off_data_entries
    blob_area = bytearray()
    relocs: list[int] = []
    for k, blob in enumerate(payloads):
        pad = (8 - (len(blob_area) % 8)) % 8
        if pad:
            blob_area.extend(b"\x00" * pad)
        blob_off = off_blobs + len(blob_area)
        blob_area.extend(blob)
        relocs.append(len(sec))  # OffsetToData field gets ADDR32NB relocation from .rsrc start
        sec.extend(struct.pack("<IIII", blob_off, len(blob), 0, 0))

    assert len(sec) == off_blobs
    sec.extend(blob_area)
    if len(sec) % 4:
        sec.extend(b"\x00" * (4 - (len(sec) % 4)))

    # Build COFF header + 1 section header + section data + relocations + 1 symbol + 4-byte strtab
    coff_hdr_sz = 20
    sec_hdr_sz = 40
    raw_ptr = coff_hdr_sz + sec_hdr_sz
    reloc_ptr = raw_ptr + len(sec)
    reloc_bytes = b"".join(struct.pack("<IIH", r_off, 0, 3) for r_off in relocs)  # 3 = IMAGE_REL_AMD64_ADDR32NB
    sym_ptr = reloc_ptr + len(reloc_bytes)

    coff = bytearray()
    coff.extend(struct.pack("<HHIIIHH", 0x8664, 1, 0, sym_ptr, 1, 0, 0))
    coff.extend(
        struct.pack(
            "<8sIIIIIIHHI",
            b".rsrc\x00\x00\x00",
            0,
            0,
            len(sec),
            raw_ptr,
            reloc_ptr,
            0,
            len(relocs),
            0,
            0x40300040,
        )
    )
    coff.extend(sec)
    coff.extend(reloc_bytes)
    # 18-byte symbol entry for .rsrc (SectionNumber=1, StorageClass=3 IMAGE_SYM_CLASS_STATIC)
    coff.extend(struct.pack("<8sIhHBB", b".rsrc\x00\x00\x00", 0, 1, 0, 3, 0))
    coff.extend(struct.pack("<I", 4))  # empty string table
    obj_path.write_bytes(bytes(coff))


if __name__ == "__main__":
    generate_all()
