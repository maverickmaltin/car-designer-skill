---
name: name-and-logo
description: "Give the user's car a name, a tagline and a logo: name ideas that fit the car, a short line for the ads, then six logo designs drawn from the name (a wordmark, a ring, a shield, wings, a hexagon, a script), and the logo they pick as a sharp SVG, a see-through PNG, a white one and a polished chrome one for the commercial. Free: no credits. Use for /name-and-logo, \"name my car\", \"give it a name\", \"make a logo for my car\", \"car badge\", \"tagline for my car\"."
argument-hint: "[a name if you have one, or nothing for ideas]"
---

# /name-and-logo

A name, a tagline and a logo for their car, like a car maker would launch it. The logo is drawn
right here from the name, with no AI pictures and no credits, as real logo files: one sharp at any
size for print and stickers, one for dark backgrounds, and a polished chrome one that the commercial
puts on its title card.

## The tool

```bash
python3 "${CLAUDE_SKILL_DIR}/../commercial/garage.py" logo
```

It's the `/commercial` tool. If `${CLAUDE_SKILL_DIR}` isn't filled in, it's
`~/.claude/skills/commercial/garage.py`. It works on the car they're on (`status` says which). No car
yet? Start with `/concept-car`.

## 1. The name

Got one? Use it. If not, look at the car (the concept picture, or the photo) and what it's for, then
offer six names in a short list, each with a few words on why it fits:

- **Easy to say and spell**, one or two words, that sound good said by a narrator: "The all-new
  Aurora." (The tool takes up to 40 letters; a longer line is a tagline.)
- **A feeling, not a description**: a place, a wind, a star, a word from another language (say what
  it means).
- **Not a real car's name** or a real maker's. Check each idea: if you can search the web, search
  "<name> car". Drop any that's already a well-known car or brand, and say why.

Then a **tagline**: 2 to 6 words, the line under the name in the ads ("Chase the light", "Built for
the long way home"). Offer three. Save both:

```bash
python3 "${CLAUDE_SKILL_DIR}/../commercial/garage.py" name "Aurora" --tagline "Chase the light"
```

For a fictional maker on the cards ("Halden Motors"), add `--maker`. Never a real car maker's name.

## 2. Six logo designs

Run `logo`. It draws six designs from the name on one sheet, `logo/logo-options.png`, and lists them:

1. **wordmark**: the name in wide-spaced capitals, with a fine line under it;
2. **ring**: the first letter inside a thin ring;
3. **shield**: a crest, the letter cut out of a solid shield;
4. **wings**: the letter in a small diamond, with swept wings;
5. **hexagon**: the letter inside a hexagon;
6. **script**: the name in flowing script, with a swept line under it (it fits about 20 letters, and
   says so when it shortens a long name).

Look at the sheet yourself, then show it. Say which two you'd pick for this car and why (a script
for a classic, a hexagon for something rugged, wings for a grand tourer). Options:

- `--letter AX`: one or two letters for the emblem designs (it's the first letter of the name
  otherwise);
- `--text "AURORA GT"`: different words from the car's name;
- `--colour "#1F3A5F"`: the logo's colour, as six-digit hex (a dark grey to start; the last colour
  used sticks until it's changed).

## 3. The logo files

When they pick one: `logo --pick 4` (with the same `--letter`, `--text` or `--colour` if they used
any). It saves in the car's `logo/` folder:

- `logo.svg`: sharp at any size, for print, stickers, a website;
- `logo.png`: see-through, in their colour;
- `logo-white.png`: for dark backgrounds;
- `logo-chrome.png`: polished metal, which the commercial puts on its title card;
- `logo-preview.png`: on white. Look at it before you show them.

Check it: the letters are right and readable, nothing's cut off, and **it doesn't look like a real car
maker's badge**. If it does (a winged B, say), pick another design or change the letter. Then run
`board` so the logo's on the design board.

## What's next

`/commercial`: the logo shines on the title, and the name and the tagline close the ad. A wordmark or
a script that spells the whole name takes the name's place on the cards, the way car makers do it. A logo made
later goes on the ad when you run `cut` again.

## The lines it won't cross

- **Never a real maker's name or badge.** Not as the car's name, not as its maker, and not a logo
  that looks like one.
- **It's a starting point, not a trademark.** Before they put the name or the logo on anything they
  sell, they should check it isn't taken where they live.

The last line is the question: **which logo do you like, or shall I try other names?**
