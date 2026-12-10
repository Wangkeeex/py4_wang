# Design system: "Sticky-note wall"

The board is drawn as the kanban wall in a team room. Tasks are sticky notes, and a note's colour is its priority. Each column is headed by a strip of blue painter's tape with a marker label. State is marked in marker: a red ring round an overdue date and a green tick on a finished note. The screen is a working tool first. The visual world supplies only the type, the palette, the density and one signature move.

All tokens live at the top of `app/static/css/style.css`. The dark values are in its `prefers-color-scheme: dark` block.

## Palette

Each colour does one job.

| Role | Light | Dark | Used for |
|---|---|---|---|
| Wall | `#f4f5f2` | `#17191b` | Page background |
| Panel | `#ffffff` | `#212427` | Forms, details panel, filter chips |
| Line | `#dfe2db` / strong `#c4c8bf` | `#33373b` / `#4a4f54` | Borders, rules, input outlines |
| Ink | `#1e1f22` | `#ecedea` | Body text |
| Muted | `#5b5e64` | `#a3a69f` | Secondary text |
| Tape | `#7db4ea` (strip at 80%) | `#2f5d8c` (strip `#4a90d9` at 42%) | Top bar and column strips only |
| Tape ink | `#10233a` | `#eaf3ff` | Text on tape |
| Note: High | `#ffc4ce` | `#f0b6c0` | High priority notes |
| Note: Medium | `#fff3a1` | `#ece18e` | Medium priority notes, error and empty-search notes |
| Note: Low | `#c6f1dc` | `#b6e2cb` | Low priority notes |
| Note ink | `#1e1f22` / `#45433c` | same | Text on notes, in both themes |
| Marker red | `#d63a2f` | `#d23b30` | Overdue ring only (text on notes `#a51d16`) |
| Marker green | `#1f8f4e` | `#1b7d43` | Done tick only |
| Primary | `#1e1f22` | `#ecedea` | The one primary button per view |
| Danger | `#c42d22` | `#ff7a70` | Delete buttons, form errors |
| Focus | `#2f6fbf` | `#7fb2ee` | Focus outline and input focus ring |
| Highlight | yellow at 70% | yellow at 35% | Text selection, like a highlighter |

## Type

| Element | Font | Size / weight |
|---|---|---|
| Page title | Figtree | 34px / 750, tracking -0.02em (30px on phones) |
| Panel heading | Figtree | 28px / 750 |
| Detail note title | Figtree | 30px / 700 (25px on phones) |
| Note title | Figtree | 17px / 700 |
| Body, note text, inputs | Figtree | 15–16.5px / 400 |
| Metadata (id, priority, due) | Figtree | 13.5px / 650, tabular figures |
| Tape labels and counts | Permanent Marker | 22px, uppercase |
| Error code | Permanent Marker | 64px |

No text is smaller than 13px. Both fonts are self-hosted (`app/static/fonts`, see its README). Permanent Marker is used only on tape and on the error note.

## Shape, depth and motion

- Notes have 2px corners, controls 8px, panels 10px.
- Note shadow: `0 1px 1px` plus `0 12px 14px -10px` at 38% ink. On hover it lifts to `0 22px 24px -14px`.
- Notes tilt under 1°, by position: -0.7°, 0.5°, -0.2°. Tape strips tilt -0.4° to 0.3° and overhang the column by 6px on each side.
- Easing is `cubic-bezier(0.16, 1, 0.3, 1)`. Transitions run 150–250ms.
- **Signature move.** Under the pointer or keyboard focus, a note straightens and rises 2px. After a move, the page opens at `/#task-N`. The note that moved then presses onto the wall (0.7s, from scale 1.05), and its ring or tick draws in.
- `prefers-reduced-motion` turns off every animation and transition.

## Components

- **Top bar.** A full-width tape strip. On the left, the brand: a small yellow note holding three bars. In the middle, the search field; pressing `/` focuses it. On the right, the black "New task" button. On phones the bar stays one row and the button shows only "+".
- **Legend filter.** The chips All, High, Medium and Low. Each priority chip carries a swatch of its note colour, so the filter is also the colour key. The active chip gets a 2px ink border.
- **Column.** A tape strip with the marker name, a right-aligned count and a "+" add button. Below it is a list of notes. An empty column shows a dashed outline with "Add a task".
- **Sticky note.** In order: the title, which is a link covering the whole note; up to three lines of description; then a meta row with `#001`, the priority word, the due date and the move arrows. The priority is always written as text as well as shown in colour.
- **No results.** One medium-colour note spans the columns: "Nothing matches …", with a "Clear filters" button.
- **Forms.** White panel with labelled 46px inputs. Priority is picked by clicking one of three coloured notes; the chosen note lifts, gets an ink outline and a green tick. Errors show a red alert at the top and a message under each field, and the page returns status 422. "Delete task" sits at the left of the actions row and asks for confirmation.
- **Detail page.** A large note, at most 620px wide, holds the title, the description and the meta row. Beside it, a details panel lists the column, priority, due date, created and updated times, and holds the move form and a link back to the note on the board.
- **Error page.** One yellow note with the code in marker, a short message and "Back to the board".

## Rules

- Colour has one job each: note colour means priority, tape means structure, red means overdue, green means done.
- No eyebrow labels above headings, no gradients, no glass, and no one-sided coloured bars.
- Light and dark follow the operating system. Notes stay light with dark ink in both themes.
- Under 1000px, the detail page stacks. Under 760px, the columns stack and the form fields go to one column.

## Appearance picker

The header's **Appearance** control is labeled **Style** on narrow screens. It applies a style immediately and saves it in the current browser. Sticky Notes is the default. The style follows the user through the board list, reminders, boards, task details, forms, and account screens.

| Style | Type and palette | Board layout and feedback |
| --- | --- | --- |
| Sticky Notes | Figtree and Permanent Marker. Painter's-tape blue and pink, yellow and mint notes. | Three-dimensional paper notes. A moved task presses onto the wall. |
| Ledger | Instrument Serif headings, warm paper and brown ink. | Lane labels in the left margin, tasks in ruled rows, dates aligned at the right. A focused row gets a paper tint. |
| Metro | Archivo Narrow headings, a cobalt header and an ivory work area. | A connected guide line runs through the lane headers. The destination node fills during a move. |
| Night Grid | Figtree with IBM Plex Mono for numeric data, a navy ground and pale blue controls. | Compact, square records on a ruled grid. The moved task's row is highlighted. |
| Soft Studio | Nunito, lavender lane surfaces and plum controls. | Rounded cards with room for touch controls along the bottom. |

Night Grid always uses a dark palette. The other styles follow the system light or dark preference. All five keep priority and due status readable as text. The picker supports keyboard navigation and Escape. Its preference is read before the first paint, and changing it leaves the current view and form fields in place.

`app/static/css/style.css` contains the original Sticky Notes system. `app/static/css/appearance.css` adds the picker, shared adjustments and the four optional appearances. Fonts are served locally.
