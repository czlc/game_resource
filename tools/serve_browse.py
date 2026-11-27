"""Serve the repository so browse.html can delete (hide) assets and delete whole packs.

usage: browse.bat (double-click), or python tools/serve_browse.py [--port 8765] [--open]
       and open http://localhost:8765/browse.html

Opened as a file, browse.html is read-only. Served from here, every card gets a 删除 button, and a chosen pack a
删除整包 button. Deleting an asset only hides it from the browse page: its id goes into tools/browse_hidden.json and browse.html
is rebuilt. Nothing else changes: source, resource/, roblox/ and catalog/ keep the asset, and asset
ids never change, so the list stays valid through every re-export. To bring an asset back, take
its id out of the list and run python tools/build_browse.py.
删除整包 deletes the pack for real: api/pack_files?pack= lists its files (original in source/, outputs, catalog, export
script, work folder), api/remove_pack moves them to the Windows Recycle Bin and rebuilds the page (see delete_pack).
It also makes downloads that are not kept on disk: api/rbxm?pack=&name= exports that one effect
from the source place file (tools/vfx/build_catalog.py export_one) and sends it. Listens on
localhost only.
"""
import argparse, ctypes, json, re, runpy, sys, tempfile, threading, webbrowser
from ctypes import wintypes
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parents[1]
HIDDEN = ROOT / 'tools/browse_hidden.json'
sys.stdout.reconfigure(line_buffering=True)  # the console window shows each deletion as it happens
lock = threading.Lock()  # one change to the list at a time

def hide(pack, name):
    catalog_path = ROOT / 'catalog' / f'{pack}.json'
    if not catalog_path.exists():
        raise ValueError(f'找不到素材包：{pack}')
    catalog = json.loads(catalog_path.read_text(encoding='utf-8'))
    asset = next((a for a in catalog['assets'] if a['name'] == name), None)
    if not asset:
        raise ValueError(f'找不到 {pack}/{name}')
    data = json.loads(HIDDEN.read_text(encoding='utf-8')) if HIDDEN.exists() else {'hidden': []}
    if asset['asset_id'] not in data['hidden']:
        data['hidden'] = sorted(data['hidden'] + [asset['asset_id']])
        HIDDEN.write_text(json.dumps(data, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    runpy.run_path(str(ROOT / 'tools/build_browse.py'))['build']()
    print('HIDDEN', asset['asset_id'])

def pack_files(pack):
    """Everything that belongs to one pack: its original under source/, its outputs, its catalog, its export
    script and notes, its work folder. Refuses when another pack is built from the same original."""
    catalog_path = ROOT / 'catalog' / f'{pack}.json'
    if not re.fullmatch(r'[a-z0-9_]+', pack) or not catalog_path.exists():
        raise ValueError(f'找不到素材包：{pack}')
    catalog = json.loads(catalog_path.read_text(encoding='utf-8'))
    kind = catalog.get('kind', 'model')
    parts = Path(catalog['source']).parts
    source = ROOT.joinpath(*parts[:3]) if len(parts) >= 3 and parts[0] == 'source' else None  # source/<kind>/<original>
    for other in (ROOT / 'catalog').glob('*.json'):
        if other != catalog_path and source and Path(json.loads(other.read_text(encoding='utf-8'))['source']).parts[:3] == parts[:3]:
            raise ValueError(f'{other.stem} 也用 {source.relative_to(ROOT).as_posix()}，不能删除')
    candidates = [source, ROOT / 'resource' / kind / pack, ROOT / 'roblox' / kind / pack, catalog_path,
                  ROOT / 'tools' / kind / 'packs' / f'{pack}.json', ROOT / 'tools/work' / pack]
    candidates += sorted((ROOT / 'tools' / kind / 'parsers').glob(f'{pack}.*'))
    candidates += sorted((ROOT / 'tools' / kind / 'parsers').glob(f'{pack}_*'))  # its helpers and word lists
    return [p for p in candidates if p and p.exists()]


def recycle(paths):
    """Move to the Windows Recycle Bin (SHFileOperation with undo), so a mistaken delete can be restored."""
    class SHFILEOPSTRUCTW(ctypes.Structure):
        _fields_ = [('hwnd', wintypes.HWND), ('wFunc', wintypes.UINT), ('pFrom', wintypes.LPCWSTR),
                    ('pTo', wintypes.LPCWSTR), ('fFlags', ctypes.c_ushort), ('fAnyOperationsAborted', wintypes.BOOL),
                    ('hNameMappings', ctypes.c_void_p), ('lpszProgressTitle', wintypes.LPCWSTR)]
    op = SHFILEOPSTRUCTW(None, 3, ''.join(str(p) + '\0' for p in paths) + '\0', None,
                         0x40 | 0x10 | 0x04 | 0x400, False, None, None)  # FO_DELETE; ALLOWUNDO|NOCONFIRMATION|SILENT|NOERRORUI
    result = ctypes.windll.shell32.SHFileOperationW(ctypes.byref(op))
    if result or op.fAnyOperationsAborted:
        raise RuntimeError(f'移到回收站失败（{result}）')


def delete_pack(pack):
    """Delete a whole pack for real (into the Recycle Bin): its files, its hidden-list entries and its row in the
    parser table of conventions.html; then rebuild the page. Returns what was deleted, and any notes."""
    paths = pack_files(pack)
    recycle(paths)
    data = json.loads(HIDDEN.read_text(encoding='utf-8')) if HIDDEN.exists() else {'hidden': []}
    data['hidden'] = [i for i in data.get('hidden', []) if not i.startswith(pack + '/')]
    data['hidden_packs'] = [p for p in data.get('hidden_packs', []) if p != pack]
    HIDDEN.write_text(json.dumps(data, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    conventions = ROOT / 'conventions.html'
    text = conventions.read_text(encoding='utf-8')
    text = re.sub(rf'^<tr><td><code>{pack}</code></td>.*\n', '', text, flags=re.M)
    conventions.write_text(text, encoding='utf-8')
    notes = [f'conventions.html 中仍提到 {pack}（如 §8 的模板表），请手动更新'] if f'parsers/{pack}.' in text else []
    runpy.run_path(str(ROOT / 'tools/build_browse.py'))['build']()
    print('DELETED PACK', pack, [p.relative_to(ROOT).as_posix() for p in paths], notes)
    return {'deleted': [p.relative_to(ROOT).as_posix() for p in paths], 'notes': notes}


class Server(ThreadingHTTPServer):
    allow_reuse_address = False  # on Windows reuse lets a second copy bind the same port silently

def rbxm(pack, name):
    """Bytes of one effect's .rbxm, exported from the source just now."""
    catalog = json.loads((ROOT / 'catalog' / f'{pack}.json').read_text(encoding='utf-8'))
    if catalog.get('kind') != 'vfx' or not any(a['name'] == name for a in catalog['assets']):
        raise ValueError(f'不是特效：{pack}/{name}')
    export_one = runpy.run_path(str(ROOT / 'tools/vfx/build_catalog.py'))['export_one']
    with tempfile.TemporaryDirectory() as tmp:
        return export_one(pack, name, tmp).read_bytes()

class Handler(SimpleHTTPRequestHandler):
    def send_text(self, code, text):
        data = text.encode('utf-8')
        self.send_response(code)
        self.send_header('Content-Type', 'text/plain; charset=utf-8')
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        url = urlparse(self.path)
        if url.path.rstrip('/').split('/')[-1] == 'pack_files':
            try:
                files = [p.relative_to(ROOT).as_posix() for p in pack_files(parse_qs(url.query)['pack'][0])]
            except Exception as e:
                return self.send_text(400, str(e))
            return self.send_text(200, json.dumps(files, ensure_ascii=False))
        if url.path.rstrip('/').split('/')[-1] != 'rbxm':
            return super().do_GET()
        q = parse_qs(url.query)
        try:
            pack, name = q['pack'][0], q['name'][0]
            data = rbxm(pack, name)
        except Exception as e:
            return self.send_text(400, str(e))
        self.send_response(200)
        self.send_header('Content-Type', 'application/octet-stream')
        self.send_header('Content-Disposition', f'attachment; filename="{name}.rbxm"')
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)
        print('RBXM', f'{pack}/{name}', len(data), 'bytes')

    def do_POST(self):
        action = self.path.rstrip('/').split('/')[-1]
        if action not in ('remove', 'remove_pack'):
            return self.send_error(404)
        try:
            body = json.loads(self.rfile.read(int(self.headers.get('Content-Length', 0))))
            with lock:
                if action == 'remove_pack':
                    result = delete_pack(str(body['pack']))
                else:
                    hide(str(body['pack']), str(body['name']))
                    result = None
        except Exception as e:
            return self.send_text(400, str(e))
        if result is not None:
            return self.send_text(200, json.dumps(result, ensure_ascii=False))
        self.send_response(204)
        self.end_headers()

def ensure_browse():
    """Build browse.html if it is missing or older than any catalog/config/builder."""
    browse = ROOT / 'browse.html'
    inputs = list((ROOT / 'catalog').glob('*.json')) + [ROOT / 'tools/build_browse.py']
    if HIDDEN.exists():
        inputs.append(HIDDEN)
    if not browse.exists() or any(p.stat().st_mtime > browse.stat().st_mtime for p in inputs):
        runpy.run_path(str(ROOT / 'tools/build_browse.py'))['build']()


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--port', type=int, default=8765)
    ap.add_argument('--open', action='store_true', help='open the page in the default browser')
    a = ap.parse_args()
    ensure_browse()
    url = f'http://localhost:{a.port}/browse.html'
    try:
        server = Server(('127.0.0.1', a.port), partial(Handler, directory=str(ROOT)))
    except OSError:
        # already serving (e.g. browse.bat clicked twice): just show the page
        print('已在运行：', url)
        if a.open: webbrowser.open(url)
        sys.exit()
    print(url, '（关闭此窗口即停止）')
    if a.open: webbrowser.open(url)
    server.serve_forever()
