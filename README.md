# Wilayah ID

Every province, regency, district, village and island of Indonesia, with official codes, postal codes, BPS codes and coordinates. Plain CSV files, read directly from the government decree and checked against its own totals.

The codes follow Kepmendagri 300.2.2-2138/2025 (25 April 2025) and its amendment 300.2.2-2430/2025 (23 June 2025).

## What's Included

| File | Rows | Contents |
|---|---:|---|
| `data/provinces.csv` | 38 | Name, capital, timezone, area, population, BPS code, point |
| `data/regencies.csv` | 514 | Name, type (`kabupaten` or `kota`), capital, area, population, BPS code, point |
| `data/districts.csv` | 7,285 | Name, number of villages, BPS code, point |
| `data/villages.csv` | 83,762 | Name, type (`desa`, `kelurahan` or `desa_adat`), postal code, population, BPS code, point |
| `data/islands.csv` | 17,374 | Name, coordinates, area, inhabited or not, outermost island or not, note |
| `data/code-changes.csv` | 12,814 | Codes that were added, removed, renamed or replaced by each decree since 2017 |
| `data/notes.csv` | 30,226 | The remark that the decree gives for a region: a new name, a split, the law behind it |
| `data/corrections.csv` | 99 | Every value that differs from the printed decree, with the original |

## Before You Use It

- **Read codes as text.** `11.10` is Kabupaten Aceh Singkil. A spreadsheet or a JSON number turns it into `11.1`.
- **`postal_match`** says how a postal code was found. Pos Indonesia publishes names without region codes, so they are matched by name.
  - `exact`: the same village name in the same district.
  - `similar`: a small spelling difference.
  - `district`: the village is not in the list, but its whole district has one postal code.
  - Empty: no safe match. The code is left out instead of guessed.
- **`population`** is the civil registry of December 2024. It is empty for 1,509 villages, most of them in Papua Barat Daya, where Dukcapil still uses other village numbers.
- **`lat` and `lng`** are one point inside the village, not the village office. A district, regency or province has the point of its most central village.
- **`bps_code`** has two codes with a space between them when BPS splits one region.
- **`capital`** is copied from the decree, which sometimes gives an old capital or the name of a district.
- **`inhabited`** and `area_km2` of an island are empty when the decree does not state them.
- **`code-changes.csv`** matches old and new codes by name. An unclear case is listed as `removed` and `added`. The older lists come from [cahyadsn/wilayah](https://github.com/cahyadsn/wilayah) and were not compared with the older decrees.

## Accuracy

`pipeline/check.py` compares the number of villages in every district, regency and province with the number that the decree states. All of them are equal, and so are the national population (284,973,643) and area (1,890,179.784 km²).

| Column in `villages.csv` | Filled | How it was checked |
|---|---:|---|
| `postal_code` | 99.8% | 98.2% have exactly the same village and district name in the list of Pos Indonesia |
| `population` | 98.2% | Of the regencies without an empty village, 98% add up to exactly the number in the decree. None has more |
| `bps_code` | 99.97% | From the official BPS table |
| `lat`, `lng` | 99.4% | Compared with the shapes of cahyadsn/wilayah_boundaries: half are within 0.4 km, 99% within 6 km |

[AUDIT.md](AUDIT.md) has a comparison with cahyadsn/wilayah, the most used dataset of this kind, and the errors in the decree itself.

## Not Included

- Boundaries.
- Changes after June 2025. No newer decree was found on 25 December 2026.

## Rebuild the Data

Needs Python 3.12 or newer. The download is about 150 MB and takes about 15 minutes, because the map server of Dukcapil is slow. The build takes about one minute.

```sh
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python pipeline/fetch.py
.venv/bin/python pipeline/build.py
.venv/bin/python pipeline/check.py
.venv/bin/python -m unittest discover -s tests
```

## Sources

| Source | Used for |
|---|---|
| [Kepmendagri 300.2.2-2138/2025](https://peraturan.bpk.go.id/Details/322942/keputusan-mendagri-no-nomor-30022-2138-tahun) and [300.2.2-2430/2025](https://peraturan.bpk.go.id/Details/322912/keputusan-mendagri-no-30022-2430-tahun-2025) | Codes, names, capitals, area, population, islands, notes |
| [Pos Indonesia](https://kodepos.posindonesia.co.id/) | Postal codes |
| [BPS, Kode Relasi](https://sig.bps.go.id/kode-relasi), period 2025 semester 1 | BPS codes |
| [Dukcapil map service](https://gis.dukcapil.kemendagri.go.id/) | Village points and population |
| [cahyadsn/wilayah](https://github.com/cahyadsn/wilayah) (MIT) | Lists of the decrees from 2015 to 2022, for `code-changes.csv` |

Access does not give a blanket licence. No reuse terms were found for the data of Pos Indonesia, BPS and Dukcapil, so check with them before commercial use.
