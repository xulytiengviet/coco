"""Breeze Studio | Sentence splitting subset adapted from Bambu text_tools.py."""
import re

_SENT_END = re.compile(r"(?<=[.!?…])\s+|(?<=[。！？；])\s*|\n+")
_ABBR = re.compile(r"(?:^|\s)(?:[A-ZĐ][A-Za-z]{0,3}|[a-z]{1,2})\.$")   # "TP." "ThS." "Q." "v.v." are not sentence ends


_WRAP = re.compile(r"(?<=[,;，、；])[ \t]*\n[ \t]*(?=\S)")


def unwrap(text):
    """A single line break after a comma is a wrapped line, not the end of a sentence."""
    return _WRAP.sub(" ", text)


def _ends(text, start=0):
    for m in _SENT_END.finditer(text, start):
        if m.group().strip(" \t") == "" and "\n" not in m.group() and _ABBR.search(text[:m.start()]):
            continue
        yield m


def split_sentences(text, lang="vi", max_tokens=400):
    """Sentence chunks for synthesis. A very short sentence (under 5 words in Vietnamese, 3 in other languages) is read together
    with the next one, or with the previous one at the end of the text: on its own it can sound distorted. A piece longer than ~max_tokens characters is cut again at commas."""
    if lang in ("zh", "ja"):
        max_tokens = min(max_tokens, 100)          # ~4 tokens per character; PL-BERT takes 512 at most
    out, carry = [], ""
    text, pieces, a = unwrap(text.strip()), [], 0
    for m in _ends(text):
        pieces.append(text[a:m.start()]); a = m.end()
    pieces.append(text[a:])
    for p in pieces:
        p = p.strip()
        if not p:
            continue
        p = (carry + " " + p).strip() if carry else p
        if len(p.split()) < (5 if lang == "vi" else 3) and lang not in ("zh", "ja"):
            carry = p; continue
        carry = ""
        while len(p) > max_tokens:
            cut = max(p.rfind(c, 0, max_tokens) for c in ",，、")
            cut = cut if cut > 0 else p.rfind(" ", 0, max_tokens)
            if cut <= 0: break
            out.append(p[:cut + 1].strip()); p = p[cut + 1:].strip()
        out.append(p if p[-1] in ".!?…,;:。！？；，、\"'”’)" else p + ("。" if lang in ("zh", "ja") else "."))   # title or line without a full stop
    if carry:
        if out: out[-1] = out[-1] + " " + carry
        else: out.append(carry)
    return out
