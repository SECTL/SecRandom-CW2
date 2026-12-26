import argparse
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parent


def build(sdk):
    version = json.loads((ROOT / 'cwplugin.json').read_text('utf-8'))['version']
    package = ROOT / 'out' / f'SecRandom-ClassWidgets2-{version}.cwplugin'
    package.parent.mkdir(exist_ok=True)
    with ZipFile(package, 'w', ZIP_DEFLATED) as archive:
        for name in ('cwplugin.json', 'QuickDraw.qml', 'main.py', 'LICENSE'):
            archive.write(ROOT / name, name)
        for name in ('__init__.py', 'client.py'):
            archive.write(sdk / 'bindings/python/secrandom_integration' / name,
                          f'libs/secrandom_integration/{name}')
    return package


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--sdk', type=Path, default=ROOT.parent / 'SecRandom-Integration-SDK')
    print(build(parser.parse_args().sdk))
