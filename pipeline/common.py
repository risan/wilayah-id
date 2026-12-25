import csv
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


def read_table(name):
    with open(DATA / f'{name}.csv', encoding='utf-8', newline='') as file:
        return list(csv.DictReader(file))


def save(path, content):
    """Write the whole file or nothing, because fetch.py never downloads a file again that exists."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + '.tmp')
    temporary.write_bytes(content)
    temporary.rename(path)


def write_json(path, value):
    save(Path(path), json.dumps(value, ensure_ascii=False).encode())
