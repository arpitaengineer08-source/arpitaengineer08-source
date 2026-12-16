import os, math, datetime, requests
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
    timeout=30
)
response.raise_for_status()
payload = response.json()
if payload.get("errors") or not payload.get("data", {}).get("user"):
    raise RuntimeError(f"GitHub contribution query failed: {payload.get('errors', payload)}")

calendar = payload["data"]["user"]["contributionsCollection"]["contributionCalendar"]
weeks = calendar["weeks"]
days = [day for week in weeks for day in week["contributionDays"]]
if not days:
    raise RuntimeError("GitHub returned an empty contribution calendar; refusing to create a fake animation.")

# Match the pink contribution chart shown below the animation in the profile README.
# Inactive days stay light; higher real contribution levels become progressively deeper pink.
palette = {
    "NONE": "#ebedf0",
    "FIRST_QUARTILE": "#ffb3d9",
    "SECOND_QUARTILE": "#ff80bf",
    "THIRD_QUARTILE": "#f5539e",
    "FOURTH_QUARTILE": "#c92a78",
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

title_font, label_font = font(22, True), font(13, True)
small_font = font(11, True)
cols, rows = len(weeks), 7
cell, gap = 12, 5
step = cell + gap
grid_w, grid_h = cols * step - gap, rows * step - gap
grid_x, grid_y = (W-grid_w)//2, 94
# GitHub calendar days are Sunday-to-Saturday, one column per week.
points = []
for wi, week in enumerate(weeks):
    for di, day in enumerate(week["contributionDays"]):
        x = grid_x + wi*step + cell/2
        y = grid_y + di*step + cell/2
        points.append((x, y, day))

total = calendar["totalContributions"]
max_count = max((d["contributionCount"] for d in days), default=0)
frames = []
frame_count = min(72, max(36, len(points)//5))
for frame in range(frame_count):
    idx = round(frame * (len(points)-1) / max(1, frame_count-1))
    x, y, current_day = points[idx]
    next_x, next_y, _ = points[min(idx+1, len(points)-1)]
    angle = math.atan2(next_y-y, next_x-x)

    im = Image.new("RGB", (W, H), "#0b1020")
    draw = ImageDraw.Draw(im)
    draw.rectangle((0, 0, W, 5), fill="#ff3158")
    draw.rectangle((0, H-5, W, H), fill="#8b5cf6")
    draw.text((34, 20), "ARPITA'S GITHUB GRAND PRIX", font=title_font, fill="#f8fafc")
    draw.text((36, 51), "LIVE FROM MY CONTRIBUTION CALENDAR", font=small_font, fill="#a78bfa")
    draw.text((W-235, 27), f"{total:,} CONTRIBUTIONS", font=label_font, fill="#f472b6")

    for wi, week in enumerate(weeks):
        for di, day in enumerate(week["contributionDays"]):
            xx, yy = grid_x + wi*step, grid_y + di*step
            fill = palette.get(day["contributionLevel"], "#172033")
            draw.rounded_rectangle((xx, yy, xx+cell, yy+cell), radius=2, fill=fill)

    # Restore the original smooth grey F1 circuit with white lane line and gold markers.
    # The calendar heatmap remains driven by real contribution data.
    track_points = []
    for point_i in range(len(points)):
        tx = grid_x + (grid_w * point_i / max(1, len(points)-1))
        ty = grid_y + (rows - 1) * step / 2 + math.sin(point_i / 4.0) * 16
        track_points.append((tx, ty))
    x, y = track_points[idx]
    next_x, next_y = track_points[min(idx+1, len(track_points)-1)]
    angle = math.atan2(next_y-y, next_x-x)
    if len(track_points) > 1:
        draw.line(track_points, fill="#4b5563", width=18, joint="curve")
        draw.line(track_points, fill="#f8fafc", width=2, joint="curve")
        for marker_i in range(0, len(track_points), 4):
            mx, my = track_points[marker_i]
            draw.ellipse((mx-2, my-2, mx+2, my+2), fill="#ffcc66")
    car = Image.new("RGBA", (48, 28), (0,0,0,0))
    cd = ImageDraw.Draw(car)
    cd.rounded_rectangle((4, 7, 44, 21), radius=6, fill="#f43f5e", outline="#ffffff", width=2)
    cd.rounded_rectangle((17, 9, 31, 19), radius=3, fill="#a5e8ff")
    cd.rectangle((0, 5, 7, 23), fill="#f8fafc")
    cd.rectangle((41, 5, 48, 23), fill="#f8fafc")
    cd.rectangle((9, 2, 16, 8), fill="#111827")
    cd.rectangle((32, 2, 39, 8), fill="#111827")
    cd.rectangle((9, 20, 16, 26), fill="#111827")
    cd.rectangle((32, 20, 39, 26), fill="#111827")
    rotated = car.rotate(-math.degrees(angle), resample=Image.Resampling.BICUBIC, expand=True)
    im.paste(rotated, (int(x-rotated.width/2), int(y-rotated.height/2)), rotated)

    draw.text((35, 250), f"DATE  {current_day['date']}", font=label_font, fill="#fbbf24")
    draw.text((350, 250), f"DAILY CONTRIBUTIONS  {current_day['contributionCount']}", font=label_font, fill="#f8fafc")
    draw.text((750, 250), "REAL GITHUB DATA  /  🏁", font=small_font, fill="#fb7185")
    frames.append(im)

frames[0].save(OUT, save_all=True, append_images=frames[1:], duration=100, loop=0, optimize=True)
print(f"Rendered {len(frames)} frames from {len(days)} real GitHub contribution days; total={total}")
