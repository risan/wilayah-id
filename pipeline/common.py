import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / 'raw'
DATA = ROOT / 'data'

VILLAGE_TYPES = {'1': 'kelurahan', '2': 'desa', '3': 'desa_adat'}


def key(name):
    """Reduce a name to its letters and digits, so that spelling variants compare equal."""
    return re.sub(r'[^a-z0-9]', '', name.lower())


def parent(code):
    return code.rsplit('.', 1)[0]


def level(code):
    return code.count('.')


def read_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False), encoding='utf-8')
