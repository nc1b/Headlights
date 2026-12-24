# From RallyBench to Headlights

The scripts that make everything Headlights takes over from the published game data of [RallyBench](https://github.com/matthewthedude/rallybench) (code MIT, models and pictures CC BY 4.0, @matthewabides).

```bash
RALLY=../rallybench tools/rally/make.sh /tmp/rally
```

takes a few minutes and about 2.5 GB in the folder it is given; the results lie in its `assets/` afterwards. `road`, `varg`, `flora`, `cockpit` or `helmet` behind the folder makes only that part.

| | |
| --- | --- |
| `cockpit/` | `cockpit.c` draws the still cabin offline from both seats with RallyBench's own formulas, not as one picture but as shares of light: from ahead, left, right, behind, the lamp inside, everything that shines by itself. `moving.mjs` reduces the driver, the wheel, the lever and the handbrake, `unwrap.py` lays them out anew, `rebake.c` paints what the full models look like on to the new picture |
| `flora/` | `shoot.c` takes pictures of plants from the side: whole trees (from RallyBench's own pictures of them), and clumps of undergrowth with as many blueberries, ferns and blades of grass as grow in its scene. Each point knows its colour, how much light from above it sends to the eye, and how much of the light of lamps |
| `road/` | `bake.py` works out RallyBench's road material for 64 m of the Trollvei. The fourth channel is water: how damp, and where it stands |
| `sounds/` | `clips.py` takes 61 of the recorded crash sounds out of RallyBench's `crash.pack` and packs them so small (4 bits a sample) that no browser has to know a format; `adpcm.py` does the same for the voices of the monsters. Not part of `make.sh`: `python3 tools/rally/sounds/clips.py <crash.pack> assets/clips.bin` |
| `helmet/` | `bake.c` lays the surface of the driver's helmet out as a disc, crown in the middle, so that there is no seam. `helmet.mjs` reduces it from 40,000 triangles to 2,500. `pack.py` turns the colours into shares of two colours that players choose |
| `varg/` | `see.c` finds what can be seen of the car at all, `reduce.mjs` reduces that, `unwrap.py` and `fit.c` lay it out, `bake.c` paints colour, light, gloss and clear coat from the full model |
