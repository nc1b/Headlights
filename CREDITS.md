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

## Scans: Poly Haven and ambientCG

Stones, stumps, streets, walls, furniture, leaves: measured and photographed out in the world, public domain (CC0). Every page at [Poly Haven](https://polyhaven.com) names the people who made the scan, and [ambientCG](https://ambientcg.com) is the work of Lennart Demes. Thank you!

**Poly Haven**

* Through RallyBench: leaves_forest_ground, forrest_ground_01, forest_leaves_02, brown_mud_rocks_01, rocky_gravel, pine_bark, knotted_pine_bark, bark_brown_02, mossy_rock
* Ground (`tools/convert/ground.py`): [snow_02](https://polyhaven.com/a/snow_02), [red_sand](https://polyhaven.com/a/red_sand), [cracked_red_ground](https://polyhaven.com/a/cracked_red_ground), [burned_ground_01](https://polyhaven.com/a/burned_ground_01), [rock_face_03](https://polyhaven.com/a/rock_face_03), [concrete_pavement_02](https://polyhaven.com/a/concrete_pavement_02), [farm_soil](https://polyhaven.com/a/farm_soil), [withered_grass](https://polyhaven.com/a/withered_grass), [red_laterite_soil_stones](https://polyhaven.com/a/red_laterite_soil_stones), [sand_02](https://polyhaven.com/a/sand_02), [coast_sand_02](https://polyhaven.com/a/coast_sand_02), [asphalt_02](https://polyhaven.com/a/asphalt_02), [concrete_wall_008](https://polyhaven.com/a/concrete_wall_008), [concrete_wall_009](https://polyhaven.com/a/concrete_wall_009), [dirty_concrete](https://polyhaven.com/a/dirty_concrete), [gravel_concrete_03](https://polyhaven.com/a/gravel_concrete_03), [brushed_concrete_03](https://polyhaven.com/a/brushed_concrete_03)
* Boulders, granite, stumps, logs and quiver trees, thinned out (`tools/coast/scans.py`): [rock_moss_set_01](https://polyhaven.com/a/rock_moss_set_01), [rock_moss_set_02](https://polyhaven.com/a/rock_moss_set_02), [namaqualand_boulder_02](https://polyhaven.com/a/namaqualand_boulder_02), [namaqualand_boulder_03](https://polyhaven.com/a/namaqualand_boulder_03), [namaqualand_boulder_04](https://polyhaven.com/a/namaqualand_boulder_04), [namaqualand_boulder_06](https://polyhaven.com/a/namaqualand_boulder_06), [tree_stump_01](https://polyhaven.com/a/tree_stump_01), [tree_stump_02](https://polyhaven.com/a/tree_stump_02), [dead_tree_trunk_02](https://polyhaven.com/a/dead_tree_trunk_02), [quiver_tree_01](https://polyhaven.com/a/quiver_tree_01), [quiver_tree_02](https://polyhaven.com/a/quiver_tree_02)
* What stands in the streets (`tools/coast/props.py`): [fire_hydrant](https://polyhaven.com/a/fire_hydrant), [metal_trash_can](https://polyhaven.com/a/metal_trash_can), [outdoor_table_chair_set_01](https://polyhaven.com/a/outdoor_table_chair_set_01), [plastic_monobloc_chair_01](https://polyhaven.com/a/plastic_monobloc_chair_01), [painted_wooden_bench](https://polyhaven.com/a/painted_wooden_bench), [utility_box_02](https://polyhaven.com/a/utility_box_02), [standing_chalkboard_01](https://polyhaven.com/a/standing_chalkboard_01), [weathered_planks](https://polyhaven.com/a/weathered_planks), [brown_planks_05](https://polyhaven.com/a/brown_planks_05), [rough_linen](https://polyhaven.com/a/rough_linen), [corrugated_iron_02](https://polyhaven.com/a/corrugated_iron_02); the bark of the palms (`leaves.py`): [palm_bark](https://polyhaven.com/a/palm_bark), [palm_tree_bark](https://polyhaven.com/a/palm_tree_bark)
* The houses (`tools/facades/make.py`): [blue_plaster_weathered](https://polyhaven.com/a/blue_plaster_weathered), [red_plaster_weathered](https://polyhaven.com/a/red_plaster_weathered), [yellow_plaster](https://polyhaven.com/a/yellow_plaster), [white_stucco_02](https://polyhaven.com/a/white_stucco_02), [whitewashed_brick](https://polyhaven.com/a/whitewashed_brick), [red_brick_03](https://polyhaven.com/a/red_brick_03), [rectangular_facade_tiles](https://polyhaven.com/a/rectangular_facade_tiles), [granite_tile](https://polyhaven.com/a/granite_tile), [terrazzo_tiles](https://polyhaven.com/a/terrazzo_tiles), [interior_tiles](https://polyhaven.com/a/interior_tiles), [floor_tiles_06](https://polyhaven.com/a/floor_tiles_06), [square_concrete_pavers](https://polyhaven.com/a/square_concrete_pavers), [concrete_pavement](https://polyhaven.com/a/concrete_pavement), [rollershutter_door](https://polyhaven.com/a/rollershutter_door), [rollershutter_window_01](https://polyhaven.com/a/rollershutter_window_01), [exterior_aircon_unit](https://polyhaven.com/a/exterior_aircon_unit), [industrial_wall_lamp](https://polyhaven.com/a/industrial_wall_lamp), [security_camera_01](https://polyhaven.com/a/security_camera_01), [potted_plant_01](https://polyhaven.com/a/potted_plant_01), [potted_plant_02](https://polyhaven.com/a/potted_plant_02), [potted_plant_04](https://polyhaven.com/a/potted_plant_04), [cardboard_box_01](https://polyhaven.com/a/cardboard_box_01), [plastic_crate_01](https://polyhaven.com/a/plastic_crate_01), [trashbag](https://polyhaven.com/a/trashbag), [covered_car](https://polyhaven.com/a/covered_car)
* The rooms behind their windows (`tools/facades/rooms.py`): [ArmChair_01](https://polyhaven.com/a/ArmChair_01), [GreenChair_01](https://polyhaven.com/a/GreenChair_01), [mid_century_lounge_chair](https://polyhaven.com/a/mid_century_lounge_chair), [Sofa_01](https://polyhaven.com/a/Sofa_01), [sofa_02](https://polyhaven.com/a/sofa_02), [sofa_03](https://polyhaven.com/a/sofa_03), [GothicBed_01](https://polyhaven.com/a/GothicBed_01), [ClassicNightstand_01](https://polyhaven.com/a/ClassicNightstand_01), [CoffeeTable_01](https://polyhaven.com/a/CoffeeTable_01), [modern_coffee_table_01](https://polyhaven.com/a/modern_coffee_table_01), [round_wooden_table_01](https://polyhaven.com/a/round_wooden_table_01), [dining_chair_02](https://polyhaven.com/a/dining_chair_02), [bar_chair_round_01](https://polyhaven.com/a/bar_chair_round_01), [metal_office_desk](https://polyhaven.com/a/metal_office_desk), [drawer_cabinet](https://polyhaven.com/a/drawer_cabinet), [painted_wooden_cabinet](https://polyhaven.com/a/painted_wooden_cabinet), [wooden_bookshelf_worn](https://polyhaven.com/a/wooden_bookshelf_worn), [steel_frame_shelves_03](https://polyhaven.com/a/steel_frame_shelves_03), [Television_01](https://polyhaven.com/a/Television_01), [CashRegister_01](https://polyhaven.com/a/CashRegister_01), [wicker_basket_01](https://polyhaven.com/a/wicker_basket_01), [wine_bottles_01](https://polyhaven.com/a/wine_bottles_01)
* The pistol: [service_pistol](https://polyhaven.com/a/service_pistol), thinned out
* The skies (`tools/sky/bake.py`): [the_sky_is_on_fire](https://polyhaven.com/a/the_sky_is_on_fire), from which the houses and lamps at its edge were taken out, [kloofendal_48d_partly_cloudy_puresky](https://polyhaven.com/a/kloofendal_48d_partly_cloudy_puresky), [overcast_soil_puresky](https://polyhaven.com/a/overcast_soil_puresky), [mud_road_puresky](https://polyhaven.com/a/mud_road_puresky)

**ambientCG**

* Leaves and blossoms (`tools/coast/leaves.py`): [Foliage001](https://ambientcg.com/view?id=Foliage001), [Foliage008](https://ambientcg.com/view?id=Foliage008), [LeafSet002](https://ambientcg.com/view?id=LeafSet002), [LeafSet022](https://ambientcg.com/view?id=LeafSet022), [LeafSet024](https://ambientcg.com/view?id=LeafSet024), [FlowerSet001](https://ambientcg.com/view?id=FlowerSet001)
* The street of the city (`tools/coast/street.py`): [Road010B](https://ambientcg.com/view?id=Road010B), [Road010C](https://ambientcg.com/view?id=Road010C), [Road012C](https://ambientcg.com/view?id=Road012C), [Road013C](https://ambientcg.com/view?id=Road013C), [Road015B](https://ambientcg.com/view?id=Road015B), [ManholeCover005](https://ambientcg.com/view?id=ManholeCover005), [ManholeCover008](https://ambientcg.com/view?id=ManholeCover008), [ManholeCover009](https://ambientcg.com/view?id=ManholeCover009), [ManholeCover011](https://ambientcg.com/view?id=ManholeCover011)
* Plaster and paint on the walls: [Plaster005](https://ambientcg.com/view?id=Plaster005), [Plaster006](https://ambientcg.com/view?id=Plaster006), [PaintedPlaster015](https://ambientcg.com/view?id=PaintedPlaster015), [PaintedPlaster017](https://ambientcg.com/view?id=PaintedPlaster017), [GraffitiSet001](https://ambientcg.com/view?id=GraffitiSet001)

## People: MakeHuman

Bodies, faces, hair and clothes were made from the free models of the [MakeHuman community](http://www.makehumancommunity.org), public domain (CC0). They were thinned out, dressed and given simpler bones by `tools/people/make.py`; folds, seams and fabric of the clothes were turned into one picture that takes any colours by `tools/people/cloth.py`.

The hands that hold the pistol are theirs as well (`tools/gun/make.py`). And so were the Stag, the Pack, the Hollow Man and what is left of a person on Long Legs, before their bones were stretched (`tools/monsters/flesh.py`): that is not how anybody from MakeHuman looks.

## Made for this game

Twelve of the thirteen cars, all rims but one, skulls, antlers, eight legs, hats, signs, dead trees, corn and mushrooms are made by the scripts in `tools/`. So is the coast city, out of the scans above: its walls, once as shapes and then as pictures with their depth (`tools/facades/`), palms, bushes and hedges leaf by leaf, umbrellas, the lifeguards' towers, its street (`tools/coast/`). Its people are the game's own figures; from far away one sees photographs of them (`tools/coast/people.mjs`). The clouds of smoke, dust and spray were computed as clouds (`tools/smoke/puffs.py`). All brands, names and number plates are invented; if one of them exists, that is chance. Engines, tyres, wind, weather and the music are computed while you play.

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
