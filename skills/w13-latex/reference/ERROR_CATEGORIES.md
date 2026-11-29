# Error categories and repair guidance

`compile.py` classifies each log error into a root-cause category so the fix is
targeted rather than reading only the first message. Categories are derived
deterministically from the message text.

| category | typical message | likely root cause | repair approach |
| --- | --- | --- | --- |
| `undefined_command` | `Undefined control sequence` | misspelled command, missing `\usepackage`, math command outside math | correct the name or add the package |
| `missing_file` | `File '...' not found` / `I can't find file` | wrong path, missing `.tex`/`.bib`/figure/class/package | add the file or fix the path |
| `package_option_clash` | `Option clash for package` | same package loaded twice with different options | load once or use `\PassOptionsToPackage` |
| `math_mode` | `Missing $ inserted` / `Missing \\$` | math outside `$...$` / `\[...\]` | wrap in the correct math environment |
| `brace` | `Extra }` / `Missing }` / `Too many }` | unbalanced braces | balance `{}` groups |
| `eof_brace` | `File ended while scanning use of` / `Runaway argument` | unclosed brace or environment | find and close the group |
| `undefined_environment` | `Environment ... undefined` | misspelled environment or missing package | correct the name or load the package |
| `environment` | `Missing \begin{...}` / `Missing \end{...}` | `\begin`/`\end` mismatch | align the pair |
| `paragraph_ended` | `Paragraph ended before ... was complete` | blank line inside a macro argument | remove the blank line |
| `float_placement` | `Not in outer par mode` | figure/table inside a box or list | move the float out |
| `counter_overflow` | `No room for a new \count` | too many counters/registers | use fewer packages or `\newcounter` |
| `math_script` | `Double subscript/superscript` | `x_i_j` | group the scripts: `x_{ij}` |
| `alignment` | `Alignment tab changed to \cr` | stray `&` outside a table | escape `&` as `\&` or wrap in a table |
| `other` | other TeX/LaTeX errors | mixed causes | read the full message and context |

## Non-error diagnostics (tracked separately)

- **Undefined citations** — `\cite{key}` has no matching `.bib` entry. Fix the
  key or add the entry; re-run BibTeX/biber.
- **Undefined references** — `\ref{label}` has no matching `\label{label}`. Fix
  the label or the reference; re-run the engine.
- **Multiply-defined labels** — two `\label` lines share one name. Rename one.
- **Missing files** — input/graphic/bib/class paths that `inspect.py` could not
  resolve in the project directory.
- **Overfull/underfull boxes** — layout warnings; fix only when a table or line
  visibly overflows; do not hide with a blind `\resizebox`.

## Fix loop discipline

1. Fix one root cause at a time; recompile after each change.
2. Keep `\label`/`\cite` keys stable unless they are the error.
3. Do not delete content to make an error disappear; replace it with the correct
   equivalent.
4. When a package or class is missing and cannot be installed, report it as an
   unresolved dependency instead of fabricating the file.
