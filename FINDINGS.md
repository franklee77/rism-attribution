# Curated Breitkopf → RISM Attribution & Rediscovery Findings

Between 1762 and 1787, Leipzig music dealer Johann Gottlob Immanuel Breitkopf published 22 illustrated catalogues printing the opening bars of roughly 15,000 works—thousands of which later vanished. Meanwhile, **[RISM](https://rism.info/)** (the world's open inventory of historical sheet music) contains 2.15 million musical openings, including hundreds of thousands of manuscripts whose composer is listed only as *Anonymus*.

I extracted **15,145** symbolic openings across four 18th-century European thematic catalogues (**Breitkopf 1762–1787** [`11,868`], **Ringmacher 1773** [`627`], **Lukas Sarasin, Basel** [`1,352`], and **Dresden Catholic Court Church 1765 & ca. 1780–84** [`1,298`]), matched them locally against the December 1, 2026 RISM open MARCXML snapshot, and audited **every single showcase case below across four independent AI model families** (Gemini Neon, Gemini Carbon, Claude Opus 5.6, and GPT-6.3 Astra) plus direct primary-manuscript facsimile checks (see [`docs/pipeline.md`](docs/pipeline.md)). Below are the **18 curated showcase cases**, grouped honestly into **9 preliminary rediscovery leads**, **2 landmark misattribution / lost-title identifications**, **6 strongly supported anonymous attributions of known works (pending specialist review)**, and **1 probable 1767 Breitkopf catalogue misattribution**.

## Summary at a Glance

| # | Composer | Work | Matched RISM Source | Verdict Tier |
|---:|---|---|---|---|
| 1 | [Maria Teresa Agnesi](#1-maria-teresa-agnesi--harpsichord-sonata-ii-in-g-major) | Harpsichord Sonata II in G major (Allegretto) | [`CZ-Pu 59 R 3876 (ff. 19v–20v)`](https://rism.online/sources/550501143) | Flagship Lead (Playable Edition) |
| 2 | [Johann Friedrich Fasch](#2-johann-friedrich-fasch--musique-de-table-in-g-major) | Musique de Table (Oboe Concerto / Suite) in G major | [`D-RUl SH 598 (olim Un 13)`](https://rism.online/sources/280002269) | Preliminary Rediscovery Lead |
| 3 | [Carl Stamitz](#3-carl-stamitz--bassoon-concerto-i-in-f-major) | Bassoon Concerto I in F major (Allegro con fuoco) | [`D-SWl Mus.346`](https://rism.online/sources/240007373) | Preliminary Rediscovery Lead (Listed Verschollen) |
| 4 | [Wilhelm Gottfried Enderle](#4-wilhelm-gottfried-enderle--violin-concerto-in-a-major) | Violin Concerto in A major | [`A-M VI 1231`](https://rism.online/sources/600094150) | Preliminary Rediscovery Lead |
| 5 | [Carl Höckh](#5-carl-hoeckh--violin-sonata-v-in-a-major) | Violin Sonata V in A major (Andante – Allegro – Polonaise – Menuet w/ 3 Var.) | [`D-B Mus.ms.anon. 1578`](https://rism.online/sources/1001191190) | Preliminary Rediscovery Lead (Digitized Full MS) |
| 6 | [Ignazio Fiorillo](#6-ignazio-fiorillo--sinfonia-i-in-g-major) | Sinfonia I in G major (for 4-part strings) | [`N-T XM 120`](https://rism.online/sources/170000065) | Preliminary Rediscovery Lead |
| 7 | [Franz Querfurth](#7-franz-querfurth--double-symphony-recovery-g-and-c) | Double Symphony Recovery: Sinfonia IV in G major & Sinfonia I in C major | [`D-Z Mu 847 (Sinf. IV) & D-Z Mu 850 (Sinf. I)`](https://rism.online/sources/220032361) | Preliminary Rediscovery Lead (Double Recovery) |
| 8 | [Christian Friedrich Schale](#8-christian-friedrich-schale--cembalo-flauto-sonatas) | Double Recovery: Sonatas II (D major) & I (F major) for Harpsichord & Flute | [`D-Bsa SA 4388, SA 4425 (4) & SA 4425 (3)`](https://rism.online/sources/469438800) | Preliminary Rediscovery Lead (Double Recovery · Ringmacher 1773) |
| 9 | [Andrea Bernasconi](#9-andrea-bernasconi--overture-11-in-d-major) | Overture / Sinfonia in D major (Allegro) | [`S-Skma Alströmer saml. 172:7`](https://rism.online/sources/190011124) | Preliminary Rediscovery Lead (Lukas Sarasin, Basel) |
| 10 | ['Mozart' → Anton Stamitz](#8-mozart-kv-deest--stamitz-symphonie-concertante) | Symphonie Concertante in F major (DTB F 10 / RISM A/I S 4350) | [`PL-CZ II-172`](https://rism.online/sources/300000865) | Solved Misattribution ('Mozart' KV deest → Anton/Carl Stamitz) |
| 11 | [Georg Philipp Telemann](#9-georg-philipp-telemann--der-weibliche-magister) | Comic Cantata 'Der weibliche Magister' (TVWV deest — Opening Aria) | [`D-Gs 2° Bibl. Uff. 562-563 Rara`](https://rism.online/sources/453001545) | Bidirectional Discovery (Lost TVWV deest Title Recovered) |
| 12 | [Angelo Maria Scaccia](#10-angelo-maria-scaccia--violin-concerto-op-1-no-1) | Violin Concerto in B-flat major, Op. 1 No. 1 (Dresden Schrank II, PS-66) | [`D-Dl Mus.2-O-1,19`](https://rism.online/sources/212003595) | Strongly Supported Attribution (Op. 1 No. 1, Schrank II PS-66) |
| 13 | [F.-A. Danican Philidor](#12-philidor--venez-sous-ces-bosquets-charmants) | Ariette 'Venez, venez sous ces bosquets charmants' (La paix du bocage, RISM A/I P 1948) | [`D-B Mus.ms. 30393 (52) & B-Br Ms II 3817 Mus`](https://rism.online/sources/450115204) | Strongly Supported Attribution (2 Anonymous MSS · Sarasin) |
| 14 | [Josef Antonín Štěpán](#11-josef-antonin-stepan--keyboard-concerto-in-d-major) | Keyboard Concerto in D major (PicŠ Š.117) | [`A-SEI V 1235`](https://rism.online/sources/600026020) | Strongly Supported Attribution (Restores Lost Parts) |
| 15 | [Georg Christoph Wagenseil](#12-georg-christoph-wagenseil--aria-quanto-fido-ladorai) | Aria 'Quanto fido l'adorai' in A major (Andantino) | [`B-Bc 5328`](https://rism.online/sources/706000199) | Strongly Supported Attribution (Sole RISM Witness) |
| 16 | [Agostino Accorimboni](#13-agostino-accorimboni--das-herbstabentheur-aria-2) | Aria 'Mit der Liebesgöttin Blicken' from Das Herbstabentheur (Il finto cavaliere) | [`D-B Mus.ms. 30076 (pp. 27–33)`](https://rism.online/sources/455026364) | Strongly Supported Attribution |
| 17 | [Anton Ferdinand Titz](#14-anton-ferdinand-titz--trois-duos-no-3-in-c-major) | Trois duos pour deux violons, No. 3 in C major (Allegro) | [`D-MT Mus.ms. 4426`](https://rism.online/sources/454009784) | Strongly Supported Attribution (3-for-3 Set) |
| 18 | ['Seiffert' → Carl Höckh](#15-seiffert--probable-carl-hockh-audit-counter-example) | Violin Solo / Sonata in A major (Adagio) | [`B-Bc 26382/III`](https://rism.online/sources/702002640) | Probable 1767 Breitkopf Misattribution |

---

## Part I — Flagship Preliminary Rediscovery Leads (9)

No named concordances for these works were found in the RISM snapshot searched (December 1, 2026 export; 1.66 million records). Two (**#1 Agnesi** and **#5 Höckh**) have open-access online facsimiles already visually verified note-for-note against Breitkopf. Each entry lists both the musical/provenance evidence and the exact offline library book or undigitized archive scan still needed for final confirmation.

<a id="1-maria-teresa-agnesi--harpsichord-sonata-ii-in-g-major"></a>

### 1. Maria Teresa Agnesi (1720–1795) — Harpsichord Sonata II in G major (Allegretto)

**Status:** `Flagship Lead · Playable Modern Edition Included` · **Breitkopf JSONL ID:** `supp02_1767:p027_left_r_r01`

| Breitkopf Printed Excerpt (Supplement II (1767), p. 26) | Matched RISM *Anonymus* Incipit (`CZ-Pu 59 R 3876 (ff. 19v–20v)`) |
| :---: | :---: |
| ![Breitkopf Printed Excerpt](findings/breitkopf/excerpts/supp02_1767__p027_left_r_r01.png) | ![RISM incipit](findings/breitkopf/rism_incipits/supp02_1767__p027_left_r_r01.png) |
| *Heading:* II. Sonate per il Cembalo Solo di AGNESI — No. II ([MDZ Scan ↗](https://www.digitale-sammlungen.de/en/view/bsb11034621?page=27)) | *Part:* `org` · Clef `C-1` · Key `xF` · Meter `c` ([RISM Record ↗](https://rism.online/sources/550501143)) |

> **Modern Performing Edition (48 measures, 3-model audited):** [**Modern Piano PDF (3 pp.)**](findings/breitkopf/agnesi_sonata_g/agnesi_sonata_g_major.pdf) · [**MIDI File (.mid)**](findings/breitkopf/agnesi_sonata_g/agnesi_sonata_g_major.mid) · [**MusicXML 3.1**](findings/breitkopf/agnesi_sonata_g/agnesi_sonata_g_major.musicxml) · [**Editorial Notes**](findings/breitkopf/agnesi_sonata_g/README.md)

- **Holding Archive:** National Library of the Czech Republic, Prague — `CZ-Pu 59 R 3876 (ff. 19v–20v)` ([`sources/550501143`](https://rism.online/sources/550501143))
- **Source Date:** 1773 (copy by Jakub Erhard Strachota)
- **Scoring & Key:** G major · Keyboard solo (catalogued in RISM as anonymous organ prelude)
- **Breitkopf PAEC:** `4''D8.G{3FG}4D-/4E8.G{3FG}4E-`

#### Why I Believe This Is a Match

- **Notes match (two voices, not just a tune):** Comparing the 1767 Breitkopf print directly against the open-access 1773 Prague manuscript shows an exact two-voice right-hand match across both opening bars—16 notes (10 top-voice melody notes shown in the PAEC string plus 6 inner-voice notes visible in the scan), right down to the soprano C-clef, dotted 32nd-note ornaments, and quarter rests.
- **Instrument & genre match:** RISM currently files this manuscript as an anonymous 'organ prelude,' simply because the 1773 copy had no title. Reading the actual digitized pages reveals a complete 48-measure, two-part Italian harpsichord sonata (marked *Allegretto*) driven by a continuous classical Alberti bass—matching Breitkopf's 'for solo harpsichord' (*per il Cembalo Solo*).
- **Listed as lost in Grove / Wikipedia (no named concordance in RISM snapshot):** Standard reference worklists (*Grove Music Online* / Wikipedia) explicitly list Agnesi's 1767 Breitkopf G-major keyboard sonata as **lost** (*"sonata, G, kbd, cited in 1767 Breitkopf catalogue"*)—and because companion Sonata I survives in two named Berlin manuscripts, that lost entry refers directly to this Sonata II. No named concordance for it was found in the RISM snapshot searched (1.66 million records), and only about a dozen solo keyboard works by Maria Teresa Agnesi—one of the 18th century's most celebrated women composers (and sister of mathematician Maria Gaetana Agnesi)—are known to survive.
- **Other signals:** Breitkopf sold this piece as 'Sonata II' in a pair of two Agnesi sonatas. Its companion, 'Sonata I,' is independently verified in two named Berlin manuscripts explicitly inscribed to 'Signora Agnese'—confirming Breitkopf had authentic Agnesi music on hand. I also transcribed all 48 measures into a modern piano edition audited bar-by-bar across three AI models.

> **Verification Status & Why Offline Checks Remain:** The Prague Strachota collection (`CZ-Pu 59 R 3876`) was catalogued only recently by Eliška Šedivá (2023), whose work feeds directly into live RISM `sources/550501143`—where fols. 19v–20v still read *Anonymus* ('organ prelude'). The remaining offline check is Pinuccia Carrer & Barbara Petrucci's printed *Composizioni per tastiera* Vols. I–II (2003, not freely readable online): although Prague is not among their listed sources, checking those two printed volumes confirms whether this exact 48-bar G-major *Allegretto* already survives in a different, un-RISM'd Italian manuscript (such as Milan or Modena), or whether Prague `59 R 3876` is the sole surviving copy.

---
<a id="2-johann-friedrich-fasch--musique-de-table-in-g-major"></a>

### 2. Johann Friedrich Fasch (1688–1758) — Musique de Table (Oboe Concerto / Suite) in G major

**Status:** `Preliminary Rediscovery Lead` · **Breitkopf JSONL ID:** `part3_1763_flauto:p029_single_r_r07`

| Breitkopf Printed Excerpt (Part III (1763), p. 27) | Matched RISM *Anonymus* Incipit (`D-RUl SH 598 (olim Un 13)`) |
| :---: | :---: |
| ![Breitkopf Printed Excerpt](findings/breitkopf/excerpts/part3_1763_flauto__p029_single_r_r07.png) | ![RISM incipit](findings/breitkopf/rism_incipits/part3_1763_flauto__p029_single_r_r07.png) |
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
| ![Breitkopf Printed Excerpt](findings/breitkopf/excerpts/supp12_1778__p041_left_l_r04.png) | ![RISM incipit](findings/breitkopf/rism_incipits/supp12_1778__p041_left_l_r04.png) |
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
| ![Breitkopf Printed Excerpt](findings/breitkopf/excerpts/supp01_1766__p034_single_r_r04.png) | ![RISM incipit](findings/breitkopf/rism_incipits/supp01_1766__p034_single_r_r04.png) |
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
<a id="5-carl-hoeckh--violin-sonata-v-in-a-major"></a>

### 5. Carl Höckh (1707–1773) — Violin Sonata V in A major (Andante – Allegro – Polonaise – Menuet w/ 3 Var.)

**Status:** `Preliminary Rediscovery Lead · Open-Access SBB Berlin Facsimile` · **Breitkopf JSONL ID:** `part2_1762_violino:p008_single_r_r05`

| Breitkopf Printed Excerpt (Part II (1762), p. 8) | Matched RISM *Anonymus* Incipit (`D-B Mus.ms.anon. 1578`) |
| :---: | :---: |
| ![Breitkopf Printed Excerpt](findings/breitkopf/excerpts/part2_1762_violino__p008_single_r_r05.png) | ![RISM incipit](findings/breitkopf/rism_incipits/part2_1762_violino__p008_single_r_r05.png) |
| *Heading:* VI. Sonate a Violino Solo con Basso, di C. HOECKH (Racc. II) — V. ([MDZ Scan ↗](https://www.digitale-sammlungen.de/en/view/bsb10624204?page=8)) | *Part:* `vl` · Clef `G-2` · Key `xFCG` · Meter `6/8` ([RISM Record ↗](https://rism.online/sources/1001191190)) |

- **Holding Archive:** Staatsbibliothek zu Berlin – Preußischer Kulturbesitz — `D-B Mus.ms.anon. 1578` ([`sources/1001191190`](https://rism.online/sources/1001191190))
- **Digitized Primary Manuscript:** [SBB Berlin Open-Access Facsimile (13 pp.) ↗](https://resolver.staatsbibliothek-berlin.de/SBB0003268100000000)
- **Source Date:** 1752 (signed 'J. L. A. Rust. Dessau 1752.')
- **Scoring & Key:** A major · vl, b (complete 4-movement sonata; 13 digitized pages)
- **Breitkopf PAEC:** `4''E8A{8.'A6''C8E}/q8E4D8C{6'BGAB''CE}`

#### Why I Believe This Is a Match

- **Notes match (visually verified against the 1752 manuscript):** Inspecting the open-access Staatsbibliothek zu Berlin facsimile directly alongside Breitkopf's 1762 print shows an exact opening match in A major, 6/8 time (*Andante*)—identical down to the grace-note appoggiatura on bar 2 and the rising 16th-note turn (differing only in a tiny written-out slide before the first high A).
- **Instrument & complete 4-movement form match:** Both Breitkopf (*a Violino Solo con Basso*) and Berlin `Mus.ms.anon. 1578` preserve a complete solo violin and continuo sonata (*Andante — Allegro — Polonaise — Menuet mit 3 Variationen*, 13 full pages online).
- **No named concordance in RISM snapshot:** Searching all 2.15 million incipits in the RISM snapshot searched turns up zero named or anonymous concordances for this sonata. Live RISM still files it as `Anonymus` with a doubtful attribution to F. W. Rust, and Edition MusanKo still lists it as anonymous.
- **Provenance clincher (Dessau 1752 & the Rust twin manuscript):** The manuscript cover is inscribed **`J. L. A. Rust. Dessau 1752.`**—Johann Ludwig Anton Rust (1721–1785), elder brother of Friedrich Wilhelm Rust (who later studied violin under Höckh at nearby Anhalt-Zerbst). Even better, my 4-model audit uncovered its physical twin from the exact same 1910 accession (`D-B Mus.ms.anon. 1574`, identically signed `'J. L. A. Rust. Dessau 1752.'` and also tagged `F. W. Rust [Doubtful]`), which is actually a known sonata by **Franz Benda (`LeeB 3.117`)**—proving J. L. A. Rust was strictly the copyist/owner in 1752. Sibling Sonata I of Breitkopf's `HOECKH Racc. II` matches `D-Dl Mus.2976-R-3` explicitly marked `'del Sig.re Hoeck'` in Pisendel's hand.

> **Verification Status & Why Offline Checks Remain:** Unanimously rated a strong rediscovery candidate across all four audit models, with one honest caveat: two other sonatas in Breitkopf's `HOECKH Racc. II` set (Nos. II and III) show competing attribution overlap with Franz Benda (`LeeB 3.110`) and J. F. Fasch (`D-Dl Mus.2423-R-3`), so Höckh's authorship remains provisional until the un-incipited inner movements (II *Allegro* and III *Polonoise*) on the SBB scan are transcribed and checked against Lee's Benda catalogue, Höckh inventories, and SBB/Zerbst archival records.

---
<a id="6-ignazio-fiorillo--sinfonia-i-in-g-major"></a>

### 6. Ignazio Fiorillo (1715–1787) — Sinfonia I in G major (for 4-part strings)

**Status:** `Preliminary Rediscovery Lead` · **Breitkopf JSONL ID:** `supp02_1767:p003_right_l_r08`

| Breitkopf Printed Excerpt (Supplement II (1767), p. 3) | Matched RISM *Anonymus* Incipit (`N-T XM 120`) |
| :---: | :---: |
| ![Breitkopf Printed Excerpt](findings/breitkopf/excerpts/supp02_1767__p003_right_l_r08.png) | ![RISM incipit](findings/breitkopf/rism_incipits/supp02_1767__p003_right_l_r08.png) |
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
<a id="7-franz-querfurth--double-symphony-recovery-g-and-c"></a>

### 7. Franz Querfurth (fl. 1760s) — Double Symphony Recovery: Sinfonia IV in G major & Sinfonia I in C major

**Status:** `Preliminary Rediscovery Lead · Double Symphony Recovery (2 Works in Zwickau)` · **Breitkopf JSONL ID:** `supp01_1766:p017_single_l_r09`

| Breitkopf Printed Excerpt (Supplement I (1766), p. 17) | Matched RISM *Anonymus* Incipit (`D-Z Mu 847 (Sinf. IV) & D-Z Mu 850 (Sinf. I)`) |
| :---: | :---: |
| ![Breitkopf Printed Excerpt](findings/breitkopf/excerpts/supp01_1766__p017_single_l_r09.png) | ![RISM incipit](findings/breitkopf/rism_incipits/supp01_1766__p017_single_l_r09.png) |
| *Heading:* VII. Sinf. del Sigr. QUERFURTH — IV. (G major) & I. (C major), a 8 V. 2 C. 2 Ob. ([MDZ Scan ↗](https://www.digitale-sammlungen.de/en/view/bsb10624209?page=17)) | *Part:* `vl 1` · Clef `G-2` · Key `xF` · Meter `c` ([RISM Record ↗](https://rism.online/sources/220032361)) |

- **Holding Archive:** Ratsschulbibliothek, Zwickau — `D-Z Mu 847 (Sinf. IV) & D-Z Mu 850 (Sinf. I)` ([`sources/220032361`](https://rism.online/sources/220032361))
- **Source Date:** 18th century (complete 4-movement 8-part sets)
- **Scoring & Key:** G major (IV) & C major (I) · Mu 847: vl (2), vla, b, fl (2), cor (2) · Mu 850: vl (2), vla, b, ob (2), cor (2)
- **Breitkopf PAEC:** `4''G{6GFGA}4B{6BAB'''C}/4D''BGD/`

#### Why I Believe This Is a Match

- **Notes match across TWO symphonies from the same Breitkopf set:** Sinfonia IV in G major (`D-Z Mu 847`, shown above) matches all 14 opening notes verbatim—including its rising 16th-note turns and plunging G-major arpeggio. Just three shelfmarks away in the same Zwickau archive, **`D-Z Mu 850`** ([RISM `sources/220032364`](https://rism.online/sources/220032364)) matches **Sinfonia I in C major** (`supp01_1766:p017_single_l_r06`, `4'C/CEG''C/EC-'C/C`) from the exact same Breitkopf `VII. Sinf. del Sigr. QUERFURTH` set.
- **Instruments match (with one standard woodwind swap):** Both Zwickau folders preserve complete 4-movement, 8-part orchestral symphonies. `Mu 850` matches Breitkopf's `2 C. 2 Ob.` strings-and-winds scoring identically; `Mu 847` uses `2 Fl.` instead of `2 Ob.` (a routine 18th-century orchestral substitution).
- **No named concordances in RISM snapshot (triples known RISM corpus):** Only **one** named Franz Querfurth source exists anywhere in RISM (`D-RH Ms 888`, E-flat symphony). Searching all 8 movements of `Mu 847` and `Mu 850` across all 2.15 million RISM incipits yields zero concordances—so confirming these two would triple Querfurth's surviving RISM symphonic corpus from 1 to 3.
- **Set link & honest attribution caveat:** Crucially, that sole named Querfurth source in RISM (`D-RH Ms 888`, `sources/450017497`) matches **Sinfonia V** on the very same Breitkopf page! *Transparent caveat:* RISM lists `D-RH Ms 888` as `Querfurth [Conjectural]` alongside `Kunze [Ascertained]`, and `Mu 850`'s C-major triad opening is simple enough that its case leans heavily on its proximity to `Mu 847`—making physical collation in Zwickau essential.

> **Verification Status & Why Offline Checks Remain:** Neither Zwickau manuscript is digitized online. Ordering scans of `D-Z Mu 847` and `D-Z Mu 850` from Ratsschulbibliothek Zwickau (to compare paper, watermarks, and copyist hands) and checking Jan LaRue's printed symphony catalogue (`Q300`) plus the Querfurth/Kunze overlap on `D-RH Ms 888` are needed before finalizing authorship.

---
<a id="8-christian-friedrich-schale--cembalo-flauto-sonatas"></a>

### 8. Christian Friedrich Schale (1713–1800) — Double Recovery: Sonatas II (D major) & I (F major) for Harpsichord & Flute

**Status:** `Preliminary Rediscovery Lead · Double Recovery across 3 Berlin Sing-Akademie MSS (Ringmacher 1773)` · **Ringmacher JSONL ID:** `ringmacher_1773:p015_r06`

| Ringmacher Printed Excerpt (Ringmacher (Berlin, 1773), p. 11) | Matched RISM *Anonymus* Incipit (`D-Bsa SA 4388, SA 4425 (4) & SA 4425 (3)`) |
| :---: | :---: |
| ![Ringmacher Printed Excerpt](findings/breitkopf/excerpts/ringmacher_1773__p015_r06.png) | ![RISM incipit](findings/breitkopf/rism_incipits/ringmacher_1773__p015_r06.png) |
| *Heading:* Ringmacher (1773), p. 11 — II. Schale (D major) & I. Schale (F major), Cembalo e Flauto ([MDZ Scan ↗](https://www.digitale-sammlungen.de/en/view/bsb10599934?page=15)) | *Part:* `cemb` · Clef `C-1` · Key `xFC` · Meter `c/` ([RISM Record ↗](https://rism.online/sources/469438800)) |

- **Holding Archive:** Sing-Akademie zu Berlin, Notenarchiv — `D-Bsa SA 4388, SA 4425 (4) & SA 4425 (3)` ([`sources/469438800`](https://rism.online/sources/469438800))
- **Source Date:** ca. 1750–1800 (3 anonymous Berlin Sing-Akademie copies)
- **Scoring & Key:** D major (II) & F major (I) · cemb part surviving; RISM cataloguer independently noted missing upper melodic voice (now identified as Flauto)
- **Ringmacher PAEC:** `4''AA+{8A'''D''AG}/2Gt4FE/`

#### Why I Believe This Is a Match

- **Notes match verbatim across TWO sonatas and THREE Berlin manuscripts:** Ringmacher's 1773 Berlin catalogue prints `II. Schale.` (D major) right below `I. Schale.` (F major) under *Trii a Cembalo* (`Cembalo, Flauto`). Both match verbatim across three anonymous Sing-Akademie zu Berlin manuscripts: `II. Schale.` matches **both** `D-Bsa SA 4388` ([469438800](https://rism.online/sources/469438800)) and `D-Bsa SA 4425 (4)` ([469442504](https://rism.online/sources/469442504)), while sibling `I. Schale.` (`p015_r05`) matches **`D-Bsa SA 4425 (3)`** ([469442503](https://rism.online/sources/469442503)) sitting immediately before `SA 4425 (4)` in the exact same bundle!
- **Solves a RISM cataloguer's own mystery:** On `D-Bsa SA 4388`, the RISM cataloguer independently wrote: *"Möglicherweise handelt es sich um keine reine Cembalosonate, sondern um ein Werk für eine (nicht erhaltene) Oberstimme und Cembalo"* ('Possibly not a pure harpsichord sonata, but a work for a lost upper voice and harpsichord'). Ringmacher 1773 identifies that missing upper voice as **Flauto** (flute).
- **No named concordances in RISM snapshot (4/4 unanimous audit):** All four independent audit models confirmed all three `D-Bsa` records remain `Anonymus` on live `rism.online` (updated Dec 2026), with zero named copies of this pair surviving in RISM. Sing-Akademie zu Berlin already holds 13 named works by Berlin court musician Christian Friedrich Schale.

> **Verification Status & Why Offline Checks Remain:** Only the harpsichord (`cemb`) parts survive in `D-Bsa SA 4388` and `SA 4425 (3)–(4)` (the flute parts are lost). Check Berlin Sing-Akademie / Zelter archival inventories and Schale worklists offline to confirm no named flute part survives separately.

---
<a id="9-andrea-bernasconi--overture-11-in-d-major"></a>

### 9. Andrea Bernasconi (ca. 1706–1784) — Overture / Sinfonia in D major (Allegro)

**Status:** `Preliminary Rediscovery Lead · 22/22 Unique Match (Lukas Sarasin Catalogue, Basel)` · **Sarasin JSONL ID:** `sarasin:p005_r04`

| Sarasin Handwritten Excerpt (Lukas Sarasin (Basel, ca. 1760–1802), p. 1) | Matched RISM *Anonymus* Incipit (`S-Skma Alströmer saml. 172:7`) |
| :---: | :---: |
| ![Sarasin Handwritten Excerpt](findings/breitkopf/excerpts/sarasin__p005_r04.png) | ![RISM incipit](findings/breitkopf/rism_incipits/sarasin__p005_r04.png) |
| *Heading:* Lukas Sarasin Catalogue (Basel, ca. 1760–1802), p. 1 — Overture 11. à 6. Allegro (Bernasconi) ([e-manuscripta Scan ↗](https://doi.org/10.7891/e-manuscripta-13836)) | *Part:* `vl 1` · Clef `G-2` · Key `xFC` · Meter `c` ([RISM Record ↗](https://rism.online/sources/190011124)) |

- **Holding Archive:** Musik- och teaterbiblioteket, Stockholm — `S-Skma Alströmer saml. 172:7` ([`sources/190011124`](https://rism.online/sources/190011124))
- **Source Date:** 1750–1799 (Alströmer Collection)
- **Scoring & Key:** D major · vl (2), vla, b (Sarasin lists 2 vl, 2 cor, vla, b; routine horn omission in chamber copies)
- **Sarasin PAEC:** `4'D^A^''F{8.''A6G}{6F'DEF}{6GAB''C}/4'D^A^''F{8.''A6G}{6F'DEF}{6GAB''C}/`

#### Why I Believe This Is a Match

- **Notes match 22 for 22 verbatim (unique in 2.15M RISM incipits):** Every single pitch, octave drop (`F#5 → D4`), dotted rhythm, and ascending D-major scale across both opening bars (`22/22` notes, `21/21` intervals, `IDF = 127.17`) matches identically between Lukas Sarasin's handwritten Basel thematic catalogue (`p. 1`, crossed out so the Basel copy itself is lost) and anonymous Stockholm `S-Skma Alströmer saml. 172:7`.
- **Zero competing attributions across all 4 audit models:** All four independent audit models confirmed `sources/190011124` is still `Anonymus` on live `rism.online`, is the sole match to this 22-note opening across all 2.15M RISM incipits, and has zero competing composer claims in RISM.
- **No incipited named Bernasconi copy in RISM:** None of the ~20 incipited Bernasconi D-major symphonies or opera overtures in RISM match this opening. Andrea Bernasconi served as court *Kapellmeister* in Munich and was widely celebrated across 18th-century Europe.

> **Verification Status & Why Offline Checks Remain:** Check the un-incipited named Bernasconi D-major symphony in Sweden (`S-Uu Instr. mus. i hs. 13:11`, [sources/190006708](https://rism.online/sources/190006708), 4 strings, 1751–1778) and un-incipited `I-Vc` Venice D-major symphonies, plus Jan LaRue's printed symphony catalogue, to see whether a named copy already survives un-incipited.

---

## Part II — Landmark Misattribution Corrections & Lost-Title Identifications (2)

Beyond anonymous manuscripts, cross-matching Breitkopf against all 2.15 million RISM incipits also catches misattributed named manuscripts and solves bidirectional catalogue mysteries—including a Polish manuscript attributed to **"Mozart" (`KV deest`)** that matches Breitkopf's 1781 Stamitz entry (redirected by Kaiser to **Anton Stamitz**), and an anonymous 1765 Breitkopf comic cantata that names a lost **`TVWV deest` Georg Philipp Telemann** work.

<a id="8-mozart-kv-deest--stamitz-symphonie-concertante"></a>

### 10. RISM: 'Mozart' (KV deest) → Anton Stamitz (Breitkopf: 'Carlo STAMITZ') — Symphonie Concertante in F major (DTB F 10 / RISM A/I S 4350)

**Status:** `Solved Misattribution · De-Attributes 'Mozart' KV deest Manuscript (Kaiser → Anton Stamitz)` · **Breitkopf JSONL ID:** `supp14_1781:p005_left_r_r08`

| Breitkopf Printed Excerpt (Supplement XIV (1781), p. 4) | Matched RISM 'Mozart' (KV deest) Incipit (`PL-CZ II-172`) |
| :---: | :---: |
| ![Breitkopf Printed Excerpt](findings/breitkopf/excerpts/supp14_1781__p005_left_r_r08.png) | ![RISM incipit](findings/breitkopf/rism_incipits/supp14_1781__p005_left_r_r08.png) |
| *Heading:* IV. Sinf. da Carlo STAMITZ — IV. a Ob. pr. Fag. pr. 2 Ob. 2 Viol. 2 Viole e B. ([MDZ Scan ↗](https://www.digitale-sammlungen.de/en/view/bsb11034633?page=5)) | *Part:* `vl 1` · Clef `G-2` · Key `bB` · Meter `c/` ([RISM Record ↗](https://rism.online/sources/300000865)) |

- **Holding Archive:** Archiwum Ojców Paulinów na Jasnej Górze, Częstochowa — `PL-CZ II-172` ([`sources/300000865`](https://rism.online/sources/300000865))
- **Source Date:** c. 1790–1800 (donated 1812; cover: 'Del Sige Mozart')
- **Scoring & Key:** F major · ob obl, fag obl, ob (2), cor (2), vl (2), vla (2), b
- **Breitkopf PAEC:** `2'F4.C8A/2F4-{6'''CDC''B}`

#### Why I Believe This Is a Match

- **Notes & unusual scoring match 100% verbatim:** Every single note, octave leap, dotted rhythm, rest, and high 16th-note flourish (`2'F4.C8A/2F4-{6'''CDC''B}`) matches identically in F major—alongside the exact same unusual scoring for solo oboe, solo bassoon, 2 orchestral oboes, 2 violins, and **2 violas** (plus 2 ad-lib horns in Poland).
- **De-attributes an unrecorded 'Mozart KV deest' puzzle in RISM:** The Jasna Góra cover reads `'Del Sige Mozart'`, so live RISM (as well as Podejko 1992 no. 963 and Poland's NIFC portal) files it under Mozart as `KV deest` with the cataloguer note **`'Brak konkordancji'`** ('No concordances found') and penciled question marks (`'Mozart ? Symf Concert.'`). Live RISM makes zero mention of Breitkopf 1781 or either Stamitz brother.
- **How the 4-model audit caught a double misattribution (Carl vs. Anton Stamitz!):** Breitkopf (1781, p. 4) printed this piece under **`Carlo STAMITZ`**, and my initial check assumed Carl Stamitz. However, during adversarial auditing, GPT-6.3 Astra pulled the open-access PDF of Fritz Kaiser's *Carl Stamitz* thematic catalogue (1962 / 2023 ed. Knüchel, pp. 152 & 317, `S.c. Nr. 21 / DTB F 10`), where Kaiser **explicitly redirects Breitkopf 1781 p. 4 No. IV to Carl's brother Anton Stamitz** (*'Ist von Anton Stamitz gedruckt bei Sieber, Paris'*—surviving complete as **`RISM A/I S 4350`**, `sources/990060674`, at `F-Pn VM25-71/72`, whereas Carl's Sieber No. 21 `S 4452` at `D-Mbs` preserves only a single `vl II` partbook).
- **What this means honestly:** `PL-CZ II-172` is almost certainly **not Mozart** and is instead a newly linked Polish concordance of Breitkopf's 1781 Stamitz entry (`DTB F 10`, attributed by Kaiser to **Anton Stamitz**)—a vivid example of why multi-model auditing matters, since it caught a sibling-composer swap *before* publication!

> **Verification Status & Why Offline Checks Remain:** Compare the surviving Jasna Góra parts (`PL-CZ II-172`, including the 6/8 *Chasse* second movement) directly against Anton Stamitz's complete Paris Sieber print (`RISM A/I S 4350`, `F-Pn VM25-71/72`) and Munich's lone `vl II` part of Carl Stamitz's `S 4452` (`sources/990060779`, `D-Mbs`) to finalize the Anton vs. Carl print identity and update RISM.

---
<a id="9-georg-philipp-telemann--der-weibliche-magister"></a>

### 11. Georg Philipp Telemann (1681–1767) — Comic Cantata 'Der weibliche Magister' (TVWV deest — Opening Aria)

**Status:** `Bidirectional Discovery · 4/4 Unanimous Audit (Aria Level)` · **Breitkopf JSONL ID:** `part6_1765_voci:p036_single_f_r05`

| Breitkopf Printed Excerpt (Part VI (1765), p. 36) | Matched RISM Contrafactum Incipit (TVWV deest) (`D-Gs 2° Bibl. Uff. 562-563 Rara`) |
| :---: | :---: |
| ![Breitkopf Printed Excerpt](findings/breitkopf/excerpts/part6_1765_voci__p036_single_f_r05.png) | ![RISM incipit](findings/breitkopf/rism_incipits/part6_1765_voci__p036_single_f_r05.png) |
| *Heading:* Deutsche scherzhaffte Cantaten. I. ANONYMI — 5. Der weibliche Magister ('Ach wer flösset meinen Lippen') ([MDZ Scan ↗](https://www.digitale-sammlungen.de/en/view/bsb10624208?page=36)) | *Part:* `S` · Clef `C-1` · Key `xFCG` · Meter `c` ([RISM Record ↗](https://rism.online/sources/453001545)) |

- **Holding Archive:** Niedersächsische Staats- und Universitätsbibliothek, Göttingen — `D-Gs 2° Bibl. Uff. 562-563 Rara` ([`sources/453001545`](https://rism.online/sources/453001545))
- **Source Date:** 1733–1739 (Uffenbach sacred parody: 'Ach wie gar nichts sind die Menschen')
- **Scoring & Key:** D minor (Breitkopf Bass) ↔ F-sharp minor (Göttingen Soprano parody) · Breitkopf: Bass solo, 2 vl, cemb · Göttingen parody: Soprano, bc (opening aria only)
- **Vocal Text:** *"Ach wer flösset meinen Lippen (parodied as: Ach wie gar nichts sind die Menschen)"*
- **Breitkopf PAEC:** `4-8,DAF{6ED}8B{6AG}/8A{6GF}`

#### Why I Believe This Is a Match

- **Notes & rhythm match 1:1 identically after transposition:** All 11 opening pitches (`+7, -4, -1, -2, +8, -1, -2, +2, -2, -2`), written durations (`4- 8 8 8 16 16 8 16 16 / 8 16 16`, a **1:1** match), barline placement, and 8-syllable trochaic meter match verbatim between Breitkopf's D-minor Bass solo (`C|`) and Göttingen's F-sharp minor Soprano sacred contrafactum (`c`)—the sole 10-interval match across all 2.15 million RISM incipits. *(My 4-model audit also caught and fixed a 1-step OMR slip on note 1 in the JSONL: `,D` on the 3rd line of bass clef, not `,C`.)*
- **Solves a two-way historical mystery:** Unlike the leads in Part I, this is a **bidirectional** discovery: Göttingen's 1733–39 manuscript index (compiled by J. F. A. von Uffenbach decades *before* Breitkopf's 1765 print) already cited Telemann (*'Teleman in einer cantate: ach wer[?] flößet φ.'*, filed in RISM as **`TVWV deest`**), while Breitkopf listed *Der weibliche Magister* under **`ANONYMI`** (right alongside two other genuine Telemann comic cantatas in the same anonymous list: No. 21 = `TVWV 20:44` and No. 23 = `TVWV 20:49`).
- **Recovers title, key, scoring, and full lyric of the model cantata:** Joining the two sources simultaneously (1) links Breitkopf's anonymous comic cantata to Telemann, (2) supplies a likely title (*Der weibliche Magister*, 'The Female Master'), D-minor key, Bass solo + 2 violins + cembalo scoring, and full opening text (*'Ach wer flösset meinen Lippen'*, resolving the `[?]` in Göttingen's index).
- **Honest scope caveat (opening aria only):** Göttingen `sources/453001545` is a 3-movement sacred pasticcio (`Compilations`: movement 2 is Uffenbach's recitative and movement 3 is a duet borrowed from Christoph Graupner's *Waffne dich mein Geist*). So Göttingen preserves only the transposed **opening aria** (voice + continuo), not the complete secular cantata.

> **Verification Status & Why Offline Checks Remain:** Check Brit Reipsch's 2001/2006 studies of Uffenbach's Göttingen Telemann parodies, Werner Menke's printed *TWV* Vol. 2 (TWV 20 secular cantatas), and the Magdeburg Telemann-Zentrum bibliography offline to confirm *Der weibliche Magister* has not already been linked in print.

---

## Part III — Strongly Supported Anonymous Attributions of Known Works (6)

Pending specialist review: these works survive under the composer's name elsewhere, **but** the matched RISM manuscript is still catalogued as `Anonymus` in the snapshot searched—including Dresden Schrank II `PS-66` (**#10 Scaccia *Op. 1 No. 1***), a copy (**#11 Štěpán**) that restores missing orchestral parts to an incomplete score, and one (**#12 Wagenseil**) that is the sole RISM-indexed musical witness.

<a id="10-angelo-maria-scaccia--violin-concerto-op-1-no-1"></a>

### 12. Angelo Maria Scaccia (c. 1690–1761) — Violin Concerto in B-flat major, Op. 1 No. 1 (Dresden Schrank II, PS-66)

**Status:** `Strongly Supported Attribution · Known Work (Op. 1 No. 1) Solves Dresden PS-66` · **Breitkopf JSONL ID:** `part2_1762_violino:p037_single_l_r05`

| Breitkopf Printed Excerpt (Part II (1762), p. 37) | Matched RISM *Anonymus* Incipit (`D-Dl Mus.2-O-1,19`) |
| :---: | :---: |
| ![Breitkopf Printed Excerpt](findings/breitkopf/excerpts/part2_1762_violino__p037_single_l_r05.png) | ![RISM incipit](findings/breitkopf/rism_incipits/part2_1762_violino__p037_single_l_r05.png) |
| *Heading:* III. Concerti di SCACCIA — II. a Viol. Conc. 2 Viol. V. B. ([MDZ Scan ↗](https://www.digitale-sammlungen.de/en/view/bsb10624204?page=37)) | *Part:* `vl 1` · Clef `G-2` · Key `bB` · Meter `2/4` ([RISM Record ↗](https://rism.online/sources/212003595)) |

- **Holding Archive:** Sächsische Landesbibliothek (SLUB), Dresden — Hofkapelle Schrank II — `D-Dl Mus.2-O-1,19` ([`sources/212003595`](https://rism.online/sources/212003595))
- **Digitized Primary Manuscript:** [SLUB Dresden Open-Access Facsimile ↗](http://digital.slub-dresden.de/id337655057)
- **Source Date:** 1720–1725 / 1735–40 (copyists Grundig & J. G. Pisendel)
- **Scoring & Key:** B-flat major · vl solo, vl (2), vla, b, ob (2), cemb (complete 3-mvt parts)
- **Breitkopf PAEC:** `4''F{8G6FE}/{8FBAB}/{8F'B}{8''G6FE}/`

#### Why I Believe This Is a Match

- **Notes match across ALL 3 movements (confirmed against printed Op. 1!):** Direct comparison between Breitkopf (1762, p. 37), SLUB Dresden's digitized *Violino Primo* part, and Scaccia's named Amsterdam print ***Opera prima*** (*VI Concerti*, Le Cène plate 557, c. 1730, **`RISM A/I S 1132`**, `sources/990057593`, digitized via `F-Pn` / IMSLP) proves all three movements of Dresden `PS-66` match **Scaccia's *Op. 1 No. 1***—making this an airtight attribution of a known printed concerto rather than a lost work!
- **Solves an anonymous Pisendel / Dresden Schrank II concerto (plus a bonus sibling!):** Live RISM, SLUB Dresden, and the Pisendel catalogue (`PS-66`) all still list `D-Dl Mus.2-O-1,19`—copied in part by Dresden concertmaster **Johann Georg Pisendel** with added oboes—as `Anonymus`. Even better, Breitkopf's sibling **Concerto III** on the same page matches **Scaccia's *Op. 1 No. 2*** AND solves **`D-Dl Mus.4155-O-1`** (`sources/212003208`), currently misfiled in RISM under the garbled name **`"Gacia"`** (`"Guaccia"` on the cover = paleographic corruption of `"Scaccia"`)!
- **Why my 4-model audit moved this from Part I to Part III:** Because RISM A/I `S 1132` has no encoded musical incipits, automated search initially showed zero named RISM concordances. During the adversarial audit, both Claude Opus 5.6 and GPT-6.3 Astra inspected the actual Le Cène *Op. 1* PDF and proved the match to *Op. 1 No. 1*—turning a premature 'rediscovery' claim into a rock-solid anonymous-manuscript attribution.

> **Verification Status & Why Offline Checks Remain:** Check Pozzi (1995, p. 220), McVeigh & Hirshberg (`VeiI`), and SLUB's Hofmusik Schrank II custodians to confirm whether `PS-66` was previously linked to Scaccia Op. 1 No. 1 in print, and collate the solo/oboe parts against `F-Pn` and Uppsala to document Pisendel's Dresden performance adaptation.

---
<a id="12-philidor--venez-sous-ces-bosquets-charmants"></a>

### 13. François-André Danican Philidor (1726–1795) — Ariette 'Venez, venez sous ces bosquets charmants' (La paix du bocage, RISM A/I P 1948)

**Status:** `Strongly Supported Attribution · Attributes 2 Anonymous MSS (Lukas Sarasin Catalogue)` · **Sarasin JSONL ID:** `sarasin:p342_r01`

| Sarasin Handwritten Excerpt (Lukas Sarasin (Basel, ca. 1760–1802), p. 338) | Matched RISM *Anonymus* Incipit (`D-B Mus.ms. 30393 (52) & B-Br Ms II 3817 Mus`) |
| :---: | :---: |
| ![Sarasin Handwritten Excerpt](findings/breitkopf/excerpts/sarasin__p342_r01.png) | ![RISM incipit](findings/breitkopf/rism_incipits/sarasin__p342_r01.png) |
| *Heading:* Lukas Sarasin Catalogue (Basel, ca. 1760–1802) — Arie 792. à 4. Discante, Allegretto (Philidor) ([e-manuscripta Scan ↗](https://doi.org/10.7891/e-manuscripta-13836)) | *Part:* `vl` · Clef `G-2` · Key `xF` · Meter `2/4` ([RISM Record ↗](https://rism.online/sources/450115204)) |

- **Holding Archive:** Staatsbibliothek zu Berlin & KBR Royal Library of Belgium, Brussels — `D-B Mus.ms. 30393 (52) & B-Br Ms II 3817 Mus` ([`sources/450115204`](https://rism.online/sources/450115204))
- **Source Date:** 18th century (2 anonymous European manuscript copies)
- **Scoring & Key:** G major · S, vl, b (G major, 2/4, Allegretto)
- **Vocal Text:** *"Venez sous ces bosquets charmants"*
- **Sarasin PAEC:** `8''D/4D{6C'B''GE}/4D{6C'B''GE}/{8D6C'B}{8''C6'BA}/`

#### Why I Believe This Is a Match

- **Exact melody, French lyrics, key, meter & tempo across TWO anonymous MSS:** Lukas Sarasin's Basel catalogue attributes *'Vennes Vennes sous ces Bosquets Charmant'* in G major (`2/4`, *Allegretto*) to **Philidor** (the celebrated French opera composer and 18th-century chess champion). It matches **two** still-anonymous RISM manuscripts verbatim: Berlin `D-B Mus.ms. 30393 (52)` ([450115204](https://rism.online/sources/450115204)) and Brussels `B-Br Ms II 3817 Mus` ([700009120](https://rism.online/sources/700009120)).
- **Confirmed against Philidor's Parisian print & Berlin anthology context:** All four audit models independently confirmed the attribution and traced the work to Philidor & Trial's un-incipited Parisian print series *[24] Ariettes périodiques*, No. XIV (*La paix du bocage*, Paris: La Chevardière, ca. 1766–68, **`RISM A/I P 1948`**, `sources/990049435`). Even better, `D-B Mus.ms. 30393 (63)` in the very same Berlin anthology is already an explicitly named Philidor ariette!

> **Verification Status & Why Offline Checks Remain:** Both `D-B Mus.ms. 30393 (52)` and `B-Br Ms II 3817 Mus` are ready for specialist review and RISM attribution updates linking them to Philidor's *Ariettes périodiques* No. XIV (`RISM A/I P 1948`).

---
<a id="11-josef-antonin-stepan--keyboard-concerto-in-d-major"></a>

### 14. Josef Antonín Štěpán / Steffan (1726–1797) — Keyboard Concerto in D major (PicŠ Š.117)

**Status:** `Strongly Supported Attribution · Restores Lost Orchestral Parts (Pending Specialist Review)` · **Breitkopf JSONL ID:** `supp02_1767:p037_right_l_r06`

| Breitkopf Printed Excerpt (Supplement II (1767), p. 37) | Matched RISM *Anonymus* Incipit (`A-SEI V 1235`) |
| :---: | :---: |
| ![Breitkopf Printed Excerpt](findings/breitkopf/excerpts/supp02_1767__p037_right_l_r06.png) | ![RISM incipit](findings/breitkopf/rism_incipits/supp02_1767__p037_right_l_r06.png) |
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
<a id="12-georg-christoph-wagenseil--aria-quanto-fido-ladorai"></a>

### 15. Georg Christoph Wagenseil (1715–1777) — Aria 'Quanto fido l'adorai' in A major (Andantino)

**Status:** `Strongly Supported Attribution · Sole RISM-Indexed Musical Witness (Pending Specialist Review)` · **Breitkopf JSONL ID:** `part6_1765_voci:p013_single_r_r04`

| Breitkopf Printed Excerpt (Part VI (1765), p. 13) | Matched RISM *Anonymus* Incipit (`B-Bc 5328`) |
| :---: | :---: |
| ![Breitkopf Printed Excerpt](findings/breitkopf/excerpts/part6_1765_voci__p013_single_r_r04.png) | ![RISM incipit](findings/breitkopf/rism_incipits/part6_1765_voci__p013_single_r_r04.png) |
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
<a id="13-agostino-accorimboni--das-herbstabentheur-aria-2"></a>

### 16. Agostino Accorimboni (1739–1818) — Aria 'Mit der Liebesgöttin Blicken' from Das Herbstabentheur (Il finto cavaliere)

**Status:** `Strongly Supported Attribution (Pending Specialist Review)` · **Breitkopf JSONL ID:** `supp16_1785_87:p041_left_l_r06`

| Breitkopf Printed Excerpt (Supplement XVI (1785–1787), p. 40) | Matched RISM *Anonymus* Incipit (`D-B Mus.ms. 30076 (pp. 27–33)`) |
| :---: | :---: |
| ![Breitkopf Printed Excerpt](findings/breitkopf/excerpts/supp16_1785_87__p041_left_l_r06.png) | ![RISM incipit](findings/breitkopf/rism_incipits/supp16_1785_87__p041_left_l_r06.png) |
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
<a id="14-anton-ferdinand-titz--trois-duos-no-3-in-c-major"></a>

### 17. Anton Ferdinand Titz (1742–1810) — Trois duos pour deux violons, No. 3 in C major (Allegro)

**Status:** `Strongly Supported Attribution · 3-for-3 Set Match (Pending Specialist Review)` · **Breitkopf JSONL ID:** `supp15_1782_84:p015_right_r_r04`

| Breitkopf Printed Excerpt (Supplement XV (1782–1784), p. 15) | Matched RISM *Anonymus* Incipit (`D-MT Mus.ms. 4426`) |
| :---: | :---: |
| ![Breitkopf Printed Excerpt](findings/breitkopf/excerpts/supp15_1782_84__p015_right_r_r04.png) | ![RISM incipit](findings/breitkopf/rism_incipits/supp15_1782_84__p015_right_r_r04.png) |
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

## Part IV — Probable Breitkopf Catalogue Misattribution (1)

A real note-for-note concordance where our multi-model audit identified a 260-year-old **Breitkopf misattribution** rather than a genuine rediscovery under Breitkopf's printed composer name—while pointing the anonymous Brussels manuscript toward its probable true composer.

<a id="15-seiffert--probable-carl-hockh-audit-counter-example"></a>

### 18. Breitkopf: 'Seiffert' → Probable Author: Carl Höckh (1707–1773) — Violin Solo / Sonata in A major (Adagio)

**Status:** `Probable 1767 Breitkopf Misattribution · Audit Finding` · **Breitkopf JSONL ID:** `supp02_1767:p015_left_l_r05`

| Breitkopf Printed Excerpt (Supplement II (1767), p. 14) | Matched RISM *Anonymus* Incipit (`B-Bc 26382/III`) |
| :---: | :---: |
| ![Breitkopf Printed Excerpt](findings/breitkopf/excerpts/supp02_1767__p015_left_l_r05.png) | ![RISM incipit](findings/breitkopf/rism_incipits/supp02_1767__p015_left_l_r05.png) |
| *Heading:* II. Soli di SEIFFERT, a Violino con Basso — I. ([MDZ Scan ↗](https://www.digitale-sammlungen.de/en/view/bsb11034621?page=15)) | *Part:* `vl` · Clef `G-2` · Key `xFCG` · Meter `c` ([RISM Record ↗](https://rism.online/sources/702002640)) |

- **Holding Archive:** Bibliothèque du Conservatoire Royal, Brussels — `B-Bc 26382/III` ([`sources/702002640`](https://rism.online/sources/702002640))
- **Source Date:** 1754 (autograph copybook of F. W. Rust)
- **Scoring & Key:** A major · vl, vlc
- **Breitkopf PAEC:** `{8''E6C'A}{8''EA}{8GE}8-6({B'''CD};3)/`

#### Evidence Summary & Verification Status

- **Notes & instruments match:** The musical match between Breitkopf's 1767 'Seiffert' Violin Solo I and anonymous Brussels `B-Bc 26382/III` is completely real—same distinctive A-major Adagio violin line with rising 16th-note triplet, same solo violin + bass scoring.
- **Audit finding — a Breitkopf error, not a Seyfert rediscovery:** Rather than a genuine J. G. Seyfert rediscovery, my multi-model audit identified this as a probable 1767 Breitkopf misattribution. Three independent auditors checked the sibling piece sold right beside it ('Solo II di SEIFFERT') and discovered it matches a Berlin manuscript (`D-B Mus.ms. 10693`) explicitly attributed to **Carl Höckh**.
- **The smoking-gun provenance clue:** Inspecting the live RISM provenance of the Brussels volume revealed it is the personal 1754 music notebook hand-copied by **Friedrich Wilhelm Rust**—who was Carl Höckh's own violin student—and contains three named Carl Höckh sonatas right next to this anonymous piece.
- **What this means:** Even 18th-century publishers like Breitkopf occasionally misattributed manuscripts. Rather than repeating a 260-year-old catalogue error, the audit flags Breitkopf's 'Seiffert' heading as mistaken and points `B-Bc 26382/III` toward its probable true composer, Carl Höckh.

> **Verification Status & Why Offline Checks Remain:** Do **not** attribute this manuscript to J. G. Seyfert. It should be flagged for specialists instead as a probable Carl Höckh sonata misattributed by Breitkopf in 1767.

---

## Contact & Verification

If you are a musicologist, archivist, librarian, or performer who recognizes any of these sources, can help check one of the printed thematic catalogues or undigitized manuscripts listed above, or spots an error, please open a GitHub Issue or get in touch via **[franklee.me](https://franklee.me)**.

## Attributions & Image Licensing

- **Breitkopf printed excerpts** (`findings/breitkopf/excerpts/`) are cropped from open IIIF scans digitized by the [Bayerische Staatsbibliothek / MDZ Munich](https://www.digitale-sammlungen.de/) ([NoC-NC/1.0](https://rightsstatements.org/vocab/NoC-NC/1.0/), non-commercial reuse only).
- **1773 Prague manuscript opening** (`CZ-Pu 59 R 3876`, fol. 19v) is provided open access by the National Library of the Czech Republic via [Manuscriptorium](https://www.manuscriptorium.com/apps/index.php?direct=record&pid=AIPDIG-NKCR__59_R_3876___3ICKKPB-cs).
- Third-party facsimile excerpts in `findings/breitkopf/excerpts/` are **excluded** from the repository's MIT and CC-BY-4.0 licenses (see [`LICENSE`](LICENSE)).
- RISM metadata and incipits are licensed under [CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/) ([RISM](https://rism.info/)); modern RISM incipit graphics in `findings/breitkopf/rism_incipits/` are rendered with [Verovio](https://www.verovio.org/).
