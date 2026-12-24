# The recorded sounds of RallyBench's crashes (crash.pack: cut from 64 recordings on Freesound, all CC0, see its docs/sounds.md) as a file that needs no decoder of the browser (adpcm.py).
#   python3 -I clips.py <crash.pack> <clips.bin>        needs ffmpeg and numpy
import json, pathlib, struct, subprocess, sys, numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).parent)); from adpcm import store
KEEP = {'hit_bush': 4, 'hit_tree_soft': 2, 'hit_tree_mid': 3, 'hit_tree_hard': 3, 'hit_stone_mid': 2, 'hit_stone_hard': 2, 'hit_ground_mid': 2, 'hit_ground_hard': 2, 'hit_asphalt_mid': 2, 'hit_asphalt_hard': 1, 'hit_post': 2, 'hit_sign': 2, 'crumple_soft': 2, 'crumple_mid': 3, 'crumple_hard': 3, 'roof_crush_mid': 2, 'glass_lamp': 3, 'glass_fall_road': 3, 'glass_fall_cabin': 3, 'window_burst': 3, 'window_crack': 2, 'windscreen_crack': 3, 'windscreen_craze': 2, 'windscreen_out': 2, 'part_loose': 2, 'settle': 1}
b = open(sys.argv[1], 'rb').read(); assert b[:4] == b'VPK1'; n, = struct.unpack('<I', b[4:8]); h = json.loads(b[8:8 + n]); at, mark = h['meta']['at'], h['meta']['mark']; i = b.index(b'OggS', 8 + n)
x = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', 'pipe:0', '-f', 'f32le', '-ac', '1', '-ar', '48000', 'pipe:1'], input=b[i:], capture_output=True, check=True).stdout, np.float32); off = int(np.argmax(np.abs(x[:3 * mark]))) - mark
taps = np.sinc(np.arange(-24, 25) / 2) * np.hamming(49) / 2; store(sys.argv[2], {name: [np.convolve(x[a + off:a + off + l], taps, 'same')[::2] for a, l in at[name][:many]] for name, many in KEEP.items()})
