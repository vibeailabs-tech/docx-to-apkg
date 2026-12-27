#!/usr/bin/env python3
import argparse, csv, datetime, hashlib, html, json, re, sqlite3, tempfile, time, unicodedata, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEMPLATE = ROOT / "template" / "sample.apkg"
OUTPUT_DIR = ROOT.parent / "output"
COLUMN_TO_FIELD = {
    "Vocabulary": "Hanzi",
    "Pronunciation": "Pinyin",
    "English": "English",
    "Vietnamese": "Vietnamese",
    "Example": "Example",
    "Sentence Pinyin": "Sentence Pinyin",
    "Sentence Translation": "Sentence Translation",
}
BASE91 = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789!#$%&()*+,-./:;<=>?@[]^_`{|}~"


def guid_for(*parts):
    n = int.from_bytes(hashlib.sha256("\x1f".join(parts).encode()).digest()[:8], "big")
    out = ""
    while n:
        n, r = divmod(n, len(BASE91))
        out = BASE91[r] + out
    return out


def notetype_id_for(reading_id, avoid):
    """Stable id for this reading. A new id makes the same Hanzi a new Anki note."""
    n = int.from_bytes(hashlib.sha256(f"docx-to-apkg\x1f{reading_id}".encode()).digest()[:8], "big")
    nid = 10**12 + (n % (9 * 10**12))
    return nid + 1 if nid == avoid else nid


def deck_id_for(name):
    """Stable deck id, so every package uses the same ids for shared parent decks."""
    n = int.from_bytes(hashlib.sha256(f"docx-to-apkg-deck\x1f{name}".encode()).digest()[:8], "big")
    return 10**12 + (n % (8 * 10**12))


def deck_json(base, deck_id, name, now):
    deck = dict(base)
    deck.update(id=deck_id, mod=now, name=name, usn=-1, collapsed=False, browserCollapsed=True,
                desc="", dyn=0, conf=1, extendNew=0, extendRev=0,
                reviewLimit=None, newLimit=None, reviewLimitToday=None, newLimitToday=None)
    for key in ("lrnToday", "revToday", "newToday", "timeToday"):
        deck[key] = [0, 0]
    return deck


def strip_html(s):
    s = re.sub(r"(?is)<style.*?</style>|<script.*?</script>", "", s)
    return html.unescape(re.sub(r"(?s)<.*?>", "", s))


def csum(s):
    return int(hashlib.sha1(strip_html(s).encode()).hexdigest()[:8], 16)


def dumps(o):
    return json.dumps(o, ensure_ascii=False, separators=(",", ":"))


def read_tsv(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        rows = [[c.strip() for c in r] for r in csv.reader(f, delimiter="\t", quoting=csv.QUOTE_NONE) if any(c.strip() for c in r)]
    if not rows:
        raise SystemExit(f"{path.name}: empty file")
    header, data = rows[0], rows[1:]
    if header != list(COLUMN_TO_FIELD):
        raise SystemExit(f"{path.name}: unexpected header {header}, expected {list(COLUMN_TO_FIELD)}")
    for n, r in enumerate(data, 2):
        if len(r) != len(header) or not all(r):
            raise SystemExit(f"{path.name}: bad row #{n}: {r}")
    return [dict(zip(header, r)) for r in data]


def main():
    parser = argparse.ArgumentParser(description="Build output/<tsv name>.apkg from one TSV. Clones the SpoonFed++ template into a note type named with the TSV stem, so the same Hanzi in another package is a new note. Audio fields stay empty. Cards go to a deck named after the reading under B. 读书.")
    parser.add_argument("tsv", help="path to one .tsv file; the .apkg uses the same name")
    args = parser.parse_args()

    tsv = Path(args.tsv)
    if tsv.suffix.lower() != ".tsv" or not tsv.is_file():
        raise SystemExit(f"not a .tsv file: {tsv}")
    rows = read_tsv(tsv)
    if not rows:
        raise SystemExit(f"{tsv.name}: no vocabulary rows")
    seen = set()
    for row in rows:
        vocab = row["Vocabulary"]
        if vocab in seen:
            raise SystemExit(f"{tsv.name}: duplicate Vocabulary {vocab!r}")
        seen.add(vocab)
    reading_id = unicodedata.normalize("NFC", tsv.stem)
    out = OUTPUT_DIR / f"{reading_id}.apkg"
    rebuilt = out.exists()

    now_ms = int(time.time() * 1000)
    now = now_ms // 1000
    with zipfile.ZipFile(TEMPLATE) as z:
        try:
            meta, stub, template_db = z.read("meta"), z.read("collection.anki2"), z.read("collection.anki21")
        except KeyError as e:
            raise SystemExit(f'{TEMPLATE}: {e.args[0]}; re-export it from Anki with "Support older Anki versions" ticked')

    with tempfile.TemporaryDirectory() as tmp:
        db_path = Path(tmp) / "collection.anki21"
        db_path.write_bytes(template_db)
        db = sqlite3.connect(db_path, isolation_level=None)
        conf_json, models_json, decks_json = db.execute("select conf, models, decks from col").fetchone()
        (model,) = json.loads(models_json).values()
        field_names = [f["name"] for f in sorted(model["flds"], key=lambda f: f["ord"])]
        missing = set(COLUMN_TO_FIELD.values()) - set(field_names)
        if missing:
            raise SystemExit(f"note type {model['name']} lacks fields {missing}")
        # Same fields and card template as the mold, but a new note type per reading.
        # Anki matches a note by note type id plus GUID, and the GUID includes that id,
        # so reusing the mold's id makes a repeated character update the old note.
        source_name = model["name"]
        model["id"] = notetype_id_for(reading_id, model["id"])
        model["name"] = f"{source_name} {reading_id}"
        model["originalId"] = model["id"]
        model["mod"] = now
        model["usn"] = -1
        old_decks = json.loads(decks_json)
        if "1" not in old_decks:
            raise SystemExit(f"{TEMPLATE}: missing Default deck")

        root_deck = "B. 读书"
        date_parts = re.fullmatch(r"(\d{4})_(\d{2})_(\d{2})_\d{2}", reading_id)
        if date_parts:
            try:
                datetime.date(*map(int, date_parts.groups()))
            except ValueError:
                raise SystemExit(f"{reading_id}: not a real date")
        parent_deck = f"{root_deck}::{date_parts.group(1)}年{date_parts.group(2)}月" if date_parts else root_deck
        leaf_deck = f"{parent_deck}::{reading_id}"
        deck_entries = []
        for name in dict.fromkeys((root_deck, parent_deck, leaf_deck)):
            deck_entries.append((name, deck_id_for(name)))
        if len({did for _, did in deck_entries}) != len(deck_entries):
            raise SystemExit(f"{reading_id}: deck id collision")
        leaf_deck_id = deck_entries[-1][1]
        model["did"] = leaf_deck_id
        decks = {str(did): deck_json(old_decks["1"], did, name, now) for name, did in deck_entries}

        ids = iter(range(now_ms, now_ms + 10**6))

        db.execute("begin")
        for table in ("notes", "cards", "revlog", "graves"):
            db.execute(f"delete from {table}")
        pos = 0
        for row in rows:
            pos += 1
            nid = next(ids)
            vocab = row["Vocabulary"]
            values = {COLUMN_TO_FIELD[c]: html.escape(v, quote=False) for c, v in row.items()}
            fields = [values.get(n, "") for n in field_names]
            db.execute("insert into notes values (?,?,?,?,?,?,?,?,?,?,?)",
                       (nid, guid_for(str(model["id"]), vocab), model["id"], now, -1, "",
                        "\x1f".join(fields), strip_html(fields[model["sortf"]]), csum(fields[0]), 0, ""))
            db.execute("insert into cards values (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                       (nid, nid, leaf_deck_id, 0, now, -1, 0, 0, pos, 0, 0, 0, 0, 0, 0, 0, 0, "{}"))
        conf = json.loads(conf_json)
        conf.update(curModel=model["id"], curDeck=leaf_deck_id, activeDecks=[leaf_deck_id], nextPos=pos + 1)
        db.execute("update col set mod=?, scm=?, conf=?, models=?, decks=?",
                   (now_ms, now_ms, dumps(conf), dumps({str(model["id"]): model}), dumps(decks)))
        db.execute("commit")
        db.execute("vacuum")
        db.close()

        OUTPUT_DIR.mkdir(exist_ok=True)
        with zipfile.ZipFile(out, "w") as z:
            z.writestr("meta", meta, compress_type=zipfile.ZIP_STORED)
            z.write(db_path, "collection.anki21", compress_type=zipfile.ZIP_DEFLATED)
            z.writestr("collection.anki2", stub, compress_type=zipfile.ZIP_STORED)
            z.writestr("media", "{}", compress_type=zipfile.ZIP_STORED)

    print(f"{pos} notes, note type {model['name']}, deck {leaf_deck} -> {out} ({out.stat().st_size} bytes)")
    if rebuilt:
        print('note: this replaced an earlier build of the same reading. Importing it with the default "Update notes: If newer" '
              "overwrites this note type and clears Audio/SP. Another reading is a different note type, so it does not touch those notes. "
              'To keep audio already on this reading, import with "Update notes: Never".')


if __name__ == "__main__":
    main()
