"""Unity GUI Bundle 10 Styles -> PNG assets. See gui_bundle.html."""
import argparse
from collections import Counter, defaultdict
import gzip
import hashlib
import io
import json
from pathlib import Path
import re
import shutil
import sys
import tarfile

import yaml
from PIL import Image, ImageCms, PngImagePlugin

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT/'tools'))
from publish import publish
from build_browse import build

PACK = 'gui_bundle'
SOURCE = ROOT/'source/image/Unity GUI Bundle 10 Styles 2.0.2/2.0.2'
WORK = ROOT/'tools/work/gui_bundle'
CONFIG = ROOT/'tools/image/packs/gui_bundle.json'
STYLES = {
    'GUI - BlueSky': ('blue_sky','蓝天'),
    'GUI - Casual Fantasy': ('casual_fantasy','休闲奇幻'),
    'GUI - Mono Round': ('mono_round','单色圆润'),
    'GUI - Simple Round': ('simple_round','简约圆润'),
    'GUI - The Stone': ('the_stone','石质'),
    'GUI - Yellow Kid': ('yellow_kid','童趣黄色'),
    'GUI Pro - Casual Game': ('casual_game','休闲游戏'),
    'GUI Pro - Fantasy RPG': ('fantasy_rpg','奇幻角色扮演'),
    'GUI Pro - Simple Casual': ('simple_casual','简约休闲'),
    'GUI Pro - Survival Clean': ('survival_clean','生存简洁'),
}


def sha(data): return hashlib.sha256(data).hexdigest()


def dump(path, value):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf8')


def style_for(package):
    matches=[v for k,v in STYLES.items() if package.startswith(k+' ')]
    if len(matches)!=1: raise ValueError('Unknown style: '+package)
    return matches[0]


def scan_package(package, fingerprint):
    # Two sequential passes: original paths, then selected bytes. Never extract archive paths.
    paths={}
    with gzip.open(package,'rb') as g:
        with tarfile.open(fileobj=g,mode='r|') as t:
            for m in t:
                if m.name.endswith('/pathname'):
                    guid=m.name.split('/')[0]
                    if not re.fullmatch('[a-f0-9]{32}',guid): raise ValueError(m.name)
                    # These packages have a trailing newline + "00" in pathname entries.
                    paths[guid]=t.extractfile(m).read().decode('utf8').splitlines()[0]
        while g.read(1024*1024): pass  # validates gzip CRC and detects truncation
    keys={k for k,v in paths.items() if v.lower().endswith('.png') and re.search(r'/Sprites?/',v)}
    cache=WORK/'cache'/package.stem;cache.mkdir(parents=True,exist_ok=True)
    with gzip.open(package,'rb') as g:
        with tarfile.open(fileobj=g,mode='r|') as t:
            for m in t:
                bits=m.name.split('/')
                if len(bits)==2 and bits[0] in keys and bits[1] in ('asset','asset.meta'):
                    (cache/(bits[0]+('.png' if bits[1]=='asset' else '.meta'))).write_bytes(t.extractfile(m).read())
        while g.read(1024*1024): pass
    items=[]
    for guid in sorted(keys):
        png=cache/(guid+'.png');meta=cache/(guid+'.meta')
        with Image.open(png) as im:
            im.load();dims=list(im.size)
        d=yaml.load(meta.read_text(encoding='utf8'),Loader=yaml.CSafeLoader)['TextureImporter']
        items.append(dict(guid=guid,path=paths[guid],size=dims,sha256=sha(png.read_bytes()),meta_sha256=sha(meta.read_bytes()),
            sprite_mode=d.get('spriteMode'),border=d.get('spriteBorder'),pivot=d.get('spritePivot'),
            sprites=d.get('spriteSheet',{}).get('sprites',[]),srgb=d.get('mipmaps',{}).get('sRGBTexture')))
    return dict(package=package.name,sha256=fingerprint,items=items)


def load_sources():
    packages=sorted(SOURCE.glob('*.unitypackage'))
    if len(packages)!=10 or len({style_for(p.name)[0] for p in packages})!=10:
        raise ValueError('Expected all ten distinct completed style packages')
    manifest=WORK/'scanned.json'
    old={r['package']:r for r in json.loads(manifest.read_text(encoding='utf8'))} if manifest.exists() else {}
    rows=[]
    for package in packages:
        fingerprint=sha(package.read_bytes());row=old.get(package.name)
        cache=WORK/'cache'/package.stem
        if row is not None and row['sha256']==fingerprint:
            try:
                for a in row['items']:
                    if sha((cache/(a['guid']+'.png')).read_bytes())!=a['sha256'] or sha((cache/(a['guid']+'.meta')).read_bytes())!=a['meta_sha256']:
                        raise ValueError('Cache mismatch')
            except (OSError, ValueError): row=None
        else: row=None
        if row is None: row=scan_package(package,fingerprint)
        rows.append(row);print('SOURCE',package.name,len(row['items']),flush=True)
    dump(manifest,rows)
    return rows


def logical(path):
    """Merge only known icon resolution folders; all colors, states, designs remain distinct."""
    rel=re.split(r'/Sprites?/',path,1)[1]
    parts=rel.split('/');result=[]
    icon_family=any(re.match(r'(Icon_(?:Picto|Item|Rune|Equip)Icons|ItemIcons)',p,re.I) for p in parts)
    for p in parts[:-1]:
        if icon_family:
            p=re.sub(r'_?\((?:x2|original|orginal)\)','',p,flags=re.I)
            if re.fullmatch(r'(?:32|64|128|256|512|1024|Original)',p,re.I): continue
            if re.fullmatch(r'(?:PictoIcon|ItemIcon|Icon_ItemIcon)_(?:32|64|128|256|512|large|small|middle)',p,re.I): continue
            p=re.sub(r'_(?:32|64|128|256|512|1024|180|240)$','',p,flags=re.I)
        result.append(p)
    stem=Path(parts[-1]).stem
    if icon_family:
        stem=re.sub(r'^(itemicon)_[lsm]_',r'\1_',stem,flags=re.I)
        stem=re.sub(r'^icon_(?:180|240)_','icon_',stem,flags=re.I)
    result.append(stem)
    # SurvivalClean Original files are equivalent to NoShadow, not Shadow.
    if 'GUI Pro-SurvivalClean/' in path and 'Icon_ItemIcons' in '/'.join(result) and not any(p.lower().startswith(('shadow','noshadow')) for p in result):
        result.insert(-1,'NoShadow')
    return '/'.join(result).lower()


def tokens(stem):
    stem=re.sub(r'([a-z])([A-Z])',r'\1 \2',stem)
    return re.findall(r'[A-Za-z]+|\d+',stem)


def category(path):
    s=path.lower()
    for words,label in [(('background','backimage'),'Graphic/Background'),(('countryflag','languageflag','icon_flag','icons_flag'),'Graphic/Flag'),
                        (('character','demo_play'),'Graphic/Illustration'),(('actiontext','action_text'),'UI/Text'),
                        (('button','/btn'),'UI/Button'),(('slider','sliders'),'UI/Bar'),(('popup',),'UI/Panel'),
                        (('frame',),'UI/Frame'),(('label','ribbon','title'),'UI/Banner'),(('rune','equip','itemicon','item_icon'),'Icon/Item')]:
        if any(w in s for w in words): return label
    return 'Icon/UI' if 'icon' in s else 'UI/Decor'


def palette(im):
    thumb=im.copy();thumb.thumbnail((96,96));c=Counter()
    for n,(r,g,b,a) in thumb.getcolors(thumb.width*thumb.height):
        if a<128: continue
        hi,lo=max(r,g,b),min(r,g,b)
        if hi<65: word='黑色'
        elif lo>215: word='白色'
        elif hi-lo<28: word='灰色'
        elif r>g*1.25 and b>g*1.2: word='紫色' if b>r*.85 else '粉色'
        elif r>b*1.35 and g>b*1.3: word='棕色' if r<185 else ('黄色' if g>r*.8 else '橙色')
        elif r==hi: word='红色'
        elif g==hi: word='绿色' if b<g*.85 else '青色'
        else: word='蓝色'
        c[word]+=n
    return [w for w,n in c.most_common() if n>=sum(c.values())*.025]


def prepare_image(raw, rect, border):
    with Image.open(io.BytesIO(raw)) as src:
        im=src.convert('RGBA')
        if src.info.get('icc_profile'):
            alpha=im.getchannel('A')
            im=ImageCms.profileToProfile(im.convert('RGB'),ImageCms.ImageCmsProfile(io.BytesIO(src.info['icc_profile'])),ImageCms.createProfile('sRGB'),outputMode='RGB').convert('RGBA')
            im.putalpha(alpha)
    if rect:
        x,y,w,h=(int(rect[k]) for k in ('x','y','width','height'))
        if min(x,y)<0 or w<=0 or h<=0 or x+w>im.width or y+h>im.height: raise ValueError('Sprite rect out of bounds')
        im=im.crop((x,im.height-y-h,x+w,im.height-y))
    original_size=list(im.size)
    l,b,r,t=(int(border.get(k,0)) for k in 'xyzw')
    if min(l,b,r,t)<0: raise ValueError('Invalid source border')
    # Unity scales opposing borders when their sum exceeds the sprite dimensions.
    if l+r>im.width:
        l=round(l*im.width/(l+r));r=im.width-l
    if t+b>im.height:
        t=round(t*im.height/(t+b));b=im.height-t
    adjusted_border=dict(x=l,y=b,z=r,w=t)
    seams=[]
    # Unity permits an empty stretch center. Insert a duplicated seam pixel for Roblox.
    if any((l,b,r,t)) and l+r==im.width:
        dst=Image.new('RGBA',(im.width+1,im.height))
        dst.paste(im.crop((0,0,l,im.height)),(0,0))
        col=min(max(l-1,0),im.width-1)
        dst.paste(im.crop((col,0,col+1,im.height)),(l,0))
        dst.paste(im.crop((l,0,im.width,im.height)),(l+1,0));im=dst;seams.append('x')
    if any((l,b,r,t)) and b+t==im.height:
        dst=Image.new('RGBA',(im.width,im.height+1))
        dst.paste(im.crop((0,0,im.width,t)),(0,0))
        row=min(max(t-1,0),im.height-1)
        dst.paste(im.crop((0,row,im.width,row+1)),(0,t))
        dst.paste(im.crop((0,t,im.width,im.height)),(0,t+1));im=dst;seams.append('y')
    pre_size=im.size
    if max(im.size)>1024: im.thumbnail((1024,1024),Image.Resampling.LANCZOS)
    sx,sy=im.width/pre_size[0],im.height/pre_size[1]
    sliced=None
    if any((l,b,r,t)):
        sliced=[l*sx,t*sy,(pre_size[0]-r)*sx,(pre_size[1]-b)*sy]
        if not (0<=sliced[0]<sliced[2]<=im.width and 0<=sliced[1]<sliced[3]<=im.height): raise ValueError('Invalid SliceCenter')
    return im,original_size,seams,sliced,adjusted_border


def sliced_preview(im, center):
    # Deterministic CPU reference rendering, with corners unchanged before thumbnailing.
    l,t,x2,y2=map(round,center);r,b=im.width-x2,im.height-y2
    if x2<=l or y2<=t:return im.copy()
    width=max(im.width,320);height=max(im.height,180)
    out=Image.new('RGBA',(width,height));xs=[0,l,x2,im.width];ys=[0,t,y2,im.height]
    dx=[0,l,width-r,width];dy=[0,t,height-b,height]
    for j in range(3):
        for i in range(3):
            if xs[i+1]>xs[i] and ys[j+1]>ys[j]:
                tile=im.crop((xs[i],ys[j],xs[i+1],ys[j+1])).resize((dx[i+1]-dx[i],dy[j+1]-dy[j]),Image.Resampling.BILINEAR)
                out.paste(tile,(dx[i],dy[j]))
    return out


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--check',action='store_true',help='Build stage and compare with published output; do not publish')
    args=ap.parse_args();rows=load_sources()
    words=json.loads(Path(__file__).with_name('gui_bundle_words.json').read_text(encoding='utf8'))
    config=json.loads(CONFIG.read_text(encoding='utf8')) if CONFIG.exists() else {'names':{},'keywords':{},'labels':{}}
    names=config['names'];used=set(names.values())
    if len(used)!=len(names) or any(not re.fullmatch('ui_[0-9]+',n) for n in used):raise ValueError('Invalid stable name mapping')
    next_id=max([int(n[3:]) for n in used] or [0]);groups=defaultdict(list)
    for row in rows:
        style,title=style_for(row['package'])
        for item in row['items']:
            if item['srgb']!=1: raise ValueError('Non-sRGB source needs explicit conversion: '+item['path'])
            if item['sprite_mode']==2:
                if not item['sprites']:raise ValueError('Missing sprite slicing data')
                sprites=item['sprites']
            elif item['sprite_mode'] in (0,1):sprites=[None]
            else:raise ValueError('Unknown sprite mode')
            for sprite in sprites:
                key=style+'/'+logical(item['path'])
                if len(sprites)>1:key+='/sprite/'+sprite['name']
                groups[key].append((row,item,sprite))
    available_groups=len(groups)
    included=config.get('include')
    if not included or len(included)!=200 or len(set(included))!=200:
        raise ValueError('Sample configuration must contain exactly 200 distinct source keys')
    if Counter(k.split('/')[0] for k in included)!=Counter({style:20 for style,_ in STYLES.values()}):
        raise ValueError('Sample configuration must contain 20 assets per style')
    missing=set(included)-groups.keys()
    if missing:raise ValueError('Selected source entries missing: '+str(sorted(missing)))
    groups={k:groups[k] for k in included}
    stage=(WORK/'stage').resolve()
    if not stage.is_relative_to(WORK.resolve()):raise ValueError('Unsafe stage path')
    if stage.exists():shutil.rmtree(stage)
    for sub in ('resource/previews','roblox'): (stage/sub).mkdir(parents=True,exist_ok=True)
    pnginfo=PngImagePlugin.PngInfo();pnginfo.add(b'sRGB',b'\x00');assets=[];excluded=[]
    for index,(key,candidates) in enumerate(sorted(groups.items())):
        row,item,sprite=max(candidates,key=lambda c:(c[1]['size'][0]*c[1]['size'][1],c[1]['path']))
        path=item['path'];style,title=style_for(row['package']);cache=WORK/'cache'/Path(row['package']).stem
        raw=(cache/(item['guid']+'.png')).read_bytes()
        border=(sprite['border'] if sprite else item['border']) or {}
        im,original_size,seams,slice_center,adjusted_border=prepare_image(raw,sprite['rect'] if sprite else None,border)
        if not im.getchannel('A').getbbox():excluded.append(dict(source=path,style=style,reason='fully_transparent'));continue
        if key not in names:next_id+=1;names[key]=f'ui_{next_id:05d}'
        name=names[key]
        ts=tokens(Path(path).stem)
        if sprite and len(item['sprites'])>1: ts+=tokens(sprite['name'])
        missing={t.lower() for t in ts if not t.isdigit() and t.lower() not in words}
        if missing:raise ValueError(f'Untranslated {path}: {sorted(missing)}')
        translated=[t if t.isdigit() else words[t.lower()] for t in ts]
        variants_text=[]
        parent=path.rsplit('/',1)[0].lower()
        for token,word in [('noshadow','无阴影'),('shadow','带阴影'),('dark','深色主题'),('light','浅色主题'),('custom','可定制')]:
            if token=='shadow' and 'noshadow' in parent: continue
            if token in parent: variants_text.append(word)
        label=config.get('labels',{}).get(key,''.join(translated)+(' · '+'、'.join(variants_text) if variants_text else ''))
        color=palette(im);shape='横向' if im.width>im.height*1.3 else ('纵向' if im.height>im.width*1.3 else '近方形')
        generic={'图标','物品','功能','示例','组合','图像','样式A','样式B','通用'}
        keywords=list(dict.fromkeys([w for w in translated if not w.isdigit() and w not in generic]+variants_text+color+[shape]+config.get('keywords',{}).get(key,[])))
        if len(keywords)<3:
            # Visible alpha is a useful distinguishing feature for monochrome assets.
            keywords.append('半透明' if im.getchannel('A').getextrema()[0]<255 else '不透明')
        if len(set(keywords))<3:raise ValueError('Need keywords: '+path)
        preview=sliced_preview(im,slice_center) if slice_center else im.copy();preview.thumbnail((256,256),Image.Resampling.LANCZOS)
        im.info.clear();preview.info.clear()  # prevent inherited ICC metadata from overriding explicit sRGB
        im.save(stage/f'resource/{name}.png',pnginfo=pnginfo)
        preview.save(stage/f'resource/previews/{name}.png',pnginfo=pnginfo)
        shutil.copyfile(stage/f'resource/{name}.png',stage/f'roblox/{name}.png')
        with Image.open(stage/f'roblox/{name}.png') as checked:
            checked.load()
            if checked.mode!='RGBA' or checked.info.get('srgb')!=0 or checked.tobytes()!=im.tobytes():raise ValueError('PNG verification failed: '+path)
        variants=[dict(path=i['path'],guid=i['guid'],sha256=i['sha256'],meta_sha256=i['meta_sha256'],dimensions=i['size']) for _,i,_ in sorted(candidates,key=lambda c:c[1]['path'])]
        settings=dict(ScaleType='Slice' if slice_center else 'Fit',ImageColor3=[1,1,1],BackgroundTransparency=1)
        if slice_center:settings.update(SliceCenter=slice_center,SliceScale=1)
        assets.append(dict(asset_id=f'{PACK}/{name}',name=name,display_name=label,keywords=keywords,category=category(path),
            style=style,style_name=title,source=row['package']+'::'+path,source_key=key,source_guid=item['guid'],source_sha256=item['sha256'],
            source_meta_sha256=item['meta_sha256'],source_variants=variants,source_dimensions=item['size'],sprite_rect=sprite['rect'] if sprite else None,
            source_border=border,adjusted_border=adjusted_border,source_pivot=sprite['pivot'] if sprite else item['pivot'],source_sprite=sprite['name'] if sprite else None,
            dimensions=list(im.size),crop_dimensions=original_size,inserted_center_seams=seams,colors=color,slice_center=slice_center,roblox_settings=settings,
            preview=f'resource/image/{PACK}/previews/{name}.png',resource=f'resource/image/{PACK}/{name}.png',output=f'roblox/image/{PACK}/{name}.png',
            output_sha256=sha((stage/f'roblox/{name}.png').read_bytes())))
        if index%250==0:print('BUILD',index,'/',len(groups),flush=True)
    catalog=dict(pack=PACK,kind='image',title='十种风格游戏界面',source=SOURCE.parent.relative_to(ROOT).as_posix(),tool='tools/image/parsers/gui_bundle.py',
        usage='按风格和用途筛选 PNG；九宫格组件使用每件记录的 roblox_settings。仅整理图像，不转换 Unity Prefab 布局或脚本。',
        source_packages=[dict(path=(SOURCE/r['package']).relative_to(ROOT).as_posix(),sha256=r['sha256'],style=style_for(r['package'])[0]) for r in rows],
        selection=dict(mode='representative_sample',per_style=20,styles='all',generated_masks=False,dimensions='largest_source_per_known_resolution_family',max_output_edge=1024),
        statistics=dict(source_images=sum(len(r['items']) for r in rows),available_groups=available_groups,assets=len(assets),size_variants_removed=sum(len(v)-1 for v in groups.values()),
                        sliced=sum(bool(a['slice_center']) for a in assets),seam_adjusted=sum(bool(a['inserted_center_seams']) for a in assets),empty=len(excluded)),
        excluded=excluded,assets=assets)
    dump(stage/'catalog.json',catalog);dump(stage/'config.json',config)
    if Counter(a['style'] for a in assets)!=Counter({style:20 for style,_ in STYLES.values()}):raise ValueError('Expected 20 exported PNGs per style')
    if len({a['asset_id'] for a in assets})!=len(assets):raise ValueError('Duplicate IDs')
    if len(list((stage/'roblox').glob('*.png')))!=len(assets):raise ValueError('Missing output')
    if args.check:
        for a in assets:
            if (ROOT/a['output']).read_bytes()!=(stage/'roblox'/f"{a['name']}.png").read_bytes():raise ValueError('Rebuild changed '+a['asset_id'])
        if (ROOT/f'catalog/{PACK}.json').read_bytes()!=(stage/'catalog.json').read_bytes() or CONFIG.read_bytes()!=(stage/'config.json').read_bytes():raise ValueError('Rebuild changed catalog or names')
        print('CHECK stable IDs and byte-identical outputs',len(assets),flush=True)
    else:
        publish(dirs=[(stage/'resource',ROOT/f'resource/image/{PACK}'),(stage/'roblox',ROOT/f'roblox/image/{PACK}')],
                files=[(stage/'catalog.json',ROOT/f'catalog/{PACK}.json'),(stage/'config.json',CONFIG)])
        build()
    print(json.dumps(catalog['statistics']),flush=True)


if __name__=='__main__':main()
