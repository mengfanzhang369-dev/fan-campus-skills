# Template and package checks

The Skill is template-aware but conservative: it checks observable facts, and it
does not invent required fields a template does not define.

## Document class

`\documentclass[options]{class}` is parsed. Standard classes (`article`, `book`,
`report`, `letter`, `beamer`, `memoir`, `slides`, `proc`, `amsart`, `amsbook`,
`amsproc`, `scrartcl`, `scrreprt`, `scrbook`) are assumed present in the TeX
distribution. A non-standard class is reported missing when its `.cls` is not in
the project directory.

## Structural requirements (hard checks)

- `\documentclass` present
- `\begin{document}` present
- `\end{document}` present
- no missing `\input`/`\include` targets
- no missing graphics
- no missing `.bib` files named by `\bibliography`

## Content requirements (warnings, not failures)

- `\title{...}` present
- `\author{...}` present
- overfull boxes (tables/paragraphs that visibly overflow)

These are warnings because a valid minimal document may omit a title or author,
and a template may fill them elsewhere. The model must confirm the template's
required fields from `task.md`; the scripts only flag observable gaps.

## Package load order

The Skill detects duplicate/conflicting package usage via the log's
`option clash` category and the `\usepackage` list. It does not reorder packages
automatically; the model proposes the fix and recompiles.

## Common template adaptations to verify

- journal/conference class: `\documentclass`, author block, abstract,
  bibliography style
- `beamer`: `\documentclass{beamer}`, `\frame`/`frame` environments, title page
- thesis class: chapter structure, `\frontmatter`/`\mainmatter`, bibliography
- CJK: `xelatex` + a CJK font; a missing font is reported, not faked

The deliverable remains the edited `.tex` plus the compiled PDF; a template
change is recorded as a source diff in `changes.txt`.
