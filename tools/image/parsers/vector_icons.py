"""Build vector_icons; see vector_icons.html. Python 3.10+, Pillow 12."""
import hashlib
import io
import json
import re
import shutil
import sys
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

from PIL import Image, ImageCms, PngImagePlugin

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'tools'))
from publish import publish
from build_browse import build

PACK = 'vector_icons'
SOURCE = 'source/image/vector-icon-pack.zip'
CONFIG = ROOT / 'tools/image/packs/vector_icons.json'
LEXICON = Path(__file__).with_name('vector_icons_words.json')
CATEGORIES = {
    'Clothing': 'Icon/Clothing', 'Currency': 'Icon/Currency', 'General': 'Icon/General',
    'Holiday': 'Icon/Holiday', 'Items': 'Icon/Item', 'Materials': 'Icon/Material',
    'Music': 'Icon/Music', 'Nature': 'Icon/Nature', 'Player': 'Icon/Player',
    'Shapes': 'Icon/Shape', 'Sports': 'Icon/Sport', 'Technology': 'Icon/Tech',
    'Tools': 'Icon/Tool', 'Town & City': 'Icon/Town', 'Transport': 'Icon/Transport',
    'UI': 'Icon/UI', 'Weapons': 'Icon/Weapon', '_THANK YOU': 'Icon/Currency',
}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def logical(path):
    """Size-independent source key. Never merge colors, states or numbered drawings."""
    parent, stem = path.rsplit('/', 1)
    stem = stem[:-4]
    if parent == '_THANK YOU/Coin Tiers' and re.fullmatch(r'coin-\d+', stem):
        return parent + '/' + stem
    match = re.fullmatch(r'(.*?)\s+Outline\s*(?:\d+)?', stem)
    if not match:
        return None
    return parent + '/' + re.sub(r'\s+', ' ', match[1].strip())


def translate(label, words):
    # Longest phrase first; preserve numbers and explicitly recognized brand names.
    pieces = []
    while label:
        match = next((k for k in sorted(words, key=len, reverse=True)
                      if label.lower().startswith(k.lower()) and
                      (len(label) == len(k) or not label[len(k)].isalpha())), None)
        if match:
            pieces.append(words[match]); label = label[len(match):].lstrip(' _-')
        else:
            m = re.match(r'\d+|[^\w]+', label)
            if not m:
                raise ValueError('Untranslated label: ' + label)
            pieces.append(m[0].strip()); label = label[m.end():].lstrip(' _-')
    return ''.join(pieces)


def colors(im):
    counts = Counter()
    # Count visible pixels, including neutral colors; omit tiny antialiasing fringes.
    for count, (r,g,b,a) in im.getcolors(im.width*im.height):
        if a < 128:
            continue
        hi,lo = max(r,g,b),min(r,g,b)
        if hi < 65: c = '黑色'
        elif lo > 215: c = '白色'
        elif hi-lo < 28: c = '灰色'
        elif r > g*1.25 and b > g*1.2: c = '紫色' if b > r*.85 else '粉色'
        elif r > b*1.35 and g > b*1.3:
            c = '棕色' if r < 185 else ('黄色' if g > r*.8 else '橙色')
        elif r == hi: c = '红色'
        elif g == hi: c = '绿色' if b < g*.85 else '青色'
        else: c = '蓝色'
        counts[c] += count
    total = sum(counts.values())
    return [c for c,n in counts.most_common() if n >= total*.015]


def dump(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')


def main():
    config = json.loads(CONFIG.read_text(encoding='utf-8')) if CONFIG.exists() else {'names':{},'keywords':{},'labels':{}}
    words = json.loads(LEXICON.read_text(encoding='utf-8'))
    names = config['names']
    if len(names.values()) != len(set(names.values())) or any(not re.fullmatch(r'[a-z][a-z0-9_]*', n) for n in names.values()):
        raise ValueError('Invalid or duplicate stable names')
    stage = (ROOT / 'tools/work/vector_icons/stage').resolve()
    assert stage.is_relative_to(ROOT / 'tools/work/vector_icons')
    if stage.exists(): shutil.rmtree(stage)
    resource, output = stage/'resource', stage/'roblox'
    resource.mkdir(parents=True); output.mkdir()
    groups = defaultdict(list)
    excluded = Counter()
    archive_bytes = (ROOT/SOURCE).read_bytes()
    assets = []
    with zipfile.ZipFile(io.BytesIO(archive_bytes)) as z:
        if len(z.namelist()) != len(set(z.namelist())):
            raise ValueError('Duplicate archive paths')
        for path in z.namelist():
            if not path.lower().endswith('.png'): continue
            key = logical(path)
            if key is None:
                excluded['non_outline_or_promotional'] += 1
                continue
            with Image.open(io.BytesIO(z.read(path))) as im:
                groups[key].append((im.width*im.height, path))
        next_id = max([int(n.rsplit('_',1)[1]) for n in names.values() if re.fullmatch(r'icon_\d+', n)] or [0])
        for key, candidates in sorted(groups.items()):
            if key not in names:
                next_id += 1; names[key] = f'icon_{next_id:04d}'
            name = names[key]
            _, path = max(candidates)
            raw = z.read(path)
            with Image.open(io.BytesIO(raw)) as src:
                im = src.convert('RGBA')
                if src.info.get('icc_profile'):
                    alpha = im.getchannel('A')
                    rgb = ImageCms.profileToProfile(im.convert('RGB'), ImageCms.ImageCmsProfile(io.BytesIO(src.info['icc_profile'])), ImageCms.createProfile('sRGB'), outputMode='RGB')
                    im = rgb.convert('RGBA'); im.putalpha(alpha)
            original = list(im.size)
            side = max(im.size)
            if side > 1024: raise ValueError(f'Unexpected oversized image: {path}')
            if im.getchannel('A').getextrema()[0] != 0: raise ValueError(f'No transparent background: {path}')
            square = Image.new('RGBA',(side,side))
            offset = ((side-im.width)//2,(side-im.height)//2)
            square.paste(im,offset)
            label = config.get('labels',{}).get(key)
            if not label:
                stem = key.rsplit('/',1)[1]
                if '/Chess ' in key:
                    stem = key.split('/')[-2] + ' ' + stem
                stem = re.sub(r'(?<=[a-z])(?=[A-Z])', ' ', stem)
                label = translate(stem,words)
            palette = colors(im)
            subject = re.sub(r'\d+', '', label).strip()
            keywords = list(dict.fromkeys([subject] + palette + config.get('keywords',{}).get(key,[])))
            if len(keywords)<3:
                raise ValueError(f'Need descriptive keywords: {key}: {keywords}')
            pnginfo = PngImagePlugin.PngInfo(); pnginfo.add(b'sRGB', b'\x00')
            square.save(resource/f'{name}.png', pnginfo=pnginfo)
            shutil.copyfile(resource/f'{name}.png',output/f'{name}.png')
            with Image.open(output/f'{name}.png') as check:
                check.load()
                assert check.mode=='RGBA' and check.size==(side,side) and check.info.get('srgb')==0
                assert check.tobytes()==square.tobytes()
            assets.append(dict(asset_id=f'{PACK}/{name}',name=name,display_name=label,keywords=keywords,
                category=CATEGORIES[key.split('/')[0]],source=path,source_key=key,source_sha256=digest(raw),
                source_variants=sorted(p for _,p in candidates),source_dimensions=original,padding_offset=list(offset),
                preview=f'resource/image/{PACK}/{name}.png', output=f'roblox/image/{PACK}/{name}.png',
                dimensions=[side,side],style='outline',color_space='sRGB',colors=palette,
                output_sha256=digest((output/f'{name}.png').read_bytes())))
    catalog = dict(pack=PACK,kind='image',title='描边彩色游戏图标',source=SOURCE,source_sha256=digest(archive_bytes),
        tool='tools/image/parsers/vector_icons.py',usage='在浏览页挑选 PNG，复制到游戏工程 core/res/assets/，由游戏上传；彩色版保持 ImageColor3 为白色。',
        selection=dict(style='outline',colors='all',mask=False,size='largest_original',square='transparent_padding'),
        statistics=dict(selected=len(assets),size_variants_removed=sum(len(g)-1 for g in groups.values()),excluded=dict(excluded)),assets=assets)
    dump(stage/'catalog.json',catalog); dump(stage/'config.json',config)
    assert len(list(resource.glob('*.png')))==len(assets)==len(list(output.glob('*.png')))
    publish(dirs=[(resource,ROOT/f'resource/image/{PACK}'),(output,ROOT/f'roblox/image/{PACK}')],
            files=[(stage/'catalog.json',ROOT/f'catalog/{PACK}.json'),(stage/'config.json',CONFIG)])
    build()
    print(json.dumps(catalog['statistics']))


if __name__ == '__main__':
    main()
