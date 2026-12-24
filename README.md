# Headlights

Night drives with friends, by a six-digit code. Something is out there. **One HTML file, no installation, works offline.**

![The start page: a red muscle car on a forest road at night](docs/start.jpg)

A remake of [RallyBench](https://github.com/matthewthedude/rallybench), rebuilt so that it runs on weak school computers and is played together.

## Play

1. Open [`headlights.html`](headlights.html) here on GitHub and press the download arrow (*Download raw file*, top right).
2. Double-click the file. It needs an up-to-date browser. It is tested in Chrome's engine (Chrome, Edge, Chromebooks); Firefox and Safari should work too.
3. That's all. The file is the whole game (16 MB) and starts without internet.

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

![Dusk in the forest, and something runs beside the car](docs/hunt.jpg)

## Driving

Choose how much you do yourself, before a round or with **G** while driving:

| | |
| --- | --- |
| Self-driving | The car drives, you watch |
| Automatic | You steer, it shifts |
| Paddles | **E** up, **Q** down |
| Gear stick | Pull the stick with the mouse, or keys **1**–**6**. The clutch works by itself |
| Full manual | Stick and clutch (**Shift**). Wrong gear or too little gas, and the engine dies: clutch down, **I** |

Arrow keys or **WASD** drive, **Space** is the handbrake, **L** lights, **K** high beam, **C** camera, **B** look back, **R** back on the road, **H** horn, **M** larger map, **T** quick words, **O** sound off. All keys can be changed. Gamepads and steering wheels work too.

## Change everything

* **13 cars**: paint, finish, patterns, numbers, rims, lamps, horns, a duck for the roof, and tuning.
* **You**: body, face, hair, hats, clothes, height.
* **The world**: the leader of a room turns land, weather, roads, monsters, gravity, grip, fog and the text on the signs, for everybody.
* **Say it in words**: type *snowy storm, giant spiders, low gravity*. Any other word is a world of its own: type your name.

![Thirteen cars](docs/cars.jpg)

## Weak computers

It measures what your computer can do and picks one of four levels of detail. On the lowest, a night drive is about 100 draw calls and 75,000 triangles. If it stutters it draws fewer pixels. Without any graphics card the processor draws a coarser picture: in a test with four processor cores about 30 pictures a second on a night drive, 13 in a daytime race with six cars.

## Build

```bash
python3 build.py
```

joins everything in `src/` and `assets/` into `headlights.html`. It needs nothing but Python 3.

```bash
node test/all.mjs
```

builds and tests: worlds, cars, rules, sound, simulated beginners at the wheel, and whole rounds in a browser (Node 22, [Playwright](https://playwright.dev) with Chromium). About a minute.

| | |
| --- | --- |
| `src/world` | codes, roads, ground, plants, signs, houses |
| `src/car` | tyres, engine, gears, the computer driver |
| `src/game` | rules, rounds, monsters, way-finding, camera |
| `src/gl` | drawing (WebGL 2, no library) |
| `src/net` | rooms (WebRTC, no library) |
| `src/audio` | every sound, computed |
| `src/ui` | menus, display, map |
| `tools` | makes the cars, monsters and people (Blender) and repacks RallyBench's forest |

`index.html` and `sw.js` are for a copy on a web server, for example GitHub Pages: after the first visit it starts without internet too.

The page has a strict content policy: only its own code runs, and the only address it may talk to is the service that looks up room codes. Names and signs that people type are cleaned and only ever shown as text. There is no chat, only quick words.

## Thanks

RallyBench by [@matthewabides](https://x.com/matthewabides) (code MIT, models and textures CC BY 4.0), [Poly Haven](https://polyhaven.com) and [MakeHuman](http://www.makehumancommunity.org) (CC0), Overpass (OFL). What comes from where: [CREDITS.md](CREDITS.md).
