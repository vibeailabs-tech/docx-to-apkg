---
name: docx-to-apkg
description: "Turn one Chinese-reading Word .docx into one Anki .apkg. Extract the underlined words, write a 7-column vocabulary TSV named YYYY_MM_DD_STT.tsv, then build a single .apkg of the same name whose cards sit in a deck named after that reading under B. 读书. Each package clones the SpoonFed++ card template into its own note type named with that reading id, so a character already studied on another day stays a separate note and can be studied again. Use this skill whenever the user supplies a .docx or .doc and wants Anki cards, an apkg, a vocabulary TSV, underlined-word extraction, docx sang apkg, làm bộ thẻ, lọc từ gạch chân, or the underlined Chinese words from a Word file turned into flashcards, even if they never say the word skill."
compatibility: Python 3 standard library only. Reads template/sample.apkg for the SpoonFed++ note type. Does not open the user's Anki collection.
---

# DOCX underlined words to one Anki package

One Word file becomes one vocabulary table and one `.apkg`. The package is named after the table. Cards belong to the reading deck `B. 读书::<YYYY年MM月>::<id>` (or `B. 读书::<id>` if the id does not use the date format).

`<skill-dir>` is the directory containing this SKILL.md. Quote every path. File names may contain spaces.

## Layout

The workspace shows two folders. This skill is one. The other is `output/`, sitting beside the skill folder, and it is the only place a finished `.apkg` is written. Tables stay inside the skill so the import folder never fills up with working files.

```
<parent>/
├── docx-to-apkg/                      this skill
│   ├── SKILL.md
│   ├── scripts/
│   │   ├── docx_underlined_words.py
│   │   └── build_apkg.py
│   ├── references/chinese-vocab-tsv.md
│   ├── template/sample.apkg           SpoonFed++ mold, read only
│   ├── extract/YYYY_MM_DD_STT.txt     underlined words, one per line
│   └── tsv/YYYY_MM_DD_STT.tsv         7-column vocabulary table
└── output/YYYY_MM_DD_STT.apkg         the only finished file
```

`<skill-dir>` is `docx-to-apkg/`. `<output-dir>` is `<parent>/output`. A reading uses the same `YYYY_MM_DD_STT` for the extract, the TSV, and the apkg. `output/` receives nothing except `.apkg` files.

## What the user gives you

- Path to one `.docx`. A `.doc` must be converted first (`textutil -convert docx FILE.doc` on macOS, or `soffice --headless --convert-to docx FILE.doc`), then run on the `.docx`.
- Optional reading date. Otherwise use today's date in the user's timezone.
- Optional request for traditional characters. Otherwise write simplified Chinese.

Do not ask for a deck name. The deck path is derived from the reading id automatically.

## Step 1 — Choose the reading id

Look at existing file names in `<skill-dir>/extract/`, `<skill-dir>/tsv/`, and `<output-dir>/` for today's date (or the date the user gave). `STT` is the next two-digit number after the highest one already used that day, or `01` when none exist. Never reuse or overwrite an id.

Example: `tsv/2026_11_23_01.tsv` already exists, so the next reading is `2026_11_23_02`.

## Step 2 — Extract underlined words

```bash
python3 "<skill-dir>/scripts/docx_underlined_words.py" "/path/to/file.docx" -o "<skill-dir>/extract/<id>.txt"
```

The script keeps the first occurrence of each word, merges adjacent underlined runs into one phrase (a tab or line break separates them), trims Western and Chinese punctuation at both ends, skips ruby pinyin, and prints the list. It only reads the document body, so words underlined in headers, footnotes, or comments are absent.

Empty list: stop. Delete the empty extract file if the script created one. Do not invent words, and do not write a TSV or an apkg.

## Step 3 — Keep every underlined word

Every line in the extract becomes one TSV row, in the same order. A word already listed in an older `tsv/*.tsv` still gets its row. Name those repeats in the report. They stay studyable: this package has its own note type, so Anki does not treat them as the older note.

## Step 4 — Write the TSV

Read `references/chinese-vocab-tsv.md` and follow its column rules. Write `tsv/<id>.tsv`. One row per extract line, same order. Keep a multi-character phrase as one row.

Check the file before building. Every row must have 7 non-empty fields, and the Vocabulary column must match the extract line for line (`diff` prints nothing):

```bash
awk -F'\t' 'NF!=7{bad++} END{print NR" rows, "(bad+0)" bad"}' "<skill-dir>/tsv/<id>.tsv"
tail -n +2 "<skill-dir>/tsv/<id>.tsv" | cut -f1 | diff - "<skill-dir>/extract/<id>.txt"
```

Fix the table when this check fails. Do not run the builder on a bad table.

## Step 5 — Build the package

```bash
python3 "<skill-dir>/scripts/build_apkg.py" "<skill-dir>/tsv/<id>.tsv"
```

The script writes `<output-dir>/<id>.apkg` and leaves `Audio` and `SP` empty. It copies the fields and card template from `template/sample.apkg`, then saves them as a new note type named `SpoonFed++ <id>` (the mold's name plus this reading id). The note type id is derived from `<id>`, not copied from the mold. GUID stays `guid_for(note type id, Hanzi)`. A different reading id is therefore a different note, and a character that already exists from another day imports as a new card. Cards are assigned to `B. 读书::<YYYY年MM月>::<id>`; the package also carries the parent decks, so import does not depend on Anki's Default deck.

Leave `template/sample.apkg` untouched. It is a real export and only a mold. If the user later changes SpoonFed++ in Anki, they replace this mold by exporting one deck that uses only that note type, with "Support older Anki versions" ticked. Do not point the built package back at the mold's note type id. That is what made repeated characters disappear on import.

If `<output-dir>/<id>.apkg` already exists, stop and ask before building again. Rebuilding the same `<id>` keeps the same note type and the same GUIDs. Importing that rebuild with Anki's default "Update notes: If newer" overwrites those notes and clears audio already added with HyperTTS. Another reading is a different note type and does not touch them. Rebuilding is safe only when the user says to rebuild, and that reimport should use "Update notes: Never" so audio on this reading survives.

## Report

Reply briefly with:

- how many underlined items were extracted
- which of those already appear in an older TSV, if any
- path of the extract file, the TSV, and the apkg
- the note type name (`SpoonFed++ <id>`) and deck path (`B. 读书::<YYYY年MM月>::<id>`)
- the 7-column and extract-match check results
- one import line: import normally. A character already studied on another day is a new note of this reading's note type, so it can be studied again. Choose "Update notes: Never" only when reimporting this same file and those notes already have audio.
