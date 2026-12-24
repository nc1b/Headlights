# Headlights

Night drives with friends, by a six-digit code. Something is out there. **One HTML file, no installation, works offline.**

![In the cockpit of the VARG R4: the driver changes gear, outside a wet road through an autumn forest](docs/cockpit.jpg)

A remake of [RallyBench](https://github.com/matthewthedude/rallybench), rebuilt so that it runs on weak school computers and is played together. Its car, its cockpit, its driver, its forest and its road are the real ones from RallyBench, made small enough for that. Everything else is new: rooms, monsters, a million worlds, twelve more cars.

## Play

1. Open [`headlights.html`](headlights.html) here on GitHub and press the download arrow (*Download raw file*, top right).
2. Double-click the file. It needs an up-to-date browser, but no graphics card. It is tested in Chrome's engine (Chrome, Edge, Chromebooks) and in Firefox; Safari should work too.
3. That's all. The file is the whole game (20 MB) and starts without internet.

Give the same file to your friends. Everybody needs the same version.

## Together

One of you chooses **Play with friends → Make a room** and gets six digits. The others type them. Up to ten people.

Computers need the internet for a moment to find each other. Then they talk directly, nothing goes through a server of ours, because there is none.

**If a school's Wi-Fi blocks that**, the game can't and won't sneak past it. But there are four honest ways left:

* **Invitation as text.** *Room → Invite* gives you a text to send by chat or mail, and your friend sends one back. That needs no lookup service, only that the network lets two computers talk to each other.
* **A phone's hotspot** for the two of you.
* **Driver + map without any connection.** Every six-digit code is a world, and every copy of the game builds the same one. One drives. The other types the world's code under *Read a map by code* and has the map: roads, fuel, closed roads, and the numbers that stand on the signs. You only have to talk.
* Everything else works alone: races against the computer, hunts, even driver + map with the computer in the other seat.

*Settings → This computer → Test this network* tells you what works where you are.

## What there is to do

| | |
| --- | --- |
| **Monster hunt** | Find the fuel cans, then get to the gate. The Stag, Long Legs, the Hollow Man, the Pack, or the Wrecker, a truck with nobody at the wheel. They see your lights and hear your engine. High beam in the face stops them, for a moment. One of you can be the monster. |
| **Driver + map** | Two people, one car. The driver sees no map. The other one sees everything and can't touch the wheel. |
| **Race** | Against each other and up to five computer drivers. |
| **Free drive** | Just the road. |

![Last light in the forest, and something runs beside the car](docs/hunt.jpg)

## Driving

Choose how much you do yourself, before a round or with **G** while driving:

| | |
| --- | --- |
| Self-driving | The car drives, you watch |
| Automatic | You steer, it shifts |
| Paddles | **E** up, **Q** down |
| Gear stick | Pull the stick with the mouse, or keys **1**–**6**. The clutch works by itself |
| Full manual | Stick and clutch (**Shift**). Wrong gear or too little gas, and the engine dies: clutch down, **I** |

Arrow keys or **WASD** drive, **Space** is the handbrake, **L** lights, **K** high beam, **C** camera (seven places, among them the driver's seat and the passenger's), **B** look back, **R** back on the road, **H** horn, **M** larger map, **T** quick words, **O** sound off. All keys can be changed. Gamepads and steering wheels work too.

## Change everything

* **13 cars**: paint, finish, patterns, numbers, rims, lamps, horns, a duck for the roof, and tuning. The VARG R4 of RallyBench too: other colours, other stripes, your number on the door.
* **You**: body, face, hair, hats, clothes, height. Among them the helmet and the race suit of RallyBench's driver, in your colours.
* **The world**: the leader of a room turns land, weather, roads, monsters, gravity, grip, fog and the text on the signs, for everybody.
* **Say it in words**: type *snowy storm, giant spiders, low gravity*. Any other word is a world of its own: type your name.

![Thirteen cars on a sunny forest road](docs/cars.jpg)

![Four people beside a rally car: a driver with helmet, someone in a field jacket, someone in dungarees with a cowboy hat, a skeleton with a pumpkin for a head](docs/people.jpg)

![The start page: a driver beside a white rally car, evening sun in the forest](docs/start.jpg)

## Weak computers, and browsers without 3D

It measures what your computer can do and picks one of four levels of detail. If it stutters, it draws fewer pixels.

Many schools switch 3D (WebGL) off in their browsers, and a browser without a graphics card has none either. Then the game draws with the processor alone. For that it has a drawing engine of its own (`native/`), which works in several threads and shows the same worlds, cars and monsters. It also takes over when a graphics card is hopelessly slow or its driver fails. Left WebGL, right the processor alone:

![Two moments, each drawn twice: a car on a forest road in the evening sun and in the rain](docs/both.jpg)

Measured without any graphics card, in a window of 1366 × 768: with four processor cores at 2.8 GHz 47 to 55 pictures a second, also in a daytime race with six cars; with only two of these cores 37 to 48. To get there, it draws the world with fewer points than the window has (540 to 800 across with four cores, 360 to 520 with two) and enlarges it. The cockpit, the map and all writing stay sharp. The pictures on this page have every point, so on such a computer the world looks coarser than here.

*Settings → This computer* says what draws on yours, *Settings → Picture* lets you choose. A browser that allows neither WebGL nor WebAssembly can't show the drive; reading the map for a friend works there too.

## Build

```bash
python3 build.py
```

joins everything in `src/` and `assets/` into `headlights.html`. It needs nothing but Python 3. Only after a change in `native/`, run `native/build.sh` first (clang and wasm-ld). How the car, the cockpit, the plants and the road get from RallyBench into `assets/`: [tools/rally](tools/rally/README.md).

```bash
node test/all.mjs
```

builds and tests: worlds, cars, rules, sound, simulated beginners at the wheel, and whole rounds in a browser with 3D switched off, with it, without threads, and with engines that break down (Node 22, [Playwright](https://playwright.dev) with Chromium). About three minutes.

| | |
| --- | --- |
| `src/world` | codes, roads, ground, plants, signs, houses |
| `src/car` | tyres, engine, gears, the computer driver |
| `src/game` | rules, rounds, monsters, way-finding, camera |
| `src/gl` | drawing (WebGL 2, no library) |
| `src/soft`, `native` | drawing without WebGL: our own engine, written in C, built to WebAssembly |
| `src/cockpit` | the cabin and the driver in the seat views, painted by a thread of their own |
| `src/net` | rooms (WebRTC, no library) |
| `src/audio` | every sound, computed |
| `src/ui` | menus, display, map |
| `tools` | makes the cars, monsters and people (Blender), and makes RallyBench's car, cockpit, plants and road small enough |

`index.html` and `sw.js` are for a copy on a web server, for example GitHub Pages: after the first visit it starts without internet too.

The page has a strict content policy: only its own code runs, and the only address it may talk to is the service that looks up room codes. Names and signs that people type are cleaned and only ever shown as text. There is no chat, only quick words.

## Thanks

RallyBench by [@matthewabides](https://x.com/matthewabides) (code MIT, models and textures CC BY 4.0): without it this would look like nothing. [Poly Haven](https://polyhaven.com) and [MakeHuman](http://www.makehumancommunity.org) (CC0), Overpass (OFL). What comes from where: [CREDITS.md](CREDITS.md).
