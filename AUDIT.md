# Audit of cahyadsn/wilayah

[cahyadsn/wilayah](https://github.com/cahyadsn/wilayah) is the most used dataset of Indonesian regions. This compares version `6d4cd58` (24 December 2026) and its sister repositories with the official sources, on 25 December 2026.

**The region codes are correct and complete. The postal codes are not reliable. The other tables have a small number of errors.**

| Table | Rows | Result |
|---|---:|---|
| `wilayah.sql`: codes | 91,599 | All equal to the decree. None missing, none extra |
| `wilayah.sql`: names | 91,599 | 10 wrong |
| `wilayah_kodepos` | 83,762 | 46% differ from Pos Indonesia |
| `wilayah_luas.sql` | 552 | 5 broken codes, all areas correct |
| `wilayah_penduduk.sql` | 553 | All totals equal to the decree |
| `wilayah_level_1_2.sql` | 552 | 2 wrong areas, 3 wrong or missing texts |
| `wilayah_pulau.sql` | 17,374 | 29 wrong or missing areas, 92 areas of Gorontalo missing, 5 islands without coordinates |
| `wilayah_boundaries` | 91,599 | 197 villages with a copied or misplaced shape |

## Postal Codes

82,263 villages have an `exact` match in the list of Pos Indonesia (see the README for what that means). The postal code differs for 37,851 of them (46%).

- 21,720 villages have a postal code that Pos Indonesia does not list at all.
- The differences are largest outside Java, for example 93% in Maluku and 92% in Gorontalo. Jakarta has 1%, Jawa Timur 11%.
- Example: Lenteng Agung in Jakarta Selatan has 12630. Pos Indonesia gives 12610.

## Names

BPS, a second official source, agrees with the decree on all ten.

| Code | In the repository | In the decree |
|---|---|---|
| 11.07.14.2046 | Mesjid Gogos | Mesjid Gogo |
| 15.02.05.1036 | Pasar Baru Rantau | Pasar Baru Rantau Panjang |
| 32.05.38 | Limbangan | Bl. Limbangan |
| 62.10.10.2008 | Tumbang Tuwe Hantapang | Tumbang Tuwe |
| 62.11.02.2005 | Papuyu I Sei Pasaman | Papuyu I Sei. Pasanan |
| 63.01.02.2011 | Simpang Empat | Simpang Empat Sungai Baru |
| 63.07.02.2011 | Baru Waki | Baru |
| 64.72.05.1004 | Sungai Siring Pelita | Sungai Siring |
| 73.26.03.1004 | Nanggala Sanpiak Satu | Nanggala Sanpiak Salu |
| 95.04.44.2005 | Leragawi/Megagirakusk | Leragawi/Megagirakuk |

Five more names end with a space: 31.72, 52.02.10.2004, 63.04.04.2011, 64.07.12.2012 and 64.07.12.2016. That breaks an exact search.

## Area Table

Five codes were saved as numbers, so they lost or gained a zero: `11.1`, `12.1`, `12.2`, `14.1` and `31.0` instead of `11.10`, `12.10`, `12.20`, `14.10` and `31`. A join with the main table misses these regions.

## Provinces and Regencies

- 92.06 Teluk Bintuni has 84,205 km² instead of 19,946.579.
- 92.11 Manokwari Selatan has 39,026 km² instead of 1,837.146.
- 16.02 is named "Kabupaten Ogan Komering". The word "Ilir" is missing.
- 81.03 Kepulauan Tanimbar has no capital. It is Saumlaki.
- 94 Papua Tengah has the capital "Nabira" instead of Nabire.

## Islands

- Sixteen large islands have an area that is about 10 times too large, such as Madura with 40,471 km². The decree has this error too (see below).
- For Kolepom the repository tried to repair the area, but 10,652 should be 11,652.
- Pulau Betet (16.07.40001) has 32.1545 instead of 37.1545 km², Pulau Kalong (51.01.40002) 0.0060 instead of 0.0600, and Pulau Pandanlaut (32.02.40009) 0 instead of 0.0007.
- Eight islands of Bali, Sumba and Tatapaan have no area, although the decree gives one. The same is true for 92 islands of Gorontalo.
- Five islands have no coordinates: 52.01.40031, 52.07.40012, 52.07.40015, 53.14.40073 and 81.02.40136. The decree gives them.

## Boundaries

- 109 villages have exactly the shape of another village.
- 111 villages lie more than 5 km outside the shape of their own district. The worst is Bina (94.05.14.2002) in Papua Tengah, at 3,397 km.
- The shape of Kabupaten Sorong (96.01) is 10 to 75 km away from all of its 30 districts.
- Malagusa (96.01.05.1012) has no shape.

## Errors in the Decree

`data/` corrects these. Every change is in [data/corrections.csv](data/corrections.csv).

- **Areas of 17 large islands.** The decree has a `0` where the thousands separator belongs: Madura is printed as 40471.1777 km² and is 4,471.1777 km². The same is true for every island above 1,000 km².
- **Coordinates of three islands** of Halmahera Selatan: Siloyang, Tapiola and Waitenger (82.04.40451, 40458 and 40463). The decree puts them at 109° east, near Kalimantan. The regency is at about 127° east. They are empty in `data/`.
- **82 names with typing defects**, such as `A m m a t`, `Soka"an` or a word that is broken over two lines.

These are reported but not changed, because only the ministry can decide them:

- About 15 names differ from the new name in their own remark. Lawe Perbunga (11.02.06.2006) should be "Pangguh" according to its remark.
- Some capitals are old. Tapanuli Tengah has Sibolga, but the regency moved to Pandan.
