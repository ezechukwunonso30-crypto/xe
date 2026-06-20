from PIL import Image, ImageDraw, ImageFont
import keyboard  # pip install keyboard

# --- CONFIG ---
BACKGROUND = "C:/Users/HUGHES X/xe/assets/template_bonkbot.jpg"  # your base image
FONT1 = "C:/Users/HUGHES X/xe/assets/Fonts/Archivo-Regular.ttf"  # Archivo-Regular
FONT2 = "C:/Windows/Fonts/arial.ttf"            # Arial fallback

img = Image.open(BACKGROUND).convert("RGBA")
draw = ImageDraw.Draw(img)

# --- Adjustable values ---
x, y = 100, 300   # starting coordinates
font_size = 36

try:
    font = ImageFont.truetype(FONT1, font_size)
except:
    font = ImageFont.truetype(FONT2, font_size)

text = "Current Return: +955.34%/0.963 SOL"

# --- Draw initial position ---
draw.text((x, y), text, font=font, fill="white")

print("Use arrow keys to move | +/- to resize | Enter to save and exit")

while True:
    img.show()
    key = keyboard.read_event(suppress=True).name

    if key == "up":
        y -= 5
    elif key == "down":
        y += 5
    elif key == "left":
        x -= 5
    elif key == "right":
        x += 5
    elif key == "+":
        font_size += 2
        font = ImageFont.truetype(FONT1, font_size)
    elif key == "-":
        font_size = max(8, font_size - 2)
        font = ImageFont.truetype(FONT1, font_size)
    elif key == "enter":
        break

    # redraw
    img = Image.open(BACKGROUND).convert("RGBA")
    draw = ImageDraw.Draw(img)
    draw.text((x, y), text, font=font, fill="white")

    print(f"x={x}, y={y}, size={font_size}")

img.save("adjusted_position.png")
print(f"✅ Saved final position: ({x}, {y}), size={font_size}")
