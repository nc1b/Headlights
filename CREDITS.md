# Credits

**Headlights** is a remake of [RallyBench](https://github.com/matthewthedude/rallybench) ("Trollvei 84") by [@matthewabides](https://x.com/matthewabides). The idea, the road of world kind 0, the physics that the driving started from, the forest, the road surface, the light, the VARG R4, its cockpit and its driver are theirs. Thank you!

## What comes from RallyBench, and what was changed

* **Code, MIT licence.** Tyres, suspension, engine and the computer driver began as RallyBench's TypeScript. They were rewritten in JavaScript and extended: clutch and gear stick, stalling, front- and rear-wheel drive, water, snow, sand, bumps, cars that push each other. How the driver in the cockpit moves, the colours of the film, the light on leaves and the material of the road follow its shaders and scripts. The cracks in the windscreen are its own generator (`src/cockpit/web.js`, `pane.js`), and when which glass breaks follows its model of damage. The simulated beginners that judge how the cars handle (`test/people.mjs`) are RallyBench's too. The notice is below and in `licenses/rallybench-MIT.txt`.
* **Models and pictures, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).** "Trollvei 84 by @matthewabides", https://github.com/matthewthedude/rallybench. All of it was changed, by the scripts in `tools/rally/` and `tools/convert/`:
  * *The VARG R4*: body, wheels, lamps, inside. Reduced from 180,000 triangles to 13,000, laid out anew, its surface painted on to two pictures. Other colours and patterns can be put on it.
  * *The cockpit*: drawn once from two seats in full detail, as pictures of colour and of light, which the game mixes. The driver, the wheel, the gear lever and the handbrake were reduced and painted anew.
  * *The race helmet* that people wear is the driver's: reduced, its colours can be changed. The race suit was painted anew after the driver's: stripes, badges and names are RallyBench's.
  * *The forest*: trees and undergrowth photographed from the side, in the numbers in which they grow there. Trunks, stones and dead wood as models, thinned out.
  * *The road*: 64 metres of the Trollvei with its cracks, repairs, sand, needles and puddles as one picture; the line of the road.
  * *Six kinds of forest floor*, made smaller; the table of colours of the film.
* **Sounds of crashes**, 61 pieces out of 64 recordings on Freesound, all CC0, chosen and cut by RallyBench ([its list](https://github.com/matthewthedude/rallybench/blob/main/docs/sounds.md)). Packed by `tools/rally/sounds/clips.py`.

## Scans: Poly Haven

From [Poly Haven](https://polyhaven.com), public domain (CC0). Every page there names the people who made the scan. Thank you!

* Through RallyBench: leaves_forest_ground, forrest_ground_01, forest_leaves_02, brown_mud_rocks_01, rocky_gravel, pine_bark, knotted_pine_bark, bark_brown_02, mossy_rock
* New here: snow_02, red_sand, cracked_red_ground, burned_ground_01, rock_face_03, concrete_pavement_02, farm_soil, withered_grass, red_laterite_soil_stones; and the pistol: [Service Pistol](https://polyhaven.com/a/service_pistol), thinned out
* The skies: [the_sky_is_on_fire](https://polyhaven.com/a/the_sky_is_on_fire), from which the houses and lamps at its edge were taken out, [kloofendal_48d_partly_cloudy_puresky](https://polyhaven.com/a/kloofendal_48d_partly_cloudy_puresky), [overcast_soil_puresky](https://polyhaven.com/a/overcast_soil_puresky), [mud_road_puresky](https://polyhaven.com/a/mud_road_puresky) (`tools/sky/bake.py`)
* The surfaces of the coast city: white_stucco, painted_plaster_wall, brick_wall_04, concrete_wall_006, patio_tiles, square_concrete_pavers, clean_asphalt

## People: MakeHuman

Bodies, faces, hair and clothes were made from the free models of the [MakeHuman community](http://www.makehumancommunity.org), public domain (CC0). They were thinned out, dressed and given simpler bones by `tools/people/make.py`; folds, seams and fabric of the clothes were turned into one picture that takes any colours by `tools/people/cloth.py`.

The hands that hold the pistol are theirs as well (`tools/gun/make.py`). And so were the Stag, the Pack, the Hollow Man and what is left of a person on Long Legs, before their bones were stretched (`tools/monsters/flesh.py`): that is not how anybody from MakeHuman looks.

## Made for this game

Twelve of the thirteen cars, all rims but one, skulls, antlers, eight legs, hats, houses, signs, cactus, corn and mushrooms are made by the scripts in `tools/`. So is the coast city: its walls with their windows and the rooms behind them (`tools/facades/`), palms, hedges, its street, and its people, who are photographs of the game's own figures (`tools/coast/`). All brands, names and number plates are invented; if one of them exists, that is chance. Engines, tyres, wind, weather and the music are computed while you play.

## Voices and shots: OpenGameArt

The monsters' voices and the pistol are mixed from recordings on [OpenGameArt](https://opengameart.org), all public domain (CC0), by `tools/monsters/voices.py`. Thank you!

* [80 CC0 creature SFX](https://opengameart.org/content/80-cc0-creature-sfx) by rubberduck
* [Horror Scream](https://opengameart.org/content/horror-scream1) by Vinrax, [High pitch scream sounds](https://opengameart.org/content/high-pitch-scream-sounds2) by pauliuw, [Female Scream 1](https://opengameart.org/content/female-scream-1) by Nocturnal_Vanguard, [Peacock scream](https://opengameart.org/content/peacock-scream) by popthebubbles4
* [Insect or Alien Scream](https://opengameart.org/content/insect-or-alien-scream) ([short](https://opengameart.org/content/insect-or-alien-scream-short)), [Ghost Breath](https://opengameart.org/content/ghost-breath) and [Ghost Monster Voice](https://opengameart.org/content/ghost-monster-voice-moaning-growling) by qubodup
* [Gunshot sounds](https://opengameart.org/content/gunshot-sounds) by Tabasco (a CZ-52) and [Handgun reload](https://opengameart.org/content/handgun-reload-sound-effect) by zer0_sol

## Letters

[Overpass](https://github.com/RedHatOfficial/Overpass) by The Overpass Project Authors, SIL Open Font License 1.1: `licenses/overpass-OFL.txt`. It is drawn after the letters on American road signs.

## Rooms

Computers find each other through the free public service of [PeerJS](https://peerjs.com), or by an invitation that you hand over yourself. The game itself then goes straight from one computer to the other.

## Only to build

[Blender](https://www.blender.org) (GPL), [meshoptimizer](https://github.com/zeux/meshoptimizer) and [xatlas](https://github.com/jpcy/xatlas) (MIT), [Python](https://www.python.org), [NumPy](https://numpy.org), [Pillow](https://python-pillow.org), [Playwright](https://playwright.dev). None of them is inside the game.

## Notice of the MIT licence of RallyBench

Copyright (c) 2026 @matthewabides (https://x.com/matthewabides)

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the "Software"), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
