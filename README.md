# Signals and Systems Notes

Personal LaTeX study notes for EEEN20131 at the University of Manchester, by Gleb Ivanov.

[Download the latest PDF](https://github.com/gulebi/EEEN20131-Signals-and-Systems-Notes/releases/latest/download/Signals-and-Systems-Notes.pdf) · [All releases](https://github.com/gulebi/EEEN20131-Signals-and-Systems-Notes/releases)

## Build

Use TeX Live with `latexmk` and `pdflatex`. Individual chapters can also be compiled separately.

```sh
latexmk -pdf SnS_Notes.tex     # Narrow pages for local editing
latexmk -pdf SnS_Notes_A4.tex  # A4, 4 cm side margins and 2 cm top/bottom margins
```

## Publish

Work in `dev`, commit and push changes, then open a pull request into `main`. Wait for **Build PDF** to pass and use **Create a merge commit**. Keep the `dev` branch.

GitHub Actions builds the A4 document and publishes it in Releases after merging into `main`. Previous releases remain available; re-running the same commit does not create a duplicate.
