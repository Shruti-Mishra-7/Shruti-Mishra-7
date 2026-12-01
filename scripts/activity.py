"""Generate an SVG activity graph from GitHub's public contribution calendar."""
import json
import os
import subprocess
from datetime import date, timedelta, timezone, datetime
from pathlib import Path
from xml.sax.saxutils import escape


def render(days):
    if not days:
        raise ValueError('No contribution calendar data returned')
    days = sorted(days, key=lambda day: day['date'])[-30:]
    counts = [int(day['contributionCount']) for day in days]
    peak = max(1, max(counts))
    points = [(54 + i * 814 / max(1, len(days)-1), 176 - n * 108 / peak)
              for i, n in enumerate(counts)]
    poly = ' '.join(f'{x:.2f},{y:.2f}' for x, y in points)
    grid = ''.join(f'<path d="M54 {y}H868" stroke="#303650" stroke-dasharray="4 5"/>'
                   for y in (68, 104, 140, 176))
    dots = ''.join(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="2.8" fill="#5eead4"><title>{escape(day["date"])}: {n}</title></circle>'
                   for (x, y), day, n in zip(points, days, counts))
    start, end = escape(days[0]['date']), escape(days[-1]['date'])
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="900" height="220" viewBox="0 0 900 220" role="img" aria-label="GitHub contribution activity, last {len(days)} days">
    <rect width="900" height="220" rx="10" fill="#121c30"/>
    <g font-family="Arial,sans-serif">
    <text x="24" y="32" fill="#a5b4fc" font-size="20" font-weight="bold">Contribution activity</text>
    <text x="876" y="32" fill="#5eead4" text-anchor="end" font-size="15">{sum(counts)} contributions / {len(days)} days</text>
    {grid}<text x="44" y="72" fill="#94a3b8" font-size="12" text-anchor="end">{peak}</text><text x="44" y="180" fill="#94a3b8" font-size="12" text-anchor="end">0</text>
    <polygon points="54,176 {poly} {points[-1][0]:.2f},176" fill="#818cf8" opacity=".18"/>
    <polyline points="{poly}" fill="none" stroke="#a5b4fc" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/>{dots}
    <text x="54" y="202" fill="#94a3b8" font-size="12">{start}</text><text x="868" y="202" text-anchor="end" fill="#94a3b8" font-size="12">{end}</text>
    </g></svg>'''


def main():
    now = datetime.now(timezone.utc)
    start = datetime.combine(now.date()-timedelta(days=29), datetime.min.time(), tzinfo=timezone.utc)
    query = '''query($login:String!, $from:DateTime!, $to:DateTime!) {
      user(login:$login) { contributionsCollection(from:$from,to:$to) {
        contributionCalendar { weeks { contributionDays { date contributionCount } } }
      } }
    }'''
    result = subprocess.run(['gh','api','graphql','-f',f'query={query}', '-f',f'login={os.environ["PROFILE_USER"]}', '-f',f'from={start.isoformat()}', '-f',f'to={now.isoformat()}'], check=True, capture_output=True, text=True)
    data=json.loads(result.stdout)
    if data.get('errors'):
        raise RuntimeError('GitHub contribution query failed')
    weeks=data['data']['user']['contributionsCollection']['contributionCalendar']['weeks']
    days=[day for week in weeks for day in week['contributionDays'] if start.date().isoformat() <= day['date'] <= now.date().isoformat()]
    Path('assets/activity.svg').write_text(render(days), encoding='utf-8')


if __name__ == '__main__':
    main()
