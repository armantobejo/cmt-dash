#!/usr/bin/env python3
"""Check WCAG 2.x contrast for the semantic `-subtle` badge pairs in both themes.

Resolves tokens straight out of src/app/static/theme.css (var(), color-mix(),
rgba() alpha compositing), then prints the ratio for 4 hues x 2 themes and
exits non-zero unless every pair is >= 4.5:1 (normal text, badge is 12px/700).

Usage: python tools/subtle_contrast_check.py [--verbose]
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

CSS = Path(__file__).resolve().parent.parent / "src/app/static/theme.css"
# theme.css's light block maps onto CoreUI's own --cui-* names; those live here.
COREUI = Path(__file__).resolve().parent.parent / "src/app/static/coreui/css/coreui.min.css"
MIN_RATIO = 4.5

HEX = re.compile(r"#([0-9a-fA-F]{3,8})")
VAR = re.compile(r"var\(\s*(--[a-z0-9-]+)\s*\)")
MIX = re.compile(r"color-mix\(\s*in srgb\s*,(.*)\)", re.S)
RGBA = re.compile(r"rgba?\(([^)]*)\)")


def lum(rgb):
    def chan(c):
        c = c / 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

    r, g, b = rgb
    return 0.2126 * chan(r) + 0.7152 * chan(g) + 0.0722 * chan(b)


def ratio(fg, bg):
    a, b = lum(fg), lum(bg)
    hi, lo = max(a, b), min(a, b)
    return (hi + 0.05) / (lo + 0.05)


def hex_rgb(text):
    h = HEX.fullmatch(text.strip())
    if not h:
        return None
    v = h.group(1)
    if len(v) == 3:
        v = "".join(c * 2 for c in v)
    return tuple(int(v[i : i + 2], 16) for i in (0, 2, 4))


def coreui_light():
    """CoreUI's light values — the `:root,[data-coreui-theme=light]` block."""
    css = COREUI.read_text(encoding="utf-8")
    m = re.search(r":root\s*,[^{]*\{(.*?)\}", css, re.S)
    if not m:
        raise ValueError(f"no :root block in {COREUI}")
    out = {}
    for decl in m.group(1).split(";"):
        k, _, v = decl.partition(":")
        if k.strip().startswith("--cui-"):
            out[k.strip()] = " ".join(v.split())
    return out


def blocks(css):
    """Split the two theme scopes into {token: raw value} maps."""
    def grab(selector):
        out = {}
        for m in re.finditer(re.escape(selector) + r"\s*\{(.*?)\}", css, re.S):
            body = re.sub(r"/\*.*?\*/", "", m.group(1), flags=re.S)
            for decl in body.split(";"):
                if decl.count(":") >= 1:
                    k, v = decl.split(":", 1)
                    k = k.strip()
                    if k.startswith("--color-"):
                        out[k] = " ".join(v.split())
        return out

    dark = grab(":root")
    light = dict(dark)
    light.update(coreui_light())
    light.update(grab('[data-coreui-theme="light"]'))
    return dark, light


def resolve(token, scope, depth=0):
    """Resolve a token to an (r, g, b) over white, and keep alpha if flattened."""
    if depth > 12:
        raise ValueError(f"token cycle at {token}")
    raw = scope[token]

    m = RGBA.fullmatch(raw.strip())
    if m:
        parts = [p.strip() for p in m.group(1).split(",")]
        rgb = tuple(float(p) for p in parts[:3])
        alpha = float(parts[3]) if len(parts) > 3 else 1.0
        return rgb, alpha

    h = hex_rgb(raw)
    if h:
        return tuple(float(c) for c in h), 1.0

    m = MIX.fullmatch(raw.strip())
    if m:
        args = [a.strip() for a in m.group(1).split(",")]
        if len(args) != 2:
            raise ValueError(f"unsupported color-mix: {raw}")
        stop = {}
        for arg in args:
            pct = re.search(r"([\d.]+)%", arg)
            if pct:
                mat = pct.group(1)
                ref = arg[: pct.start()].strip()
            else:
                mat = None
                ref = arg
            rgb, alpha = _stop(ref, scope, depth, token)
            stop[float(mat) if mat else None] = (rgb, alpha)
        if None not in stop:
            raise ValueError(f"color-mix without a percentage-less stop: {raw}")
        base_rgb, base_alpha = stop[None]
        pct, (top_rgb, top_alpha) = next((k, v) for k, v in stop.items() if k is not None)
        p = pct / 100
        rgb = tuple(top_rgb[i] * p + base_rgb[i] * (1 - p) for i in range(3))
        alpha = top_alpha * p + base_alpha * (1 - p)
        return rgb, alpha

    rgb, alpha = _stop(raw, scope, depth, token)
    return rgb, alpha


def _stop(ref, scope, depth, token):
    if ref.startswith("var("):
        name = VAR.fullmatch(ref)
        if not name:
            raise ValueError(f"unsupported var() form: {ref}")
        return resolve(name.group(1), scope, depth + 1)
    h = hex_rgb(ref)
    if h:
        return tuple(float(c) for c in h), 1.0
    raise ValueError(f"unsupported color stop {ref!r} in {token}")


def over(fg, bg):
    rgb, alpha = fg
    return tuple(rgb[i] * alpha + bg[i] * (1 - alpha) for i in range(3))


def hexs(rgb):
    return "#%02x%02x%02x" % tuple(int(round(c)) for c in rgb)


PAIRS = [
    ("success", "--color-success-on-subtle", "--color-success-subtle"),
    ("info", "--color-info-on-subtle", "--color-info-subtle"),
    ("warning", "--color-warning-on-subtle", "--color-warning-subtle"),
    ("danger", "--color-danger-on-subtle", "--color-danger-subtle"),
    ("secondary", "--color-text-muted", "--color-secondary-subtle"),
]

ROOT = Path(__file__).resolve().parent.parent
TEMPLATES = ROOT / "src/app/templates"
HELPERS = ROOT / "src/app/template_helpers.py"
CLASS = re.compile(r"\bbg-([a-z]+)-subtle\b")
# plain CoreUI utility pair: `badge bg-<sem>` (not `-subtle`, which is handled above)
PLAIN = re.compile(r"\bbg-(success|info|warning|danger|secondary)(?![\w-])")
RULE = re.compile(r"([^{}]+)\{([^{}]*)\}")
DECL_BG = re.compile(r"background(?:-color)?\s*:\s*(var\(\s*--[a-z0-9-]+\s*\))")
DECL_FG = re.compile(r"(?<!-)color\s*:\s*(var\(\s*--[a-z0-9-]+\s*\))")


def template_subtle_classes():
    """Every `bg-<x>-subtle` class the templates actually emit."""
    seen = set()
    for path in TEMPLATES.rglob("*.html"):
        seen.update(CLASS.findall(path.read_text(encoding="utf-8")))
    return sorted(seen)


def plain_classes():
    """Every plain `bg-<sem>` badge class a template or badge_class() emits.

    The templates splice the hue in (`bg-{% if … %}danger{% else %}success{% endif %}`),
    so this reads all three literals; the helper's return values count too.
    """
    seen = set()
    for path in list(TEMPLATES.rglob("*.html")) + [HELPERS]:
        seen.update(PLAIN.findall(path.read_text(encoding="utf-8")))
    return sorted(seen)


def consuming_rule(css, cls):
    """The rule painting `.badge.bg-<cls>-subtle`, as its (background, color) tokens.

    Selector must name the class and carry !important — `.text-<sem>` above is
    author-!important too, so a plain declaration would lose on specificity.
    """
    body = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    for m in RULE.finditer(body):
        selectors, decls = m.group(1).replace(" ", ""), m.group(2)
        if f".bg-{cls}-subtle" not in selectors or "!important" not in decls:
            continue
        bg, fg = DECL_BG.search(decls), DECL_FG.search(decls)
        if bg and fg:
            return var_name(bg.group(1)), var_name(fg.group(1))
    return None


def plain_rule(css, cls):
    """The rule painting `.badge.bg-<cls>`, as its (background, color) tokens.

    Same trap as the -subtle half: CoreUI's `.bg-<cls>` is `background-color: …`
    !important, so a rule without !important on BOTH halves paints the tinted text
    on CoreUI's saturated fill. Returns None when a half or the !important is gone.
    """
    body = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    for m in RULE.finditer(body):
        selectors, decls = m.group(1).replace(" ", ""), m.group(2)
        if f".bg-{cls}" not in selectors or f".bg-{cls}-subtle" in selectors:
            continue
        bg, fg = DECL_BG.search(decls), DECL_FG.search(decls)
        if not bg or not fg or "!important" not in decls:
            continue
        return var_name(bg.group(1)), var_name(fg.group(1))
    return None


def var_name(text):
    m = VAR.fullmatch(text)
    if not m:
        raise ValueError(f"not a var(): {text}")
    return m.group(1)


def main(argv):
    verbose = "--verbose" in argv
    css = CSS.read_text(encoding="utf-8")
    dark, light = blocks(css)
    failures = []
    origin = hexs(resolve("--color-surface", dark)[0])
    print(f"{CSS.as_posix()}  (dark surface {origin}, min ratio {MIN_RATIO})")
    print(f"{'theme':6} {'pair':10} {'text':9} {'bg':9} {'ratio':>6}  verdict")
    for theme, scope in (("dark", dark), ("light", light)):
        page = resolve("--color-surface", scope)[0]
        for label, text_tok, bg_tok in PAIRS:
            bg = over(resolve(bg_tok, scope), page)
            fg = over(resolve(text_tok, scope), bg)
            r = ratio(fg, bg)
            ok = r >= MIN_RATIO
            if not ok:
                failures.append((theme, label, r))
            print(
                f"{theme:6} {label:10} {hexs(fg):9} {hexs(bg):9} {r:6.2f}  "
                f"{'pass' if ok else 'FAIL'}"
            )
            if verbose:
                print(f"       {text_tok} = {scope.get(text_tok)}")
                print(f"       {bg_tok} = {scope.get(bg_tok)}")

    # The templates' own class strings: a bg-<x>-subtle the CSS never consumes
    # renders with CoreUI's tint + `.text-<x>`'s !important instead.
    classes = template_subtle_classes()
    print(f"\ntemplates emit {len(classes)} bg-*-subtle badge classes")
    for theme, scope in (("dark", dark), ("light", light)):
        page = resolve("--color-surface", scope)[0]
        for cls in classes:
            label = f"bg-{cls}-subtle"
            pair = consuming_rule(css, cls)
            if pair is None:
                failures.append((theme, label, None))
                print(f"{theme:6} {label:16} {'-':9} {'-':9} {'-':>6}  NO RULE")
                continue
            bg_tok, fg_tok = pair
            bg = over(resolve(bg_tok, scope), page)
            fg = over(resolve(fg_tok, scope), bg)
            r = ratio(fg, bg)
            ok = r >= MIN_RATIO
            if not ok:
                failures.append((theme, label, r))
            print(
                f"{theme:6} {label:16} {hexs(fg):9} {hexs(bg):9} {r:6.2f}  "
                f"{'pass' if ok else 'FAIL'}"
            )

    # The other half: templates emit plain `bg-<x>` (no `-subtle`). CoreUI's
    # `.bg-<x>` is `background-color: … !important`, so the consuming rule needs
    # !important on both halves or the tinted text lands on the saturated fill.
    plains = plain_classes()
    print(f"\ntemplates emit {len(plains)} plain bg-* badge classes")
    for theme, scope in (("dark", dark), ("light", light)):
        page = resolve("--color-surface", scope)[0]
        for cls in plains:
            label = f"bg-{cls}"
            pair = plain_rule(css, cls)
            if pair is None:
                failures.append((theme, label, None))
                print(f"{theme:6} {label:16} {'-':9} {'-':9} {'-':>6}  NO RULE")
                continue
            bg_tok, fg_tok = pair
            bg = over(resolve(bg_tok, scope), page)
            fg = over(resolve(fg_tok, scope), bg)
            r = ratio(fg, bg)
            ok = r >= MIN_RATIO
            if not ok:
                failures.append((theme, label, r))
            print(
                f"{theme:6} {label:16} {hexs(fg):9} {hexs(bg):9} {r:6.2f}  "
                f"{'pass' if ok else 'FAIL'}"
            )

    if failures:
        print(
            "\nFAIL: "
            + ", ".join(
                f"{t}/{p} {'no rule' if r is None else f'{r:.2f}'}" for t, p, r in failures
            )
        )
        return 1
    print("\nPASS: all token pairs and template -subtle badges >= 4.5:1")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
