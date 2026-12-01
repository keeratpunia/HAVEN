# Final Project-III report

`pnpm report:final` builds `HAVEN-Final-Report.docx` and `HAVEN-Final-Report.pdf` in the
department's prescribed format (UIET Sample Sheets 1–4 and the General Instructions). The
progress report (`pnpm report`, one folder up) is separate and unchanged.

| Path | What it is |
|---|---|
| `content/*.md` | The chapters, in file-name order |
| `content/06-5-testing.md` | Section 6.5. **Empty = four reserved pages.** Write the testing and feedback section here and rebuild; the reserved pages are replaced and the contents and page numbers update. Start with `###` sub-headings (6.5.1. …); the `6.5 Testing` heading is added by the build. |
| `content/prelims/acknowledgement.md` | The acknowledgement page |
| `diagrams/` | Diagram sources (`.mmd` Mermaid, `.dot` Graphviz, `.uc.json` use-case) and the rendered PNGs |
| `screenshots/` | Phone screenshots from `scripts/capture.mjs` (local demo, demo data only, phone numbers and coordinates masked) |
| `assets/uiet_logo.png` | The UIET logo on the title page |
| `reference/` | The department's scanned format sheet and notice: **never committed** (`.gitignore`) |
| `FACTS.md` | Where every number in the report comes from |

## Content format

- `# Title` starts a chapter, `## Title` a division (N.M), `### Title` a sub-division (N.M.K.).
- Paragraphs, `- ` bullets, `1. ` numbered lists; `**bold**`, `*italic*`, `` `code` ``.
- `[TO FILL: …]` is printed with a yellow highlight; the build lists every one.
- Citations: `[@key]`, with the reference in `content/09-bibliography.md` as `- [@key] text`.
  References are numbered in order of first citation (IEEE).
- Cross-references: `[[fig:x]]`, `[[tab:x]]`, `[[eq:x]]` print as "Fig. 6.3", "Table 3.1", "Eq. 6.2".
- Table: `:::table Caption {#tab:x} | widths=30,70 | size=10` … pipe rows (first row = header) … `:::`
- Figure: `@figure path | Caption {#fig:x} | h=400` (`w=`, `h=` in points; `rotate=yes` for a landscape figure).
- Two phone screenshots side by side, each with its own number:
  `@phones a.png | Caption {#fig:a} || b.png | Caption {#fig:b}`
- Equation: `@eq name {#eq:x}`, where `name` is a key of `EQUATIONS` in `scripts/build_final.py`.
- Code: a fenced block; text after an em dash in the opening line is printed as its source line.

## After building

`scripts/check_words.py` prints every place outside section 6.5 where the PDF uses a word
about testing or feedback, so each hit can be judged. Then render the pages and look at them.
