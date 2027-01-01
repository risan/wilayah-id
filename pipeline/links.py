"""Wikipedia, Wikidata and logo links for every province and regency."""

import html
import re
import urllib.parse

from common import RAW, ROOT, read_json

PUBLIC_LOGOS = ROOT / 'public' / 'logos'
LOGO_WIDTH = 320
WEBP_WIDTH = 160
WEBP_QUALITY = 82

# These articles are named differently from the Kemendagri name.
TITLE_OVERRIDES = {
    '15.04': 'Kabupaten Batang Hari',
    '19.71': 'Kota Pangkalpinang',
    '21.72': 'Kota Tanjungpinang',
    '62.71': 'Kota Palangka Raya',
    '71.09': 'Kabupaten Kepulauan Siau Tagulandang Biaro',
    '72.04': 'Kabupaten Tolitoli',
    '72.09': 'Kabupaten Tojo Una-Una',
    '74.72': 'Kota Baubau',
    '92.03': 'Kabupaten Fakfak',
}

# Three articles give the emblem in a form that the infobox parser cannot read.
LOGO_OVERRIDES = {
    '53.06': 'Lambang Kabupaten Flores Timur.jpg',
    '73': 'Coat of arms of South Sulawesi.svg',
    '81.02': 'Lambang Kabupaten Maluku Tenggara.gif',
}

IMAGE_KEYS = ('lambang', 'logo', 'image_shield', 'image_coat', 'coat_of_arms')
LOGO_PATTERN = re.compile(r'\|\s*(' + '|'.join(IMAGE_KEYS) + r')\s*=\s*([^|\n]+)', re.I)
FILE_PREFIX = re.compile(r'^(?:berkas|file|image)\s*:\s*', re.I)


def title_for(code, name):
    return TITLE_OVERRIDES.get(code, name)


def clean_filename(value):
    value = re.sub(r'<!--.*?-->', '', value, flags=re.S)
    value = html.unescape(re.sub(r'<[^>]+>', '', value)).strip()
    value = value.replace('[[', '').replace(']]', '')
    value = FILE_PREFIX.sub('', value).strip()
    value = value.split('|')[0].strip()
    return value.replace('_', ' ')


def lambang_from_wikitext(wikitext):
    for match in LOGO_PATTERN.finditer(wikitext):
        value = match.group(2).strip()

        if '{{#property' in value.lower():
            continue

        filename = clean_filename(value)

        if filename:
            return filename

    return ''


def wikipedia_url(title):
    return 'https://id.wikipedia.org/wiki/' + urllib.parse.quote(title.replace(' ', '_'), safe='_()')


def wikidata_url(qid):
    return f'https://www.wikidata.org/wiki/{qid}'


def metadata_path(code):
    return RAW / 'wikipedia' / f'{code}.json'


def logo_files(code):
    return sorted(path for path in (RAW / 'logos').glob(f'{code}.*') if path.stem == code)


def logo_path(code):
    matches = logo_files(code)

    if not matches:
        raise RuntimeError(f'No logo file for {code}. Run pipeline/fetch.py first.')

    return matches[0]


def rows(regions):
    result = []

    for code in sorted(regions):
        path = metadata_path(code)

        if not path.exists():
            raise RuntimeError(f'No Wikipedia metadata for {code}. Run pipeline/fetch.py first.')

        meta = read_json(path)
        logo_path(code)
        result.append([
            code,
            wikipedia_url(meta['title']),
            wikidata_url(meta['qid']),
            f'/logos/{code}.png',
        ])

    return result


def write_logos(regions):
    from PIL import Image

    PUBLIC_LOGOS.mkdir(parents=True, exist_ok=True)

    for code in sorted(regions):
        source = logo_path(code)

        with Image.open(source) as image:
            if image.mode not in ('RGB', 'RGBA'):
                image = image.convert('RGBA')

            png = image

            if png.width > LOGO_WIDTH:
                png = png.resize((LOGO_WIDTH, round(png.height * LOGO_WIDTH / png.width)), Image.Resampling.LANCZOS)

            png.save(PUBLIC_LOGOS / f'{code}.png', 'PNG', optimize=True)

            webp = image

            if webp.width > WEBP_WIDTH:
                webp = webp.resize(
                    (WEBP_WIDTH, round(webp.height * WEBP_WIDTH / webp.width)),
                    Image.Resampling.LANCZOS,
                )

            webp.save(PUBLIC_LOGOS / f'{code}.webp', 'WEBP', quality=WEBP_QUALITY, method=4)
