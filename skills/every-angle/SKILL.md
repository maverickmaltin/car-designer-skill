---
name: every-angle
description: "Show the user's car from every angle: the front, the front three-quarter, the side, the back three-quarter, the back and the top, all the same car in the same studio, then a design board with every view and a viewer to spin it round with a drag. From their concept car or photos of their real car. Use for /every-angle, \"show it from every angle\", \"all the views\", \"design board\", \"spin it round\", \"360 of my car\", \"turnaround\"."
argument-hint: "[nothing: it works on the car you're on]"
---

# /every-angle

Their car from every side, like a car maker's press kit: six views of the same car in the same
studio, a design board with all of them on one page, and a viewer they can spin round with a drag.

## The tool

```bash
python3 "${CLAUDE_SKILL_DIR}/../commercial/garage.py" prompts angles
```

It's the `/commercial` tool. If `${CLAUDE_SKILL_DIR}` isn't filled in, it's
`~/.claude/skills/commercial/garage.py`. It works on the car they're on (`status` says which). No car
yet? Start with `/concept-car`, or `garage.py new "Name" --photo car.jpg` for a real car.

How the pictures get made is in `filming.md` in the commercial folder. Read it before you make
anything.

## 1. The six views

Run `prompts angles`. It writes six prompts into `pictures.json`, each with the concept (or the real
car's photos) attached, so it's the exact same car every time, at the same distance, in the same
studio:

| Picture | The view |
| --- | --- |
| `front` | straight on, facing you |
| `front-3q` | the front corner: the front toward the left of the picture, angled toward you |
| `side` | the profile, the front pointing left |
| `rear-3q` | the back corner: the back toward the right, the front pointing away to the left |
| `rear` | straight on from behind |
| `top` | from directly above, the front pointing up |

The directions matter: the spin viewer turns the car round by fading from one view to the next, and
it mirrors them for the other side. Make them, following `filming.md`:

- **With Higgsfield:** about 0.75 credits each, about 5 for all six. Say the price and ask first.
  Save each straight into the car's folder as `pictures/side.png` and so on.
- **Without it:** the steps for ChatGPT or Gemini, then `garage.py add side ~/Downloads/picture.png`
  for each.

## 2. Check them

Look at all six together before you show them:

- **It's the same car in every view**: the same paint, wheels, lights, roof and proportions. A back
  that doesn't match the front is the usual problem: redo it with the front-3q view and the concept
  attached (ask before spending).
- **Each view faces the way the table says.** One that's only mirrored (the front pointing right in
  the side view) goes in with `--flip`: `garage.py add side ~/Downloads/side.png --flip`.
- No text, no real makers' badges, the whole car in frame.

## 3. The board and the spin

Run `board`. It makes:

- **`board.png`**: one 1920 by 1080 page with the name, the logo (if there is one), the tagline, the
  concept big, the sketch or a photo, the inside, all six views along the bottom and the date. Look at
  it, then show it. Anything missing shows as a "not made yet" tile, and the `NOT YET` line says
  which.
- **`spin.html`**: their car turning round on its own; drag it (or use the arrow keys) to spin it.
  It needs at least three of the five side-on views, and works offline: they can send the file to
  anyone. Give them its path; it opens in any browser.

Make the board again whenever a picture changes, and after `/name-and-logo` so the logo's on it.

## What's next

`/name-and-logo` if it hasn't got a name and a logo yet, then `/commercial`: the commercial uses
these views, so the car in every shot is this one.

## The lines it won't cross

- **No real makers' badges** on any view, and a real car's number plate stays blank.
- **Nothing is spent without a yes.** No credits get spent until they say yes to the cost.

The last line is the question: **want any view changed, or shall we give it a name and a logo?**
