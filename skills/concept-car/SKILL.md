---
name: concept-car
description: "Turn any sketch into a real concept car: a photo of a drawing (on a napkin, in a notebook, on a whiteboard, a kid's doodle) becomes a finished, photorealistic concept car that looks like it's actually been built, shown the way a car maker reveals one. It keeps the shape and every feature they drew. Works from a few words too. Use for /concept-car, \"turn my sketch into a car\", \"make my drawing a real car\", \"design me a car\", \"concept car\", \"napkin sketch\"."
argument-hint: "[a photo of your sketch, or a few words about the car]"
---

# /concept-car

Their drawing, made real. A photo of a little sketch becomes a concept car that looks like it's
actually been built: their shape, their lines and everything they drew, finished, painted and lit
like a car maker's reveal photo. It's the first step of the pack. The other skills design the inside,
show it from every angle, give it a name and a logo, and make its TV commercial.

## The tool

```bash
python3 "${CLAUDE_SKILL_DIR}/../commercial/garage.py" new "Aurora" --sketch ~/Desktop/napkin.jpg
```

It's the `/commercial` tool. If `${CLAUDE_SKILL_DIR}` isn't filled in, it's
`~/.claude/skills/commercial/garage.py`. It remembers the car they're on, so the other skills pick it
up. Each car gets its own folder in `~/Documents/Car Designer/` (the `FOLDER` line).

How the pictures get made (with Higgsfield, or free with ChatGPT or Gemini) is in `filming.md` in the
commercial folder. Read it before you make anything.

## 1. The sketch

Ask for what you don't have, in one message:

- **A photo of the sketch.** Any drawing works: a napkin, a notebook, a whiteboard, a kid's doodle.
  Flat-on, in good light, the whole drawing in frame. No sketch? A few words work too ("a tiny
  electric camper van for two").
- **What it's for**, in a line: "a small electric grand tourer for coast road trips", "an off-road
  truck for a family of five". It's the brief every picture follows.
- **A name**, if they have one. If not, use a working name and offer `/name-and-logo` later.

## 2. Set it up

```bash
python3 "${CLAUDE_SKILL_DIR}/../commercial/garage.py" new "Aurora" --sketch ~/Desktop/napkin.jpg --brief "a small electric grand tourer for coast road trips"
python3 "${CLAUDE_SKILL_DIR}/../commercial/garage.py" describe "a low, wide two-door coupe with a long bonnet, a glass roof, thin full-width light bars and big smooth wheels" --colour "sunset copper, satin finish"
```

Look at the sketch yourself before you write `describe`: what kind of car it is, how many doors, the
shape of the roof, the lights, the wheels, any wing or vent they drew. Write what's there in 20 to 60
words, plus anything they said. Don't add features they didn't draw. If the colour isn't in the
drawing, ask, or pick one that suits it and say so.

## 3. Make the concept car

Run `prompts concept`. It writes the prompt into `pictures.json`: turn the sketch (attached) into the
finished car, keeping its exact shape and every feature drawn in it, as a studio reveal photo from
the front corner, with no real makers' badges. Then make it, following `filming.md`:

- **With Higgsfield:** about 0.75 credits. Say the price and ask first. Then upload the sketch and run
  `generate_image` with the item's params, the sketch as the reference. Save it straight into the
  car's folder as `pictures/concept.png`.
- **Without it:** hand them the steps for ChatGPT or Gemini (attach the sketch, paste the prompt),
  then put the picture in place: `garage.py add concept ~/Downloads/picture.png`.

## 4. Check it

Look at it next to the sketch before you show them:

- **It's their car.** The same shape, the same proportions, the same roofline, and every feature they
  drew (the lights, the wheels, the wing). This matters most: it should look like the sketch came true.
- A finished car: real paint, real glass, real wheels, nothing melted or missing.
- No text, no watermarks, and no real car maker's badge.

Show them the sketch and the concept side by side. If it drifted from the drawing, say how, and offer
to make it again with that in the `describe` line (ask before spending). Once it's right, every other
picture is made from it, so get this one right first.

## 5. What's next

Say it's the same car from here on, and offer the rest of the pack:

- `/interior`: the inside, designed to match.
- `/every-angle`: front, side, back, top, a design board and a viewer to spin it round.
- `/name-and-logo`: a name, a tagline and a logo.
- `/commercial`: its TV commercial, driving along the coast at sunset like it's coming out next year.

## The lines it won't cross

- **Their design.** It follows their sketch; it doesn't swap in a real car's shape, and the car never
  wears a real maker's badge or name.
- **It's a picture, not engineering.** It shows what the car would look like. It doesn't claim the
  car is safe, road-legal or buildable as drawn.
- **Nothing is spent without a yes.** No credits get spent until they say yes to the cost.

The last line is the question: **want to change anything about the car, or shall we design the
inside next?**
