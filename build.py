#!/usr/bin/env python3
"""Puts the whole game into one file:   python3 build.py   ->   headlights.html      (needs nothing but Python 3)

The code in src/ is written as modules (import { a } from './b.js', nothing fancier). They are joined in the order in which they need each other.
Everything in assets/ goes in as text. The finished page never loads anything from anywhere."""
import base64, gzip, hashlib, pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parent
SRC, ASSETS = ROOT / 'src', ROOT / 'assets'
IMPORT = re.compile(r"^import\s+(?:(?:\{([^}]*)\}|\*\s+as\s+\w+|\w+)\s+from\s+)?'([^']+)';?[ \t]*(?://.*)?$", re.M)
EXPORT = re.compile(r'^export\s+(?=(?:const|let|function|class|async)\b)', re.M)
GIVE = re.compile(r'^export\s+(?:async\s+)?(?:const|let|function\*?|class)\s+(.*)$', re.M)


def join(entry):
    """All modules that `entry` needs, each after those it needs itself, each in a scope of its own."""
    order, stack, gives = [], [], {}
    label = lambda path: '$' + re.sub(r'\W', '_', path.relative_to(SRC).with_suffix('').as_posix())

    def visit(path):
        if path in stack:
            sys.exit('these files need each other in a circle: ' + ' -> '.join(p.name for p in stack + [path]))
        if path in gives:
            return
        text = path.read_text(encoding='utf-8')
        stack.append(path)
        gives[path] = [n for line in GIVE.findall(text) for n in names_in(line)]

        def take(m):
            names, target = [n.strip() for n in (m.group(1) or '').split(',') if n.strip()], (path.parent / m.group(2)).resolve()
            visit(target)
            for n in names:
                if n not in gives[target]:
                    sys.exit(f'{path.name}: {target.name} has no {n}')
            return f"const {{ {', '.join(names)} }} = {label(target)};" if names else ''
        body = EXPORT.sub('', IMPORT.sub(take, text)).strip()
        stack.pop()
        order.append(f'// ==== {path.relative_to(SRC).as_posix()}\nconst {label(path)} = (() => {{\n{body}\nreturn {{ {", ".join(gives[path])} }};\n}})();')

    visit(entry.resolve())
    return '\n\n'.join(order)


def names_in(line):
    """Names that one line at the top level makes: `a = 1, b = (x, y) => 2` -> a, b."""
    m = re.match(r'(\w+)\s*(?:\(|\{|extends)', line)
    if m:
        return [m.group(1)]
    out, depth, start, quote = [], 0, True, ''
    i = 0
    while i < len(line):
        c = line[i]
        if quote:
            if c == '\\':
                i += 1
            elif c == quote:
                quote = ''
        elif c in '\'"`':
            quote = c
        elif line.startswith('//', i):
            break
        elif c in '([{':
            depth += 1
            if depth == 1 and start and c in '[{':  # const { a, b } = ...
                end = line.find('}' if c == '{' else ']', i)
                out += [x.split(':')[-1].split('=')[0].strip() for x in line[i + 1:end].split(',') if x.strip()]
                start = False
        elif c in ')]}':
            depth -= 1
        elif depth == 0 and c == ',':
            start = True
        elif depth == 0 and c == ';':
            break
        elif depth == 0 and start and (c.isalnum() or c in '_$'):
            m = re.match(r'[\w$]+', line[i:])
            out.append(m.group(0))
            i += len(m.group(0)) - 1
            start = False
        i += 1
    return out


def safe(text):  # nothing in a script may look like its end
    return text.replace('</script', '<\\/script').replace('<!--', '<\\!--')


def build():
    page = (SRC / 'index.html').read_text(encoding='utf-8')
    code = join(SRC / 'main.js')
    files = []
    for f in sorted(ASSETS.iterdir()):
        if f.suffix in ('.bin', '.webp', '.woff2'):
            files.append(f'<template id="file:{f.name}">{base64.b64encode(f.read_bytes()).decode()}</template>')  # not <script>: Chrome keeps the text of those twice
    if len(list(ASSETS.glob('engine*.wasm'))) != 2:
        sys.exit('assets/engine.wasm or assets/engine-old.wasm is missing: run native/build.sh')
    for f in sorted(ASSETS.glob('*.wasm')):  # the drawing engine for browsers without WebGL (native/)
        files.append(f'<template id="file:{f.stem}.bin">{base64.b64encode(gzip.compress(f.read_bytes(), 9, mtime=0)).decode()}</template>')
    files.append(f'<script type="text/plain" id="file:softworker">{safe(join(SRC / "soft/worker.js"))}</script>')
    files.append(f'<script type="text/plain" id="file:cabinworker">{safe(join(SRC / "cockpit/worker.js"))}</script>')  # paints the cockpit (native/cabin.c)
    files.append(f'<script type="text/plain" id="file:worklet">{safe(join(SRC / "audio/worklet.js"))}</script>')  # the sound runs in a thread of its own
    css = (SRC / 'ui/style.css').read_text(encoding='utf-8')
    for f in ASSETS.glob('*.woff2'):
        css = css.replace(f'url({f.name})', f'url(data:font/woff2;base64,{base64.b64encode(f.read_bytes()).decode()})')
    files = [x for x in files if '.woff2">' not in x]
    credits = (ROOT / 'CREDITS.md').read_text(encoding='utf-8') + '\n\n' + (ROOT / 'licenses/overpass-OFL.txt').read_text(encoding='utf-8')  # the licence of the letters has to be in every copy
    out = page.replace('/*STYLE*/', css).replace('<!--FILES-->', '\n'.join(files) + f'\n<script type="text/plain" id="file:credits">{safe(credits)}</script>')
    script = "(() => {\n'use strict';\n" + safe(code) + '\n})();'
    # only this very script and this very style may run; the page may talk to nobody but the service that looks up room codes
    print_of = lambda t: "'sha256-" + base64.b64encode(hashlib.sha256(t.encode()).digest()).decode() + "'"
    policy = f"default-src 'none'; script-src {print_of(script)} data: 'wasm-unsafe-eval'; style-src {print_of(css)}; font-src data:; img-src data: blob:; connect-src data: wss://0.peerjs.com; worker-src blob: 'self'; base-uri 'none'; form-action 'none'"
    out = out.replace('<!--POLICY-->', policy).replace('/*CODE*/', script)
    (ROOT / 'headlights.html').write_text(out, encoding='utf-8')
    return len(out.encode()), len(code)


if __name__ == '__main__':
    size, code = build()
    print(f'headlights.html: {size / 1e6:.1f} MB, of that {code / 1e3:.0f} kB code')
