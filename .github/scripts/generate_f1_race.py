from PIL import Image, ImageDraw, ImageFont
import math, os

W, H = 1000, 300
FRAMES = 24
OUT = "assets/f1-github-race.gif"
os.makedirs("assets", exist_ok=True)

def font(size, bold=False):
    paths = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/Library/Fonts/Arial.ttf",
    ]
    for p in paths:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()

title_font = font(22, True)
small_font = font(12, True)
repo_names = ["E-COMMERCE INTELLIGENCE", "OLA RIDE INSIGHTS", "VAYU AIR INTELLIGENCE",
              "TOURISM ANALYTICS", "PHONEPE PULSE", "MOVIEIQ"]
frames = []

# A contribution-inspired grid, with a luminous race circuit winding through it.
cols, rows = 52, 7
cell, gap = 12, 5
grid_w = cols * (cell + gap)
grid_x = (W - grid_w) // 2
grid_y = 92
track_points = []
for c in range(cols):
    x = grid_x + c * (cell + gap) + cell / 2
    y = grid_y + (rows - 1) * (cell + gap) / 2 + math.sin(c / 4.0) * 16
    track_points.append((x, y))

for f in range(FRAMES):
    im = Image.new("RGB", (W, H), "#0b1020")
    d = ImageDraw.Draw(im)
    # subtle top/bottom race stripes
    d.rectangle((0, 0, W, 5), fill="#ff3158")
    d.rectangle((0, H-5, W, H), fill="#8b5cf6")
    d.text((34, 22), "ARPITA'S GITHUB GRAND PRIX", font=title_font, fill="#f8fafc")
    d.text((36, 52), "DATA • PROJECTS • PIT STOPS", font=small_font, fill="#a78bfa")
    d.text((W-250, 28), "RACE MODE  /  2026", font=small_font, fill="#f472b6")

    # contribution-style heatmap tiles
    for c in range(cols):
        for r in range(rows):
            intensity = (c * 7 + r * 11 + (c // 5) * 3) % 5
            palette = ["#172033", "#173b3a", "#176b58", "#20a879", "#8cf0b5"]
            x = grid_x + c * (cell + gap)
            y = grid_y + r * (cell + gap)
            d.rounded_rectangle((x, y, x+cell, y+cell), radius=2, fill=palette[intensity])

    # Circuit line and lane markers
    d.line(track_points, fill="#39445d", width=18, joint="curve")
    d.line(track_points, fill="#f8fafc", width=2, joint="curve")
    for i in range(0, len(track_points), 4):
        x, y = track_points[i]
        d.ellipse((x-2, y-2, x+2, y+2), fill="#ffcc66")

    # Car position and direction
    idx = (f * 3) % len(track_points)
    x, y = track_points[idx]
    x2, y2 = track_points[(idx+1) % len(track_points)]
    angle = math.atan2(y2-y, x2-x)
    car = Image.new("RGBA", (54, 30), (0,0,0,0))
    cd = ImageDraw.Draw(car)
    cd.rounded_rectangle((4, 7, 50, 23), radius=7, fill="#f43f5e", outline="#ffffff", width=2)
    cd.rounded_rectangle((17, 9, 36, 21), radius=4, fill="#a5e8ff")
    cd.rectangle((0, 5, 8, 25), fill="#f8fafc")
    cd.rectangle((46, 5, 54, 25), fill="#f8fafc")
    cd.ellipse((9, 3, 17, 9), fill="#111827")
    cd.ellipse((37, 3, 45, 9), fill="#111827")
    cd.ellipse((9, 21, 17, 27), fill="#111827")
    cd.ellipse((37, 21, 45, 27), fill="#111827")
    rotated = car.rotate(-math.degrees(angle), resample=Image.Resampling.BICUBIC, expand=True)
    im.paste(rotated, (int(x-rotated.width/2), int(y-rotated.height/2)), rotated)

    # Pit-stop strip
    d.text((36, 238), "PIT STOPS", font=small_font, fill="#fbbf24")
    shown = repo_names[(f//4) % len(repo_names)]
    d.rounded_rectangle((130, 230, 965, 268), radius=10, fill="#151f33", outline="#374151", width=1)
    d.text((150, 241), shown, font=small_font, fill="#f8fafc")
    d.text((820, 241), "🏁  FULL THROTTLE", font=small_font, fill="#fb7185")
    frames.append(im)

frames[0].save(OUT, save_all=True, append_images=frames[1:], duration=90, loop=0, optimize=True)
