import os
import io
import uuid
import random
from datetime import datetime
from PIL import Image, ImageDraw, ImageFont

# === PATHS ===
TEMPLATE_PATH = "assets/template_bonkbot.jpg"
FONT_PATH_ARIAL = "assets/fonts/arial.ttf"
FONT_PATH_ARCHIVO = "assets/fonts/Archivo-Regular.ttf"
FONT_ROI_PATH = "assets/fonts/arial.ttf"
OUTPUT_DIR = "generated_pnls"
os.makedirs(OUTPUT_DIR, exist_ok=True)

# === COLORS ===
COLORS = {
    "token": "#f3f5f2",
    "roi": "#20c74a",
    "label": "#000000",
    "text": "#000000",
    "username": "#f3f5f2",
    "timestamp_block": "#333333",
    "timestamp_quote": "#068504",
}

# === FONT SIZES ===
FONTSZ = {
    "token_name": 35,
    "roi": 40,
    "ticket": 20,
    "address": 20,
    "label": 20,
    "value": 20,
    "duration": 20,
    "quote": 20,
    "time": 11,
    "username": 18,
}

# === RANDOM QUOTES ===
QUOTES = [
    "What is this about, please tell\nme",
    "Bitcoin is shorting their coins rn thats\nwhy there is a serge in price",
    "I'm on that no taxes shootout with the\nIRS type shit",
    "What do we reckon in peak bull run?!?\n20 - 30b market cap?",
    "SHIT I MIGHT HAVE ANOTHER\nBANGER",
]

# === LAYOUT ===
LAYOUT = {
    "username_x_pct": 0.75,
    "username_y_pct": 0.1,
    "token_x_offset_px": 208,
    "token_y_pct": 0.212,
    "roi_block_x_offset_px": 38,
    "roi_y_pct": 0.38,
    "roi_y_offset_pct": 0.0,
    "roi_max_width_px": 500,
    "roi_font_size": 100,
    "segment1_x_pct": 0.59,
    "segment1_y_pct": 0.41,
    "segment2_y_pct": 0.61,
    "segment3_y_pct": 0.835,
    "segment_spacing_px": 25,
    "block_width_pct": 0.35,
    "timestamp_block_x_pct": 0.92,
    "timestamp_block_y_pct": 0.78,
    "timestamp_quote_x_pct": 0.93,
    "timestamp_quote_y_pct": 0.92,
    "pfp_pos_px": (922, 10),      # ← Change these numbers freely — they will be used exactly
    "pfp_size_px": (75, 75),       # ← You can also adjust size here
}

# === HELPERS ===
def load_font(path, size):
    try:
        if not os.path.exists(path):
            raise FileNotFoundError(f"Font file not found: {path}")
        return ImageFont.truetype(path, size)
    except Exception as e:
        print(f"[WARN] Could not load font {path}: {e}")
        return ImageFont.load_default()

def text_size(draw, text, font):
    bbox = draw.textbbox((0, 0), text, font=font)
    return bbox[2] - bbox[0], bbox[3] - bbox[1]

def split_address(addr):
    addr = (addr or "").strip().replace(" ", "")
    if not addr:
        return "", ""
    n = len(addr)
    if n < 12:
        return addr, ""
    cut = n // 3
    return addr[:cut * 2], addr[cut * 2:]

def wrap_text_to_width(draw, text, font, max_width):
    words = text.split()
    if not words:
        return []
    lines, cur = [], words[0]
    for w in words[1:]:
        test = cur + " " + w
        if text_size(draw, test, font)[0] <= max_width:
            cur = test
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    return lines

def add_square_pfp(base_img, pfp_bytes, position=(0, 0), size=(100, 100)):
    """Add square Telegram profile photo to image."""
    try:
        if not pfp_bytes:
            print("[DEBUG] No PFP bytes provided — skipping")
            return
        print(f"[DEBUG] PFP bytes length: {len(pfp_bytes)}")
        pfp = Image.open(io.BytesIO(pfp_bytes)).convert("RGBA")
        print(f"[DEBUG] PFP loaded: original size={pfp.size}, mode={pfp.mode}, format={pfp.format or 'N/A'}")
        pfp = pfp.resize(size, Image.LANCZOS)
        print(f"[DEBUG] PFP resized to {size}, pasting at {position}")
        base_img.paste(pfp, position, pfp)
        print("[DEBUG] PFP pasted successfully")
    except Exception as e:
        print(f"[ERROR] Failed to add PFP: {type(e).__name__}: {e}")

# === MAIN ===
def generate_image(data: dict) -> str:
    """
    Generates BonkBot PNL image.
    :param data: dict of values containing token_name, token_symbol, roi_percent, pnl_amount,
                 wallet_address, entry_mc, current_mc, duration, username, pfp_bytes
    :return: path to generated image
    """
    try:
        if not os.path.exists(TEMPLATE_PATH):
            raise FileNotFoundError(f"Template image not found: {TEMPLATE_PATH}")

        token = data.get("token_name", "N/A")
        symbol = data.get("token_symbol", "N/A")
        roi = data.get("roi_percent", "N/A")
        pnl = data.get("pnl_amount", "N/A")
        addr = data.get("wallet_address", "")
        entry_mc = data.get("entry_mc", "N/A")
        current_mc = data.get("current_mc", "N/A")
        duration = data.get("duration", "N/A")
        username = data.get("username", "Unknown")
        pfp_bytes = data.get("pfp_bytes")

        img = Image.open(TEMPLATE_PATH).convert("RGB")
        draw = ImageDraw.Draw(img)
        W, H = img.size

        # Debug info
        print(f"[DEBUG] Template size: {W} × {H}")
        print(f"[DEBUG] Using PFP position from LAYOUT: {LAYOUT['pfp_pos_px']}")
        print(f"[DEBUG] Using PFP size from LAYOUT: {LAYOUT['pfp_size_px']}")

        # Profile Photo — uses exactly what is in LAYOUT (no override)
        if pfp_bytes:
            add_square_pfp(img, pfp_bytes,
                           position=LAYOUT["pfp_pos_px"],
                           size=LAYOUT["pfp_size_px"])
        else:
            print("[DEBUG] No pfp_bytes provided — skipping profile picture")

        # Fonts
        font_token = load_font(FONT_PATH_ARCHIVO, FONTSZ["token_name"])
        font_roi = load_font(FONT_PATH_ARIAL, FONTSZ["roi"])
        font_ticket = load_font(FONT_PATH_ARIAL, FONTSZ["ticket"])
        font_address = load_font(FONT_PATH_ARIAL, FONTSZ["address"])
        font_label = load_font(FONT_PATH_ARIAL, FONTSZ["label"])
        font_value = load_font(FONT_PATH_ARIAL, FONTSZ["value"])
        font_duration = load_font(FONT_PATH_ARIAL, FONTSZ["duration"])
        font_quote = load_font(FONT_PATH_ARIAL, FONTSZ["quote"])
        font_time = load_font(FONT_PATH_ARIAL, FONTSZ["time"])
        font_username = load_font(FONT_PATH_ARIAL, FONTSZ["username"])

        # Username
        uname = f"@{username}" if username else "@Unknown"
        draw.text(
            (W * LAYOUT["username_x_pct"], H * LAYOUT["username_y_pct"]),
            uname, font=font_username, fill=COLORS["username"]
        )

        # Token Text
        left_x = LAYOUT.get("left_block_x_offset_px", 0.9)
        token_text = token.strip() or "Unknown"

        font_token_adj = font_token
        if len(token_text) > 12:
            try:
                font_token_adj = ImageFont.truetype("assets/fonts/SpaceGrotesk-Bold.ttf", font_token.size - 10)
            except OSError:
                font_token_adj = ImageFont.truetype("arial.ttf", font_token.size - 10)

        token_x = left_x + LAYOUT["token_x_offset_px"]
        token_y_centered = int(H * LAYOUT["token_y_pct"])
        total_width = sum(text_size(draw, ch, font_token_adj)[0] + 4 for ch in token_text) - 4
        token_x_centered = token_x - total_width // 2
        x_cursor = token_x_centered
        letter_spacing = 5

        for ch in token_text:
            for dx in range(-2, 2):
                for dy in range(-2, 2):
                    draw.text((x_cursor + dx, token_y_centered + dy), ch, font=font_token_adj, fill=COLORS["token"])
            ch_w, _ = text_size(draw, ch, font_token_adj)
            x_cursor += ch_w + letter_spacing

        # ROI - normal text, no glow/outline
        roi_x = left_x + LAYOUT["roi_block_x_offset_px"]
        roi_y = int(H * LAYOUT["roi_y_pct"]) + int(H * LAYOUT["roi_y_offset_pct"])
        roi_text = str(roi)

        font_size = LAYOUT["roi_font_size"]
        font_roi_current = None
        while font_size >= 36:
            try:
                font_roi_current = ImageFont.truetype(FONT_ROI_PATH, font_size)
                rw, rh = text_size(draw, roi_text, font_roi_current)
                if rw <= LAYOUT["roi_max_width_px"]:
                    break
            except:
                pass
            font_size -= 2

        if font_roi_current is None:
            font_roi_current = ImageFont.truetype(FONT_ROI_PATH, 40)  # fallback

        letter_spacing = 3

        x_cursor = roi_x
        for ch in roi_text:
            draw.text((x_cursor, roi_y), ch, font=font_roi_current, fill=COLORS["roi"])
            ch_w, _ = text_size(draw, ch, font_roi_current)
            x_cursor += ch_w + letter_spacing

        # Info Segments
        block_x = int(W * LAYOUT["segment1_x_pct"])
        block_width = int(W * LAYOUT["block_width_pct"])
        spacing = LAYOUT["segment_spacing_px"]
        y = int(H * LAYOUT["segment1_y_pct"])

        header_prefix = f"{symbol} | "
        header_suffix = " |"
        draw.text((block_x, y), header_prefix, font=font_ticket, fill=COLORS["text"])
        prefix_w, _ = text_size(draw, header_prefix, font_ticket)
        x_cursor = block_x + prefix_w
        for ch in token:
            draw.text((x_cursor, y), ch, font=font_value, fill=COLORS["text"])
            ch_w, _ = text_size(draw, ch, font_value)
            x_cursor += ch_w
        draw.text((x_cursor, y), header_suffix, font=font_ticket, fill=COLORS["text"])

        # Address
        y += spacing
        addr1, addr2 = split_address(addr)
        draw.text((block_x, y), addr1, font=font_address, fill=COLORS["text"])
        y += spacing
        if addr2:
            draw.text((block_x, y), addr2, font=font_address, fill=COLORS["text"])

        # Performance
        y2 = int(H * LAYOUT["segment2_y_pct"])
        draw.text((block_x, y2), "Current Return:", font=font_label, fill=COLORS["label"])
        lw, _ = text_size(draw, "Current Return:", font_label)
        draw.text((block_x + lw + 10, y2), f"{roi} / {pnl}", font=font_value, fill=COLORS["roi"])
        y2 += spacing

        draw.text((block_x, y2), "Entry Market Cap:", font=font_label, fill=COLORS["label"])
        lw, _ = text_size(draw, "Entry Market Cap:", font_label)
        draw.text((block_x + lw + 10, y2), entry_mc, font=font_value, fill=COLORS["text"])
        y2 += spacing

        draw.text((block_x, y2), "Current Market Cap:", font=font_label, fill=COLORS["label"])
        lw, _ = text_size(draw, "Current Market Cap:", font_label)
        draw.text((block_x + lw + 10, y2), current_mc, font=font_value, fill=COLORS["text"])
        y2 += spacing

        draw.text((block_x, y2), "Duration:", font=font_label, fill=COLORS["label"])
        lw, _ = text_size(draw, "Duration:", font_label)
        draw.text((block_x + lw + 10, y2), duration, font=font_duration, fill=COLORS["text"])

        # Block timestamp
        now_block = datetime.now().strftime("%I:%M %p")
        tw, _ = text_size(draw, now_block, font_time)
        bx = int(W * LAYOUT["timestamp_block_x_pct"]) - tw
        by = int(H * LAYOUT["timestamp_block_y_pct"])
        draw.text((bx, by), now_block, font=font_time, fill=COLORS["timestamp_block"])

        # Quote
        quote = random.choice(QUOTES)
        quote_offset_x = int(W * 0.09)
        quote_x = block_x + quote_offset_x
        lines = wrap_text_to_width(draw, quote, font_quote, block_width - quote_offset_x)
        qy = int(H * LAYOUT["segment3_y_pct"])
        for line in lines:
            draw.text((quote_x, qy), line, font=font_quote, fill=COLORS["text"])
            qy += text_size(draw, line, font_quote)[1] + 6

        # Quote timestamp
        now_quote = datetime.now().strftime("%I:%M %p")
        twq, _ = text_size(draw, now_quote, font_time)
        qx = int(W * LAYOUT["timestamp_quote_x_pct"]) - twq
        qy_ts = int(H * LAYOUT["timestamp_quote_y_pct"])
        draw.text((qx, qy_ts), now_quote, font=font_time, fill=COLORS["timestamp_quote"])

        # Save
        out_name = f"bonkbot_{uuid.uuid4().hex}.jpg"
        out_path = os.path.join(OUTPUT_DIR, out_name)
        img.save(out_path, "JPEG", quality=95)
        return out_path
    except Exception as e:
        print(f"[ERROR] Failed to generate Bonkbot PNL: {e}")
        raise

# === Test Run Example ===
if __name__ == "__main__":
    sample_data = {
        "token_name": "GRNTAL",
        "token_symbol": "GRN",
        "roi_percent": "+121.98",
        "pnl_amount": "+127SOL",
        "wallet_address": "Hlioyfvtd7bC3d3bJk9nvs s4f1ybv9bvs3",
        "entry_mc": "12.6k @200",
        "current_mc": "12.6k @200",
        "duration": "11:23:33",
        "username": "hughesx",
        "pfp_bytes": None  # ← Replace with actual bytes when testing PFP
    }
    generated_path = generate_image(sample_data)
    print(f"[INFO] Generated image saved to: {generated_path}")
