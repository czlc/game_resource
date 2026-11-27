"""Build catalog/<pack>.json and resource/vfx/<pack>/previews/ for a Roblox VFX pack, and check that
every effect exports as .rbxm. Same for every pack; folder rules in conventions.html.

usage: python tools/vfx/build_catalog.py PACK [--partial]  build everything and the browse page;
                                                          --partial allows effects not yet recorded
       python tools/vfx/build_catalog.py PACK --items       print the recording list for Stager.run
       python tools/vfx/build_catalog.py PACK --items --missing   only effects not yet recorded

Inputs (see tools/vfx/readme.html):
- tools/vfx/packs/<pack>.json: source, usage, hand markers by ref ("environment" scene
  effect, "exclude" not an effect, "light" record on a light backdrop; combine with "+"), and
  "names": the asset name of every ref ever given one. Names never change and are never reused: a
  new effect gets the next free number of its category's prefix; an excluded or re-classified
  effect keeps its name (reserved). Written back by this tool.
- tools/work/<pack>/metrics.json: S.metrics() of every root from Studio, in parser order:
  [{"i", "ref", ...metrics}].
- tools/work/<pack>/rec/<i>.webp and <i>.json: previews and their sidecars from record.py. A
  recording is used for the effect whose ref its sidecar names, and only if its source_sha256 is
  the current source file's; anything else counts as not recorded (a stale preview is never shown
  for another effect, or for a changed one).
- catalog/<pack>.json (the previous one): the published names, the first time names are fixed.

Everything is built into tools/work/<pack>/stage/ and checked first: every listed effect has a
preview (unless --partial) and exports as an .rbxm whose emitters match the measurements. Only then
are resource/vfx/<pack>/previews/ and catalog/<pack>.json replaced at once (tools/publish.py); on
any failure the previous outputs stay as they were and the exit code is 1.
The .rbxm files are not kept: they come from the source in a second, so the browse page server
makes one when it is downloaded (export_one). Both use tools/vfx/export_rbxm.luau run with Lune
(LUNE env var, ~/bin/lune/lune.exe, or lune on PATH); without Lune the build fails.

Categories follow how an effect emits (tools/vfx/stager.lua), never an intended use:
  Point        emitters on Attachments gathered at one spot; effects worn by a character too,
               tagged 带示范角色
  Area         emitters on a Part, or attachments spread across a Part
  Beam         a Beam joining two points over 40 studs apart
  Environment  marked "environment"
Left out: "exclude" markers, and anything with no particle emitter, Beam or Trail.
Tags: 单层 (one or two emitters and nothing else), 爆发型 (fired by :Emit), and performance notes.
Plain Python; runs build_browse.py at the end.
"""
import colorsys, hashlib, json, os, re, runpy, shutil, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
GROUPS = {  # category -> (name prefix, catalog category, Chinese)
    'point': ('point', 'VFX/Point', '点状特效'), 'area': ('area', 'VFX/Area', '区域特效'),
    'beam': ('beam', 'VFX/Beam', '光束'), 'environment': ('env', 'VFX/Environment', '环境'),
}
LONG_LIFE = 2.0  # seconds; particles living longer get the long warm-up

# Generic English VFX vocabulary -> Chinese keywords (pack-agnostic, see conventions.html §3 & §5)
VFX_LEXICON = {
    'absorb': ['吸收', '聚气'], 'aura': ['光环', '气场'], 'auras': ['光环', '气场'],
    'beam': ['光束', '射线'], 'blast': ['冲击波', '爆破'], 'blasts': ['冲击波', '爆破'],
    'brazier': ['火盆', '燃烧'], 'cloud': ['云雾', '云团'], 'cyberpunk': ['赛博', '科技'],
    'dark': ['暗影', '黑暗'], 'dragon': ['龙', '龙息'], 'dust': ['微尘', '光尘'],
    'electric': ['电流', '雷电'], 'energy': ['能量'], 'explosion': ['爆炸', '爆破'],
    'field': ['力场', '结界'], 'fire': ['火焰', '火'], 'flame': ['火焰', '烈焰'],
    'fog': ['雾气', '迷雾'], 'force': ['力场', '护盾'], 'frost': ['冰霜', '寒冰'],
    'glow': ['发光', '微光'], 'ground': ['地面'], 'heal': ['治疗', '恢复'],
    'ice': ['冰', '冰霜'], 'impact': ['受击', '冲击'], 'impacts': ['受击', '冲击'],
    'ki': ['气功', '能量波'], 'lava': ['熔岩', '岩浆'], 'leaves': ['落叶', '树叶'],
    'light': ['光芒', '光'], 'lightning': ['闪电', '雷电', '电'], 'magic': ['魔法'],
    'poison': ['毒', '毒雾'], 'portal': ['传送门', '空间门'], 'portals': ['传送门', '空间门'],
    'rain': ['雨', '降雨'], 'ripple': ['波纹', '涟漪'], 'ripples': ['波纹', '涟漪'],
    'rock': ['岩石', '碎石'], 'rocks': ['岩石', '碎石'], 'shield': ['护盾', '防护罩'],
    'slash': ['斩击', '剑气'], 'smoke': ['烟雾', '烟尘'], 'snow': ['雪', '雪花'],
    'spark': ['火花', '火星'], 'sparks': ['火花', '火星'], 'spell': ['施法', '魔法'],
    'spellcasting': ['施法', '魔法'], 'sphere': ['球体', '光球'], 'splash': ['飞溅', '水花'],
    'star': ['星星', '星光'], 'storm': ['风暴', '雷暴'], 'sunshine': ['阳光', '圣光'],
    'surge': ['电涌', '雷电'], 'swirl': ['漩涡', '旋风'], 'swirls': ['漩涡', '旋风'],
    'sword': ['剑', '武器附魔'], 'thunder': ['雷电', '闪电'], 'tree': ['树木'],
    'water': ['水', '水流'], 'waterfall': ['瀑布', '水流'], 'weather': ['天气'],
    'wind': ['风', '气流'],
}


def auto_keywords(ref, colour, m, notes, blend):
    """Derive generic Chinese keywords from source name tokens, colour and measured mechanics."""
    kws = []
    # Translate generic English terms from the source path
    for tok in re.findall(r'[A-Za-z]+', ref.lower()):
        for w in VFX_LEXICON.get(tok, ()):
            if w not in kws:
                kws.append(w)
    if colour:
        c = colour + '色'
        if c not in kws:
            kws.append(c)
    if m.get('bursts'):
        kws.append('爆发')
    elif m.get('liveParticles', 0) > 0:
        kws.append('持续')
    if m.get('beams', 0) > 0:
        kws.extend(['光束', '射线'])
    if m.get('trails', 0) > 0:
        kws.append('拖尾')
    if blend == 'additive':
        kws.append('发光')
    if m.get('humanoid'):
        kws.extend(['角色', '环绕'])
    return kws


def merge_keywords(manual, auto):
    out, seen = [], set()
    for w in list(manual or ()) + list(auto or ()):
        w = str(w).strip()
        if w and w not in seen:
            seen.add(w)
            out.append(w)
    return out

def find_lune():
    for c in (os.environ.get('LUNE'), str(Path.home() / 'bin/lune/lune.exe'), shutil.which('lune')):
        if c and Path(c).exists():
            return c

def export_rbxm(cfg, catalog_path, out):
    lune = find_lune()
    if not lune:
        sys.exit('FAILED: Lune not found, cannot export .rbxm (set LUNE or put lune on PATH)')
    r = subprocess.run([lune, 'run', str(ROOT / 'tools/vfx/export_rbxm.luau'), str(ROOT / cfg['source']),
                        str(catalog_path), str(out)])
    if r.returncode != 0:
        sys.exit('FAILED: .rbxm export reported missing or mismatched effects (see above)')

def export_one(pack, name, out_dir):
    """Export one catalogued effect as out_dir/<name>.rbxm, for a download; returns its path.
    Refuses when the source file is no longer the version the catalog (and its previews) was built
    from: the download must be the effect the page shows."""
    cfg = json.loads((ROOT / 'tools/vfx/packs' / f'{pack}.json').read_text(encoding='utf-8'))
    catalog = json.loads((ROOT / 'catalog' / f'{pack}.json').read_text(encoding='utf-8'))
    if catalog.get('source_sha256') != source_sha256(cfg):
        raise RuntimeError(f'源包已更新，与浏览页的预览不是同一版本；请先重新构建：python tools/vfx/build_catalog.py {pack}')
    lune = find_lune()
    if not lune:
        raise RuntimeError('找不到 Lune，无法生成 rbxm（设置 LUNE 环境变量或把 lune 放进 PATH）')
    r = subprocess.run([lune, 'run', str(ROOT / 'tools/vfx/export_rbxm.luau'), str(ROOT / cfg['source']),
                        str(ROOT / 'catalog' / f'{pack}.json'), str(out_dir), name],
                       capture_output=True, text=True, encoding='utf-8', errors='replace')
    out = Path(out_dir) / f'{name}.rbxm'
    if r.returncode != 0 or not out.exists():
        raise RuntimeError('rbxm 导出失败：' + (r.stdout + r.stderr).strip()[-500:])
    return out

def colour_word(rgb):
    if not rgb:
        return ''
    h, s, v = colorsys.rgb_to_hsv(*(c / 255 for c in rgb))
    if v < 0.2: return '黑'
    if s < 0.22: return '白' if v > 0.75 else '灰'
    deg = h * 360
    for limit, word in [(15, '红'), (40, '橙'), (70, '黄'), (160, '绿'), (200, '青'), (255, '蓝'), (290, '紫'), (340, '粉'), (361, '红')]:
        if deg < limit: return word

def emits(m):
    return m['particles'] + m['beams'] + m['trails'] > 0

def category(m, marks):
    if 'environment' in marks: return 'environment'
    if m['humanoid']: return 'point'
    return {'point': 'point', 'beam': 'beam'}.get(m['kind'], 'area')

def source_sha256(cfg):
    """Version of the pack's source file, stamped on every recording of it."""
    h = hashlib.sha256()
    with open(ROOT / cfg['source'], 'rb') as f:
        for block in iter(lambda: f.read(1 << 20), b''):
            h.update(block)
    return h.hexdigest()

def recordings(cfg, work):
    """ref -> sidecar of its recording, for recordings of the current source version only."""
    version = source_sha256(cfg)
    by_ref = {}
    for p in (work / 'rec').glob('*.json'):
        d = json.loads(p.read_text(encoding='utf-8'))
        if d.get('ref') and d.get('source_sha256') == version and (work / 'rec' / f"{d['index']:04d}.webp").exists():
            by_ref[d['ref']] = d
    return by_ref

def load(pack):
    cfg = json.loads((ROOT / 'tools/vfx/packs' / f'{pack}.json').read_text(encoding='utf-8'))
    work = ROOT / 'tools/work' / pack
    metrics = json.loads((work / 'metrics.json').read_text(encoding='utf-8'))
    return cfg, work, metrics, recordings(cfg, work)

def items_text(cfg, metrics, sidecars, only_missing=False):
    """Recording list: e environment, l light backdrop (marked, or found dark last time), w long warm-up.
    only_missing: just the effects with no recording of the current source version."""
    out = []
    for m in metrics:
        marks = set(cfg['markers'].get(m['ref'], '').split('+'))
        if 'exclude' in marks or not emits(m):
            continue
        if only_missing and m['ref'] in sidecars:
            continue
        dark = sidecars.get(m['ref'], {}).get('dark')
        code = ('e' if 'environment' in marks else '') + ('l' if 'light' in marks or dark else '') \
            + ('w' if m['maxLifetime'] > LONG_LIFE else '')
        out.append(f"{m['i']}{code}")
    return ','.join(out)

def assign_names(cfg, metrics, old_catalog):
    """ref -> name, stable across rebuilds (see the docstring)."""
    names = cfg.get('names')
    if names is None:  # first run with fixed names: start from the names already published
        names = {a['source']: a['name'] for a in (old_catalog or {}).get('assets', [])}
    used = {}
    for n in names.values():
        prefix, num = n.rsplit('_', 1)
        used[prefix] = max(used.get(prefix, 0), int(num))
    for m in metrics:
        marks = set(cfg['markers'].get(m['ref'], '').split('+'))
        if m['ref'] in names or 'exclude' in marks or not emits(m):
            continue
        prefix = GROUPS[category(m, marks)][0]
        used[prefix] = used.get(prefix, 0) + 1
        names[m['ref']] = f'{prefix}_{used[prefix]:03d}'
    return names

def main():
    pack = sys.argv[1]
    cfg, work, metrics, sidecars = load(pack)
    if '--items' in sys.argv:
        print(items_text(cfg, metrics, sidecars, only_missing='--missing' in sys.argv))
        return
    catalog_path = ROOT / 'catalog' / f'{pack}.json'
    old = json.loads(catalog_path.read_text(encoding='utf-8')) if catalog_path.exists() else None
    names = assign_names(cfg, metrics, old)

    stage = work / 'stage'
    shutil.rmtree(stage, ignore_errors=True)
    (stage / 'previews').mkdir(parents=True)
    (stage / 'rbxm').mkdir()
    assets, missing, meta_by_name = [], [], {}
    for m in metrics:
        marks = set(cfg['markers'].get(m['ref'], '').split('+'))
        if 'exclude' in marks or not emits(m):
            continue
        name = names[m['ref']]
        _, cat, zh = GROUPS[category(m, marks)]
        side = sidecars.get(m['ref'], {})
        colour = colour_word(side.get('rgb') or m.get('emitterColor'))
        notes = []
        if m['humanoid']: notes.append('带示范角色')
        if m['particles'] + m['beams'] + m['trails'] <= 2 and not m['meshes'] and not m['decals']: notes.append('单层')
        if m['bursts']: notes.append('爆发型')
        if m['maxRate'] >= 1000: notes.append('发射率极高')
        if m['maxLifetime'] >= 5: notes.append('粒子寿命长')
        if m['beams'] >= 20: notes.append('Beam 较多')
        if m['scripts']: notes.append('含脚本，编辑模式预览不完整')
        rec = work / 'rec' / f"{side['index']:04d}.webp" if side else None
        if rec:
            shutil.copy2(rec, stage / 'previews' / f'{name}.webp')
        else:
            missing.append(name)
        asset_id = f'{pack}/{name}'
        meta_by_name[name] = (m, colour, notes)
        assets.append({
            'asset_id': asset_id, 'name': name,
            'display_name': f'{colour}{"色" if colour else ""}{zh} {name.rsplit("_", 1)[1]}',
            'keywords': [],
            'category': cat,
            'source': m['ref'],  # path inside the source file, as the pack's parser writes it
            'work_index': m['i'],  # its row in tools/work/<pack>/metrics.json (this measurement session)
            'emission': m['kind'],
            'components': {'particles': m['particles'], 'beams': m['beams'], 'trails': m['trails'], 'meshes': m['meshes']},
            'mechanics': {k: m.get(k) for k in ('liveParticles', 'maxLifetime', 'maxSize', 'maxTravel', 'bursts',
                                                'followsHost', 'staysInWorld', 'hostSize', 'longestBeam')},
            'textures': m['textures'],
            'notes': notes,
            'preview': f'resource/vfx/{pack}/previews/{name}.webp' if rec else None,
        })
    if missing and '--partial' not in sys.argv:
        sys.exit(f'FAILED: {len(missing)} effects have no recording yet (e.g. {missing[:5]}); record them or pass --partial')
    # the source version everything here was built from; on-demand downloads check against it
    catalog = {'pack': pack, 'kind': 'vfx', 'title': cfg['title'], 'source': cfg['source'],
               'source_sha256': source_sha256(cfg),
               'tool': 'tools/vfx/readme.html', 'usage': cfg['usage'], 'assets': assets}
    staged_catalog = stage / 'catalog.json'
    staged_catalog.write_text(json.dumps(catalog, ensure_ascii=False, indent=2), encoding='utf-8')
    export_rbxm(cfg, staged_catalog, stage / 'rbxm')
    built = {p.stem for p in (stage / 'rbxm').glob('*.rbxm')}
    # blend mode from the effects themselves (LightEmission): additive ones need LightEmission = 1
    # wherever their textures are reused, or black texture backgrounds show as black squares
    values = json.loads((stage / 'rbxm' / '_blend.json').read_text(encoding='utf-8'))
    manual_kw = cfg.get('keywords', {})
    few_kw = []
    for a in assets:
        v = values.get(a['name']) or []
        a['blend'] = ('additive' if all(x >= 0.99 for x in v) else 'alpha' if all(x <= 0.01 for x in v) else 'mixed') if v else None
        m, colour, notes = meta_by_name[a['name']]
        a['keywords'] = merge_keywords(manual_kw.get(a['source']), auto_keywords(a['source'], colour, m, notes, a['blend']))
        if len(a['keywords']) < 3:
            few_kw.append(a['name'])
    if few_kw:
        sys.exit(f'FAILED: {len(few_kw)} effects have fewer than 3 keywords (e.g. {few_kw[:5]}); add them to tools/vfx/packs/{pack}.json')
    staged_catalog.write_text(json.dumps(catalog, ensure_ascii=False, indent=2), encoding='utf-8')
    lacking = [a['name'] for a in assets if a['name'] not in built]
    if lacking:
        sys.exit(f'FAILED: {len(lacking)} .rbxm not written (e.g. {lacking[:5]})')

    sys.path.insert(0, str(ROOT / 'tools'))
    from publish import publish
    # the pack config carries the name map: published with the outputs that use those names, so a
    # failure can never leave new names visible but unrecorded
    cfg['names'] = names
    staged_cfg = stage / 'pack.json'
    staged_cfg.write_text(json.dumps(cfg, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    publish(dirs=[(stage / 'previews', ROOT / 'resource/vfx' / pack / 'previews')],
            files=[(staged_catalog, catalog_path), (staged_cfg, ROOT / 'tools/vfx/packs' / f'{pack}.json')])
    shutil.rmtree(stage / 'rbxm', ignore_errors=True)  # checked; downloads are made on demand
    shutil.rmtree(ROOT / 'roblox/vfx' / pack / 'rbxm', ignore_errors=True)  # from before they were
    print('CATALOG', pack, len(assets), 'assets', 'missing previews:', len(missing))
    runpy.run_path(str(ROOT / 'tools/build_browse.py'))['build']()

if __name__ == '__main__':
    main()
