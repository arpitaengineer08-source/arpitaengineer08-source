from __future__ import annotations

import os
from datetime import datetime
from pathlib import Path

import requests
from PIL import Image, ImageDraw, ImageFont

USERNAME = "arpitaengineer08-source"
TOKEN = os.environ["GITHUB_TOKEN"]
OUT = Path("assets/f1-contribution-race.gif")
OUT.parent.mkdir(parents=True, exist_ok=True)

QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            contributionCount
            contributionLevel
            date
          }
        }
      }
    }
  }
}
"""

response = requests.post(
    "https://api.github.com/graphql",
    json={"query": QUERY, "variables": {"login": USERNAME}},
    headers={"Authorization": f"Bearer {TOKEN}"},
    timeout=30,
)
response.raise_for_status()
payload = response.json()
if payload.get("errors"):
    raise RuntimeError(payload["errors"])
calendar = payload["data"]["user"]["contributionsCollection"]["contributionCalendar"]
weeks = calendar["weeks"][-52:]

levels = {
    "FIRST_QUARTILE": 1,
    "SECOND_QUARTILE": 2,
    "THIRD_QUARTILE": 3,
    "FOURTH_QUARTILE": 4,
}
counts = []
for week in weeks:
    for day in week["contributionDays"]:
        counts.append(levels.get(day["contributionLevel"], 0))

W, H = 1120, 260
cell, gap = 13, 5
left, top = 28, 78
cols = len(weeks)
rows = 7
grid_w = cols * (cell + gap) - gap
grid_h = rows * (cell + gap) - gap
palette = ["#24233A", "#56306F", "#8A3FA0", "#D45BC5", "#FF91D8"]
bg = "#11111F"
white = "#F8F5FF"
pink = "#FF4FA3"
cyan = "#55E6FF"

def font(size, bold=False):
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/Library/Fonts/Arial.ttf",
    ]
    for candidate in candidates:
        if Path(candidate).exists():
            return ImageFont.truetype(candidate, size)
    return ImageFont.load_default()

title_font = font(25, True)
small_font = font(13)
frames = []
total = len(counts)
# Travel row-by-row like a race circuit, reversing direction on alternate rows.
route = []
for row in range(rows):
    columns = range(cols) if row % 2 == 0 else range(cols - 1, -1, -1)
    for col in columns:
        route.append((col, row))

for frame_no in range(36):
    progress = frame_no / 35
    pos = min(len(route) - 1, int(progress * (len(route) - 1)))
    col, row = route[pos]
    x = left + col * (cell + gap) + cell // 2
    y = top + row * (cell + gap) + cell // 2

    im = Image.new("RGB", (W, H), bg)
    d = ImageDraw.Draw(im)
    d.text((left, 22), "ARPITA'S CONTRIBUTION GRAND PRIX", font=title_font, fill=white)
    d.text((left, 52), f"{calendar['totalContributions']:,} contributions  •  LAST 52 WEEKS", font=small_font, fill="#B9B2CC")

    for idx, value in enumerate(counts):
        c, r = idx // 7, idx % 7
        if c >= cols:
            continue
        x0 = left + c * (cell + gap)
        y0 = top + r * (cell + gap)
        d.rounded_rectangle((x0, y0, x0 + cell, y0 + cell), radius=3, fill=palette[value])

    # Draw a subtle racing line through the contribution squares.
    points = []
    for c, r in route[:pos + 1]:
        points.append((left + c * (cell + gap) + cell // 2, top + r * (cell + gap) + cell // 2))
    if len(points) > 1:
        d.line(points, fill="#FF4FA3", width=2)

    # Tiny top-down F1 car: body, cockpit, wings and wheels.
    d.ellipse((x - 12, y - 12, x + 12, y + 12), fill="#FFFFFF", outline=pink, width=2)
    d.rounded_rectangle((x - 4, y - 10, x + 4, y + 10), radius=3, fill=pink)
    d.ellipse((x - 3, y - 3, x + 3, y + 3), fill="#202033")
    d.rectangle((x - 8, y - 8, x - 4, y - 4), fill=cyan)
    d.rectangle((x + 4, y - 8, x + 8, y - 4), fill=cyan)
    d.rectangle((x - 8, y + 4, x - 4, y + 8), fill=cyan)
    d.rectangle((x + 4, y + 4, x + 8, y + 8), fill=cyan)

    d.text((left, 222), "PIT LANE  •  BUILD  •  ANALYSE  •  SHIP", font=small_font, fill="#B9B2CC")
    d.text((W - 190, 222), f"LAP {frame_no + 1:02d}/36", font=small_font, fill=pink)
    frames.append(im)

frames[0].save(
    OUT,
    save_all=True,
    append_images=frames[1:],
    duration=90,
    loop=0,
    optimize=True,
)
print(f"Created {OUT} with {calendar['totalContributions']} contribution count.")
