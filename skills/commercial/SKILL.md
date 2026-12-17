---
name: commercial
description: "Make a full TV commercial for the user's car, driving along the coast at sunset like it's coming out next year: from a photo of their real car, or the concept car they designed with this pack. It writes the ad shot by shot (aerial, headlights, tracking, wheel, inside, pass-by, the hero stop), films it, adds the narrator, the music, the title and the logo, and cuts it into a finished 30-second ad. Use for /commercial, \"make a commercial for my car\", \"car ad\", \"TV ad for my car\", \"advert for my concept car\", \"my car driving along the coast\"."
argument-hint: "[a photo of your car, or the car you designed]"
---

# /commercial

A real-looking TV commercial for their car: driving along a coast road at sunset, the headlights
coming on, the wheels spinning, the sun flaring across the paint, a narrator, the music lifting for
the reveal, and the name on screen like it's coming out next year. It works from one photo of their
real car, or from the concept car they designed with `/concept-car`. It ends in `commercial.mp4`.

## The tool

```bash
python3 "${CLAUDE_SKILL_DIR}/garage.py" commercial
```

If `${CLAUDE_SKILL_DIR}` isn't filled in, it's `~/.claude/skills/commercial/garage.py`. All five
skills use this tool. It remembers the car they're on, so the other skills pick it up without asking.
Each car has its own folder in `~/Documents/Car Designer/` (the `FOLDER` line).

How the shots get filmed, and what goes in a commercial for a real car, is in `filming.md` in this
folder. Read it before you make anything.

## 1. The car

`garage.py status` says which car they're on. If they designed one with this pack, use it (`list`
shows every car; `--car "Dad's Mustang"` after any command picks one by its name or its folder). If
not, ask for what you don't have, in one message:

- **A photo of the car.** The whole car, in daylight, from the front corner is best. A side-on photo
  and one from the back corner make it more exact (up to 3). A photo of the dashboard makes the inside
  shot their real interior.
- **What they call it**: "Dad's Mustang", "The Blue Beast", or the car's name.
- **Where it's going:** 16:9 (YouTube, a TV) or 9:16 (Reels, TikTok, Shorts).

Then set it up:

```bash
python3 "${CLAUDE_SKILL_DIR}/garage.py" new "The Blue Beast" --photo ~/Desktop/car.jpg --format 9:16
python3 "${CLAUDE_SKILL_DIR}/garage.py" describe "a blue 2015 hatchback with black wheels and a roof box" --colour "deep metallic blue"
python3 "${CLAUDE_SKILL_DIR}/garage.py" name --tagline "Ready when you are"
```

Look at the photo yourself and write the `describe` line from it: the kind of car, its era, its
colour, its wheels, anything that makes it theirs (20 to 40 words). Every prompt uses it. A tagline
is 2 to 6 words; offer three if they haven't got one.

**A real maker's car.** It's a fan-made commercial: `filming.md` has what that means. If `new` got
`--maker` with a real car maker's name, the tool warns, because the end card would show it: take it
off (`name --maker ""`) unless they want it.

**One photo is enough, and more makes it theirs.** The shots show the car from the side and the back
and from inside, and `commercial` and `shots` say (as a `NOTE`) which ones have no picture to go on.
Then offer the two fixes, cheapest first: a photo of the dashboard (`add interior FILE`) and photos of
the side and the back (`add side FILE`, `add rear-3q FILE`), or making those views from their photo
with `prompts angles` (about 0.75 credits each, after a yes). Without them, the AI guesses those
sides.

## 2. Write it

Run `commercial`. It writes `commercial.json` from the `coast` look (a winding coast road, the sun
setting over the sea) and prints it as a timeline, about 30 seconds:

1. **Aerial**: the car on the coast road from high above, first narrator line.
2. **Headlights**: a close-up as they switch on.
3. **Tracking**: low, alongside it at speed, the second line.
4. **The wheel**, spinning.
5. **Inside**: hands on the wheel, the sea through the windscreen, the third line.
6. **The pass-by**: it sweeps past, the sun flaring across the paint.
7. **The hero stop** at a clifftop lookout as the sun sinks, and the last line: "The all-new Aurora.
   Chase the light."
8. **The title**: "THE ALL-NEW" (a concept) or "INTRODUCING" (a real car), the chrome logo and the
   name.
9. **The end card**: the logo, the name, the tagline, "COMING 2027" for a concept (next year, always),
   and the small print.

Other settings: `garage.py looks` lists them (`city` at night, `mountain` pass, `desert` highway,
`snow`, race `track`). `commercial --look city --redo` starts again in one, and `commercial --format
9:16` switches the format and keeps their changes. Nothing is lost either way: the old
`commercial.json` and any stills, clips and voice lines made for the old version go into the car's
`old/` folder (the tool says what moved, and they can move any back). The coast at sunset is the
default because it's the one people picture.

Make it theirs. Edit `commercial.json` to change any line: the narrator lines (`vo`, 3 to 10 words,
about 2.3 words a second), an `action`, a `place` or a `camera`, a shot's `seconds`, the `small_print`,
or the end card's `text` ("ON SALE NEVER" for a joke). Each shot's `view` says which picture of the
car the AI gets (`front`, `side`, `rear-3q`, `interior`...), and its `move` is how its still moves
when there's no clip yet (`push`, `pull`, `left`, `right`). More keys: `"hush": true` (the music
drops out), `"beat": "drop"` (where it lifts), `"sfx"`, `"sound"` (a clip's own sound, 0 to 1),
`"clip"` and `"from"` (their own footage), and for the whole ad `"music"`, `"music_from"`,
`"music_volume"`, `"scene_sound"`, `"accent"` (a colour) and `"bars"` (the letterbox bars, 16:9 only).

Run `script` after every change. It checks the timing (a line too long for its shot, a card that's
too wordy), prints the music brief, and makes `storyboard.html`. Open it with the `OPEN IT` line, or
point them to it, and show them the ad as a short script: the shots and the narrator's lines.

"Shot 5" means the scene marked `#5` in the timeline. Never renumber scenes once anything is made:
the files are named after them (`shot-05.png`, `vo-05.wav`).

## 3. A free preview first

Before any credits: `garage.py voice --say` (on a Mac, a free robot narrator) and `garage.py cut`.
With no pictures yet it makes `commercial-preview.mp4` with a card for each shot. It's the timing,
the cards, the logo and the voice, for free. Show them `commercial-frames.jpg`.

## 4. Film it

Run `shots`. It writes `shots.json`: a still and a Seedance 2.5 clip for every shot (each with the
car's pictures as references and the view that shot needs), the voice lines and the music, each with
its prompt and file name. `TO MAKE` says how much. Then follow `filming.md`:

1. **Price it and ask once** ("about 225 credits at 720p, or about 105 as a 480p draft").
2. **The stills**, then check every one: the same car, the right way round, no text or badges, a
   blank plate. Show them; redo what's off (ask first).
3. **The clips**, from the stills. `check` makes `contact.jpg`: look at it.
4. **The narrator and the music.**
5. **Cut it**: `garage.py cut`. Every shot with a clip plays the clip; a shot with only a still gets a
   slow camera move, so it's a finished ad either way. It adds the letterbox bars, the title with the
   chrome logo (`/name-and-logo` makes it), the end card, and the sound: the narrator, the music
   dipping under the voice, and the clips' own road sound, at streaming loudness.

Look at `commercial-frames.jpg` (a frame from every scene of the cut) before you show them. Then give
them the `OPEN IT` line, and say where it is: `~/Documents/Car Designer/<car>/commercial.mp4`.

No Higgsfield? `filming.md` has the steps for ChatGPT or Gemini (the stills, free) and any
image-to-video app (the clips), or filming their own car for real. A commercial made from stills
alone, with the slow camera moves, costs nothing but the stills.

## The lines it won't cross

- **A real car is a fan-made ad.** "Fan-made, not an official ad" stays on the end card. No copying
  the maker's adverts, slogans or logo animations, and it's never passed off as the maker's own.
- **No real makers' badges on a concept car**, and no real person's face as the subject.
- **Safe driving.** Fast and beautiful, on an empty road: no crashes, no racing past people, no phone
  at the wheel. Their own footage is filmed by a passenger, never the driver.
- **Nothing is posted or spent without a yes.** It never uploads or shares the ad, and no credits
  get spent until they say yes to the cost.

The last line is the question: **want to change anything in the ad, or shall we film it?**
