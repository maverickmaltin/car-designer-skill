# The Car Designer skill

**Turn Claude into your own car designer. It turns a sketch on a napkin into a real concept car.**
It's completely free, and it's not just one skill. It's 5 of them, and every one does a different
job:

- **It turns any sketch into a real concept car.** Take a photo of a little drawing, and you get a
  car that looks like it's actually been built: your shape and everything you drew, finished like a
  car maker's reveal photo.
- **It designs the inside.** The dashboard, the seats and the materials, made to match the outside.
- **It shows it from every angle.** Front, side, back and top, the same car every time, on a design
  board, with a viewer you can drag to spin it round.
- **It gives it a name and a logo.** Name ideas, a tagline, and six logo designs drawn from the name,
  with the one you pick as real logo files (and a chrome one for the ad).
- **The commercial.** A full TV commercial for your car, driving along the coast at sunset, like it's
  coming out next year: the shots, the narrator, the music and the logo, cut into a 30-second ad. It
  works from a photo of your real car too.

Free and MIT, no API key. **Your pictures stay in your chat, and no credits get spent, until you say
yes.** Making the pictures and filming the ad use AI credits (on Higgsfield, or the apps you like),
and it tells you the cost first. The logo, the design board, the spin viewer and cutting the ad are
free.

## Install in 30 seconds

1. Open the **Claude desktop app** and choose **Code**. Under the message box, keep **Local** picked
   and choose a folder.
2. Paste this in and press Enter:

```
https://github.com/maverickmaltin/car-designer-skill
Install this skill, then confirm /concept-car works.
```

Just the link and "install this skill" works too. Then start a new Code chat and type
`/concept-car`, with a photo of your sketch.

You need a paid Claude plan (Pro or higher), because the Code tab isn't on the Free plan. It has to
be **Code**: pasting the link into a normal chat doesn't install anything.

### What "install this skill" does

It puts the 5 skill folders in `~/.claude/skills/`, where Claude Code finds your skills in every
session. On a Mac, Linux, or Windows with Git Bash, that's one command, and it doesn't need Git:

```bash
mkdir -p ~/.claude/skills && cd ~/.claude/skills && curl -fsSL https://github.com/maverickmaltin/car-designer-skill/archive/refs/heads/main.tar.gz | tar -xz && cp -R car-designer-skill-main/skills/* . && rm -rf car-designer-skill-main && ls -d concept-car interior every-angle name-and-logo commercial
```

It downloads this repo, copies the 5 skill folders across, deletes the download and lists what's
installed: `concept-car`, `interior`, `every-angle`, `name-and-logo` and `commercial`. To check the
tool works:

```bash
python3 ~/.claude/skills/commercial/garage.py doctor
```

It lists what your computer has, and ends with `READY` when everything's there. If it says ffmpeg is
missing, it gives the one command to install it (below). Claude, if you're installing this for
someone: first check whether `~/.claude/skills/` already has a folder with one of those 5 names
that isn't from this pack, and ask before replacing it. Then run those two commands, install ffmpeg
if `doctor` asks for it (tell them first), and tell them to type `/concept-car` in a new Code chat,
or `/reload-skills` in this one.

After that:

- **New skills show up in a new Code chat.** If typing `/con` shows nothing, start one, or type
  `/reload-skills`.
- **Python 3 runs the tool.** Check with `python3 --version`. On a Mac, if it's missing, a box from
  Apple offers to install it for free. Click Install, wait, and try again.
- **ffmpeg makes the design board and cuts the commercial.** It's free. On a Mac with Homebrew:
  `brew install ffmpeg` (no Homebrew? Get it at [brew.sh](https://brew.sh) first: its installer asks
  for your Mac password in Terminal). On Windows: `winget install --id Gyan.FFmpeg`. On Linux:
  `sudo apt install ffmpeg`. The prompts, the logo and the spin viewer work without it.
- **To update**, run the same command again. Your cars, in `~/Documents/Car Designer/`, are left alone.
- **To remove it all**, say "remove the car designer skills", or run
  `rm -rf ~/.claude/skills/{concept-car,interior,every-angle,name-and-logo,commercial}`. Your cars
  stay in `~/Documents/Car Designer/` until you delete them.

## The 5 skills

| Command | What it does |
| --- | --- |
| `/concept-car` | Turns a photo of any sketch (a napkin, a notebook, a whiteboard, a kid's doodle) into a photorealistic concept car that keeps your shape and every feature you drew, shown like a car maker's reveal photo. Works from a few words too. It checks the result against your sketch before you see it. |
| `/interior` | Designs the inside to match the outside: the dashboard and the windscreen, the seats through the open door, and a close-up of the wheel and the materials. You pick the feel (leather and wood, recycled fabric, no screens at all...). |
| `/every-angle` | The same car from six angles (front, front corner, side, back corner, back and top) in the same studio, a design board with every view, the inside, the name and the logo on one page, and `spin.html`: the car turning round, that you drag to spin. |
| `/name-and-logo` | Name ideas that fit the car (checked against real car names), a tagline, and six logo designs drawn from the name: a wordmark, a ring, a shield, wings, a hexagon and a script. The one you pick comes as an SVG, a see-through PNG, a white one and a chrome one. No AI pictures and no credits. |
| `/commercial` | A full TV commercial for your car, from a photo of your real car or the concept you designed: an aerial shot on a coast road at sunset, the headlights coming on, a tracking shot, the wheel, the inside, the pass-by and the hero stop, with a narrator, music that lifts for the reveal, the chrome logo on the title, and "COMING 2027" on the end card. Five more settings (a city at night, a mountain pass, a desert highway, snow, a race track). Filmed with Seedance 2.5, or made free from stills with slow camera moves. |

See it work first: [a sample run, from a napkin sketch to the commercial](examples/aurora-sample.md).

## Your first 15 minutes

1. **Install it** (above). One minute.
2. **Make your sketch real.** Draw a car on anything, take a photo, and in a new Code chat type
   `/concept-car` and attach it. Say what the car is for.
3. **Design the rest.** `/interior`, `/every-angle` and `/name-and-logo`. The logo and the board are
   free; each picture is under a credit.
4. **See the ad for free.** Type `/commercial` and ask for a free preview: it writes the ad shot by
   shot and cuts it with cards where the shots will go and, on a Mac, a free robot narrator.
5. **Film it.** Connect Higgsfield (below), and it films every shot with your car in it, after telling
   you the cost. Then you've got `commercial.mp4`.

Got a real car? Skip to step 4: `/commercial` with a photo of it.

## Connect Higgsfield (once)

The logo, the board, the spin viewer, the script and the preview all work without it. With it, every
picture and every shot gets made right inside Claude (the pictures with Higgsfield's image models,
the shots with Seedance 2.5, plus the narrator and the music). Without it, you get the exact prompt
for every picture and every shot to use in the apps you like (ChatGPT or Gemini for the pictures,
any image-to-video app for the shots).

To connect it, go to [higgsfield.ai/mcp](https://higgsfield.ai/mcp) and click **Add Higgsfield to
Claude**. It opens Claude's add-connector form already filled in: click **Add**, then **Connect**,
and sign in to Higgsfield. (Or add it by hand: click **Plugins** in Claude's left sidebar, then
**Add**, then **Add custom connector**. Name it **Higgsfield**, paste `https://mcp.higgsfield.ai/mcp`
as the URL, click **Continue**, then **Add**, and sign in. On some accounts it's **Customize**, then
**Connectors**, then **+ Add**.) Test it by asking "What is my Higgsfield credit balance?" It needs a
paid Higgsfield plan.

**What it costs** (December 2026; the skills always check the real price first): a picture is about
0.75 credits, so the whole design (the concept, the inside and six angles) is about 8 credits. Video
is about 7 credits a second at 720p (about 3 at 480p), so a 30-second commercial comes to about 225
credits at 720p, or about 105 as a 480p draft. A commercial made from stills alone, with slow camera
moves, is about 5. It asks before spending any.

## The fine print

**It's AI.** The car can change a little from picture to picture (a wheel, a light). The skills check
every picture against your sketch or your photos, and redo the one that's off (after you say yes to
the cost).

**A real car makes a fan-made ad.** A commercial for a real maker's car says "A fan-made commercial,
not an official ad. Made with AI." on its end card. It doesn't copy the maker's adverts, slogans or
logo, and its number plate stays blank. Don't post it as the maker's own ad.

**Your designs don't wear real badges.** A concept car never gets a real car maker's logo or name, and
the logo designs are drawn from your name. Before you put a name or a logo on anything you sell,
check it isn't taken where you live.

**Pictures, not engineering.** It shows what your car would look like. It doesn't say it's safe,
road-legal, or buildable as drawn.

**Safe driving only.** The commercial is fast and beautiful on an empty road: no crashes, no racing
past people. If you film your own car for it, a passenger films, never the driver.

**Your pictures stay yours.** Claude reads them in your chat, like any picture you send it. They only
go to Higgsfield if you say yes to making something there. Your cars are saved in
`~/Documents/Car Designer/` on your computer.

**Music you're allowed to use.** Music made with Higgsfield, or a track you have the rights to. A song
you don't own can get your ad muted or taken down.

**Nothing happens without you.** It never posts or sends anything, and no credits get spent until you
say yes to the cost.

**Not made by them.** This isn't affiliated with any car maker, or with Higgsfield, ByteDance
(Seedance), ElevenLabs, OpenAI or Google.

## For power users

- **As a plugin**, inside Claude Code:
  `/plugin marketplace add maverickmaltin/car-designer-skill`, then
  `/plugin install car-designer@car-designer-skill`. Plugin commands get a prefix:
  `/car-designer:commercial`.
- **For one project only:** copy the `skills/` folders into that project's `.claude/skills/`.
- **No Claude Code?** Paste any single `SKILL.md` at the top of a chat and it runs as a mode. You lose
  the Python tool, and with it the logo, the board and the cut.
- **More than one car:** every command works on the car you're on; add `--car "Its Name"` to work on
  another (`list` shows them all).
- **Your cars somewhere else:** set `GARAGE_HOME` to a folder.

The tool runs on plain Python 3.9 or newer with nothing else to install, plus ffmpeg for the board
and the cut (on Windows, type `python` instead of `python3`). It reads HEIC photos from an iPhone on a
Mac.

```bash
python3 skills/commercial/garage.py doctor                     # ffmpeg, the fonts, the free voice
python3 skills/commercial/garage.py new "Aurora" --sketch napkin.jpg   # or --photo car.jpg for a real car
python3 skills/commercial/garage.py describe "a low two-door electric coupe..." --colour "copper"
python3 skills/commercial/garage.py prompts concept            # the prompt, and what to attach (pictures.json)
python3 skills/commercial/garage.py add concept ~/Downloads/render.png
python3 skills/commercial/garage.py prompts interior           # and: prompts angles
python3 skills/commercial/garage.py name "Aurora" --tagline "Chase the light"
python3 skills/commercial/garage.py logo                       # six designs; then: logo --pick 4
python3 skills/commercial/garage.py board                      # board.png and spin.html
python3 skills/commercial/garage.py commercial --look coast    # the ad, shot by shot (commercial.json)
python3 skills/commercial/garage.py shots                      # every still, clip, voice line and the music
python3 skills/commercial/garage.py check                       # what's made, what's missing, a contact sheet
python3 skills/commercial/garage.py voice --say                # a free draft narrator on a Mac
python3 skills/commercial/garage.py cut                        # commercial.mp4
python3 skills/commercial/garage.py status                     # the car you're on, and what's next
```

## License

MIT. Use it, change it, share it.
