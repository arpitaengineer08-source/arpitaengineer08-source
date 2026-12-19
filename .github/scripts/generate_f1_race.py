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
calendar_year = today.year
year_start = datetime.date(calendar_year, 1, 1)
year_end = datetime.date(calendar_year, 12, 31)
# Query complete Monday-to-Sunday columns for the selected calendar year.
start = year_start - datetime.timedelta(days=year_start.weekday())
end = year_end + datetime.timedelta(days=6 - year_end.weekday())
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
        "to": f"{end.isoformat()}T23:59:59Z"
    }},
    timeout=30,
)
response.raise_for_status()
payload = response.json()
if payload.get("errors") or not payload.get("data", {}).get("user"):
    raise RuntimeError(f"GitHub contribution query failed: {payload.get('errors', payload)}")

calendar = payload["data"]["user"]["contributionsCollection"]["contributionCalendar"]
weeks = calendar["weeks"]
# Keep the full 53-week calendar grid, but blank dates outside the selected year.
for week in weeks:
    for day in week["contributionDays"]:
        day_date = datetime.date.fromisoformat(day["date"])
        if not (year_start <= day_date <= year_end):
            day["contributionCount"] = 0
            day["contributionLevel"] = "NONE"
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
total = sum(day["contributionCount"] for day in days)
frames = []
frame_count = 72

# Export a static pink heatmap from this exact same calendar for the README.
PINK_OUT = "assets/pink-contribution-calendar.png"
heatmap_w = max(900, len(weeks) * 17 + 70)
heatmap_h = 190
heatmap = Image.new("RGB", (heatmap_w, heatmap_h), "#0b1020")
hd = ImageDraw.Draw(heatmap)
hd.text((28, 14), f"{calendar_year} CONTRIBUTION CALENDAR", font=title_font, fill="#f8fafc")
month_font = font(10, True)
month_seen = set()
for wi, week in enumerate(weeks):
    for day in week["contributionDays"]:
        day_date = datetime.date.fromisoformat(day["date"])
        if day_date.day == 1 and day_date.year == calendar_year:
            hd.text((grid_x + wi * step - 2, 52), day_date.strftime("%b"), font=month_font, fill="#cbd5e1")
            month_seen.add((wi, day_date.month))
            break
pink_palette = {
    "NONE": "#171526",
    "FIRST_QUARTILE": "#57264f",
    "SECOND_QUARTILE": "#8a3475",
    "THIRD_QUARTILE": "#c84d9b",
    "FOURTH_QUARTILE": "#ff91d8",
}
for wi, week in enumerate(weeks):
    for di, day in enumerate(week["contributionDays"]):
        xx, yy = grid_x + wi * step, 75 + di * step
        fill = pink_palette.get(day["contributionLevel"], pink_palette["NONE"])
        hd.rounded_rectangle((xx, yy, xx + cell, yy + cell), radius=2, fill=fill)
heatmap.save(PINK_OUT, optimize=True)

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

    # Detailed top-down midnight-navy F1 car with red/yellow racing accents.
    # A compact stylized silhouette inspired by modern single-seater race cars.
    car = Image.new("RGBA", (86, 42), (0, 0, 0, 0))
    cd = ImageDraw.Draw(car)
    # Four wide racing tyres.
    for tx, ty in [(16, 2), (16, 31), (57, 2), (57, 31)]:
        cd.rounded_rectangle((tx, ty, tx + 14, ty + 10), radius=4, fill="#080b12", outline="#697386", width=1)
        cd.line((tx + 4, ty + 2, tx + 4, ty + 8), fill="#374151", width=1)
    # Rear wing and deep navy body.
    cd.rounded_rectangle((5, 6, 19, 36), radius=3, fill="#111827", outline="#f8fafc", width=1)
    cd.polygon([(13, 10), (54, 12), (78, 18), (78, 24), (54, 30), (13, 32)],
               fill="#111827", outline="#94a3b8")
    # Red side pods and bright yellow nose.
    cd.polygon([(27, 11), (49, 13), (57, 18), (57, 24), (49, 29), (27, 31),
                (34, 24), (34, 18)], fill="#dc2638")
    cd.polygon([(52, 16), (77, 19), (84, 21), (77, 23), (52, 26), (60, 21)],
               fill="#facc15", outline="#fef08a")
    # Front wing, endplates and rear-wing accents.
    cd.polygon([(76, 15), (85, 13), (85, 28), (76, 26)], fill="#dc2638", outline="#f8fafc")
    cd.rectangle((5, 8, 18, 11), fill="#dc2638")
    cd.rectangle((5, 31, 18, 34), fill="#dc2638")
    # Driver cockpit with cyan-tinted visor and halo.
    cd.ellipse((39, 14, 54, 28), fill="#050914", outline="#f8fafc", width=1)
    cd.ellipse((43, 17, 51, 25), fill="#67e8f9")
    cd.arc((37, 12, 56, 30), start=190, end=350, fill="#d1d5db", width=2)
    # Yellow centre stripe and small red/yellow livery flashes.
    cd.line((20, 20, 69, 21), fill="#facc15", width=2)
    cd.polygon([(26, 13), (35, 15), (30, 18)], fill="#dc2638")
    cd.polygon([(26, 29), (35, 27), (30, 24)], fill="#dc2638")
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

frames[0].save(OUT, save_all=True, append_images=frames[1:], duration=220, loop=0, optimize=True)
print(f"Rendered {len(frames)} frames and {PINK_OUT} from the {calendar_year} calendar ({len(weeks)} weeks / {len(days)} cells); total={total}")
