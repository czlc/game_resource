"""Record short animated previews of the Studio viewport, in step with Stager.run in Studio.

Each item's slot: Studio frames it on the empty stage at the slot start and grabs nothing; this
script grabs that empty view as a plate halfway to `plate`; the effect appears at `plate`, is left
to warm up (`warmup`, or `warmup-long` for items marked "w"), and `duration` seconds are grabbed;
then `tail` before the next slot. The same lengths are in tools/vfx/stager.lua (S.PLATE, S.WARMUP,
S.WARMUP_LONG, S.RECORD, S.TAIL). Frames are cropped to the pixels that differ from the plate and
written as an animated WebP named by root index, with a sidecar JSON:
  ref and source_sha256 (which effect of which version of the source file this is: build_catalog.py
  uses a recording only when both match, so a re-parsed or updated pack never gets the wrong
  preview), crop, black (screen asleep or locked), dark (effect darker than what it covers:
  re-record with a light backdrop), rgb (mean colour of the effect's own pixels), plate_late.

usage: python tools/vfx/record.py RECT T0_MS ITEMS OUT_DIR --pack PACK [--fps 12] [--size 320] [--keep-plates]
RECT is "x0,y0,x1,y1" from calibrate.py. ITEMS is the same list given to Stager.run, such as
"1-20,40e,82lw". Studio flashes magenta before the first slot; its onset corrects for Studio's clock.
--pack names the pack, whose tools/work/<pack>/metrics.json gives each index's ref; the Studio
session must list the roots in that same order (see readme.html). The display is kept awake; the
Studio viewport must stay visible and unobstructed.
"""
import argparse, ctypes, json, time
from concurrent.futures import ThreadPoolExecutor
from ctypes import wintypes
from pathlib import Path
import numpy as np
from PIL import Image

ctypes.windll.shcore.SetProcessDpiAwareness(2)
user32, gdi32 = ctypes.windll.user32, ctypes.windll.gdi32

class Grabber:
    """GDI BitBlt of one screen region: a few ms per frame, unlike full-desktop ImageGrab."""
    def __init__(self, x, y, w, h):
        self.x, self.y, self.w, self.h = x, y, w, h
        self.screen = user32.GetDC(0)
        self.mem = gdi32.CreateCompatibleDC(self.screen)
        self.bmp = gdi32.CreateCompatibleBitmap(self.screen, w, h)
        gdi32.SelectObject(self.mem, self.bmp)
        class BITMAPINFOHEADER(ctypes.Structure):
            _fields_ = [('biSize', wintypes.DWORD), ('biWidth', wintypes.LONG), ('biHeight', wintypes.LONG),
                        ('biPlanes', wintypes.WORD), ('biBitCount', wintypes.WORD), ('biCompression', wintypes.DWORD),
                        ('biSizeImage', wintypes.DWORD), ('biXPelsPerMeter', wintypes.LONG), ('biYPelsPerMeter', wintypes.LONG),
                        ('biClrUsed', wintypes.DWORD), ('biClrImportant', wintypes.DWORD)]
        self.info = BITMAPINFOHEADER(ctypes.sizeof(BITMAPINFOHEADER), w, -h, 1, 32, 0, 0, 0, 0, 0, 0)
        self.buf = ctypes.create_string_buffer(w * h * 4)
    def grab(self):
        gdi32.BitBlt(self.mem, 0, 0, self.w, self.h, self.screen, self.x, self.y, 0x00CC0020)  # SRCCOPY
        gdi32.GetDIBits(self.mem, self.bmp, 0, self.h, self.buf, ctypes.byref(self.info), 0)
        return np.frombuffer(self.buf.raw, np.uint8).reshape(self.h, self.w, 4)[:, :, 2::-1].copy()

def crop_box(frames, plate, min_side, pad=1.15):
    """Square box around everything in frames that differs from the empty plate, padded."""
    h, w, _ = frames[0].shape
    mask = np.zeros((h, w), bool)
    bg = plate.astype(np.int16)
    for f in frames:
        mask |= np.abs(f.astype(np.int16) - bg).max(axis=2) > 30
    # Studio overlays: view cube (top right) and plugin notices (bottom right)
    mask[:140, -160:] = False
    mask[-130:, -300:] = False
    # count changes per 8x8 block: isolated specks drop out, small solid things such as a dummy stay
    B = 8
    blocks = mask[:h // B * B, :w // B * B].reshape(h // B, B, w // B, B).sum(axis=(1, 3)) >= 10
    rows, cols = np.where(blocks)
    if len(rows) < 3:
        side = h; cx, cy = w // 2, h // 2
    else:
        y0, y1 = rows.min() * B, (rows.max() + 1) * B; x0, x1 = cols.min() * B, (cols.max() + 1) * B
        side = int(max(y1 - y0, x1 - x0) * pad + 16)
        side = max(min_side, min(side, h))
        cx, cy = int((x0 + x1) / 2), int((y0 + y1) / 2)
    left = min(max(cx - side // 2, 0), w - side)
    top = min(max(cy - side // 2, 0), h - side)
    return left, top, left + side, top + side

def parse_items(text):
    """"1-3,40e,41lw" -> [(1, ''), (2, ''), (3, ''), (40, 'e'), (41, 'lw')]"""
    items = []
    for part in text.split(','):
        # trailing letters are Stager.run's; only "w" (long warm-up) changes the timing
        codes = part.lstrip('0123456789-')
        lo, _, hi = part[:len(part) - len(codes)].partition('-')
        items += [(i, codes) for i in range(int(lo), int(hi or lo) + 1)]
    return items

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('rect'); ap.add_argument('t0', type=int)
    ap.add_argument('items')
    ap.add_argument('out')
    ap.add_argument('--pack', required=True, help='pack name: index -> ref from its metrics.json, source version')
    # must match S.PLATE, S.WARMUP, S.WARMUP_LONG, S.RECORD, S.TAIL in tools/vfx/stager.lua
    ap.add_argument('--plate', type=float, default=1.0)
    ap.add_argument('--warmup', type=float, default=1.6)
    ap.add_argument('--warmup-long', type=float, default=4.0)
    ap.add_argument('--duration', type=float, default=2.0)
    ap.add_argument('--tail', type=float, default=0.4)
    ap.add_argument('--fps', type=float, default=12)
    ap.add_argument('--size', type=int, default=320)
    ap.add_argument('--keep-plates', action='store_true', help='also save each plate and a frame as PNG')
    a = ap.parse_args()
    from build_catalog import load, source_sha256
    cfg, _, metrics, _ = load(a.pack)
    refs = {m['i']: m['ref'] for m in metrics}
    version = source_sha256(cfg)
    unknown = [i for i, _ in parse_items(a.items) if i not in refs]
    if unknown:
        raise SystemExit(f'items not in metrics.json: {unknown[:5]}')
    x0, y0, x1, y1 = map(int, a.rect.split(','))
    grabber = Grabber(x0, y0, x1 - x0, y1 - y0)
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    # ES_CONTINUOUS | ES_SYSTEM_REQUIRED | ES_DISPLAY_REQUIRED: a sleeping display captures as black
    ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | 0x00000001 | 0x00000002)

    def wait_until(t):
        while True:
            d = t - time.time()
            if d <= 0: return
            time.sleep(min(d, 0.01))

    # Studio flashes magenta from t0 - 6 s (its clock); the onset on screen, minus that time, is how
    # far its clock and rendering run ahead of ours. Every slot time below is shifted by it.
    h, w = y1 - y0, x1 - x0
    sync_at = a.t0 / 1000 - 6.0
    wait_until(sync_at - 1.0)
    onset = None
    while time.time() < sync_at + 2.0:
        f = grabber.grab()
        c = f[h // 2 - 20:h // 2 + 20, w // 2 - 20:w // 2 + 20].reshape(-1, 3).mean(axis=0)
        if c[0] > 200 and c[2] > 200 and c[1] < 90:
            onset = time.time()
            break
        time.sleep(0.005)
    if onset is None:
        print(json.dumps({'sync': 'flash not seen; Studio viewport hidden or run not started'}), flush=True)
        return
    shift = onset - sync_at
    print(json.dumps({'sync': round(shift, 3)}), flush=True)
    a.t0 += shift * 1000

    n = int(a.duration * a.fps)

    def finish(i, plate, frames, lag, plate_late):
        """Crop, encode and report one item; runs on a worker so the next slot's grabs stay on time."""
        box = crop_box(frames[::3], plate, min_side=(y1 - y0) // 4)
        images = [Image.fromarray(f).crop(box).resize((a.size, a.size), Image.LANCZOS) for f in frames]
        if a.keep_plates:
            Image.fromarray(np.hstack([plate, frames[n // 2]])).save(out / f'{i:04d}_plate.png')
        path = out / f'{i:04d}.webp'
        images[0].save(path, save_all=True, append_images=images[1:], duration=int(1000 / a.fps), loop=0, quality=70, method=4)
        black = bool(max(f.max() for f in frames[::6]) < 8)
        # effect darker than what it covers: worth re-recording on a light backdrop
        diff = [frames[f].astype(np.int16).sum(axis=2) - plate.astype(np.int16).sum(axis=2) for f in range(0, n, 6)]
        changed = [d[np.abs(d) > 60] for d in diff]
        values = np.concatenate(changed) if any(len(c) for c in changed) else np.zeros(1)
        dark = bool(len(values) > 500 and np.median(values) < 0)
        # the effect's own colour: pixels that changed, weighted by how much they changed
        rgb = None
        f = frames[n // 2].astype(np.int16)
        d = np.abs(f - plate.astype(np.int16)).max(axis=2)
        sel = d > 30
        if sel.sum() > 200:
            wgt = d[sel].astype(np.float64)
            rgb = [int(v) for v in (f[sel] * wgt[:, None]).sum(axis=0) / wgt.sum()]
        info = {'index': i, 'ref': refs[i], 'source_sha256': version, 'lag': round(lag, 3), 'crop': box[2] - box[0], 'kb': path.stat().st_size // 1024,
                'black': black, 'dark': dark, 'rgb': rgb, 'plate_late': plate_late}
        (out / f'{i:04d}.json').write_text(json.dumps(info), encoding='utf-8')
        print(json.dumps(info), flush=True)

    with ThreadPoolExecutor(max_workers=2) as pool:
        jobs = []
        slot_start = a.t0 / 1000
        for i, codes in parse_items(a.items):
            warmup = a.warmup_long if 'w' in codes else a.warmup
            next_slot = slot_start + a.plate + warmup + a.duration + a.tail
            wait_until(slot_start + a.plate * 0.5)
            # a plate grabbed after the effect appears would hide the effect's own props from the crop
            plate_late = time.time() > slot_start + a.plate * 0.8
            plate = grabber.grab()
            start = slot_start + a.plate + warmup
            slot_start = next_slot
            wait_until(start)
            frames = []
            for f in range(n):
                wait_until(start + f / a.fps)
                frames.append(grabber.grab())
            lag = time.time() - (start + (n - 1) / a.fps)
            jobs.append(pool.submit(finish, i, plate, frames, lag, plate_late))
        for job in jobs:
            job.result()

if __name__ == '__main__':
    main()
