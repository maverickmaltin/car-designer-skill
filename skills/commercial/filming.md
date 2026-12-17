# Making the pictures and filming the commercial

The tool writes two lists in the car's folder, each with the exact prompt, settings, what to attach
and the file name for everything:

- `pictures.json` (from `garage.py prompts`): the design pictures. The concept car, the inside, and
  the six angles.
- `shots.json` (from `garage.py shots`): the commercial. A still of every shot, a video clip of
  every shot, the voiceover lines and the music.

This is how to turn them into the real thing, with Higgsfield or without it, and how to check them.

## Whose car, and what's in it

- **A real car is a fan-made ad.** If it's a car from a real maker (their own car, their dad's, their
  dream car), the commercial says so: "A fan-made commercial, not an official ad. Made with AI." stays
  on the end card. Don't copy the maker's real adverts, slogans, music or logo animations, and leave
  the maker's name off the cards unless they ask for it (it's still their car's name in the
  voiceover). Never post it as the maker's own ad.
- **A concept car has no real badges.** The prompts ask for no logos of real car makers. If a picture
  comes back with a real maker's badge on it, make it again.
- **Number plates stay blank.** A real car's plate is left blank in the pictures and the clips. It
  keeps their plate number off the internet.
- **People are in the background only.** Hands on the wheel, a driver seen from behind. Nobody's
  face is the subject, and never a real, recognisable person.
- **It drives safely.** Fast and sweeping, on an empty road. No crashes, no street racing past
  people, no phone in hand, nothing an ad regulator would pull.

## Photos that work (a real car)

The whole car in frame, in daylight, nothing in front of it, from about headlight height. The best
first photo is from the front corner (the front three-quarter). A side-on photo and one from the back
corner make it more exact: up to 3, with `--photo` on `new` or `garage.py add photo FILE`. A photo of
the dashboard (`add interior FILE`) makes the inside shot their real interior instead of a made-up one.

## With Higgsfield

Use this when the Higgsfield connector is connected (its tools include `generate_image`,
`generate_video`, `media_upload` and `estimate_video_cost`). The design pictures are cheap. For the
commercial, make the stills first: they're cheap, and they're where you catch a car that's wrong.
Then make the clips, which start from the stills.

1. **Check the models.** Run `models_explore` with action `get` for `auto` (type image) and
   `seedance_2_5` (type video), to confirm the modes, durations, resolutions and reference roles below.
   Seedance 2.5 is the video model: it starts from a picture, keeps the car from the references, and
   makes the sound in the same clip.
2. **Price it, then ask.** Run the estimates for what you're about to make:
   - `estimate_image_cost` for the pictures or the stills (model `auto`, the count);
   - `estimate_video_cost` for each clip with its own `params` (Seedance 2.5, `omni_reference`, its
     duration, resolution and aspect ratio). Clips of the same length cost the same, so price one and
     multiply;
   - `estimate_audio_cost` for the voice lines and the music.

   Add it up and ask once: **"Make all 7 shots with Higgsfield? It costs about X credits."** Say what a
   cheaper draft costs too: `"resolution": "480p"` in `commercial.json` is less than half the price,
   then make the keepers again at 720p. Nothing is uploaded or spent until they say yes. If Higgsfield
   asks which balance to pay from, ask them that too.
3. **Upload the pictures it needs, once.** For each file in an item's `refs`, run `media_upload` with
   the filename, then `curl -X PUT -T pictures/concept.jpg "<upload_url>"` with the content type it
   gives, then `media_confirm`. Write the ids into `pictures/higgsfield.json`
   (`{"concept.jpg": "<id>"}`) so a later chat doesn't upload them again. A picture that changes
   (a new concept) needs uploading again.
4. **The design pictures** (`pictures.json`). For each item, call `generate_image` with its `params`
   exactly (the prompt, `model` `auto`, `use_case` `product`, the aspect ratio) and `medias`: the
   files in its `refs`, in that order, each with the role `image_references`. The prompt names them by
   number ("the car in reference image 1"), so the order matters. Several at once:
   `generate_image_batch`, then `jobs_wait`. Save each one straight into the car's `pictures/` folder,
   named for its role: `curl -fsSL "<image url>" -o pictures/front-3q.png`. (A picture they give you
   from anywhere else goes in with `garage.py add front-3q FILE`.)
5. **The stills** (`stills` in `shots.json`). The same way: `generate_image` with the item's `params`
   and its `refs` as `image_references`, saved as its `save_as` (`stills/shot-03.png`). Keep each
   still's job id: its clip starts from it.
6. **Check every picture before anything else is made from it.** Look at each one:
   - it's the same car: the same shape, lights, wheels and paint as the concept or the photos (this is
     the one that matters most);
   - it's the view the prompt asked for, facing the right way (the spin viewer needs that; a view
     that's only mirrored can go in with `add ROLE FILE --flip`);
   - no text, captions, watermarks, real makers' badges or readable number plates; no melted wheels
     or extra mirrors;
   - for a still, it reads as the moment in the shot.

   Show them the pictures side by side and say which you'd redo. Ask before spending on a redo.
7. **The clips** (`clips` in `shots.json`). For each item, call `generate_video` with its `params`
   exactly (model `seedance_2_5`, `mode` `omni_reference`, duration, resolution, aspect ratio,
   `generate_audio` true, the prompt) and `medias`:
   - the still for that shot as `start_image` (its job id works as the value, or upload the file);
   - the pictures in its `refs` as `image_references`, in that order.

   Use `generate_video_batch` for several (up to 12 at a time), then `jobs_wait`, and download each as
   its `save_as`: `curl -fsSL "<video url>" -o scenes/shot-03.mp4`.
8. **Check the clips.** Run `garage.py check`. It reads every clip (length, shape, sound) and makes
   `contact.jpg`, a frame from every shot: look at it. Then watch the hero shots (the first and the
   last). Redo a clip when the car changes shape or colour, the wheels don't turn, it drives
   backwards, or there's text on screen. Ask before each redo.
9. **The voiceover** (`voice` in `shots.json`). Run `list_voices` and pick a warm, confident narrator
   like the one each line's `voice_wanted` asks for (play the preview if there is one). Never one of
   the account owner's own cloned voices. Put its `voice_id` in each line's params, then
   `generate_audio` (or `generate_audio_batch`) with model `seed_audio`, and download each as its
   `save_as`: `sound/vo-01.mp3`. If a line is too fast or too slow, change `speech_rate` (-50 to 100).
10. **The music** (`music`). `generate_audio` with model `elevenlabs_music_v2_5`, the brief as the
    prompt, its `duration` and `force_instrumental` true. Download it as `sound/music.mp3`. The brief
    has the timestamps: where it lifts for the reveal and the big hit on the name.

Then run `garage.py check` once more, and `garage.py cut`.

### What it costs (December 2026)

Always run the estimates, because prices change. As a guide, on Higgsfield in December 2026:

- a picture or a still: about 0.75 credits;
- Seedance 2.5 video: about 7 credits a second at 720p (a 4-second clip is 28), about 3 a second at
  480p;
- the music: about 9 credits a minute; a voice line: under 1 credit.

The design pictures (the concept, the inside and all six angles) come to about 8 credits. A
30-second commercial (7 stills, 30 seconds of clips, the voice and the music) comes to about 225
credits at 720p, or about 105 as a 480p draft.

## Without Higgsfield

Every step works with other apps, or for free. Hand them plain steps, one thing at a time, and save
everything into the car's folder with the file names in the lists. The tool doesn't care where a
picture or a clip came from.

**The pictures and the stills** (ChatGPT, Gemini or any image app that takes reference pictures):

1. Start a new chat.
2. Attach the pictures the item lists in `refs`, in order, and name each file and its folder in
   plain words ("1: concept.jpg in Documents/Car Designer/aurora/pictures").
3. Paste the item's `prompt` exactly, in a code block, and send.
4. Save the picture, then put it in place: `garage.py add front-3q ~/Downloads/picture.png` for a
   design picture, or save a still as its `save_as` (`stills/shot-03.png`). Next picture: a new chat.

**The clips** (any AI video app that starts from a picture, called image-to-video):

1. Upload the still as the first frame (some apps call it the start image).
2. Add the car pictures as references if the app takes them.
3. Paste the clip's `prompt`, set the length to at least its `duration` and the shape to the
   commercial's (16:9 or 9:16), and make it.
4. Save it as its `save_as` (`scenes/shot-03.mp4`).

**Or film it for real.** It's their car: any clip from a phone works. Save it as
`scenes/shot-03.mp4`, or point the shot at it with `"clip": "~/Desktop/drive.mov"` in
`commercial.json`. `"from": 2.5` starts it 2.5 seconds in. A shot filmed this way needs no still.
`check` says which part of each clip is used, and whether it gets cropped or runs short. Real and AI
shots cut together fine. Filming from a moving car is for a passenger, never the driver.

**No clips at all yet?** `garage.py cut` still makes a commercial from the stills, each one moving
slowly (a push in, a pan), with the cards, the voice and the music. Where a shot has no still either,
there's a card, and it's saved as `commercial-preview.mp4`. It's a free way to check the timing
before anything gets filmed.

**The voiceover:** record it yourself as a voice memo, one file a line: `sound/vo-01.m4a`. Or run
`garage.py voice --say` on a Mac for a free draft in the Mac's own voice (`sound/vo-01.wav`). It
sounds like a robot, but it's free and it's good for the timing.

**The music:** a track you have the rights to use (your own, a music library you pay for, or a free
library such as YouTube's). Set `"music": "~/Music/track.mp3"` in `commercial.json`;
`"music_from": 12` starts it 12 seconds in. Or use the brief with any AI music app and save it as
`sound/music.mp3`.

When everything's back, check it the same way as above. If they'd like it done right here next time,
point them to the Higgsfield part of the README.

## What to tell them

It's AI: a car can change a little from shot to shot (a wheel, a light), and that's normal. Redo the
one shot that's off instead of the whole commercial. For a real car, keep "fan-made" on it, and
don't post it as the maker's own ad.
