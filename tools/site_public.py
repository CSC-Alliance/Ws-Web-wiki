"""Generate the public Pages reader exclusively from versioned public inputs."""
import argparse
import json
from pathlib import Path

from atlas import digest
from site_candidate import build, encode
from wiki import ROOT, require

DEST = ROOT / 'site'
MANIFEST = 'public-manifest.json'


def files():
    html, assets, boot = build()
    output = {'index.html': html, '404.html': html, **assets}
    manifest = dict(schema=1, version=boot['version'],
                    files={name: digest(raw) for name, raw in sorted(output.items())})
    return {**output, MANIFEST: encode(manifest) + b'\n'}


def check(expected):
    require(DEST.is_dir(), 'public site absent')
    actual = {p.name for p in DEST.iterdir() if p.is_file()}
    require(actual == set(expected) and all(p.is_file() for p in DEST.iterdir()),
            'public site file inventory differs')
    for name, raw in expected.items():
        require((DEST / name).read_bytes() == raw, 'public site drift: ' + name)


def write(expected):
    if DEST.exists():
        require(DEST.is_dir() and not DEST.is_symlink(), 'unexpected public site path')
        previous = DEST / MANIFEST
        require(previous.is_file(), 'existing site has no generated-file inventory')
        old = json.loads(previous.read_bytes())
        require(old.get('schema') == 1 and isinstance(old.get('files'), dict), 'site inventory')
        names = set(old['files']) | {MANIFEST}
        require({p.name for p in DEST.iterdir()} == names, 'unexpected file in site')
        for name, sha in old['files'].items():
            require(Path(name).name == name and (DEST / name).is_file() and
                    not (DEST / name).is_symlink() and digest((DEST / name).read_bytes()) == sha,
                    'modified generated file: ' + name)
        for name in names - set(expected):
            (DEST / name).unlink()
    else:
        DEST.mkdir()
    for name, raw in expected.items():
        (DEST / name).write_bytes(raw)
    check(expected)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    output = files()
    if args.write:
        write(output)
    else:
        check(output)
    print('public Pages reader verified:', len(output), 'files')
