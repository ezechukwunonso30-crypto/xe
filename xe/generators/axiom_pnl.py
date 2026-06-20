import os
import io
import uuid
from PIL import Image, ImageDraw, ImageFont

BACKGROUND_PATH = "assets/template_axiom.jpg"
FONT_PATH = "assets/fonts/NeueHaasDisplayRoman.ttf"
OUTPUT_DIR = "generated_pnls"
os.makedirs(OUTPUT_DIR, exist_ok=True)

LAYOUT = {
    "symbol_pos": (53, 184),
    "pnl_pos": (164, 285),
    "roi_pos": (436, 448),
    "invested_pos": (459, 511),
    "position_pos": (459, 575),
    "username_pos": (145, 688),
    "pfp_pos_px": (53, 689),
    "pfp_size_px": (80, 75),
}

COLORS = {
    "symbol": "white",
    "pnl": "#1f1e1e",
    "roi": "#00FF99",
    "invested": "white",
    "position": "white",
    "username": "white",
}

FONTS = {
    "symbol": 65,
    "pnl": 82,
    "roi": 42,
    "invested": 42,
    "position": 42,
    "username": 61,
}

def add_square_pfp(base_img, pfp_bytes, position=(0, 0), size=(100, 100)):
    """Add square Telegram profile photo to image."""
    try:
        if not pfp_bytes:
            print("[DEBUG] No PFP bytes provided")
            return
        pfp = Image.open(io.BytesIO(pfp_bytes)).convert("RGBA")
        print(f"[DEBUG] PFP loaded: size={pfp.size}, format={pfp.format}")
        pfp = pfp.resize(size, Image.LANCZOS)
        base_img.paste(pfp, position, pfp)
        print(f"[DEBUG] PFP pasted at {position}")
    except Exception as e:
        print(f"[WARN] Could not overlay profile photo: {e}")

def generate_image(symbol, pnl, roi, invested, position, username, pfp_bytes=None):
    """
    Generates Axiom PNL image with profile photo.
    :param symbol: Token symbol
    :param pnl: Profit/loss amount
    :param roi: ROI percentage
    :param invested: Invested amount
    :param position: Position amount
    :param username: User’s Telegram username
    :param pfp_bytes: Telegram profile photo bytes
    :return: Path to generated image
    """
    try:
        if not os.path.exists(BACKGROUND_PATH):
            raise FileNotFoundError(f"Template image not found: {BACKGROUND_PATH}")
        if not os.path.exists(FONT_PATH):
            raise FileNotFoundError(f"Font file not found: {FONT_PATH}")

        img = Image.open(BACKGROUND_PATH).convert("RGB")
        draw = ImageDraw.Draw(img)
        f = lambda size: ImageFont.truetype(FONT_PATH, size)

        # Profile Photo
        if pfp_bytes:
            add_square_pfp(img, pfp_bytes, position=LAYOUT["pfp_pos_px"], size=LAYOUT["pfp_size_px"])

        # Symbol
        draw.text(LAYOUT["symbol_pos"], symbol or "N/A", font=f(FONTS["symbol"]), fill=COLORS["symbol"])

        # PNL (Bold + Letter Spacing)
        x, y = LAYOUT["pnl_pos"]
        pnl_font = f(FONTS["pnl"])
        letter_spacing = 8
        pnl_text = str(pnl or "0")

        x_cursor = x
        for ch in pnl_text:
            for dx in [-2, -1, 0, 1, 2]:
                for dy in [-2, -1, 0, 1, 2]:
                    draw.text((x_cursor + dx, y + dy), ch, font=pnl_font, fill=COLORS["pnl"])
            draw.text((x_cursor, y), ch, font=pnl_font, fill=COLORS["pnl"])
            ch_w, _ = draw.textbbox((0, 0), ch, font=pnl_font)[2:]
            x_cursor += ch_w + letter_spacing

        # ROI, Invested, Position, Username
        draw.text(LAYOUT["roi_pos"], roi or "N/A", font=f(FONTS["roi"]), fill=COLORS["roi"])
        draw.text(LAYOUT["invested_pos"], invested or "N/A", font=f(FONTS["invested"]), fill=COLORS["invested"])
        draw.text(LAYOUT["position_pos"], position or "N/A", font=f(FONTS["position"]), fill=COLORS["position"])
        draw.text(LAYOUT["username_pos"], f"@{username}" if username else "@Unknown", font=f(FONTS["username"]), fill=COLORS["username"])

        file_name = f"axiom_{uuid.uuid4().hex}.jpg"
        output_path = os.path.join(OUTPUT_DIR, file_name)
        img.save(output_path, "JPEG", quality=95)
        return output_path
    except Exception as e:
        print(f"[ERROR] Failed to generate Axiom PNL: {e}")
        raise