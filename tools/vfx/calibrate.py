"""Find the Roblox Studio viewport on screen by locating a magenta calibration wall.

Prints the viewport rectangle in physical screen pixels as JSON and saves a full-screen
grab for checking. Used before tools/vfx/record.py.
"""
import ctypes, json, sys
from pathlib import Path
from PIL import ImageGrab

ctypes.windll.shcore.SetProcessDpiAwareness(2)
shot = ImageGrab.grab(all_screens=True)
out = Path(sys.argv[1]) if len(sys.argv) > 1 else None
if out:
    shot.save(out)
w, h = shot.size
px = shot.load()

def magenta(p):
    r, g, b = p[:3]
    return r > 200 and b > 200 and g < 90

# Scan on a coarse grid. Keep only rows and columns that are mostly magenta, so pink pixels
# elsewhere on screen (thumbnails of pink effects, for instance) do not stretch the box.
step = 4
cols, rows = {}, {}
for y in range(0, h, step):
    for x in range(0, w, step):
        if magenta(px[x, y]):
            cols[x] = cols.get(x, 0) + 1
            rows[y] = rows.get(y, 0) + 1
if not cols:
    print(json.dumps({'found': False, 'screen': [w, h]}))
    sys.exit(1)
xs = [x for x, n in cols.items() if n > max(cols.values()) * 0.5]
ys = [y for y, n in rows.items() if n > max(rows.values()) * 0.5]
x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
while x0 > 0 and magenta(px[x0 - 1, (y0 + y1) // 2]): x0 -= 1
while x1 < w - 1 and magenta(px[x1 + 1, (y0 + y1) // 2]): x1 += 1
while y0 > 0 and magenta(px[(x0 + x1) // 2, y0 - 1]): y0 -= 1
while y1 < h - 1 and magenta(px[(x0 + x1) // 2, y1 + 1]): y1 += 1
# all_screens coordinates start at the virtual-screen origin
left = ctypes.windll.user32.GetSystemMetrics(76)
top = ctypes.windll.user32.GetSystemMetrics(77)
print(json.dumps({'found': True, 'rect': [x0 + left, y0 + top, x1 + 1 + left, y1 + 1 + top], 'size': [x1 - x0 + 1, y1 - y0 + 1], 'screen': [w, h]}))
