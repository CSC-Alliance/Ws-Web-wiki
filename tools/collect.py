"""Explicit local refresh of DE and WFCD public inputs. No Wiki requests."""
from pathlib import Path
import argparse, concurrent.futures, hashlib, json, lzma, re, time, urllib.request

ROOT = Path(__file__).resolve().parents[1]
LOCAL = ROOT / '.local'
WFCD = '28365bd447b65f8b95d8c6f0ae157bd44cf8729d'
BASE = 'https://raw.githubusercontent.com/WFCD/warframe-items/' + WFCD + '/data/json/'
FIXED = {
    'drops.html': 'https://www.warframe.com/droptables',
    'pc305.html': 'https://www.warframe.com/en/patch-notes/pc/30-5-0',
    'pc45.html': 'https://www.warframe.com/en/patch-notes/pc/45-0-0',
    'tau.html': 'https://www.warframe.com/zh-hans/news/tau-zh-hans',
    'wfcd.json': BASE + 'i18n/zh.json',
    'frames.json': BASE + 'Warframes.json',
    'weapons.json': BASE + 'Primary.json',
}
MANIFEST = 'https://content.warframe.com/PublicExport/Manifest/'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def manifest(data, locale):
    # DE appends a trailer. Never use the last, potentially truncated icon manifest.
    size = int.from_bytes(data[5:13], 'little')
    if not 300 < size < 65536:
        raise ValueError('invalid index length')
    for n in range(32):
        try:
            raw = lzma.LZMADecompressor(memlimit=64 << 20).decompress(
                data[:len(data)-n], max_length=size+1)
        except lzma.LZMAError:
            continue
        if not size-8 <= len(raw) <= size:
            continue
        lines = [s.strip() for s in raw.decode('ascii').splitlines() if s.strip()]
        if not lines[-1].startswith('ExportManifest.json!'):
            continue
        if not all(re.fullmatch(r'Export[A-Za-z]+_'+locale+r'\.json![\w+_-]+', x)
                   for x in lines[:-1]):
            raise ValueError('invalid manifest row')
        result = {x.split('!')[0]: MANIFEST+x for x in lines[:-1]}
        if len(result) != len(lines)-1 or len(result) < 15:
            raise ValueError('manifest incomplete or duplicate')
        return result
    raise ValueError('invalid DE index')


def download(job,folder=LOCAL):
    name, url, expected = job
    if url not in FIXED.values() and not url.startswith(MANIFEST) and not re.fullmatch(
            r'https://origin\.warframe\.com/PublicExport/index_(en|zh)\.txt\.lzma', url):
        raise ValueError('unknown origin')
    if Path(name).name != name or name in ('.','..'):
        raise ValueError(name)
    file = folder / name
    if expected and file.is_file() and digest(file.read_bytes()) == expected:
        return name, url, expected
    req = urllib.request.Request(url, headers={'User-Agent':'CSC-Alliance-Wiki-Pilot/0.1'})
    for retry in range(3):
        try:
            with urllib.request.urlopen(req, timeout=45) as response:
                data = response.read(96 << 20)
            if not data or len(data) == 96 << 20:
                raise ValueError(name)
            if name.endswith('.json'):
                json.loads(data, strict=False)
            if name.endswith('.html') and b'<html' not in data.lower():
                raise ValueError(name)
            sha = digest(data)
            if expected and sha != expected:
                raise ValueError(name+' changed; review new snapshot separately')
            tmp = file.with_suffix(file.suffix+'.part')
            tmp.write_bytes(data)
            tmp.replace(file)
            print(name,len(data),flush=True)
            return name, url, sha
        except OSError:
            if retry == 2:
                raise
            time.sleep(2**retry)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--refresh',action='store_true',help='create a new candidate lock locally')
    args = parser.parse_args()
    LOCAL.mkdir(exist_ok=True)
    lock = {}
    folder = LOCAL/'candidate' if args.refresh else LOCAL
    folder.mkdir(exist_ok=True)
    if args.refresh:
        sources = FIXED.copy()
        for lang in ('en','zh'):
            name = 'index_'+lang+'.txt.lzma'
            _, url, sha = download((name,'https://origin.warframe.com/PublicExport/'+name,None),folder)
            lock[name] = dict(url=url,sha256=sha)
            sources.update(manifest((folder/name).read_bytes(),lang))
        jobs = [(n,u,None) for n,u in sources.items()]
    else:
        wanted = json.loads((ROOT/'data/sources.lock.json').read_text('utf8'))
        jobs = [(n,v['url'],v['sha256']) for n,v in wanted.items()]
    with concurrent.futures.ThreadPoolExecutor(3) as pool:
        for n,u,h in pool.map(lambda job: download(job,folder),jobs):
            lock[n] = dict(url=u,sha256=h)
    if args.refresh:
        (LOCAL/'candidate.json').write_text(json.dumps(lock,sort_keys=True,indent=2)+'\n','utf8')
    print('verified',len(lock))


if __name__ == '__main__':
    main()
