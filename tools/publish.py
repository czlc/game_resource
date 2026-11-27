"""Swap a pack's freshly built outputs into place, all or nothing.

Parsers build every output into a stage folder (tools/work/<pack>/stage/), check it, and only then
call publish(). The old outputs stay untouched until the stage is complete and checked; if any
swap fails (a file open in another program, a full disk), everything already swapped is put back,
so the previous version stays usable. See conventions.html.

    publish(dirs=[(stage_dir, target_dir), ...], files=[(stage_file, target_file), ...],
            carry=('readme.html',))

carry: file names to keep from the old target folders when the stage has none (hand-written notes
next to generated files). Plain Python; importable from Blender's Python too.
"""
import os
import shutil
import time
from pathlib import Path


def _delete(path: Path):
    if path.is_dir():
        shutil.rmtree(path)
    elif path.exists():
        path.unlink()


def _replace(src, dst, tries=6):
    """os.replace, retried: on Windows a virus scanner or the search indexer often holds a file for a
    moment, which makes renaming its folder fail with access denied."""
    for n in range(tries):
        try:
            return os.replace(src, dst)
        except PermissionError:
            if n == tries - 1:
                raise
            time.sleep(0.5)


def publish(dirs=(), files=(), carry=()):
    dirs = [(Path(s), Path(t)) for s, t in dirs]
    files = [(Path(s), Path(t)) for s, t in files]
    for stage, target in dirs + files:
        if not stage.exists():
            raise FileNotFoundError(f'stage output missing: {stage}')
    for stage, target in dirs:
        for name in carry:
            if (target / name).exists() and not (stage / name).exists():
                shutil.copy2(target / name, stage / name)
    swapped = []  # [stage, target, backup or None, moved in], in order
    try:
        for stage, target in dirs + files:
            target.parent.mkdir(parents=True, exist_ok=True)
            backup = target.with_name(target.name + '.old')
            _delete(backup)
            if target.exists():
                _replace(target, backup)
            else:
                backup = None
            step = [stage, target, backup, False]
            swapped.append(step)
            _replace(stage, target)
            step[3] = True
    except BaseException:
        # put every target back as it was before this call, including ones that did not exist:
        # a new output that was moved in goes back to its stage, then the old one is restored
        for stage, target, backup, moved in reversed(swapped):
            if moved and target.exists():
                _replace(target, stage)
            if backup is not None:
                _replace(backup, target)
        raise
    for _, _, backup, _ in swapped:
        if backup is not None:
            try:
                _delete(backup)
            except OSError as e:  # still in use; harmless, removed on the next run
                print('could not remove', backup, e)
