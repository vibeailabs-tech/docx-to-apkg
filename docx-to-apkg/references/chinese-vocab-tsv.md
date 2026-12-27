# Chinese vocabulary TSV

Column rules for the table. File location and the `YYYY_MM_DD_STT` id live in `SKILL.md`: write `tsv/<id>.tsv`.

## Columns

Exactly seven, tab-separated, in this order:

Vocabulary	Pronunciation	English	Vietnamese	Example	Sentence Pinyin	Sentence Translation

- Vocabulary: Chinese characters only.
- Pronunciation: pinyin with tone marks.
- English: concise English meaning.
- Vietnamese: concise Vietnamese meaning.
- Example: one natural, easy Chinese sentence that contains the vocabulary word.
- Sentence Pinyin: full pinyin with tone marks for the entire example sentence.
- Sentence Translation: English translation of the example sentence.

## Rules

- Always include the header row.
- One vocabulary item per row.
- No tab characters inside a cell, and no empty cells.
- Prefer simplified Chinese unless the user requests traditional Chinese.
- If a character or phrase is ambiguous, use the sense from the reading.
- After writing, confirm every row has exactly seven fields.
