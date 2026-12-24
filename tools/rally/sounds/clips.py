# The recorded sounds of RallyBench's crashes (crash.pack: cut from 64 recordings on Freesound, all CC0, see its docs/sounds.md) as a file that needs no decoder of the browser: IMA ADPCM, 4 bits a sample, 24 kHz.
#   python3 -I clips.py <crash.pack> <clips.bin>        needs ffmpeg and numpy
import json, struct, subprocess, sys, numpy as np
KEEP = {'hit_bush': 4, 'hit_tree_soft': 2, 'hit_tree_mid': 3, 'hit_tree_hard': 3, 'hit_stone_mid': 2, 'hit_stone_hard': 2, 'hit_ground_mid': 2, 'hit_ground_hard': 2, 'hit_asphalt_mid': 2, 'hit_asphalt_hard': 1, 'hit_post': 2, 'hit_sign': 2, 'crumple_soft': 2, 'crumple_mid': 3, 'crumple_hard': 3, 'roof_crush_mid': 2, 'glass_lamp': 3, 'glass_fall_road': 3, 'glass_fall_cabin': 3, 'window_burst': 3, 'window_crack': 2, 'windscreen_crack': 3, 'windscreen_craze': 2, 'windscreen_out': 2, 'part_loose': 2, 'settle': 1}
b = open(sys.argv[1], 'rb').read(); assert b[:4] == b'VPK1'; n, = struct.unpack('<I', b[4:8]); h = json.loads(b[8:8 + n]); at, mark = h['meta']['at'], h['meta']['mark']; i = b.index(b'OggS', 8 + n)
x = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', 'pipe:0', '-f', 'f32le', '-ac', '1', '-ar', '48000', 'pipe:1'], input=b[i:], capture_output=True, check=True).stdout, np.float32); off = int(np.argmax(np.abs(x[:3 * mark]))) - mark
STEP = [7, 8, 9, 10, 11, 12, 13, 14, 16, 17, 19, 21, 23, 25, 28, 31, 34, 37, 41, 45, 50, 55, 60, 66, 73, 80, 88, 97, 107, 118, 130, 143, 157, 173, 190, 209, 230, 253, 279, 307, 337, 371, 408, 449, 494, 544, 598, 658, 724, 796, 876, 963, 1060, 1166, 1282, 1411, 1552, 1707, 1878, 2066, 2272, 2499, 2749, 3024, 3327, 3660, 4026, 4428, 4871, 5358, 5894, 6484, 7132, 7845, 8630, 9493, 10442, 11487, 12635, 13899, 15289, 16818, 18500, 20350, 22385, 24623, 27086, 29794, 32767]; TURN = [-1, -1, -1, -1, 2, 4, 6, 8]
def adpcm(s):
    p, k, out = 0, 0, []
    for v in s:
        d = int(v) - p; c = 8 if d < 0 else 0; d = abs(d); st = STEP[k]; q = st >> 3
        if d >= st: c |= 4; d -= st; q += st
        if d >= st >> 1: c |= 2; d -= st >> 1; q += st >> 1
        if d >= st >> 2: c |= 1; q += st >> 2
        p = max(-32768, min(32767, p - q if c & 8 else p + q)); k = max(0, min(88, k + TURN[c & 7])); out.append(c)
    if len(out) & 1: out.append(0)
    return bytes(out[i] | out[i + 1] << 4 for i in range(0, len(out), 2))
taps = np.sinc(np.arange(-24, 25) / 2) * np.hamming(49) / 2; data, meta, o = b'', {}, 0
for name, many in KEEP.items():
    meta[name] = []
    for a, l in at[name][:many]:
        s = np.convolve(x[a + off:a + off + l], taps, 'same')[::2]; top = np.abs(s).max(); quiet = np.nonzero(np.abs(s) > top * .004)[0]; s = s[:quiet[-1] + 1] * np.minimum(1, (quiet[-1] + 1 - np.arange(quiet[-1] + 1)) / 240); g = max(top / .98, 1e-4); e = adpcm(np.clip(s / g, -1, 1) * 32767); meta[name].append([o, len(e) * 2, round(float(g), 4)]); data += e; o += len(e)
j = json.dumps({'rate': 24000, 'at': meta}, separators=(',', ':')).encode(); j += b' ' * (-len(j) % 4); open(sys.argv[2], 'wb').write(struct.pack('<I', len(j)) + j + data); print(sum(len(v) for v in meta.values()), 'sounds,', round(o * 2 / 24000, 1), 's,', (len(data) + len(j)) // 1000, 'kB; loudest', {k: max(q[2] for q in v) for k, v in meta.items()})
