# docx-to-apkg

Agent skill biến **các từ gạch chân trong file Word (.docx)** thành **một gói thẻ Anki (.apkg)**, có pinyin, nghĩa Anh, nghĩa Việt và câu ví dụ.

```
bai_doc.docx
    │
    ├─(1) script lọc từ gạch chân ──► docx-to-apkg/extract/2026_12_26_01.txt
    ├─(2) agent viết bảng 7 cột ────► docx-to-apkg/tsv/2026_12_26_01.tsv
    └─(3) script đóng gói ──────────► output/2026_12_26_01.apkg
```

- **Mỗi bài đọc một deck.** Thẻ vào `B. 读书::2026年12月::2026_12_26_01`. Gói tự mang theo cây deck, không phụ thuộc deck Default.
- **Từ gặp lại vẫn học được.** Mỗi bài có note type riêng, nên một từ xuất hiện ở hai bài là hai note độc lập.
- **Không cần cài thêm gì.** Chỉ dùng thư viện chuẩn của Python 3, và không mở collection Anki của bạn.

## Cài đặt

Cần `python3` và Anki.

```bash
git clone https://github.com/vibeailabs-tech/docx-to-apkg
cd docx-to-apkg
```

Cách đơn giản nhất là mở thư mục này bằng agent và bảo nó dùng `docx-to-apkg/SKILL.md`. Muốn dùng ở mọi nơi thì copy skill vào thư mục skill của agent:

| Agent | Lệnh |
|---|---|
| Devin | `mkdir -p ~/.config/devin/skills && cp -R docx-to-apkg ~/.config/devin/skills/` |
| Claude Code | `mkdir -p ~/.claude/skills && cp -R docx-to-apkg ~/.claude/skills/` |
| Cursor | `mkdir -p ~/.cursor/skills && cp -R docx-to-apkg ~/.cursor/skills/` |
| Hermes | `hermes skills install vibeailabs-tech/docx-to-apkg/docx-to-apkg` |

`output/` luôn nằm **cạnh** thư mục skill. Ví dụ, cài vào `~/.claude/skills/` thì file `.apkg` nằm ở `~/.claude/skills/output/`.

## Cách dùng

Gạch chân các từ cần học trong Word, lưu lại, rồi nói với agent:

> Chạy docx-to-apkg với file `~/Desktop/bai_doc.docx`

Có thể nói thêm:

- **Ngày đọc.** Mặc định là hôm nay.
- **Chữ phồn thể.** Mặc định là giản thể.

Agent chọn mã bài `YYYY_MM_DD_STT` (`STT` là số thứ tự trong ngày, bắt đầu từ `01`), làm cả ba bước, rồi báo số từ, các từ đã gặp ở bài cũ và đường dẫn file. Nếu tài liệu không có từ gạch chân, agent dừng lại và không bịa từ.

File `.doc` cũ phải chuyển sang `.docx` trước:

```bash
textutil -convert docx FILE.doc                    # macOS
soffice --headless --convert-to docx FILE.doc      # LibreOffice
```

## Nhập vào Anki

File → Import → chọn file `.apkg` trong `output/`.

| Trường hợp | Cách làm |
|---|---|
| Bài mới, kể cả có từ đã học ở bài khác | Import bình thường |
| Import lại một bài đã có audio | Chọn **Update notes: Never** để không mất audio |
| Bài import từ bản cũ, thẻ đang ở Default | Browse → chọn thẻ → Change Deck |

Field `Audio` và `SP` để trống. Bạn có thể tạo audio sau bằng add-on HyperTTS.

## Chạy tay

```bash
ID=2026_12_26_01

# 1. Lọc từ gạch chân
python3 docx-to-apkg/scripts/docx_underlined_words.py "bai_doc.docx" -o "docx-to-apkg/extract/$ID.txt"

# 2. Tự viết docx-to-apkg/tsv/$ID.tsv, rồi kiểm tra: phải ra "0 bad" và diff không in gì
awk -F'\t' 'NF!=7{bad++} END{print NR" rows, "(bad+0)" bad"}' "docx-to-apkg/tsv/$ID.tsv"
tail -n +2 "docx-to-apkg/tsv/$ID.tsv" | cut -f1 | diff - "docx-to-apkg/extract/$ID.txt"

# 3. Đóng gói
python3 docx-to-apkg/scripts/build_apkg.py "docx-to-apkg/tsv/$ID.tsv"
```

Lệnh đóng gói ghi đè file `.apkg` cùng mã bài nếu đã có.

## Quy tắc

### Lọc từ

- Giữ đúng thứ tự trong bài, bỏ từ trùng.
- Các đoạn gạch chân liền nhau được gộp thành một cụm. Chữ không gạch chân, tab hoặc xuống dòng sẽ tách cụm.
- Bỏ dấu câu ở hai đầu, cả kiểu Tây lẫn kiểu Trung (`《茶》，` → `茶`).
- Nhận gạch chân trực tiếp và gạch chân qua character style.
- Bỏ qua pinyin chú trên chữ (ruby), header, footer, footnote, endnote và comment.

### Bảng TSV

UTF-8, phân tách bằng tab, có dòng tiêu đề. `Vocabulary` không được trùng, và không ô nào được trống.

| Cột TSV | Field trong Anki | Nội dung |
|---|---|---|
| `Vocabulary` | `Hanzi` | Từ, chỉ chữ Hán |
| `Pronunciation` | `Pinyin` | Pinyin có dấu thanh |
| `English` | `English` | Nghĩa tiếng Anh ngắn |
| `Vietnamese` | `Vietnamese` | Nghĩa tiếng Việt ngắn |
| `Example` | `Example` | Một câu dễ có chứa từ đó |
| `Sentence Pinyin` | `Sentence Pinyin` | Pinyin của cả câu |
| `Sentence Translation` | `Sentence Translation` | Bản dịch tiếng Anh của câu |

Pinyin, nghĩa và câu ví dụ do mô hình viết, nên hãy xem lại trước khi học.

### Gói `.apkg`

- **Deck:** `B. 读书::<YYYY年MM月>::<mã bài>`. Mã bài không theo dạng ngày thì vào `B. 读书::<mã bài>`. Muốn đổi deck gốc, sửa `root_deck` trong `build_apkg.py`.
- **Note type:** `SpoonFed++ <mã bài>`, lấy field và mặt thẻ từ `template/sample.apkg`.
- **Đổi mặt thẻ:** trong Anki, export một deck chỉ dùng note type SpoonFed++, tick **Support older Anki versions**, rồi thay file `template/sample.apkg`.

## Cấu trúc repo

```
.
├── README.md
├── docx-to-apkg/                      thư mục skill
│   ├── SKILL.md                       hướng dẫn cho agent
│   ├── scripts/
│   │   ├── docx_underlined_words.py   lọc từ gạch chân
│   │   └── build_apkg.py              đóng gói .apkg
│   ├── references/chinese-vocab-tsv.md
│   ├── template/sample.apkg           khuôn thẻ SpoonFed++
│   ├── evals/                         ba bài kiểm tra mẫu
│   ├── extract/                       danh sách từ (không commit)
│   └── tsv/                           bảng từ vựng (không commit)
└── output/                            file .apkg (không commit)
```

## Skill liên quan

- [`docx-to-chinese-vocab`](https://github.com/vibeailabs-tech/docx-to-chinese-vocab): chỉ lọc từ gạch chân ra TSV.
- [`chinese-vocab-tsv`](https://github.com/vibeailabs-tech/chinese-vocab-tsv): quy tắc bảng từ vựng 7 cột.
- [`chinese`](https://github.com/vibeailabs-tech/chinese): bộ skill tiếng Trung, có `anki-apkg-builder`.
