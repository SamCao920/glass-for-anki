"""WebView content injection and CSS/JS hooks for Silica Glass for Anki."""

from __future__ import annotations

import json
from typing import Any

from .config import GlassConfig


def active_toolbar_tab_id(state: str | None) -> str:
    """Map Anki's main window state to the corresponding top toolbar link ID."""
    if state in ("deckBrowser", "overview"):
        return "decks"
    return ""


def build_dynamic_css_vars(cfg: GlassConfig, *, dark_mode: bool, uses_native_card: bool) -> str:
    """Generate per-user CSS variables reflecting current add-on settings."""
    accent = cfg.accent_hex(dark_mode)
    ar, ag, ab = cfg.accent_rgb(dark_mode)
    blur_px = int(round(cfg.blur_level * 38))
    if dark_mode:
        opacity = cfg.card_opacity(True)
        glass_bg = f"rgba(38, 40, 46, {opacity:.2f})"
        accent_glass_top = f"rgba({ar}, {ag}, {ab}, 0.62)"
        accent_glass_bottom = f"rgba({ar}, {ag}, {ab}, 0.44)"
        accent_glass_hover_top = f"rgba({ar}, {ag}, {ab}, 0.74)"
        accent_glass_hover_bottom = f"rgba({ar}, {ag}, {ab}, 0.54)"
        accent_border = f"rgba({min(255, ar + 70)}, {min(255, ag + 70)}, {min(255, ab + 70)}, 0.48)"
        accent_glow = f"rgba({ar}, {ag}, {ab}, 0.32)"
        accent_soft = f"rgba({ar}, {ag}, {ab}, 0.24)"
    else:
        opacity = cfg.card_opacity(False)
        glass_bg = f"rgba(255, 255, 255, {opacity:.2f})"
        accent_glass_top = f"rgba({ar}, {ag}, {ab}, 0.78)"
        accent_glass_bottom = f"rgba({ar}, {ag}, {ab}, 0.62)"
        accent_glass_hover_top = f"rgba({ar}, {ag}, {ab}, 0.86)"
        accent_glass_hover_bottom = f"rgba({ar}, {ag}, {ab}, 0.72)"
        accent_border = "rgba(255, 255, 255, 0.45)"
        accent_glow = f"rgba({ar}, {ag}, {ab}, 0.26)"
        accent_soft = f"rgba({ar}, {ag}, {ab}, 0.14)"

    # When native NSGlassEffectView handles the card backdrop, let the WebView
    # remain fully transparent on the main canvas so native Liquid Glass refracts cleanly.
    main_bg_override = (
        ""
        if uses_native_card
        else f"html.silica-css-card body.silica-main-view {{ background: {glass_bg} !important; }}"
    )

    return f"""
:root {{
    --silica-radius: {cfg.card_corner_radius}px;
    --silica-accent: {accent};
    --silica-accent-soft: {accent_soft};
    --silica-accent-glass-top: {accent_glass_top};
    --silica-accent-glass-bottom: {accent_glass_bottom};
    --silica-accent-glass-hover-top: {accent_glass_hover_top};
    --silica-accent-glass-hover-bottom: {accent_glass_hover_bottom};
    --silica-accent-border: {accent_border};
    --silica-accent-glow: {accent_glow};
    --silica-glass-bg: {glass_bg};
    --silica-blur: {blur_px}px;
    --canvas: transparent !important;
}}
html, body {{
    background: transparent !important;
    background-color: transparent !important;
}}
{main_bg_override}
"""


def _context_body_classes(context: Any) -> list[str]:
    """Return semantic CSS body classes for the given Anki WebView context."""
    if context is None:
        return []
    cls_name = type(context).__name__
    mapping = {
        "TopToolbar": ["silica-toolbar"],
        "BottomToolbar": ["silica-bottom"],
        "DeckBrowser": ["silica-main-view", "silica-deckbrowser"],
        "Overview": ["silica-main-view", "silica-overview"],
        "OverviewBottomBar": ["silica-bottom"],
        "DeckBrowserBottomBar": ["silica-bottom"],
        "Reviewer": ["silica-main-view", "silica-reviewer"],
        "ReviewerBottomBar": ["silica-bottom"],
    }
    return mapping.get(cls_name, [])


def apply_web_content(
    web_content: Any,
    context: Any,
    *,
    addon_package: str,
    cfg: GlassConfig,
    dark_mode: bool,
    uses_native_card: bool,
    mw_state: str | None = None,
) -> None:
    """Inject Silica Glass CSS, JS, and body classes into Anki WebContent."""
    if not cfg.enabled:
        return

    classes = _context_body_classes(context)
    if not classes:
        return

    web_content.css.append(f"/_addons/{addon_package}/web/glass.css")
    web_content.js.append(f"/_addons/{addon_package}/web/glass.js")

    dyn_css = build_dynamic_css_vars(cfg, dark_mode=dark_mode, uses_native_card=uses_native_card)
    if cfg.unified_titlebar:
        classes.append("silica-unified-titlebar")
    if cfg.floating_pills:
        classes.append("silica-pills")

    opts = {
        "enabled": cfg.enabled,
        "usesNativeCard": uses_native_card,
        "unifiedTitlebar": cfg.unified_titlebar,
        "floatingPills": cfg.floating_pills,
        "isToolbar": "silica-toolbar" in classes,
        "activeTabId": active_toolbar_tab_id(mw_state) if "silica-toolbar" in classes else "",
    }

    web_content.head += f"<style id='silica-glass-vars'>{dyn_css}</style>"
    web_content.head += (
        "<script>"
        "document.addEventListener('DOMContentLoaded', function() {"
        f"  if (document.body) document.body.classList.add({', '.join(json.dumps(c) for c in classes)});"
        f"  if (window.__silicaGlassSync) window.__silicaGlassSync({json.dumps(opts)});"
        "});"
        "</script>"
    )


def inject_live_into_webview(
    webview: Any,
    *,
    cfg: GlassConfig,
    dark_mode: bool,
    uses_native_card: bool,
    mw_state: str | None = None,
    is_toolbar: bool = False,
) -> None:
    """Update an already-loaded AnkiWebView without reloading its HTML."""
    if webview is None:
        return
    opts = {
        "enabled": cfg.enabled,
        "usesNativeCard": uses_native_card,
        "unifiedTitlebar": cfg.unified_titlebar,
        "floatingPills": cfg.floating_pills,
        "isToolbar": is_toolbar,
        "activeTabId": active_toolbar_tab_id(mw_state) if (cfg.enabled and is_toolbar) else "",
    }
    if not cfg.enabled:
        js = f"""
(function() {{
    const el = document.getElementById('silica-glass-vars');
    if (el) el.remove();
    if (window.__silicaGlassSync) window.__silicaGlassSync({json.dumps(opts)});
}})();
"""
    else:
        dyn_css = build_dynamic_css_vars(cfg, dark_mode=dark_mode, uses_native_card=uses_native_card)
        js = f"""
(function() {{
    let el = document.getElementById('silica-glass-vars');
    if (!el) {{
        el = document.createElement('style');
        el.id = 'silica-glass-vars';
        document.head.appendChild(el);
    }}
    el.textContent = {json.dumps(dyn_css)};
    if (window.__silicaGlassSync) window.__silicaGlassSync({json.dumps(opts)});
}})();
"""
    try:
        webview.eval(js)
    except Exception:
        pass


def inject_sveltekit_glass(
    webview: Any,
    *,
    addon_package: str,
    cfg: GlassConfig,
    dark_mode: bool,
) -> None:
    """Inject or toggle Liquid Glass CSS on SvelteKit AnkiWebViews (Stats, Editor, etc.)."""
    if webview is None:
        return
    href = f"/_addons/{addon_package}/web/sveltekit_glass.css"
    dyn_css = build_dynamic_css_vars(cfg, dark_mode=dark_mode, uses_native_card=True)
    if not cfg.enabled:
        js = """
(function() {
    const link = document.getElementById('silica-sveltekit-css');
    if (link) link.disabled = true;
    const vars = document.getElementById('silica-sveltekit-vars');
    if (vars) vars.remove();
})();
"""
    else:
        js = f"""
(function() {{
    let link = document.getElementById('silica-sveltekit-css');
    if (!link) {{
        link = document.createElement('link');
        link.id = 'silica-sveltekit-css';
        link.rel = 'stylesheet';
        link.href = {json.dumps(href)};
        document.head.appendChild(link);
    }} else {{
        link.disabled = false;
    }}
    let vars = document.getElementById('silica-sveltekit-vars');
    if (!vars) {{
        vars = document.createElement('style');
        vars.id = 'silica-sveltekit-vars';
        document.head.appendChild(vars);
    }}
    vars.textContent = {json.dumps(dyn_css)};
}})();
"""
    try:
        webview.eval(js)
    except Exception:
        pass


def inject_sveltekit_glass_if_needed(
    webview: Any,
    *,
    addon_package: str,
    cfg: GlassConfig,
    dark_mode: bool,
) -> None:
    """Inject SvelteKit Liquid Glass CSS into a main webview when hosting a SvelteKit page (e.g. Congrats)."""
    if webview is None:
        return
    href = f"/_addons/{addon_package}/web/sveltekit_glass.css"
    dyn_css = build_dynamic_css_vars(cfg, dark_mode=dark_mode, uses_native_card=True)
    if not cfg.enabled:
        js = """
(function() {
    const link = document.getElementById('silica-sveltekit-css');
    if (link) link.disabled = true;
    const vars = document.getElementById('silica-sveltekit-vars');
    if (vars) vars.remove();
})();
"""
    else:
        js = f"""
(function() {{
    if (document.querySelector('link[href*="/web/glass.css"]')) return;
    let link = document.getElementById('silica-sveltekit-css');
    if (!link) {{
        link = document.createElement('link');
        link.id = 'silica-sveltekit-css';
        link.rel = 'stylesheet';
        link.href = {json.dumps(href)};
        document.head.appendChild(link);
    }} else {{
        link.disabled = false;
    }}
    let vars = document.getElementById('silica-sveltekit-vars');
    if (!vars) {{
        vars = document.createElement('style');
        vars.id = 'silica-sveltekit-vars';
        document.head.appendChild(vars);
    }}
    vars.textContent = {json.dumps(dyn_css)};
}})();
"""
    try:
        webview.eval(js)
    except Exception:
        pass
