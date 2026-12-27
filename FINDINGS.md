# Curated Breitkopf → RISM *Anonymus* Attribution Findings

Between 1762 and 1787, Leipzig music dealer Johann Gottlob Immanuel Breitkopf published 22 illustrated catalogues printing the opening bars of roughly 15,000 works—thousands of which later vanished. Meanwhile, **[RISM](https://rism.info/)** (the world's open inventory of historical sheet music) contains 2.15 million musical openings, including **292,716** manuscripts whose composer is listed only as *Anonymus*.

I extracted all 22 Breitkopf volumes (**11,868** symbolic openings; see [`catalogs/breitkopf/`](catalogs/breitkopf/README.md)), matched them offline against the December 1, 2026 RISM open MARCXML snapshot, and audited the strongest hits across four different AI models (see [`docs/pipeline.md`](docs/pipeline.md)). Below are the **10 curated showcase cases**, grouped honestly into **5 preliminary rediscovery leads**, **4 strongly supported attributions of known works (pending specialist review)**, and **1 caught false lead**.

## Summary at a Glance

| # | Composer | Work | Anonymous RISM Source | Verdict Tier |
|---:|---|---|---|---|
| 1 | [Maria Teresa Agnesi](#1-maria-teresa-agnesi--harpsichord-sonata-ii-in-g-major) | Harpsichord Sonata II in G major (Allegretto) | [`CZ-Pu 59 R 3876 (ff. 19v–20v)`](https://rism.online/sources/550501143) | Flagship Lead (Playable Edition) |
| 2 | [Johann Friedrich Fasch](#2-johann-friedrich-fasch--musique-de-table-in-g-major) | Musique de Table (Oboe Concerto / Suite) in G major | [`D-RUl SH 598 (olim Un 13)`](https://rism.online/sources/280002269) | Preliminary Rediscovery Lead |
| 3 | [Carl Stamitz](#3-carl-stamitz--bassoon-concerto-i-in-f-major) | Bassoon Concerto I in F major (Allegro con fuoco) | [`D-SWl Mus.346`](https://rism.online/sources/240007373) | Preliminary Rediscovery Lead (Listed Verschollen) |
| 4 | [Wilhelm Gottfried Enderle](#4-wilhelm-gottfried-enderle--violin-concerto-in-a-major) | Violin Concerto in A major | [`A-M VI 1231`](https://rism.online/sources/600094150) | Preliminary Rediscovery Lead |
| 5 | [Ignazio Fiorillo](#5-ignazio-fiorillo--sinfonia-i-in-g-major) | Sinfonia I in G major (for 4-part strings) | [`N-T XM 120`](https://rism.online/sources/170000065) | Preliminary Rediscovery Lead |
| 6 | [Josef Antonín Štěpán](#6-josef-antonin-stepan--keyboard-concerto-in-d-major) | Keyboard Concerto in D major (PicŠ Š.117) | [`A-SEI V 1235`](https://rism.online/sources/600026020) | Strongly Supported Attribution (Restores Lost Parts) |
| 7 | [Georg Christoph Wagenseil](#7-georg-christoph-wagenseil--aria-quanto-fido-ladorai) | Aria 'Quanto fido l'adorai' in A major (Andantino) | [`B-Bc 5328`](https://rism.online/sources/706000199) | Strongly Supported Attribution (Sole RISM Witness) |
| 8 | [Agostino Accorimboni](#8-agostino-accorimboni--das-herbstabentheur-aria-2) | Aria 'Mit der Liebesgöttin Blicken' from Das Herbstabentheur (Il finto cavaliere) | [`D-B Mus.ms. 30076 (pp. 27–33)`](https://rism.online/sources/455026364) | Strongly Supported Attribution |
| 9 | [Anton Ferdinand Titz](#9-anton-ferdinand-titz--trois-duos-no-3-in-c-major) | Trois duos pour deux violons, No. 3 in C major (Allegro) | [`D-MT Mus.ms. 4426`](https://rism.online/sources/454009784) | Strongly Supported Attribution (3-for-3 Set) |
| 10 | ['Seiffert' → Carl Höckh](#10-seiffert--probable-carl-hockh-audit-counter-example) | Violin Solo / Sonata in A major (Adagio) | [`B-Bc 26382/III`](https://rism.online/sources/702002640) | Rejected by Audit (Misattribution) |

---

## Part I — Flagship Rediscovery Leads (5)

No named concordances for these works were found in the RISM snapshot searched (December 1, 2026 export; 1.66 million records). Each entry lists both the musical/provenance evidence and the exact offline library book or undigitized archive scan still needed for final confirmation.

<a id="1-maria-teresa-agnesi--harpsichord-sonata-ii-in-g-major"></a>

### 1. Maria Teresa Agnesi (1720–1795) — Harpsichord Sonata II in G major (Allegretto)

**Status:** `Flagship Lead · Playable Modern Edition Included` · **Breitkopf JSONL ID:** `supp02_1767:p027_left_r_r01`

| Breitkopf Printed Excerpt (Supplement II (1767), p. 26) | Matched RISM *Anonymus* Incipit (`CZ-Pu 59 R 3876 (ff. 19v–20v)`) |
| :---: | :---: |
| ![Breitkopf excerpt](findings/breitkopf/excerpts/supp02_1767__p027_left_r_r01.png) | ![RISM incipit](findings/breitkopf/rism_incipits/supp02_1767__p027_left_r_r01.png) |
| *Heading:* II. Sonate per il Cembalo Solo di AGNESI — No. II ([MDZ Scan ↗](https://www.digitale-sammlungen.de/en/view/bsb11034621?page=27)) | *Part:* `org` · Clef `C-1` · Key `xF` · Meter `c` ([RISM Record ↗](https://rism.online/sources/550501143)) |

**1773 Prague Manuscript Opening (Primary Source):**

![Primary manuscript opening: CZ-Pu 59 R 3876, fol. 19v (National Library of the Czech Republic / Manuscriptorium)](findings/breitkopf/excerpts/cz_pu_59_r_3876_f19v_opening.png)

*Primary manuscript opening: CZ-Pu 59 R 3876, fol. 19v (National Library of the Czech Republic / Manuscriptorium)*

> **Modern Performing Edition (48 measures, 3-model audited):** [**Modern Piano PDF (3 pp.)**](findings/breitkopf/agnesi_sonata_g/agnesi_sonata_g_major.pdf) · [**MIDI File (.mid)**](findings/breitkopf/agnesi_sonata_g/agnesi_sonata_g_major.mid) · [**MusicXML 3.1**](findings/breitkopf/agnesi_sonata_g/agnesi_sonata_g_major.musicxml) · [**Editorial Notes**](findings/breitkopf/agnesi_sonata_g/README.md)

- **Holding Archive:** National Library of the Czech Republic, Prague — `CZ-Pu 59 R 3876 (ff. 19v–20v)` ([`sources/550501143`](https://rism.online/sources/550501143))
- **Source Date:** 1773 (copy by Jakub Erhard Strachota)
- **Scoring & Key:** G major · Keyboard solo (catalogued in RISM as anonymous organ prelude)
- **Breitkopf PAEC:** `4''D8.G{3FG}4D-/4E8.G{3FG}4E-`

#### Why I Believe This Is a Match

- **Notes match (two voices, not just a tune):** Comparing the 1767 Breitkopf print directly against the open-access 1773 Prague manuscript shows an exact two-voice right-hand match across both opening bars—16 notes (10 top-voice melody notes shown in the PAEC string plus 6 inner-voice notes visible in the scan), right down to the soprano C-clef, dotted 32nd-note ornaments, and quarter rests.
- **Instrument & genre match:** RISM currently files this manuscript as an anonymous 'organ prelude,' simply because the 1773 copy had no title. Reading the actual digitized pages reveals a complete 48-measure, two-part Italian harpsichord sonata (marked *Allegretto*) driven by a continuous classical Alberti bass—matching Breitkopf's 'for solo harpsichord' (*per il Cembalo Solo*).
- **No named concordance in RISM snapshot:** No named concordance for this G-major sonata was found in the RISM snapshot searched (1.66 million records). Only about a dozen solo keyboard works by Maria Teresa Agnesi—one of the 18th century's most celebrated women composers (and sister of mathematician Maria Gaetana Agnesi)—are known to survive.
- **Other signals:** Breitkopf sold this piece as 'Sonata II' in a pair of two Agnesi sonatas. Its companion, 'Sonata I,' is independently verified in two named Berlin manuscripts explicitly inscribed to 'Signora Agnese'—confirming Breitkopf had authentic Agnesi music on hand. I also transcribed all 48 measures into a modern piano edition audited bar-by-bar across three AI models.

> **Verification Status & Why Offline Checks Remain:** The Prague Strachota collection (`CZ-Pu 59 R 3876`) was catalogued only recently by Eliška Šedivá (2023), whose work feeds directly into live RISM `sources/550501143`—where fols. 19v–20v still read *Anonymus* ('organ prelude'). The remaining offline check is Pinuccia Carrer & Barbara Petrucci's printed *Composizioni per tastiera* Vols. I–II (2003, not freely readable online): although Prague is not among their listed sources, checking those two printed volumes confirms whether this exact 48-bar G-major *Allegretto* already survives in a different, un-RISM'd Italian manuscript (such as Milan or Modena), or whether Prague `59 R 3876` is the sole surviving copy.

---
<a id="2-johann-friedrich-fasch--musique-de-table-in-g-major"></a>

### 2. Johann Friedrich Fasch (1688–1758) — Musique de Table (Oboe Concerto / Suite) in G major

**Status:** `Preliminary Rediscovery Lead` · **Breitkopf JSONL ID:** `part3_1763_flauto:p029_single_r_r07`

| Breitkopf Printed Excerpt (Part III (1763), p. 27) | Matched RISM *Anonymus* Incipit (`D-RUl SH 598 (olim Un 13)`) |
| :---: | :---: |
| ![Breitkopf excerpt](findings/breitkopf/excerpts/part3_1763_flauto__p029_single_r_r07.png) | ![RISM incipit](findings/breitkopf/rism_incipits/part3_1763_flauto__p029_single_r_r07.png) |
| *Heading:* III. Conc. di FASCH — III. a Ob. Conc. 1 Fl. Viol. Viola, Bassono oblig. Violonc. (Musique de Table.) ([MDZ Scan ↗](https://www.digitale-sammlungen.de/en/view/bsb10624205?page=29)) | *Part:* `vl 2` · Clef `G-2` · Key `xF` · Meter `2/4` ([RISM Record ↗](https://rism.online/sources/280002269)) |

- **Holding Archive:** Landesarchiv Thüringen – Staatsarchiv Rudolstadt — `D-RUl SH 598 (olim Un 13)` ([`sources/280002269`](https://rism.online/sources/280002269))
- **Source Date:** 1776 (signed 'Script: E L Gerber. K 76')
- **Scoring & Key:** G major · 5 surviving parts: vl 2, vla, violone, ob 1, fag (vl 1 & fl missing)
- **Breitkopf PAEC:** `{6,G'GFG}{6,G'BAB}/{6,G'GFG}{6,G''DCD}/`

#### Why I Believe This Is a Match

- **Notes match (16 for 16, unique in RISM):** All 16 rapid opening sixteenth notes match note-for-note, including a highly distinctive string-crossing pattern that jumps repeatedly down to the lowest open G string and back up. That 15-interval fingerprint occurs only once across all 2.15 million musical openings in RISM.
- **Instruments match (and solve a RISM mystery):** Breitkopf specifies an unusually specific Baroque ensemble: 1 solo oboe, 1 flute, obbligato bassoon, and strings. The anonymous Rudolstadt folder preserves 5 parts (2nd violin, viola, bass, 1st oboe, bassoon; 1st violin and flute are missing). RISM cataloguers assumed a 2nd oboe was also missing—Breitkopf's listing proves there was only ever one oboe.
- **No named concordance in RISM snapshot:** Searching all 12 movement openings of this manuscript across all 2.15 million incipits in the RISM snapshot searched turns up no named concordance. Johann Friedrich Fasch—a contemporary whom J. S. Bach admired enough to hand-copy five of his orchestral suites—had none of his music printed during his lifetime, so lost works are common.
- **Other signals (title, copyist & how it stayed hidden):** Both Breitkopf (1763) and the anonymous manuscript carry the exact same subtitle: *Musique de Table* / *Mvsic de Table* (court banquet music). Even better, the manuscript is signed and dated 1776 by **Ernst Ludwig Gerber**, a famous German music lexicographer whose father studied with J. S. Bach. Scholars missed it because it was misfiled inside a box of 19th-century theater polkas and ballets (1820–1910), while Breitkopf's sibling Concerto I in the same set is already verified as authentic Fasch (`FaWV L:d3`).

> **Verification Status & Why Offline Checks Remain:** (1) Rüdiger Pfeiffer's 1988 printed Fasch catalogue (*FaWV*) is not freely readable online and must be checked to confirm its exact 'lost' entry number and verify no specialist already linked `SH 598` in print. (2) Because Breitkopf only prints the opening movement and Rudolstadt's manuscript is not digitized online, scans of the physical parts are needed to confirm whether Fasch composed all 12 movements (or just the opening 3-movement Sinfonia, with dances added later) and to inspect a second uncatalogued banquet suite bound into the 2nd violin part.

---
<a id="3-carl-stamitz--bassoon-concerto-i-in-f-major"></a>

### 3. Carl Stamitz (1745–1801) — Bassoon Concerto I in F major (Allegro con fuoco)

**Status:** `Preliminary Rediscovery Lead · Listed Verschollen in Kaiser (1962)` · **Breitkopf JSONL ID:** `supp12_1778:p041_left_l_r04`

| Breitkopf Printed Excerpt (Supplement XII (1778), p. 28) | Matched RISM *Anonymus* Incipit (`D-SWl Mus.346`) |
| :---: | :---: |
| ![Breitkopf excerpt](findings/breitkopf/excerpts/supp12_1778__p041_left_l_r04.png) | ![RISM incipit](findings/breitkopf/rism_incipits/supp12_1778__p041_left_l_r04.png) |
| *Heading:* II. Concerti da STAMITZ — I. a Fag. conc. 2 C. 2 Fl. 2 Viol. V. e B. ([MDZ Scan ↗](https://www.digitale-sammlungen.de/en/view/bsb11034631?page=41)) | *Part:* `vl 1` · Clef `G-2` · Key `bB` · Meter `c/` ([RISM Record ↗](https://rism.online/sources/240007373)) |

- **Holding Archive:** Landesbibliothek Mecklenburg-Vorpommern, Schwerin — `D-SWl Mus.346` ([`sources/240007373`](https://rism.online/sources/240007373))
- **Source Date:** 1790–1798 (RISM lists copyist F. A. Pfeiffer [1752–1787])
- **Scoring & Key:** F major · fag solo, vl 1, vl 2, vla, b, ob (2), cor (2) (mvts 2–3 partially cut)
- **Breitkopf PAEC:** `2''F4.F8F/4.C8'A{8B''CDE}`

#### Why I Believe This Is a Match

- **Notes match:** All 9 opening notes, pitches, rhythms, and key (F major) match Breitkopf's 1778 entry verbatim (aside from a tiny ornament grace-note flourish at the start of the manuscript). From bar 2 onward it is clearly distinct from Carl Stamitz's other surviving F-major bassoon concertos.
- **Instruments match:** Both sources are solo bassoon concertos accompanied by 2 horns, 2 woodwinds, and strings. Breitkopf lists 2 flutes while the Schwerin manuscript uses 2 oboes—an everyday 18th-century swap that also happens between Schwerin's own two copies of another Carl Stamitz bassoon concerto (`Mus.340` vs. `Mus.305`).
- **Officially listed as 'completely lost':** No named concordance was found in the RISM snapshot searched. Better yet, my audit pulled the archived PDF of Fritz Kaiser's standard Carl Stamitz catalogue (1962, p. 367 / typescript p. 92; `KaiS [92.1]`), which explicitly declares Breitkopf 1778 Bassoon Concertos Nos. 1–5 *'überhaupt verschollen'* ('completely lost').
- **Other signals (and an honest caution):** The manuscript lives at the Schwerin court library—one of Europe's richest repositories of Carl Stamitz bassoon concertos—and was linked to Schwerin's resident bassoonist-copyist Franz Anton Pfeiffer. Caveat: Pfeiffer also copied concertos by other composers (Vanhal, Rosetti, J. C. Bach), and the outer solo/string parts of `Mus.346` were physically cut away at the end of movement 2 and all of movement 3, leaving movement 1 intact and only inner accompaniment parts for the rest.

> **Verification Status & Why Offline Checks Remain:** (1) Musicologist David J. Rhodes published a dissertation (1983) and articles (1994) specifically on Schwerin's bassoon concertos that are not available in full text online—those must be checked to be sure he didn't already identify `Mus.346`. (2) Ordering scans from Schwerin is needed to inspect the handwriting and paper, because RISM's record has an internal contradiction: it names copyist F. A. Pfeiffer (who died in 1787) on a manuscript dated 1790–1798, and physical inspection will show exactly how much of movements 2–3 survives.

---
<a id="4-wilhelm-gottfried-enderle--violin-concerto-in-a-major"></a>

### 4. Wilhelm Gottfried Enderle (1722–1790) — Violin Concerto in A major

**Status:** `Preliminary Rediscovery Lead` · **Breitkopf JSONL ID:** `supp01_1766:p034_single_r_r04`

| Breitkopf Printed Excerpt (Supplement I (1766), p. 34) | Matched RISM *Anonymus* Incipit (`A-M VI 1231`) |
| :---: | :---: |
| ![Breitkopf excerpt](findings/breitkopf/excerpts/supp01_1766__p034_single_r_r04.png) | ![RISM incipit](findings/breitkopf/rism_incipits/supp01_1766__p034_single_r_r04.png) |
| *Heading:* I. Conc. del Sigr. ENDERLE. (Violino conc. 2 Violini, Viola, Basso) ([MDZ Scan ↗](https://www.digitale-sammlungen.de/en/view/bsb10624209?page=34)) | *Part:* `vl` · Clef `G-2` · Key `xFCG` · Meter `c` ([RISM Record ↗](https://rism.online/sources/600094150)) |

- **Holding Archive:** Benediktinerstift Melk, Musikarchiv — `A-M VI 1231` ([`sources/600094150`](https://rism.online/sources/600094150))
- **Source Date:** 18th century ('Ex rebus Josephi Ružiczky')
- **Scoring & Key:** A major · vl solo, vl 1, vl 2, vla, bc (complete 5 parts)
- **Breitkopf PAEC:** `8'A/8''E4E8E6({C'BA};3)8A8-8E/`

#### Why I Believe This Is a Match

- **Notes match:** All 9 opening notes match note-for-note in key (A major), meter, and rhythm—including an unusual descending sixteenth-note triplet turn right in the middle of bar 1. That exact melodic fingerprint is unique across all 2.15 million openings in RISM.
- **Instruments match:** Both Breitkopf (1766) and the anonymous Austrian manuscript call for the exact same 5-part scoring: solo violin accompanied by two violins, viola, and bass—and all 5 parts survive complete.
- **No named concordance in RISM snapshot:** No named concordance was found in the RISM snapshot searched. Wilhelm Gottfried Enderle was concertmaster of the famed Darmstadt court orchestra (whose archives suffered heavy WWII losses); fewer than 60 named manuscripts by him survive worldwide, and only two other solo violin concertos (in G and B-flat) are known.
- **Other signals:** All four independent AI auditors unanimously rated this the cleanest, most uncontradicted orchestral match in the batch. The manuscript survives in the historic music archive of Melk Abbey in Austria with an 18th-century Bohemian/Moravian musician's ownership mark (*'Ex rebus Josephi Ružiczky'*).

> **Verification Status & Why Offline Checks Remain:** Because Breitkopf only prints one full measure of music and Melk Abbey's manuscript is not digitized online, ordering scans of all 5 parts from Melk is necessary to verify that movements 2 and 3 match Enderle's style and to inspect the title wrapper for any faded, trimmed, or erased attribution notes.

---
<a id="5-ignazio-fiorillo--sinfonia-i-in-g-major"></a>

### 5. Ignazio Fiorillo (1715–1787) — Sinfonia I in G major (for 4-part strings)

**Status:** `Preliminary Rediscovery Lead` · **Breitkopf JSONL ID:** `supp02_1767:p003_right_l_r08`

| Breitkopf Printed Excerpt (Supplement II (1767), p. 3) | Matched RISM *Anonymus* Incipit (`N-T XM 120`) |
| :---: | :---: |
| ![Breitkopf excerpt](findings/breitkopf/excerpts/supp02_1767__p003_right_l_r08.png) | ![RISM incipit](findings/breitkopf/rism_incipits/supp02_1767__p003_right_l_r08.png) |
| *Heading:* II. Sinf. di FIORILLO. — I. a 2 Violin. V. B. ([MDZ Scan ↗](https://www.digitale-sammlungen.de/en/view/bsb11034621?page=3)) | *Part:* `vl 1` · Clef `G-2` · Key `xF` · Meter `c` ([RISM Record ↗](https://rism.online/sources/170000065)) |

- **Holding Archive:** NTNU University Library (Gunnerus Library), Trondheim — `N-T XM 120` ([`sources/170000065`](https://rism.online/sources/170000065))
- **Source Date:** c. 1780 (Trondhjems Musikalske Selskab)
- **Scoring & Key:** G major · vl 1, vl 2, vla, bc (4-part strings only)
- **Breitkopf PAEC:** `4''G'G4.G{6AB}/{8''CDEF}{6GGDD}{6EE'BB}/`

#### Why I Believe This Is a Match

- **Notes match (17 for 17 verbatim):** All 17 opening notes—a bold octave drop, dotted rhythm, rising scale, and cascading sixteenth-note pairs—match identically in G major and 4/4 time. (My blind vision OMR originally slipped by one staff line on the final two notes, reading `EECC` instead of `EE'BB`; fuzzy matching still caught it, and zooming into the Breitkopf scan confirmed it really prints `EE'BB`—a 17-for-17 exact match, now corrected in the JSONL.)
- **Instruments match:** Almost every neighboring symphony on the same Breitkopf page calls for horns and oboes, but this one explicitly specifies pure 4-part strings alone (2 violins, viola, bass)—matching the anonymous Norwegian manuscript part-for-part.
- **No named concordance in RISM snapshot:** No named concordance was found in the RISM snapshot searched. Ignazio Fiorillo (a prominent Neapolitan-trained court music director in Brunswick and Kassel, and father of violinist Federigo Fiorillo) has very few surviving independent symphonies.
- **Other signals:** The manuscript was copied around 1780 for the Trondheim Musical Society in Norway—showing how German-Italian symphonic repertoire circulated all the way to Scandinavia through dealers like Breitkopf.

> **Verification Status & Why Offline Checks Remain:** (1) Jan LaRue's printed *Catalogue of 18th-Century Symphonies* (Vol. 1, identifier `F521`) is not freely searchable online and must be checked to ensure no other composer has a competing claim to this opening. (2) Scans from Trondheim (not yet digitized) and undigitized opera scores from Fiorillo's Brunswick years (in Wolfenbüttel) should be checked to inspect movements 2–3 and see whether this string sinfonia originally served as an opera overture.

---

## Part II — Strongly Supported Anonymous Attributions of Known Works (4)

Pending specialist review: these works survive under the composer's name elsewhere, **but** the matched RISM manuscript is still catalogued as `Anonymus` in the snapshot searched—including one copy (**#6 Štěpán**) that restores missing orchestral parts to an incomplete score, and one (**#7 Wagenseil**) that is the sole RISM-indexed musical witness.

<a id="6-josef-antonin-stepan--keyboard-concerto-in-d-major"></a>

### 6. Josef Antonín Štěpán / Steffan (1726–1797) — Keyboard Concerto in D major (PicŠ Š.117)

**Status:** `Strongly Supported Attribution · Restores Lost Orchestral Parts (Pending Specialist Review)` · **Breitkopf JSONL ID:** `supp02_1767:p037_right_l_r06`

| Breitkopf Printed Excerpt (Supplement II (1767), p. 37) | Matched RISM *Anonymus* Incipit (`A-SEI V 1235`) |
| :---: | :---: |
| ![Breitkopf excerpt](findings/breitkopf/excerpts/supp02_1767__p037_right_l_r06.png) | ![RISM incipit](findings/breitkopf/rism_incipits/supp02_1767__p037_right_l_r06.png) |
| *Heading:* II. Conc. di STEFFANI — I. a Cemb. conc. 2 Viol. V. B. ([MDZ Scan ↗](https://www.digitale-sammlungen.de/en/view/bsb11034621?page=37)) | *Part:* `cemb` · Clef `G-2` · Key `xFC` · Meter `c/` ([RISM Record ↗](https://rism.online/sources/600026020)) |

- **Holding Archive:** Benediktinerstift Seitenstetten, Musikarchiv — `A-SEI V 1235` ([`sources/600026020`](https://rism.online/sources/600026020))
- **Source Date:** 18th century
- **Scoring & Key:** D major · cemb solo, vl 1, vl 2, vla, b (complete 5 parts)
- **Breitkopf PAEC:** `2.''D4A/q6G{8F6EF}4.D{8'A''DF}/{6FExDE}`

#### Why I Believe This Is a Match

- **Notes match (14 opening notes verbatim):** All 14 printed opening notes (13 main notes plus the opening grace note) match verbatim—including the dotted rhythms, rising D-major arpeggio, and chromatic D-sharp lower neighbor in bar 3.
- **Instruments match (and restore missing orchestral parts):** Both Breitkopf and the anonymous Seitenstetten Abbey manuscript call for solo harpsichord plus strings (2 violins, viola, bass—no horns). Crucially, this anonymous copy preserves all 5 parts intact.
- **Why it's a major part-recovery rather than a totally lost work:** My multi-model audit found that this concerto already survives under Steffan's name at Schloss Zeil in Germany (`PicŠ Š.117`, [RISM 456014703](https://rism.online/sources/456014703))—which automated matching missed because the Schloss Zeil copy is **missing its 1st violin, 2nd violin, and bass parts**. Attributing this anonymous Austrian copy therefore turns an unperformable fragment back into a complete, playable concerto.
- **Other signals (plus a fascinating opera puzzle):** Breitkopf printed the surname as 'STEFFANI,' a common 18th-century spelling of Bohemian-Viennese master Joseph Anton Steffan (piano teacher to Marie Antoinette)—confirmed because sibling Concerto II matches a known Steffan manuscript in Louisville. Bonus mystery: this exact 14-note theme (grace note, chromatic D-sharp, and all) also appears transposed up a half-step in Antonio Boroni's 1766 opera aria *'Sento oimè che il mio cervello.'*

> **Verification Status & Why Offline Checks Remain:** The attribution to Steffan (`PicŠ Š.117`) is strongly supported and ready for specialist review / RISM submission. The remaining specialist step is comparing scans of Seitenstetten's undigitized manuscript against Schloss Zeil to confirm all three movements match—and to investigate the intriguing musical link with Boroni's 1766 opera.

---
<a id="7-georg-christoph-wagenseil--aria-quanto-fido-ladorai"></a>

### 7. Georg Christoph Wagenseil (1715–1777) — Aria 'Quanto fido l'adorai' in A major (Andantino)

**Status:** `Strongly Supported Attribution · Sole RISM-Indexed Musical Witness (Pending Specialist Review)` · **Breitkopf JSONL ID:** `part6_1765_voci:p013_single_r_r04`

| Breitkopf Printed Excerpt (Part VI (1765), p. 13) | Matched RISM *Anonymus* Incipit (`B-Bc 5328`) |
| :---: | :---: |
| ![Breitkopf excerpt](findings/breitkopf/excerpts/part6_1765_voci__p013_single_r_r04.png) | ![RISM incipit](findings/breitkopf/rism_incipits/part6_1765_voci__p013_single_r_r04.png) |
| *Heading:* WAGENSEIL. — I. Quanto fido l'adorai (Soprano, 2 Violini, Viola, Basso) ([MDZ Scan ↗](https://www.digitale-sammlungen.de/en/view/bsb10624208?page=13)) | *Part:* `S` · Clef `C-1` · Key `xFCG` · Meter `2/4` ([RISM Record ↗](https://rism.online/sources/706000199)) |

- **Holding Archive:** Bibliothèque du Conservatoire Royal, Brussels — `B-Bc 5328` ([`sources/706000199`](https://rism.online/sources/706000199))
- **Source Date:** 18th century (Divers Airs italiens)
- **Scoring & Key:** A major · Soprano, keyboard reduction (clav/b)
- **Vocal Text:** *"Quanto fido l'adorai"*
- **Breitkopf PAEC:** `6''ED/{6CD}{6DE}{6EF}8F/8'GA`

#### Why I Believe This Is a Match

- **Notes & lyrics match:** Both the 11-note rising soprano melody in A major (2/4 time) and the exact Italian opening line *'Quanto fido l'adorai'* match verbatim between Breitkopf (1765) and the anonymous Brussels manuscript.
- **Instruments match (keyboard reduction):** Breitkopf advertises the full orchestral version (soprano with strings); the anonymous Brussels volume preserves a contemporary voice-and-keyboard reduction of the exact same aria.
- **Sole RISM-indexed copy (though orchestral parts exist offline):** This is the only musical copy of the aria indexed anywhere in RISM. However, my audit caught a citation in Robert Eitner's classic 1904 source lexicon (Vol. X) noting named orchestral parts in Rostock, Germany—which simply haven't been entered into RISM yet. So this is a high-value anonymous attribution rather than a completely lost piece.
- **Other signals:** Georg Christoph Wagenseil was Imperial Court Composer in Vienna (the elder statesman young Mozart famously asked to turn pages for him at Schönbrunn Palace). His vocal works have never received a modern thematic catalogue, and `B-Bc 5328` was the last remaining anonymous aria in its Brussels sequence.

> **Verification Status & Why Offline Checks Remain:** This attribution of Brussels `B-Bc 5328` to Wagenseil is strongly supported and ready for specialist review / RISM submission. An optional scholarly follow-up is checking the un-indexed Rostock orchestral parts and Wagenseil's Viennese opera scores (in Vienna's National Library) to identify which specific opera this aria came from.

---
<a id="8-agostino-accorimboni--das-herbstabentheur-aria-2"></a>

### 8. Agostino Accorimboni (1739–1818) — Aria 'Mit der Liebesgöttin Blicken' from Das Herbstabentheur (Il finto cavaliere)

**Status:** `Strongly Supported Attribution (Pending Specialist Review)` · **Breitkopf JSONL ID:** `supp16_1785_87:p041_left_l_r06`

| Breitkopf Printed Excerpt (Supplement XVI (1785–1787), p. 40) | Matched RISM *Anonymus* Incipit (`D-B Mus.ms. 30076 (pp. 27–33)`) |
| :---: | :---: |
| ![Breitkopf excerpt](findings/breitkopf/excerpts/supp16_1785_87__p041_left_l_r06.png) | ![RISM incipit](findings/breitkopf/rism_incipits/supp16_1785_87__p041_left_l_r06.png) |
| *Heading:* Opera. Das Herbstabentheur. Da Sign. AGOSTI. — 2. Aria ('Mit der Liebes Göt-') ([MDZ Scan ↗](https://www.digitale-sammlungen.de/en/view/bsb11034635?page=41)) | *Part:* `cemb` · Clef `C-1` · Key `bBE` · Meter `c` ([RISM Record ↗](https://rism.online/sources/455026364)) |

- **Holding Archive:** Staatsbibliothek zu Berlin – Preußischer Kulturbesitz — `D-B Mus.ms. 30076 (pp. 27–33)` ([`sources/455026364`](https://rism.online/sources/455026364))
- **Source Date:** 1775–1799 (Breslau/Silesian provenance)
- **Scoring & Key:** B-flat major · Soprano, harpsichord reduction
- **Vocal Text:** *"Mit der Liebesgöttin Blicken"*
- **Breitkopf PAEC:** `8'FF/{8B''D}{8DF}4.F`

#### Why I Believe This Is a Match

- **Notes & lyrics match:** Exact note-for-note match in B-flat major (4/4 time) together with the German aria lyric *'Mit der Liebesgöttin Blicken'* (Breitkopf prints *'Mit der Liebes Göt-'* underneath the staff).
- **Instruments match (vocal reduction):** Breitkopf advertises the full orchestral aria from the comic opera *Das Herbstabentheur*; the anonymous Berlin anthology (copied in Silesia/Breslau) preserves a soprano-and-harpsichord reduction.
- **Known work, unattributed copy (a classic pseudonym trap):** Automated software initially flagged this as 'no named copy found' because Breitkopf shortened Roman opera composer Agostino Accorimboni's name to 'Sign. AGOSTI.' Auditing under his full name revealed surviving full opera scores in Karlsruhe, Hamburg, and Paris—so the opera isn't lost, but this is a strong case for attributing the anonymous Berlin copy in RISM.
- **Other signals:** All four AI auditors unanimously confirmed the match; Act I No. 1 of Breitkopf's same set matches the named Hamburg and Karlsruhe scores explicitly crediting Accorimboni.

> **Verification Status & Why Offline Checks Remain:** This match is strongly supported and ready for specialist review / RISM attribution update linking Berlin `D-B Mus.ms. 30076` (pp. 27–33) to Agostino Accorimboni's *Il finto cavaliere* / *Das Herbstabentheur*.

---
<a id="9-anton-ferdinand-titz--trois-duos-no-3-in-c-major"></a>

### 9. Anton Ferdinand Titz (1742–1810) — Trois duos pour deux violons, No. 3 in C major (Allegro)

**Status:** `Strongly Supported Attribution · 3-for-3 Set Match (Pending Specialist Review)` · **Breitkopf JSONL ID:** `supp15_1782_84:p015_right_r_r04`

| Breitkopf Printed Excerpt (Supplement XV (1782–1784), p. 15) | Matched RISM *Anonymus* Incipit (`D-MT Mus.ms. 4426`) |
| :---: | :---: |
| ![Breitkopf excerpt](findings/breitkopf/excerpts/supp15_1782_84__p015_right_r_r04.png) | ![RISM incipit](findings/breitkopf/rism_incipits/supp15_1782_84__p015_right_r_r04.png) |
| *Heading:* III. Duetti da Anton Ferdinand TITZ. Vienna. — III. (2 Violini) ([MDZ Scan ↗](https://www.digitale-sammlungen.de/en/view/bsb11034634?page=15)) | *Part:* `vl 1` · Clef `G-2` · Key `natural` · Meter `c` ([RISM Record ↗](https://rism.online/sources/454009784)) |

- **Holding Archive:** Kloster Metten, Musikbibliothek — `D-MT Mus.ms. 4426` ([`sources/454009784`](https://rism.online/sources/454009784))
- **Source Date:** Late 18th century
- **Scoring & Key:** C major · 2 violins
- **Breitkopf PAEC:** `4'G/4''C^'E^,G4.''C{8'G''CE}/4.E8D4C-/`

#### Why I Believe This Is a Match

- **Notes match (all 3 duets in the set):** Not only does Duet No. 3 match note-for-note in C major, but all three anonymous duets inside Metten Abbey's folder (in B-flat, G, and C) match all three duets printed under Anton Ferdinand Titz in Breitkopf 1782–84.
- **Instruments match:** Both Breitkopf and the anonymous Bavarian monastery manuscript are scored for two unaccompanied violins.
- **Known work, unattributed monastery copy:** The audit confirmed that these three duets survive in an 18th-century Viennese print by Torricella (`RISM A/I T 789`) and a named Vienna manuscript—so the music isn't lost, but the anonymous Kloster Metten copy has never been linked to Titz in RISM.
- **Other signals:** Checking spelling variants during the audit also uncovered a misfiled named copy catalogued under 'DITZ' in Keszthely, Hungary (`H-KE 1150`).

> **Verification Status & Why Offline Checks Remain:** This 3-for-3 set match is strongly supported and ready for specialist review / RISM attribution update linking `D-MT Mus.ms. 4426` (`RISM 454009781–454009784`) to Anton Ferdinand Titz.

---

## Part III — Audit Counter-Example: A Caught Misattribution (1)

Included for transparency: a real note-for-note match to Breitkopf where adversarial auditing caught a 260-year-old publisher misattribution and prevented a false claim.

<a id="10-seiffert--probable-carl-hockh-audit-counter-example"></a>

### 10. Breitkopf: 'Seiffert' → Probable Author: Carl Höckh (1707–1773) — Violin Solo / Sonata in A major (Adagio)

**Status:** `Rejected by Audit · Probable 1767 Breitkopf Misattribution` · **Breitkopf JSONL ID:** `supp02_1767:p015_left_l_r05`

| Breitkopf Printed Excerpt (Supplement II (1767), p. 14) | Matched RISM *Anonymus* Incipit (`B-Bc 26382/III`) |
| :---: | :---: |
| ![Breitkopf excerpt](findings/breitkopf/excerpts/supp02_1767__p015_left_l_r05.png) | ![RISM incipit](findings/breitkopf/rism_incipits/supp02_1767__p015_left_l_r05.png) |
| *Heading:* II. Soli di SEIFFERT, a Violino con Basso — I. ([MDZ Scan ↗](https://www.digitale-sammlungen.de/en/view/bsb11034621?page=15)) | *Part:* `vl` · Clef `G-2` · Key `xFCG` · Meter `c` ([RISM Record ↗](https://rism.online/sources/702002640)) |

- **Holding Archive:** Bibliothèque du Conservatoire Royal, Brussels — `B-Bc 26382/III` ([`sources/702002640`](https://rism.online/sources/702002640))
- **Source Date:** 1754 (autograph copybook of F. W. Rust)
- **Scoring & Key:** A major · vl, vlc
- **Breitkopf PAEC:** `{8''E6C'A}{8''EA}{8GE}8-6({B'''CD};3)/`

#### Audit Breakdown (Why I Rejected This Lead)

- **Notes & instruments DO match:** The musical match between Breitkopf's 1767 'Seiffert' Violin Solo I and anonymous Brussels `B-Bc 26382/III` is completely real—same distinctive A-major Adagio violin line with rising 16th-note triplet, same solo violin + bass scoring.
- **Why the attribution FAILS (why I rejected it):** Even 18th-century publishers like Breitkopf made mistakes. Three independent AI auditors checked the sibling piece sold right beside it ('Solo II di SEIFFERT') and discovered it matches a Berlin manuscript explicitly attributed to a different composer: **Carl Höckh**.
- **The smoking-gun provenance clue:** Inspecting the live RISM provenance of the Brussels volume revealed it is the personal 1754 music notebook hand-copied by **Friedrich Wilhelm Rust**—who was Carl Höckh's own violin student—and contains three named Carl Höckh sonatas right next to this anonymous piece.
- **Why it's included here:** This is a cautionary counter-example showing why a real note-for-note match to Breitkopf is never enough on its own: checking sibling works and copyist history caught a 260-year-old publisher misattribution before I could repeat it.

> **Verification Status & Why Offline Checks Remain:** Do **not** attribute this manuscript to J. G. Seyfert. It should be flagged for specialists instead as a probable Carl Höckh sonata misattributed by Breitkopf in 1767.

---

## Contact & Verification

If you are a musicologist, archivist, librarian, or performer who recognizes any of these sources, can help check one of the printed thematic catalogues or undigitized manuscripts listed above, or spots an error, please open a GitHub Issue or get in touch via **[franklee.me](https://franklee.me)**.

## Attributions & Image Licensing

- **Breitkopf printed excerpts** (`findings/breitkopf/excerpts/`) are cropped from open IIIF scans digitized by the [Bayerische Staatsbibliothek / MDZ Munich](https://www.digitale-sammlungen.de/) ([NoC-NC/1.0](https://rightsstatements.org/vocab/NoC-NC/1.0/), non-commercial reuse only).
- **1773 Prague manuscript opening** (`CZ-Pu 59 R 3876`, fol. 19v) is provided open access by the National Library of the Czech Republic via [Manuscriptorium](https://www.manuscriptorium.com/apps/index.php?direct=record&pid=AIPDIG-NKCR__59_R_3876___3ICKKPB-cs).
- Third-party facsimile excerpts in `findings/breitkopf/excerpts/` are **excluded** from the repository's MIT and CC-BY-4.0 licenses (see [`LICENSE`](LICENSE)).
- RISM metadata and incipits are licensed under [CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/) ([RISM](https://rism.info/)); modern RISM incipit graphics in `findings/breitkopf/rism_incipits/` are rendered with [Verovio](https://www.verovio.org/).
