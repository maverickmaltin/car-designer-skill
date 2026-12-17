---
name: interior
description: "Design the inside of the user's car to match the outside: the dashboard, the seats and a close-up of the materials, as photorealistic interior photos, from their concept car (or photos of their real car). Use for /interior, \"design the inside\", \"the interior\", \"what does it look like inside\", \"design the dashboard\", \"the cabin\"."
argument-hint: "[what the inside should feel like: materials, colours, screens]"
---

# /interior

The inside of their car, designed to match the outside: three interior photos, the way a car maker
shows one. The dashboard and the windscreen from behind the front seats, the seats through the open
door, and a close-up of the steering wheel and the materials.

## The tool

```bash
python3 "${CLAUDE_SKILL_DIR}/../commercial/garage.py" prompts interior
```

It's the `/commercial` tool. If `${CLAUDE_SKILL_DIR}` isn't filled in, it's
`~/.claude/skills/commercial/garage.py`. It works on the car they're on (`status` says which). No car
yet? Start with `/concept-car`.

How the pictures get made is in `filming.md` in the commercial folder. Read it before you make
anything.

## 1. The feel

The inside is made from the concept car picture, so it follows its shapes and colours. Ask one
question, with three ideas that suit their car, so they can just pick:

- the materials (tan leather and wood, recycled fabric and matt metal, carbon fibre and suede);
- the screens (one wide curved screen, no screens at all, round dials);
- anything special (a fridge, seats that turn round, a bed in the back, a dog seat).

Then save it:

```bash
python3 "${CLAUDE_SKILL_DIR}/../commercial/garage.py" describe --inside "warm tan leather, wood and brushed metal, one wide curved screen across the dashboard"
```

## 2. Make the three pictures

Run `prompts interior`. It writes three prompts into `pictures.json` (`interior-1` the dashboard,
`interior-2` the seats, `interior-3` a detail), each with the concept car attached so the inside
matches the outside: no people, no text, no real makers' badges. Make them, following `filming.md`:

- **With Higgsfield:** about 0.75 credits each. Say the price and ask first. Save each straight into
  the car's folder as `pictures/interior-1.png` and so on.
- **Without it:** the steps for ChatGPT or Gemini, then `garage.py add interior ~/Downloads/picture.png`
  for each (it fills `interior-1`, `-2`, `-3` in turn; `add interior-2 FILE` replaces one).

A real car works too: with a photo of their real dashboard (`add interior FILE`), the commercial's
inside shot uses it. The prompts here make a new one.

## 3. Check them

Look at each one before you show them:

- it matches the outside: the same style, the same colours, the same kind of car (a sports car's
  inside isn't a minivan's);
- it's what they asked for: the materials, the screens, the special thing;
- no people, no text, no real makers' logos on the wheel or the screens, nothing melted.

Show the three together. Redo the one that's off (ask before spending).

## 4. What's next

The design board (`/every-angle`) puts the dashboard on it, and the commercial's inside shot
(`/commercial`) uses the inside pictures as references, so the inside in the ad is this one.

## The lines it won't cross

- **No real makers' badges** on the steering wheel or the screens.
- **Nothing is spent without a yes.** No credits get spent until they say yes to the cost.

The last line is the question: **want to change anything inside, or shall we see it from every
angle?**
