"""Read-only repository health check for game_resource.

usage:
    python tools/check_repo.py [--strict] [--skip-local-builds]

Checks:
  1. catalog/*.json schema, unique/valid names, >=3 keywords per asset, and referenced files
  2. category translations in tools/build_browse.py (CATEGORY_ZH)
  3. source/ top-level kinds, unfinished downloads, and tools/browse_hidden.json entries
  4. documentation links and conventions.html parser table consistency
  5. Git / LFS hygiene (tracked-but-ignored files, large non-LFS binaries, projected clean repo size)

Never modifies repository files. Exits 1 on any ERROR (or WARN when --strict is set).
"""
import argparse
import json
import os
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VALID_KINDS = {'model', 'image', 'vfx', 'lighting', 'texture', 'audio', 'animation'}
UNFINISHED_SUFFIXES = ('.baiduyun.p.downloading', '.baiduyun.downloading', '.crdownload', '.part')
LARGE_BIN_EXTS = {'.fbx', '.blend', '.unitypackage', '.rbxl', '.webp', '.zip', '.7z', '.rar'}
LARGE_NON_LFS_BYTES = 5 * 1024 * 1024  # 5 MiB


def load_category_zh():
    text = (ROOT / 'tools/build_browse.py').read_text(encoding='utf-8')
    block = text.split('CATEGORY_ZH = {', 1)[1].split('}', 1)[0]
    return set(re.findall(r"'([A-Za-z]+)':", block))


def parse_conventions_parsers():
    text = (ROOT / 'conventions.html').read_text(encoding='utf-8')
    sec = text.split('<h3>现有解析器</h3>', 1)[1].split('</table>', 1)[0]
    rows = []
    for m in re.finditer(r'<tr><td><code>([a-z0-9_]+)</code></td><td>([a-z]+)</td><td>(.*?)</td>', sec):
        rows.append((m.group(1), m.group(2), '未发布产物' in m.group(3)))
    return rows


def is_local_model_fbx(rel_path):
    p = Path(rel_path)
    return len(p.parts) >= 3 and p.parts[0] == 'roblox' and p.parts[1] == 'model' and p.suffix.lower() == '.fbx'


def main():
    ap = argparse.ArgumentParser(description='Read-only repository health check')
    ap.add_argument('--strict', action='store_true', help='exit non-zero on warnings too')
    ap.add_argument('--skip-local-builds', action='store_true',
                    help='do not fail when locally-rebuilt ignored outputs (e.g. roblox/model/**/*.fbx) are absent')
    args = ap.parse_args()

    errors = []
    warnings = []
    infos = []

    def err(msg):
        errors.append(msg)

    def warn(msg):
        warnings.append(msg)

    def info(msg):
        infos.append(msg)

    # 1. Catalogs & category translations
    cat_zh = load_category_zh()
    catalog_paths = sorted((ROOT / 'catalog').glob('*.json'))
    if not catalog_paths:
        err('catalog/ 中没有任何 .json 文件')

    all_asset_ids = set()
    catalog_packs = {}
    untranslated_ascii_cats = Counter()
    non_ascii_cats = Counter()
    total_assets = 0
    skipped_local_fbx = 0

    for cp in catalog_paths:
        try:
            data = json.loads(cp.read_text(encoding='utf-8'))
        except Exception as e:
            err(f'{cp.relative_to(ROOT).as_posix()}: JSON 解析失败 ({e})')
            continue

        pack = data.get('pack')
        kind = data.get('kind')
        if pack != cp.stem:
            err(f'{cp.name}: pack={pack!r} 与文件名 {cp.stem!r} 不一致')
        if kind not in VALID_KINDS:
            err(f'{cp.name}: 未知 kind={kind!r}（允许：{sorted(VALID_KINDS)}）')
        for req in ('pack', 'kind', 'title', 'source', 'tool', 'usage', 'assets'):
            if req not in data or data[req] in (None, ''):
                err(f'{cp.name}: 缺少顶层字段 {req}')

        catalog_packs[cp.stem] = kind

        for path_key in ('source', 'tool'):
            val = data.get(path_key)
            if val and not (ROOT / val).exists():
                err(f'{cp.name}: {path_key} 路径不存在: {val}')

        assets = data.get('assets', [])
        total_assets += len(assets)
        seen_names = set()
        bad_kw = 0
        missing_refs = []

        for a in assets:
            name = a.get('name', '')
            asset_id = a.get('asset_id', '')
            if not re.fullmatch(r'[a-z0-9_]+', name):
                err(f'{cp.name}: 非法素材名 {name!r}')
            if name in seen_names:
                err(f'{cp.name}: 重复素材名 {name!r}')
            seen_names.add(name)

            expected_id = f'{pack}/{name}'
            if asset_id != expected_id:
                err(f'{cp.name}: asset_id={asset_id!r} 应为 {expected_id!r}')
            all_asset_ids.add(asset_id)

            for req in ('display_name', 'category', 'source', 'preview'):
                if not a.get(req):
                    err(f'{cp.name}/{name}: 缺少必填字段 {req}')

            kws = a.get('keywords')
            if not isinstance(kws, list) or len(kws) < 3:
                bad_kw += 1

            cat = a.get('category', '')
            if cat:
                parts = cat.split('/')
                if not cat.isascii() or len(parts) != 2:
                    non_ascii_cats[f'{cp.stem}:{cat}'] += 1
                else:
                    for seg in parts:
                        if seg not in cat_zh:
                            untranslated_ascii_cats[cat] += 1
                            break

            ref_paths = []
            for k in ('preview', 'output', 'output_vc', 'icon'):
                if a.get(k):
                    ref_paths.append((k, a[k]))
            for c_path in a.get('companions') or []:
                ref_paths.append(('companions', c_path))
            for anim in a.get('animations') or []:
                if isinstance(anim, dict):
                    if anim.get('output'):
                        ref_paths.append(('animations.output', anim['output']))
                    if anim.get('preview'):
                        ref_paths.append(('animations.preview', anim['preview']))

            for field, rel_path in ref_paths:
                if not (ROOT / rel_path).exists():
                    if args.skip_local_builds and is_local_model_fbx(rel_path):
                        skipped_local_fbx += 1
                    else:
                        missing_refs.append((name, field, rel_path))

        if bad_kw:
            err(f'catalog/{cp.name}: {bad_kw}/{len(assets)} 件素材缺少关键词或少于 3 个（违反 conventions.html §5）')
        if missing_refs:
            sample = ', '.join(f'{n}.{k}={p}' for n, k, p in missing_refs[:3])
            err(f'catalog/{cp.name}: {len(missing_refs)} 处引用文件不存在（示例：{sample}）')

    if untranslated_ascii_cats:
        err(f'tools/build_browse.py CATEGORY_ZH 缺少英文分类翻译: {dict(untranslated_ascii_cats)}')
    if non_ascii_cats:
        packs_with_zh = sorted({k.split(':', 1)[0] for k in non_ascii_cats})
        warn(f'部分包直接使用中文 category（未走英文大类/小类 + CATEGORY_ZH）: {packs_with_zh}（共 {len(non_ascii_cats)} 个分类）')

    info(f'已检查 {len(catalog_paths)} 个 catalog，共 {total_assets} 件素材'
         + (f'（跳过 {skipped_local_fbx} 个本地重建 FBX 检查）' if skipped_local_fbx else ''))

    # 2. source/ structure & unfinished downloads & browse_hidden.json
    source_dir = ROOT / 'source'
    if source_dir.exists():
        for entry in sorted(source_dir.iterdir()):
            if entry.is_dir() and entry.name not in VALID_KINDS:
                err(f'source/{entry.name}/ 不是 conventions.html §2 登记的类型（允许：{sorted(VALID_KINDS)}）')
        unfinished = []
        for dp, _, fns in os.walk(source_dir, followlinks=False):
            for fn in fns:
                if fn.lower().endswith(UNFINISHED_SUFFIXES):
                    unfinished.append(Path(dp, fn).relative_to(ROOT).as_posix())
        if unfinished:
            err(f'source/ 中存在 {len(unfinished)} 个未下载完的残留文件（示例：{unfinished[:3]}）')

    hidden_path = ROOT / 'tools/browse_hidden.json'
    if hidden_path.exists():
        hidden_data = json.loads(hidden_path.read_text(encoding='utf-8'))
        stale_hidden = [aid for aid in hidden_data.get('hidden', []) if aid not in all_asset_ids]
        if stale_hidden:
            warn(f'tools/browse_hidden.json 包含 {len(stale_hidden)} 个不存在的素材 ID: {stale_hidden[:5]}')

    # 3. Docs & conventions parser table
    table_entries = {pack: (kind, unpublished) for pack, kind, unpublished in parse_conventions_parsers()}
    for pack in sorted(catalog_packs):
        if pack not in table_entries:
            err(f'conventions.html §3 现有解析器表未登记 catalog/{pack}.json')
    for pack, (kind, unpublished) in sorted(table_entries.items()):
        if pack not in catalog_packs and not unpublished:
            warn(f'conventions.html §3 登记了 {pack} ({kind})，但没有对应的 catalog/{pack}.json')

    doc_files = [ROOT / p for p in ('readme.html', 'index.html', 'conventions.html', 'tools/readme.html', 'roblox/readme.html')]
    href_re = re.compile(r'href="([^"]+)"')
    for doc in doc_files:
        if not doc.exists():
            continue
        text = doc.read_text(encoding='utf-8')
        for href in href_re.findall(text):
            if href.startswith(('#', 'http://', 'https://', 'mailto:')):
                continue
            target_str = href.split('#', 1)[0]
            if not target_str or target_str == 'browse.html':
                continue
            target = (doc.parent / target_str).resolve()
            if not target.exists():
                err(f'{doc.relative_to(ROOT).as_posix()}: 死链 href="{href}"')

    # 4. Git / LFS hygiene
    if (ROOT / '.git').exists():
        r_ls = subprocess.run(['git', 'ls-files', '-z'], cwd=ROOT, capture_output=True)
        r_lfs = subprocess.run(['git', '-c', 'core.quotepath=false', 'lfs', 'ls-files', '-n'], cwd=ROOT, capture_output=True, text=True, encoding='utf-8')
        if r_ls.returncode == 0:
            tracked = [p for p in r_ls.stdout.decode('utf-8').split('\0') if p]
            lfs_set = set(r_lfs.stdout.splitlines()) if r_lfs.returncode == 0 else set()

            # Tracked files now matching .gitignore (--no-index checks rules even for already-tracked paths;
            # -z avoids Windows CRLF translation breaking --stdin matching)
            r_ign = subprocess.run(
                ['git', 'check-ignore', '--no-index', '--stdin', '-z'],
                cwd=ROOT, input=('\0'.join(tracked) + '\0').encode('utf-8'),
                capture_output=True
            )
            tracked_but_ignored = set(p for p in r_ign.stdout.decode('utf-8').split('\0') if p) if r_ign.returncode in (0, 1) else set()
            if tracked_but_ignored:
                ign_sz = sum((ROOT / f).stat().st_size for f in tracked_but_ignored if (ROOT / f).exists())
                warn(f'当前 Git 索引中仍有 {len(tracked_but_ignored)} 个已被 .gitignore 忽略的文件（共 {ign_sz/1024/1024:.1f} MB），尚未取消追踪或重建历史')

            # Check remaining files that WOULD stay in a clean repo
            clean_normal_bytes = 0
            clean_lfs_bytes = 0
            clean_lfs_count = 0
            clean_normal_count = 0
            large_non_lfs = []
            for f in tracked:
                if f in tracked_but_ignored:
                    continue
                fp = ROOT / f
                if not fp.exists() or fp.is_symlink():
                    continue
                sz = fp.stat().st_size
                if f in lfs_set:
                    clean_lfs_bytes += sz
                    clean_lfs_count += 1
                else:
                    clean_normal_bytes += sz
                    clean_normal_count += 1
                    if sz >= LARGE_NON_LFS_BYTES or fp.suffix.lower() in LARGE_BIN_EXTS:
                        large_non_lfs.append((sz, f))

            if large_non_lfs:
                large_non_lfs.sort(reverse=True)
                sample = ', '.join(f'{f} ({s/1024/1024:.1f} MB)' for s, f in large_non_lfs[:5])
                warn(f'有 {len(large_non_lfs)} 个非 LFS 大/重型二进制文件将被普通 Git 追踪（示例：{sample}）')

            info(
                f'按当前 .gitignore + .gitattributes 规则预估干净仓库体积：'
                f'普通 Git 约 {clean_normal_bytes/1024/1024:.1f} MB（{clean_normal_count:,} 文件），'
                f'LFS 约 {clean_lfs_bytes/1024/1024:.1f} MB（{clean_lfs_count:,} 文件）'
            )

    # Report
    print('=== INFO ===')
    for m in infos:
        print(f'  [OK] {m}')
    if warnings:
        print(f'\n=== WARNINGS ({len(warnings)}) ===')
        for m in warnings:
            print(f'  [WARN] {m}')
    if errors:
        print(f'\n=== ERRORS ({len(errors)}) ===')
        for m in errors:
            print(f'  [ERR] {m}')
    else:
        print('\n=== ERRORS (0) ===')

    if errors or (args.strict and warnings):
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
