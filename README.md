# Signals and Systems Notes

Personal study notes for EEEN20131 Signals and Systems at the University of Manchester, written by Gleb Ivanov.

The complete document is built from `SnS_Notes.tex`. Each chapter in `chapters/` can also be compiled independently using `subfiles`.

## Read and download

Open **Releases → Latest → Signals-and-Systems.pdf** to download the latest published notes. Older published versions remain available in Releases. GitHub also provides ZIP and tar.gz source archives for each release.

The release PDF always has the same filename: `Signals-and-Systems.pdf`. A website can link to `/releases/latest/download/Signals-and-Systems.pdf` under this repository's GitHub URL without updating the link for each release.

Website integration, including a PDF.js reader, is described in Russian in [WEBSITE_HANDOFF_RU.md](WEBSITE_HANDOFF_RU.md).

## Development and publication

| Event | Result |
| --- | --- |
| Push to `dev` | Compile the full PDF and save a preview under the workflow's Artifacts section |
| Open or update a pull request into `main` | Check that the proposed version compiles |
| Merge into `main` | Compile and automatically publish a GitHub Release |
| Run the workflow manually on `main` | Publish the current version or safely retry a failed publication |
| Run the workflow manually on another branch | Compile a preview without publishing |

Work in `dev`. When a version is ready, open a pull request from `dev` into `main`, wait for **Build PDF** to pass, and use **Create a merge commit**. Keep `dev` after merging. Ordinary merge commits suit these two persistent branches better than repeated squash merges.

Each source commit has a deterministic release tag, such as `v2026.12.14-0123456789ab`. Re-running publication for the same commit does not create another release or overwrite a published PDF. Uploads are completed in a draft before it becomes public. If `main` has advanced, an older workflow does not replace the latest release.

The date inside the CI-built PDF is the source commit date. Release publication time is available separately through GitHub's `published_at` field.

## Local build

Install TeX Live with `latexmk`, `pdflatex`, and the packages used in `sns_notes_styles.sty`. CI uses TeX Live 2026.

```sh
latexmk -pdf -file-line-error -halt-on-error -interaction=nonstopmode -outdir=build/ci SnS_Notes.tex
```

This command writes `build/ci/SnS_Notes.pdf`. Existing LaTeX Workshop settings still build PDFs beside their source files, with auxiliary files in `build/`.

Generated PDFs and build files are excluded from Git. PDF illustrations placed in `images/` can still be tracked. `material/` and `examples/` are local reference materials and are excluded from Git and release source archives.

## First GitHub setup

The repository root must be this `LaTeX Notes` folder. GitHub only discovers `.github/workflows/` at the repository root; do not upload the entire parent course folder as this repository.

The local setup contains `main` and `dev`. No GitHub repository URL is hardcoded in the workflow. The commands below use a suggested repository name; replace it if desired. Run them from this folder after signing in to GitHub CLI:

```sh
gh auth login --hostname github.com
gh repo create signals-and-systems-notes --public --source . --remote origin
git push -u origin main
git push -u origin dev
gh repo edit --default-branch main
```

The first push of `main` triggers the first release. In repository settings, leave merge commits enabled and automatic deletion of merged branches disabled. Add a rule for `main` requiring a pull request and the **Build PDF** status check. Do not require an additional approving reviewer for a solo repository. GitHub Pages and custom Actions secrets are not needed: publication uses the built-in `GITHUB_TOKEN`.

Local Git initialization does not activate these GitHub settings. They must be applied after the remote repository exists and the first check has run.
