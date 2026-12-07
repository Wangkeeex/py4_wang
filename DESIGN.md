# Design system: "Andon"

The board is drawn as a Toyota-style production board, where the kanban method comes from. Tasks are numbered kanban cards, the columns are stations with ink name plates, and andon lamps light up when a station holds work or needs attention. The screen is a working tool first. The visual world adds only type, palette, density and one signature move, the andon strip.

All tokens live at the top of `app/static/css/style.css`.

## Palette

Colour strategy: restrained ground, committed shell. Every colour carries a meaning.

| Role | Light | Dark | Used for |
|---|---|---|---|
| Ground | `#e7e9ec` | `#0f1114` | Page background (cool concrete) |
| Lane | `#dcdfe3` | `#171a1e` | Station lanes, chips |
| Surface | `#ffffff` | `#1f2227` | Cards, panels, inputs |
| Plate | `#15171b` | `#050607` | Andon strip, station name plates |
| Text | `#15171b` | `#eceef1` | Body text |
| Safety yellow | `#ffcc00` | `#ffcc00` | Top rail, selection, focus glow on inputs, hazard tape |
| Lamp: to do | `#f4f5f7` | same | Station holds work |
| Lamp: in progress / due today | `#f2a900` | same | Work under way, due today |
| Lamp: done | `#22a55c` | same | Finished work |
| Lamp: overdue | `#e2321f` | same | Overdue tasks, 404 |
| Focus ring | `#2f6feb` | `#6f9bff` | Keyboard focus outline |

## Type

One family: Inter (variable, self-hosted in `app/static/fonts`, SIL OFL).

| Element | Size / weight |
|---|---|
| Page title | 28px / 750, tracking -0.02em |
| Panel title | 24px / 750 |
| Card title | 14.5px / 650 |
| Body | 14px / 400 |
| Station and andon labels | 11.5–12px / 700–750, uppercase, tracking 0.08em |
| Card number, counts, dates | tabular figures |

## Components

- **Andon strip:** five cells on a plate: To do, In progress, Done, Due today, Overdue. A lamp is lit when its count is above zero; alert counts take the lamp colour.
- **Station lane:** an ink name plate (lamp, uppercase name, count, add button) over a lane-coloured list.
- **Kanban card:** white, 3px corners, card number `No. 004` top left, priority (signal bars) or a green DONE stamp top right, title, two-line description, due-date chip, move buttons. Overdue cards get a full red border.
- **Buttons:** ink primary (yellow primary inside pages in dark mode), white secondary, red-outlined danger, ghost.
- **Danger zone:** irreversible actions sit next to a strip of yellow-black hazard tape.

## Rules

- Corners are 3–4px; nothing is pill-shaped except lamps.
- No one-sided coloured bars, gradient text or eyebrow labels above headings.
- Motion is 150–200ms and only shows state: card lift on hover, a yellow flash on the card you just created or moved.
- Empty lanes tell the user what to do next.
