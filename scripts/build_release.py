"""Build one reviewed evaluation ZIP from source, never from existing output files."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from atlas import __version__
from atlas.extended import write_zip

SOURCE_DIRS = ('atlas', 'tests', 'scripts', 'examples', 'scenarios')
ROOT_FILES = ('.gitignore', 'pyproject.toml', 'run-demo.bat', 'LICENSE')
HISTORICAL = ('validation/ireland/catalog.json', 'validation/ireland/retrieval.json',
              'validation/real-data-summary.json')


def source_files(root):
    files = set(root.glob('*.md'))
    files.update(root / name for name in ROOT_FILES + HISTORICAL)
    for folder in SOURCE_DIRS:
        files.update(p for p in (root / folder).rglob('*') if p.is_file()
                     and '__pycache__' not in p.parts and p.suffix != '.pyc')
    files.discard(root / 'examples/catalog-reviewed.json')
    return sorted(files)


def invoke(root, *args):
    subprocess.run([sys.executable, *args], cwd=root, check=True)


def build(output):
    with tempfile.TemporaryDirectory(prefix='atlas-release-') as td:
        stage = Path(td) / 'data-suitability-atlas'; stage.mkdir()
        sources = source_files(ROOT)
        for path in sources:
            target = stage / path.relative_to(ROOT)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, target)
        # Detect stale fixtures instead of silently publishing a different data snapshot.
        fixture_bytes = {p.relative_to(stage): p.read_bytes() for p in (stage / 'scenarios').rglob('*') if p.is_file()}
        invoke(stage, 'scripts/build_fixtures.py')
        regenerated = {p.relative_to(stage): p.read_bytes() for p in (stage / 'scenarios').rglob('*') if p.is_file()}
        if regenerated != fixture_bytes:
            raise ValueError('Fixtures differ from their builder; regenerate and review them before release')
        invoke(stage, '-m', 'unittest', 'discover', '-s', 'tests', '-q')
        invoke(stage, '-m', 'atlas', 'benchmarks')
        invoke(stage, '-m', 'atlas', 'demo')
        invoke(stage, '-m', 'atlas', 'verify-bundle', 'output/replay-bundle.zip')
        invoke(stage, '-m', 'atlas', 'review', '--catalog', 'examples/catalog-secondary.json',
               '--review', 'examples/review-example.json', '--output', 'examples/catalog-reviewed.json')
        invoke(stage, '-m', 'atlas', 'evaluate', '--requirements', 'examples/requirements.json',
               '--catalog', 'examples/catalog-reviewed.json', '--output', 'validation/reviewed')
        invoke(stage, 'scripts/export_preview.py')
        invoke(stage, 'scripts/check_outputs.py')
        # Plain-text companion exposes code and evidence to tools that cannot open ZIP members.
        text_files = [stage / p.relative_to(ROOT) for p in sources]
        text_files += sorted((stage / 'output').rglob('*.json'))
        text_files += sorted((stage / 'output').rglob('*.html'))
        audit = ['DATA SUITABILITY ATLAS ' + __version__ + '\nExact UTF-8 source and generated report text.\n']
        for path in text_files:
            audit.append('\n===== ' + path.relative_to(stage).as_posix() + ' =====\n' + path.read_text(encoding='utf-8'))
        (stage / 'AUDIT-SOURCE.txt').write_text('\n'.join(audit), encoding='utf-8')
        blobs = {p.relative_to(stage).as_posix(): p.read_bytes() for p in sorted(stage.rglob('*'))
                 if p.is_file() and '__pycache__' not in p.parts and p.suffix != '.pyc'}
        manifest = {name: hashlib.sha256(raw).hexdigest() for name, raw in blobs.items()}
        blobs['RELEASE-MANIFEST.json'] = json.dumps(manifest, sort_keys=True, indent=2).encode()
        output.parent.mkdir(parents=True, exist_ok=True)
        write_zip(output, {'data-suitability-atlas/' + name: raw for name, raw in blobs.items()})
    with ZipFile(output) as archive:
        if archive.testzip() is not None:
            raise ValueError('Release archive CRC verification failed')
        for name, expected in manifest.items():
            if hashlib.sha256(archive.read('data-suitability-atlas/' + name)).hexdigest() != expected:
                raise ValueError('Release archive digest mismatch: ' + name)
    print(f'Created {output}: {len(blobs)} files; all manifest hashes verified')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=ROOT / 'dist' / f'Data-Suitability-Atlas-v{__version__}.zip')
    args = parser.parse_args()
    build(args.output.resolve())
