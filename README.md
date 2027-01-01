# Wilayah ID

Every province, regency, district, village and island of Indonesia, with official codes, postal codes, BPS codes, coordinates, borders, logos, Wikipedia and Wikidata links, land neighbours and statistics. Plain CSV and TopoJSON files, read directly from the government decree and checked against its own totals.

**[wilayah.datatins.com](https://wilayah.datatins.com)** shows every region on a map, finds it by its name, region code or postal code, and serves the same data as a free JSON API.

The codes follow Kepmendagri 300.2.2-2138/2025 (25 April 2025) and its amendment 300.2.2-2430/2025 (23 June 2025).

## What's Included

| File | Rows | Contents |
|---|---:|---|
| `data/provinces.csv` | 38 | Name, abbreviation, ISO 3166-2, island group, capital, timezone, area, population, BPS code, point |
| `data/regencies.csv` | 514 | Name, type (`kabupaten` or `kota`), capital, area, population, BPS code, point |
| `data/districts.csv` | 7,285 | Name, number of villages, BPS code, point |
| `data/villages.csv` | 83,762 | Name, type (`desa`, `kelurahan` or `desa_adat`), postal code, population, BPS code, point |
| `data/islands.csv` | 17,374 | Name, coordinates, area, inhabited or not, outermost island or not, note |
| `data/links.csv` | 552 | Wikipedia and Wikidata links, and the logo path for every province and regency |
| `data/stats.csv` | 552 | 2026 minimum wage and its kind (`ump` or `umk`), 2025 HDI, 2026 poverty rate |
| `data/neighbours.csv` | 552 | Land neighbours of every province and regency, as space-separated codes |
| `public/logos/` | 1,104 files | Emblem of each province and regency: a 320-pixel PNG and a 160-pixel WebP |
| `data/code-changes.csv` | 12,834 | Codes that were added, removed, renamed or replaced by each decree since 2017 |
| `data/notes.csv` | 30,226 | The remark that the decree gives for a region: a new name, a split, the law behind it |
| `data/corrections.csv` | 105 | Every value that differs from the printed decree, with the original |
| `data/borders/` | 515 files | The villages of each regency as TopoJSON, and all regencies in `regencies.json` |

## API

Static JSON files with open CORS. No key and no login.

| Path | Contents |
|---|---|
| `/api/provinces.json` | All provinces |
| `/api/regencies.json` | All regencies and cities |
| `/api/regencies/32.json` | The regencies and cities of one province |
| `/api/districts/32.73.json` | The districts of one regency or city |
| `/api/villages/32.73.02.json` | The villages of one district |
| `/api/islands/65.03.json` | The islands of one regency or city, or `35.00` for those that only have a province |
| `/api/links.json` | Wikipedia and Wikidata links and logo paths |
| `/api/stats.json` | Minimum wage, HDI and poverty |
| `/api/neighbours.json` | Land neighbours |
| `/api/borders/32.73.json` | The villages of one regency with their borders, postal codes and population, as TopoJSON. `regencies.json` has all regencies |
| `/csv/villages.csv` | One table of `data/` |
| `/download/wilayah.zip` | All tables and this file |

The fields have the names of the CSV columns. An empty value is `null`, `inhabited` is `true`, `false` or `null`, and `outermost` is `true` or `null`. Numeric columns are numbers and codes stay text. An unknown code gives a 404, and so does a regency without islands.

## Before You Use It

- **Read codes as text.** `11.10` is Kabupaten Aceh Singkil. A spreadsheet or a JSON number turns it into `11.1`.
- **`postal_match`** says how a postal code was found. Pos Indonesia publishes names without region codes, so they are matched by name.
  - `exact`: the same village name in the same district. Capital letters, spaces and punctuation are ignored, and the district itself can have a small spelling difference.
  - `similar`: a small spelling difference, or `II` instead of `2` or `Dua`.
  - `district`: the village is not in the list, but its whole district has one postal code.
  - Empty: no safe match. The code is left out instead of guessed.
- **`population`** is the civil registry of December 2024. It is empty for 1,509 villages, most of them in Papua Barat Daya, where Dukcapil still uses other village numbers.
- **`lat` and `lng`** are one point inside the village, not the village office. A district, regency or province has the point of its most central village.
- **`bps_code`** is not always one unique code.
  - BPS splits some regions. They have several codes with a space between them, six at most.
  - BPS joins some regions. Six village codes and two district codes are used more than once, so a unique index fails.
  - The BPS table has some crossed rows, such as Katoi with the code of Tolala. The codes follow the name that BPS gives. Unclear cases are empty.
- **`capital`** is copied from the decree, which sometimes gives an old capital or the name of a district.
- **`abbreviation`, `iso_3166_2` and `island_group`** are on every province. The abbreviation is a common short name, not an official code. `island_group` is one of `sumatera`, `jawa`, `nusa_tenggara`, `kalimantan`, `sulawesi`, `maluku` or `papua`.
- **`links.csv`** gives a Wikipedia article and Wikidata item for every province and regency. `logo` points to `public/logos/<code>.png`. The emblems come from Wikimedia Commons or Wikipedia and are resized to 320 pixels wide; `public/logos/<code>.webp` is a 160-pixel WebP of the same emblem for the site.
- **`stats.csv`** has one row per province and regency. `wage_2026` is the 2026 minimum wage in rupiah. `wage_kind` is `ump` for a province or a regency without its own minimum wage, and `umk` for a regency or city with one. `hdi_2025` is the 2025 Human Development Index and `poverty_2026` is the 2026 poverty headcount ratio (P0). Province poverty is from March 2026.
- **`neighbours.csv`** lists the codes of regions that share a land border, derived from `data/borders/regencies.json`. Island provinces and regencies without a shared border have an empty value.
- **56 islands belong to a province only.** Their code has `00` for the regency, such as `35.00.40001`, so a foreign key to `regencies.csv` fails.
- **Three islands have no coordinates.** The decree puts them 1,900 km from their regency (see `corrections.csv`).
- **`inhabited`** and `area_km2` of an island are empty when the decree does not state them.
- **`data/borders/`** is not an official source of borders.
  - Each file has the properties `c` (code) and `a` (km², measured on the map before the shapes were simplified). The API adds the name and the other columns.
  - Neighbours share their border, so `topojson.merge` joins villages into a district without gaps. The border of a village moved by about 40 m at most, and in `regencies.json` by about 500 m.
  - 530 villages have no border, 71 of them in Kabupaten Pasaman Barat. The areas add up to 99.5% of the national area, and 497 of the 514 regencies are within 10% of the area in the decree.
- **`code-changes.csv`** matches old and new codes by name. Regions that exchanged their codes are listed as `recoded`. An unclear case is listed as `removed` and `added`, also when both have the same code. The older lists come from [cahyadsn/wilayah](https://github.com/cahyadsn/wilayah) and were not compared with the older decrees.

## Accuracy

`pipeline/check.py` compares the number of villages in every district, regency and province with the number that the decree states. All of them are equal, and so are the national population (284,973,643) and area (1,890,179.784 km²). It also checks that `links.csv`, `stats.csv` and `neighbours.csv` cover every province and regency, that every logo file exists, that neighbour links are symmetric, and that wages, HDI and poverty are in range.

| Column in `villages.csv` | Filled | How it was checked |
|---|---:|---|
| `postal_code` | 99.8% | 98.2% are an `exact` match |
| `population` | 98.2% | Of the regencies without an empty village, 98% add up to exactly the number in the decree. None has more |
| `bps_code` | 99.96% | From the official BPS table, with its crossed rows repaired by name |
| `lat`, `lng` | 99.4% | Compared with the shapes of cahyadsn/wilayah_boundaries: half are within 0.4 km, 99% within 6 km |

[AUDIT.md](AUDIT.md) has a comparison with cahyadsn/wilayah, the most used dataset of this kind, and the errors in the decree itself.

## Not Included

- Changes after June 2025. No newer decree was found on 31 December 2026.

## Rebuild the Data

Needs Python 3.12 or newer. The download is about 1.4 GB and takes about 35 minutes, because the map server of Dukcapil is slow. The build takes about two minutes. The borders also need Node, for [mapshaper](https://github.com/mbloch/mapshaper).

```sh
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python pipeline/fetch.py
.venv/bin/python pipeline/build.py
npm ci && .venv/bin/python pipeline/borders.py
.venv/bin/python pipeline/neighbours.py
.venv/bin/python pipeline/check.py
.venv/bin/python -m unittest discover -s tests
```

`pipeline/build.py` also writes the PNG and WebP logos from the downloaded thumbnails, so it needs Pillow from `requirements.txt`. The province abbreviations, ISO codes and island groups are in `pipeline/provinces-meta.csv`; the March 2026 province poverty rates are in `pipeline/province-poverty-2026.csv`. `pipeline/neighbours.py` runs after `pipeline/borders.py`, because it reads `data/borders/regencies.json`.

`pipeline/news.py` tells whether there is a newer decree. A weekly job of [sekolah](https://github.com/risan/sekolah/blob/main/.github/workflows/update.yml) runs it and fails when there is, because GitHub stops the schedule of a repository that rarely changes. BPS and Dukcapil do not answer GitHub, so look there from Indonesia. On 31 December 2026 none of the three had anything newer. After an update, change the decree in that file too.

`fetch.py` keeps the files that are already in `raw/`. Remove that folder first to get new data.

## Run the Site

Needs the Node version in `.node-version`. The site only reads `data/`, so it does not need Python.

```sh
npm ci
npm run dev
npm run build     # also checks the limits of Cloudflare
npm test
npm run test:e2e  # tests the built site in Chromium: npx playwright install chromium
```

Cloudflare Workers Builds deploys `main` as static files, without a Worker script.

The home page is a map made with [MapLibre](https://maplibre.org/). The roads, rivers and sea under the borders come from [OpenFreeMap](https://openfreemap.org/), with data of OpenStreetMap. Without it, the borders still show.

The colours and the header have the design of [saham-id](https://github.com/risan/saham-id), [reksadana-id](https://github.com/risan/reksadana-id) and [fx](https://github.com/risan/fx). The sister sites [biaya-hidup](https://github.com/risan/biaya-hidup), [apbd](https://github.com/risan/apbd), [bencana](https://github.com/risan/bencana) and [sekolah](https://github.com/risan/sekolah) look the same. These files are equal in all five, so change them in all five:

- `src/styles/global.css`, `src/styles/pickers.css` and `src/styles/explorer.css` (in bencana and sekolah with one more rule, for the buttons on a phone)
- `src/layouts/PageData.astro`
- `src/components/SelectBox.vue`, and `ComboBox.vue` in biaya-hidup and apbd

The logo is in `public/favicon.svg` and in `src/layouts/Base.astro`. `favicon.ico`, `apple-touch-icon.png` and `og.png`, the picture of a shared link, are made from it.

### Visits

[PagePatrol](https://github.com/risan/pagepatrol), the site owner's own analytics at `patrol.risanb.com`, counts the visits without cookies, and clicks on the buttons with a name in `data-pagepulse-click`. The script tag is in [`src/layouts/Base.astro`](src/layouts/Base.astro). PagePatrol accepts visits only from `wilayah.datatins.com`, and the script does nothing on localhost.

### Error Reports

Errors in the browser go to [PagePatrol](https://github.com/risan/pagepatrol), the site owner's own error tracker at `patrol.risanb.com`. This happens only on `wilayah.datatins.com`, never on localhost or a preview. [`src/lib/errors.js`](src/lib/errors.js) starts it.

A report holds the error and its stack, the page address without the part after `?` or `#`, the browser, the screen and window size, and up to 15 recent steps: pages opened, the kind of control clicked, and failed requests. Quoted text, links, email addresses and numbers are removed from error messages, because they can hold what a visitor typed.

The build makes source maps, so that a report shows the original file and line. A build of `main` in Workers Builds uploads them with the build secret `OOOPS_UPLOAD_TOKEN`, which only production builds may have. Every build then deletes the maps from `dist/`, because they are not public.

Do not edit `src/vendor/pagepatrol`. To update it, run `npm run export -- https://patrol.risanb.com /path/to/wilayah-id/src/vendor/pagepatrol` in the folder `client` of PagePatrol.

## Sources

| Source | Used for |
|---|---|
| [Kepmendagri 300.2.2-2138/2025](https://peraturan.bpk.go.id/Details/322942/keputusan-mendagri-no-nomor-30022-2138-tahun) and [300.2.2-2430/2025](https://peraturan.bpk.go.id/Details/322912/keputusan-mendagri-no-30022-2430-tahun-2025) | Codes, names, capitals, area, population, islands, notes |
| [Pos Indonesia](https://kodepos.posindonesia.co.id/) | Postal codes |
| [BPS, Kode Relasi](https://sig.bps.go.id/kode-relasi), period 2025 semester 1 | BPS codes |
| [BPS, IPM 2025](https://www.bps.go.id/id/publication/2026/04/24/f96755ab0e48765d028c0462/indeks-pembangunan-manusia-2025.html) | HDI 2025 for provinces and regencies |
| [BPS, Profil Kemiskinan Maret 2026](https://www.bps.go.id/id/pressrelease/2026/08/05/2594/persentase-penduduk-miskin-maret-2026-turun-menjadi-8-07-persen-.html) | Province poverty rate, March 2026 |
| [quarcs-lab/indonesia514](https://github.com/quarcs-lab/indonesia514) | Regency poverty rate (P0) for 2026 |
| [hargabbmhariini](https://hargabbmhariini.com/upah-minimum/) | Provincial and regency/city minimum wages for 2026 |
| [Wikipedia](https://id.wikipedia.org/) and [Wikidata](https://www.wikidata.org/) | Article and item links for provinces and regencies |
| [Wikimedia Commons](https://commons.wikimedia.org/) | Emblems of provinces and regencies |
| [Dukcapil map service](https://gis.dukcapil.kemendagri.go.id/) | Village points, population and borders |
| [cahyadsn/wilayah](https://github.com/cahyadsn/wilayah) (MIT) | Lists of the decrees from 2015 to 2022, for `code-changes.csv` |

Access does not give a blanket licence. No reuse terms were found for the data of Pos Indonesia, BPS and Dukcapil, so check with them before commercial use.
