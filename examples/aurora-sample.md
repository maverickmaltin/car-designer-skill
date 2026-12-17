# Sample run: a napkin sketch to a 30-second commercial

This is one full run of the five skills on a sample car called **Aurora**, from a sketch to the cut
commercial, with what the tool printed (shortened a little).

**About the pictures.** Every picture in this sample is a stand-in drawn by a script and labelled
SAMPLE, so you can see what goes where without anyone spending credits. In a real run, those are AI
pictures and clips of your car, made with Higgsfield or the apps you like, from the prompts below.
The logo, the design board, the spin viewer, the free narrator and the cut are the tool's real output.

## 1. `/concept-car`: the sketch

![The napkin sketch](aurora-napkin-sketch.jpg)

```
$ garage.py new "Aurora" --sketch napkin-sketch.jpg --brief "a small electric grand tourer for coastal road trips, two doors, low and wide"
SKETCH     pictures/sketch.jpg (1400x1000)
NEW        Aurora: a concept car, from a sketch

$ garage.py describe "a low, wide two-door electric grand tourer with a long bonnet, a glass roof, thin full-width light bars front and back, and big smooth wheels" --colour "sunset copper with a satin finish"

$ garage.py prompts concept
PICTURE    concept: the concept car, attach: pictures/sketch.jpg
```

The prompt it wrote, with the sketch attached:

> A professional automotive design render of a brand-new concept car, wide 16:9 frame. Turn the
> sketch in reference image 1 into the finished car: keep its exact shape, proportions, stance and
> lines, and every feature drawn in it (the lights, the grille, the windows, the wheels, any wings or
> vents), made real. What it's for: a small electric grand tourer for coastal road trips, two doors,
> low and wide. The car: a low, wide two-door electric grand tourer with a long bonnet, a glass roof,
> thin full-width light bars front and back, and big smooth wheels. Paint: sunset copper with a satin
> finish. The view: a front three-quarter view: the front of the car toward the left of the picture,
> angled toward you, from headlight height, the whole car in frame with space around it. A clean
> design-studio setting: a smooth pale grey floor, a seamless grey backdrop, big soft lights and
> gentle reflections in the paint. Photorealistic, like a car maker's official concept-car reveal
> photo. No text, no watermarks, and no badges or logos of real car makers.

```
$ garage.py add concept render.png
ADDED      the concept car: pictures/concept.jpg (1600x900)
NEXT       prompts interior, prompts angles, or the name and logo
```

## 2. `/interior` and 3. `/every-angle`

```
$ garage.py describe --inside "warm tan leather, wood and brushed metal, a wide curved screen across the dashboard"
$ garage.py prompts interior          # three prompts: the dashboard, the seats, a detail
$ garage.py add dashboard dashboard.png
$ garage.py add seats seats.png
$ garage.py prompts angles            # six prompts, each with the concept attached
$ garage.py add front front.png       # and front-3q, side, rear-3q, rear, top
NEXT       the other views (front-3q, side, rear-3q, rear, top), then board
```

## 4. `/name-and-logo`

```
$ garage.py name "Aurora" --tagline "Chase the light"
$ garage.py logo
LOGOS      logo/logo-options.png  (six designs for AURORA: look at it)
```

![The six logo designs](aurora-logos.jpg)

```
$ garage.py logo --pick 4 --colour "#C8643A"
LOGO       wings for AURORA: 1200x487
FILES      logo/logo.svg, logo.png, logo-white.png, logo-chrome.png

$ garage.py board
BOARD      board.png  (look at it)
SPIN       spin.html  (drag to turn it round)
```

![The design board](aurora-board.jpg)

## 5. `/commercial`

```
$ garage.py commercial
COMMERCIAL Aurora: Coast at sunset, 0:30, 16:9
0:00 #1    4.0 s  shot, front-3q: A sweeping aerial shot from high above: the Aurora drives along a winding coastal road high above the ocean, the sun setting low over the sea in warm golden light.
           VO: "Some roads take you somewhere."
0:04 #2    2.5 s  shot, front: Close-up of the Aurora's headlights as they switch on and glow.
0:06 #3    3.5 s  shot, side: A low tracking shot alongside the Aurora at speed on a winding coastal road high above the ocean, the ocean glittering far below behind it.
           VO: "This one takes you away."
0:10 #4    2.0 s  shot, side: Close-up of the Aurora's front wheel turning fast, the road blurring past.
0:12 #5    3.0 s  shot, interior: Inside the Aurora: hands on the steering wheel, the ocean glittering far below through the windscreen.
           VO: "Built for the long way home."
0:15 #6    2.5 s  shot, rear-3q: The Aurora sweeps past the camera, the low golden sun flaring across its paint.
0:18 #7    4.0 s  shot, front-3q: The Aurora slows to a stop at a clifftop lookout above the sea, the sun sinking into the sea behind it.
           VO: "The all-new Aurora. Chase the light."
0:22 #8    3.5 s  title card: THE ALL-NEW
0:25 #9    4.5 s  end card: COMING 2027

$ garage.py shots
TO MAKE    7 stills, 7 clips (30 s of video at 720p, 16:9), 4 voice lines, 31 s of music
```

Shot 1's clip prompt, for Seedance 2.5 with its still as the first frame and three pictures of the
car attached:

> A sweeping aerial shot from high above: the Aurora drives along a winding coastal road high above
> the ocean, the sun setting low over the sea in warm golden light. Camera: a drone shot, slowly
> following the car. Start from the first frame exactly. The car stays exactly as in the reference
> images from every side: the same shape, lights, wheels and paint. Look: warm golden-hour colour
> grade, long soft shadows, gentle lens flares, shot on a cinema camera with anamorphic lenses, like
> a premium car commercial. Smooth, cinematic motion with real-world physics: the wheels turn as it
> moves. Sound: the soft hum of the electric motor, the tyres on the road, the wind and the sea. No
> music, no voices. No on-screen text.

```
$ garage.py voice --say
VOICE      4 lines in Daniel's voice. It's a free draft: a Higgsfield voice or your own recording sounds far more like a real advert.

$ garage.py cut
SOUND      4 voiceover lines; loudness -14.1 LUFS (streaming apps play at -14)
STILLS     shot 1, 2, 3, 4, 5, 6, 7 are stills, moving slowly. Make the clips (shots.json) and cut again for a commercial where the car really drives.
COMMERCIAL commercial.mp4  (0:30, 1920x1080)
FRAMES     commercial-frames.jpg
```

A frame from every scene of the cut: the seven shots (stills moving slowly here, because no clips
were made for the sample), the chrome logo on the title, and the end card.

![A frame from every scene](aurora-commercial-frames.jpg)

With real pictures and clips, the same run costs about 8 credits for the design pictures and about
225 credits for the filmed commercial at 720p (about 105 as a 480p draft). A commercial made from
the stills alone, moving like this, is about 5.
