"""html_to_latex.py — convert TipTap HTML to LaTeX.

Design constraint: output must work inside tabularray cells (X[l] columns)
as well as in normal document flow.  Therefore NO block-level environments
(\begin{itemize}, \begin{center}, \begin{tabular} …) are emitted — they
break tabularray's row scanner.  All structure is expressed with \par,
\textbullet, \hangindent, {\centering …} etc.

Supported elements
  Inline:  strong/b  em/i  u  s/strike/del  code  a  br  sup  sub
  Block:   p (with text-align)  h1 h2 h3 h4
  Lists:   ul  ol  li  (nested, ol with counters)
  Table:   table / tr / td|th  → tblr (tabularray, already loaded)
  Fallback: legacy plain-text (not starting with "<")
"""
from __future__ import annotations
import re
from html.parser import HTMLParser

# ---------------------------------------------------------------------------
# Character sanitisation (Word / copy-paste trash)
# ---------------------------------------------------------------------------

# Characters that are outright illegal in LaTeX / TeX input and should be
# dropped silently.  Includes control chars, zero-width joiners, soft hyphen,
# BOM, and the Unicode replacement character.
_STRIP_RE = re.compile(
    "["
    "\x00-\x08\x0b\x0c\x0e-\x1f"   # C0 controls except \t \n \r
    "­"                          # soft hyphen
    "​-‏"                   # zero-width space / joiners / marks
    "  "                    # line / paragraph separators (handled below)
    "﻿"                          # BOM
    "�"                          # replacement character
    "]"
)

# Characters that should be normalised rather than dropped.
_NORMALIZE = str.maketrans({
    # Space variants → plain space (whitespace-only lines are then stripped
    # in latex() so these become empty-line paragraph signals)
    " ": " ",   # non-breaking space
    " ": " ",   # figure space
    " ": " ",   # punctuation space
    " ": " ",   # thin space  ("half space" in Word)
    " ": " ",   # hair space
    " ": " ",   # narrow no-break space
    " ": " ",   # medium mathematical space
    # Typographic punctuation → ASCII equivalents
    "‘": "'",  # left single quotation mark
    "’": "'",  # right single quotation mark / apostrophe
    "“": '"',  # left double quotation mark
    "”": '"',  # right double quotation mark
    "–": "--",  # en dash
    "—": "---", # em dash
    "…": "...", # ellipsis
})


def _sanitize(t: str) -> str:
    """Remove/normalise characters that cause problems in LuaLaTeX."""
    t = t.translate(_NORMALIZE)
    t = _STRIP_RE.sub("", t)
    return t


# ---------------------------------------------------------------------------
# Character escaping
# ---------------------------------------------------------------------------

_SPECIAL = str.maketrans({
    "&":  r"\&",
    "%":  r"\%",
    "$":  r"\$",
    "#":  r"\#",
    "_":  r"\_",
    "{":  r"\{",
    "}":  r"\}",
    "~":  r"\textasciitilde{}",
    "^":  r"\textasciicircum{}",
    "\\": r"\textbackslash{}",
})


def _esc(t: str) -> str:
    return _sanitize(t).translate(_SPECIAL)


_PLAIN_RE = re.compile(r"\\[&%$#_{}]|[&%$#_{}~^\\]")


def escape_plain(t: str) -> str:
    """Escape text that was typed as plain text. Unlike _esc it keeps quotes and
    dashes as typed, and leaves what is already escaped (\\% and friends)."""
    return _PLAIN_RE.sub(lambda m: m[0] if len(m[0]) == 2 else m[0].translate(_SPECIAL),
                         _STRIP_RE.sub("", t))


# ---------------------------------------------------------------------------
# HTML → LaTeX converter
# ---------------------------------------------------------------------------

class _Conv(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self._out:    list[str] = []
        self._stack:  list[str] = []
        # paragraph buffer (collect content before we know alignment)
        self._pbuf:   list[str] | None = None
        self._palign: str | None = None
        # table state
        self._cbuf:   list[str] | None = None
        self._row:    list[str] = []
        self._trows:  list[list[str]] = []
        self._thead:  list[list[str]] = []
        self._tcols:  int = 0
        self._in_head: bool = False
        # ordered-list counter stack (one entry per nesting level)
        self._ol_counters: list[int] = []

    # ---- active write target -----------------------------------------------

    def _buf(self) -> list[str]:
        if self._cbuf is not None:
            return self._cbuf
        if self._pbuf is not None:
            return self._pbuf
        return self._out

    # ---- helpers -----------------------------------------------------------

    def _in_list(self) -> bool:
        return any(t in ("ul", "ol") for t in self._stack)

    # ---- SAX callbacks -----------------------------------------------------

    def handle_starttag(self, tag: str, attrs: list) -> None:
        self._stack.append(tag)
        ad = dict(attrs)

        # --- paragraph ---
        if tag == "p":
            self._pbuf = []
            m = re.search(r"text-align:\s*(\w+)", ad.get("style", ""))
            self._palign = m.group(1) if m else None

        # --- inline formatting ---
        elif tag in ("strong", "b"):
            self._buf().append(r"\textbf{")
        elif tag in ("em", "i"):
            self._buf().append(r"\textit{")
        elif tag == "u":
            self._buf().append(r"\underline{")
        elif tag in ("s", "strike", "del"):
            self._buf().append(r"\sout{")
        elif tag == "code":
            self._buf().append(r"\texttt{")
        elif tag == "sup":
            self._buf().append(r"\textsuperscript{")
        elif tag == "sub":
            self._buf().append(r"\textsubscript{")
        elif tag == "a":
            pass  # just output link text, ignore href

        # --- headings ---
        elif tag in ("h1", "h2"):
            self._buf().append(r"\textbf{\large ")
        elif tag in ("h3", "h4"):
            self._buf().append(r"\textbf{")

        # --- line break ---
        elif tag == "br":
            # \newline avoids tabularray row-separator interpretation of \\
            self._buf().append("\\newline\n")

        # --- lists ---
        # No \begin{itemize}/\begin{enumerate} — these break tabularray cells.
        # Each <li> opens a hanging-indent paragraph instead.
        elif tag == "ul":
            pass  # structure handled per <li>
        elif tag == "ol":
            self._ol_counters.append(0)

        elif tag == "li":
            if "ol" in self._stack:
                self._ol_counters[-1] += 1
                n = self._ol_counters[-1]
                self._out.append(
                    f"\n\\par\\noindent"
                    f"\\hangindent=1.5em\\hangafter=1 {n}.\\enspace "
                )
            else:
                self._out.append(
                    "\n\\par\\noindent"
                    "\\hangindent=1.5em\\hangafter=1 \\textbullet\\enspace "
                )

        # --- table ---
        elif tag == "table":
            self._trows, self._thead, self._tcols = [], [], 0
        elif tag == "thead":
            self._in_head = True
        elif tag == "tbody":
            self._in_head = False
        elif tag == "tr":
            self._row = []
        elif tag in ("td", "th"):
            self._cbuf = []

    def handle_endtag(self, tag: str) -> None:
        if self._stack and self._stack[-1] == tag:
            self._stack.pop()

        # --- paragraph ---
        if tag == "p":
            txt   = "".join(self._pbuf or [])
            align = self._palign
            self._pbuf, self._palign = None, None
            if align == "center":
                # {\centering …\par} works inside tabularray; \begin{center} does not
                self._out.append(f"\n{{\\centering {txt}\\par}}\n")
            elif align == "right":
                self._out.append(f"\n{{\\raggedleft {txt}\\par}}\n")
            else:
                self._out.append(f"\n{txt}\n")

        # --- inline closing brace ---
        elif tag in ("strong", "b", "em", "i", "u", "s", "strike", "del",
                      "code", "sup", "sub", "h1", "h2", "h3", "h4"):
            self._buf().append("}")

        # --- lists end: close the last hanging paragraph ---
        elif tag in ("ul", "ol"):
            self._out.append("\n\\par\n")
            if tag == "ol" and self._ol_counters:
                self._ol_counters.pop()

        # --- table cells / rows ---
        elif tag in ("td", "th"):
            self._row.append("".join(self._cbuf or []))
            self._cbuf = None
            if len(self._row) > self._tcols:
                self._tcols = len(self._row)
        elif tag == "tr":
            if self._in_head:
                self._thead.append(self._row)
            else:
                self._trows.append(self._row)
            self._row = []
        elif tag == "thead":
            self._in_head = False
        elif tag == "table":
            self._emit_table()

    def handle_data(self, data: str) -> None:
        # Skip whitespace-only text nodes produced by TipTap's HTML indentation.
        # They would create blank lines (\par) before \item / list content.
        if not data.strip():
            # A space between two formatted words matters; indentation between
            # tags (which contains line breaks) does not.
            if "\n" not in data and (self._pbuf is not None or self._cbuf is not None):
                self._buf().append(" ")
            return
        self._buf().append(_esc(data))

    # ---- table emitter -----------------------------------------------------

    def _emit_table(self) -> None:
        all_rows = self._thead + self._trows
        if not all_rows:
            return
        cols = self._tcols or max((len(r) for r in all_rows), default=1)

        # Single-cell table (Word frame / text-box) → unwrap to plain content.
        # Nesting a tblr inside another tblr X[l] cell causes "Dimension too
        # large" in tabularray's cell-width measurement.
        if len(all_rows) == 1 and cols == 1:
            self._out.append(f"\n{all_rows[0][0] if all_rows[0] else ''}\n")
            return

        # Build tblr (tabularray) — safe for nesting; avoids \begin{tabular}
        # which conflicts with \\ row separators in the outer tabularray scan.
        colspec = " ".join(["X[l]"] * cols)
        lines: list[str] = [
            f"\\begin{{tblr}}{{width=\\linewidth,"
            f"colspec={{{colspec}}},hlines,vlines}}"
        ]
        if self._thead:
            for ri, row in enumerate(self._thead):
                row = row + [""] * (cols - len(row))
                cells = " & ".join(
                    f"\\textbf{{{c}}}" if c else "" for c in row
                )
                lines.append(cells + r" \\")
        for row in self._trows:
            row = row + [""] * (cols - len(row))
            lines.append(" & ".join(row) + r" \\")
        lines.append("\\end{tblr}")
        self._out.append("\n" + "\n".join(lines) + "\n")

    # ---- result ------------------------------------------------------------

    def latex(self, par_mode: bool = False) -> str:
        raw = "".join(self._out)
        # Normalise Windows CRLF / bare CR in text content to LF so that the
        # newline-counting logic below works regardless of source platform.
        result = re.sub(r"\r\n?", "\n", raw)
        # Collapse whitespace-only lines (plain spaces/tabs — _sanitize() has
        # already normalised all Unicode space variants to regular space).
        # These become empty lines and feed into the newline-tier logic below.
        result = re.sub(r"^[ \t]+$", "", result, flags=re.MULTILINE)
        result = result.strip()
        # Normalise 4+ newlines to exactly 3 so the three tiers are distinct.
        result = re.sub(r"\n{4,}", "\n\n\n", result)
        # str.replace not re.sub: re.sub interprets backslashes in replacements.
        if par_mode:
            # Document-body context: real \par boundaries let TeX apply widow/
            # orphan penalties across page breaks.
            # <br> tags emit \newline\n — promote to paragraph break so \par
            # replaces them too (single \n would otherwise become a space).
            result = result.replace("\\newline\n", "\n\n")
            result = result.replace("\n\n\n", "\\par\\bigskip ")   # wide gap
            result = result.replace("\n\n",   "\\par ")            # normal gap
        else:
            # Tabularray cell context: \par switches cells to vertical mode and
            # causes "Dimension too large"; use \newline instead.
            # \vspace BEFORE \newline: \vadjust attaches to the current line.
            result = result.replace("\n\n\n", "\\vspace{2em}\\newline ")   # wide gap
            result = result.replace("\n\n",   "\\vspace{1em}\\newline ")   # normal gap
        result = result.replace("\n", " ")                         # inline wrap
        if not par_mode:
            # After a list or centred block TeX is between paragraphs, where
            # \newline is an error; a centred block must start its own one.
            after_par = re.compile(r"(\\par\b\}?\s*(?:\s*\\vspace\{\d+em\})*)\s*\\newline\b\s*")
            count = 1
            while count:
                result, count = after_par.subn(r"\1 ", result)
            result = re.sub(r"(\{\\(?:centering|raggedleft) )", r"\\par\1", result)
        return result


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def html_to_latex(html: str, par_mode: bool = False) -> str:
    """Convert TipTap HTML to LaTeX safe for tabularray cells and document flow.

    par_mode=True: emit \\par for paragraph breaks (document body — allows
    widow/orphan protection across page breaks).
    par_mode=False (default): emit \\newline (safe inside tabularray cells).

    If *html* does not look like HTML (legacy plain text stored before the
    rich-text editor was introduced) it is escaped and paragraph/line breaks
    are converted to LaTeX equivalents.
    """
    if not html:
        return ""
    if not html.strip().startswith("<"):
        # Legacy plain-text path (plain text stored before rich-text editor)
        import textwrap
        txt = textwrap.dedent(html.replace("\r\n", "\n")).strip()
        txt = escape_plain(txt)
        if par_mode:
            # Use str.replace not re.sub: re.sub interprets \p as bad escape.
            # Temporarily replace multi-newlines with a sentinel first.
            txt = re.sub(r"\n{2,}", "\x00", txt)
            txt = txt.replace("\x00", "\\par\\medskip ")
            return txt.replace("\n", "\\par ")
        txt = re.sub(r"\n{2,}", r"\\vspace{1em}", txt)
        return txt.replace("\n", r"\\")
    c = _Conv()
    c.feed(html)
    return c.latex(par_mode=par_mode)
