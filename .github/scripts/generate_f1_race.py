import os
import math
import datetime
import requests
from PIL import Image, ImageDraw, ImageFont

USER = "arpitaengineer08-source"
TOKEN = os.environ["GITHUB_TOKEN"]
W, H = 1000, 300
OUT = "assets/f1-github-race.gif"
os.makedirs("assets", exist_ok=True)

today = datetime.datetime.now(datetime.timezone.utc).date()
start = today - datetime.timedelta(days=363)
query = """
query($login: String!, $from: DateTime!, $to: DateTime!) {
  user(login: $login) {
    contributionsCollection(from: $from, to: $to) {
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays { date contributionCount contributionLevel }
        }
      }
    }
  }
}
"""
response = requests.post(
    "https://api.github.com/graphql",
    headers={"Authorization": f"Bearer {TOKEN}", "Content-Type": "application/json"},
    json={"query": query, "variables": {
        "login": USER,
        "from": f"{start.isoformat()}T00:00:00Z",
        "to": f"{today.isoformat()}T23:59:59Z"
    }},
    timeout=30,
)
response.raise_for_status()
payload = response.json()
if payload.get("errors") or not payload.get("data", {}).get("user"):
    raise RuntimeError(f"GitHub contribution query failed: {payload.get('errors', payload)}")

calendar = payload["data"]["user"]["contributionsCollection"]["contributionCalendar"]
weeks = calendar["weeks"]
days = [day for week in weeks for day in week["contributionDays"]]
if not days:
    raise RuntimeError("GitHub returned an empty contribution calendar.")

# Original GitHub-green contribution heatmap, with intensity from live contribution levels.
palette = {
    "NONE": "#172033",
    "FIRST_QUARTILE": "#174b43",
    "SECOND_QUARTILE": "#16785f",
    "THIRD_QUARTILE": "#20a879",
    "FOURTH_QUARTILE": "#8cf0b5",
}

def font(size, bold=False):
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()

title_font = font(22, True)
label_font = font(13, True)
small_font = font(11, True)
cols, rows = len(weeks), 7
cell, gap = 12, 5
step = cell + gap
grid_w = cols * step - gap
grid_x, grid_y = (W - grid_w) // 2, 91

# Lay out real calendar days in GitHub's week columns.
day_points = []
for wi, week in enumerate(weeks):
    for di, day in enumerate(week["contributionDays"]):
        x = grid_x + wi * step + cell / 2
        y = grid_y + di * step + cell / 2
        day_points.append((x, y, day))

# Smooth wavy grey circuit follows the contribution calendar's width.
track_points = []
for i in range(len(day_points)):
    x = grid_x + (grid_w * i / max(1, len(day_points) - 1))
    y = grid_y + (rows - 1) * step / 2 + math.sin(i / 5.0) * 17
    track_points.append((x, y))

repo_names = [
    "E-COMMERCE INTELLIGENCE",
    "OLA RIDE INSIGHTS",
    "VAYU AIR INTELLIGENCE",
    "TOURISM ANALYTICS",
    "PHONEPE PULSE",
    "MOVIEIQ",
]
total = calendar["totalContributions"]
frames = []
frame_count = 60

for frame in range(frame_count):
    idx = round(frame * (len(day_points) - 1) / max(1, frame_count - 1))
    x, y = track_points[idx]
    next_x, next_y = track_points[min(idx + 1, len(track_points) - 1)]
    angle = math.atan2(next_y - y, next_x - x)
    current_day = day_points[idx][2]

    im = Image.new("RGB", (W, H), "#0b1020")
    draw = ImageDraw.Draw(im)
    draw.rectangle((0, 0, W, 5), fill="#ff3158")
    draw.rectangle((0, H - 5, W, H), fill="#8b5cf6")
    draw.text((34, 20), "ARPITA'S GITHUB GRAND PRIX", font=title_font, fill="#f8fafc")
    draw.text((36, 51), "DATA  •  PROJECTS  •  PIT STOPS", font=small_font, fill="#a78bfa")
    draw.text((W - 235, 27), f"{total:,} CONTRIBUTIONS", font=label_font, fill="#f472b6")

    # Real contribution heatmap.
    for wi, week in enumerate(weeks):
        for di, day in enumerate(week["contributionDays"]):
            xx, yy = grid_x + wi * step, grid_y + di * step
            fill = palette.get(day["contributionLevel"], palette["NONE"])
            draw.rounded_rectangle((xx, yy, xx + cell, yy + cell), radius=2, fill=fill)

    # Original grey asphalt circuit, white centre line and gold lane markers.
    if len(track_points) > 1:
        draw.line(track_points, fill="#39445d", width=18, joint="curve")
        draw.line(track_points, fill="#f8fafc", width=2, joint="curve")
        for marker_i in range(0, len(track_points), 8):
            mx, my = track_points[marker_i]
            draw.ellipse((mx - 2, my - 2, mx + 2, my + 2), fill="#ffcc66")

    # Detailed top-down F1 car: pointed nose, front/rear wings, cockpit and four tyres.
    car = Image.new("RGBA", (76, 38), (0, 0, 0, 0))
    cd = ImageDraw.Draw(car)
    # Tyres first, so the chassis sits cleanly over them.
    for tx, ty in [(15, 2), (15, 27), (48, 2), (48, 27)]:
        cd.rounded_rectangle((tx, ty, tx + 12, ty + 9), radius=3, fill="#090d16", outline="#64748b", width=1)
    # Rear wing and central body.
    cd.rounded_rectangle((5, 5, 17, 32), radius=3, fill="#e11d48", outline="#f8fafc", width=1)
    cd.polygon([(13, 9), (52, 12), (70, 17), (52, 22), (13, 28)], fill="#f43f5e", outline="#ffffff")
    # Side pods and front wing.
    cd.rounded_rectangle((28, 8, 48, 29), radius=6, fill="#fb315b", outline="#fecdd3", width=1)
    cd.polygon([(65, 13), (75, 10), (75, 24), (65, 21)], fill="#f8fafc", outline="#94a3b8")
    # Driver cockpit / halo.
    cd.ellipse((36, 12, 49, 25), fill="#0f172a", outline="#e2e8f0", width=1)
    cd.ellipse((39, 14, 46, 22), fill="#7dd3fc")
    cd.line((34, 11, 51, 26), fill="#e2e8f0", width=2)
    # Small racing number detail.
    cd.text((20, 14), "8", fill="#fff1f2")
    rotated = car.rotate(-math.degrees(angle), resample=Image.Resampling.BICUBIC, expand=True)
    im.paste(rotated, (int(x - rotated.width / 2), int(y - rotated.height / 2)), rotated)

    # Pit-stop carousel: every label is one of the user's actual featured repositories.
    draw.text((36, 238), "PIT STOPS", font=small_font, fill="#fbbf24")
    shown = repo_names[(frame // 4) % len(repo_names)]
    draw.rounded_rectangle((130, 230, 965, 268), radius=10, fill="#151f33", outline="#374151", width=1)
    draw.text((150, 241), shown, font=small_font, fill="#f8fafc")
    draw.text((820, 241), "FULL THROTTLE", font=small_font, fill="#fb7185")
    draw.text((36, 279), f"{current_day['date']}  •  {current_day['contributionCount']} contributions", font=small_font, fill="#cbd5e1")
    frames.append(im)

frames[0].save(OUT, save_all=True, append_images=frames[1:], duration=135, loop=0, optimize=True)
print(f"Rendered {len(frames)} frames from {len(days)} real GitHub contribution days; total={total}")
