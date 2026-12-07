"""Silica Glass for Anki — Liquid Glass UI add-on inspired by dqhieu/Silica."""

from __future__ import annotations

import weakref
from typing import Any

from aqt import gui_hooks, mw
from aqt.qt import QAction, QTimer, Qt
from aqt.theme import theme_manager
from aqt.webview import AnkiWebViewKind

from .config import GlassConfig, migrate_raw_config
from .qt_theme import GlassWindowController, build_qt_stylesheet
from .web_hooks import (
    apply_web_content,
    inject_live_into_webview,
    inject_sveltekit_glass,
    inject_sveltekit_glass_if_needed,
)

_ADDON_PACKAGE = mw.addonManager.addonFromModule(__name__)
_CONTROLLER = GlassWindowController()
_SETTINGS_DIALOG: Any = None
_SECONDARY_WEBVIEWS: weakref.WeakSet[Any] = weakref.WeakSet()

_MAIN_WEBVIEW_KINDS = (
    AnkiWebViewKind.TOP_TOOLBAR,
    AnkiWebViewKind.MAIN,
    AnkiWebViewKind.BOTTOM_TOOLBAR,
)


def _load_config() -> GlassConfig:
    raw = mw.addonManager.getConfig(__name__)
    cfg, migrated = migrate_raw_config(raw)
    if migrated:
        _save_config(cfg)
    return cfg


def _save_config(cfg: GlassConfig) -> None:
    mw.addonManager.writeConfig(__name__, cfg.to_dict())


def _is_dark() -> bool:
    try:
        return bool(theme_manager.night_mode)
    except Exception:
        return False


def _refresh_all(cfg: GlassConfig | None = None) -> None:
    if cfg is None:
        cfg = _load_config()
    dark = _is_dark()
    _CONTROLLER.apply_to_main_window(mw, cfg, dark_mode=dark)
    theme_manager.apply_style()
    _CONTROLLER.update_secondary_windows(cfg, dark_mode=dark)

    uses_native = _CONTROLLER.uses_native_card_surface(cfg)
    state = getattr(mw, "state", None)
    inject_live_into_webview(
        getattr(mw, "toolbarWeb", None),
        cfg=cfg,
        dark_mode=dark,
        uses_native_card=uses_native,
        mw_state=state,
        is_toolbar=True,
    )
    main_web = getattr(mw, "web", None)
    inject_live_into_webview(
        main_web,
        cfg=cfg,
        dark_mode=dark,
        uses_native_card=uses_native,
        mw_state=state,
        is_toolbar=False,
    )
    inject_sveltekit_glass_if_needed(
        main_web,
        addon_package=_ADDON_PACKAGE,
        cfg=cfg,
        dark_mode=dark,
    )
    inject_live_into_webview(
        getattr(mw, "bottomWeb", None),
        cfg=cfg,
        dark_mode=dark,
        uses_native_card=uses_native,
        mw_state=state,
        is_toolbar=False,
    )
    for webview in list(_SECONDARY_WEBVIEWS):
        _apply_to_secondary_webview(webview, cfg=cfg, dark=dark)


def _on_style_did_init(style: str) -> str:
    cfg = _load_config()
    if not cfg.enabled:
        return style
    return style + "\n" + build_qt_stylesheet(cfg, dark_mode=_is_dark())


def _on_main_window_did_init() -> None:
    cfg = _load_config()
    _CONTROLLER.apply_to_main_window(mw, cfg, dark_mode=_is_dark())
    theme_manager.apply_style()


def _on_theme_did_change() -> None:
    # AnkiWebView.on_theme_did_change resets page background colors to solid CANVAS;
    # schedule on the next event-loop tick so transparency is restored right after.
    QTimer.singleShot(0, _safe_refresh_after_theme)


def _safe_refresh_after_theme() -> None:
    try:
        if getattr(mw, "windowHandle", None) is None or mw.windowHandle() is None:
            return
        _refresh_all()
    except RuntimeError:
        pass


def _on_state_did_change(new_state: str, _old_state: str) -> None:
    cfg = _load_config()
    if not cfg.enabled:
        return

    def _sync_after_state() -> None:
        try:
            if getattr(mw, "windowHandle", None) is None or mw.windowHandle() is None:
                return
            dark = _is_dark()
            uses_native = _CONTROLLER.uses_native_card_surface(cfg)
            _CONTROLLER.sync_main_card_geometry(mw)
            inject_live_into_webview(
                getattr(mw, "toolbarWeb", None),
                cfg=cfg,
                dark_mode=dark,
                uses_native_card=uses_native,
                mw_state=new_state,
                is_toolbar=True,
            )
            main_web = getattr(mw, "web", None)
            if main_web is not None:
                _CONTROLLER.make_webview_transparent(main_web, transparent=True, dark_mode=dark)
                inject_live_into_webview(
                    main_web,
                    cfg=cfg,
                    dark_mode=dark,
                    uses_native_card=uses_native,
                    mw_state=new_state,
                    is_toolbar=False,
                )
                inject_sveltekit_glass_if_needed(
                    main_web,
                    addon_package=_ADDON_PACKAGE,
                    cfg=cfg,
                    dark_mode=dark,
                )
        except RuntimeError:
            pass

    QTimer.singleShot(0, _sync_after_state)


def _on_webview_will_set_content(web_content: Any, context: object | None) -> None:
    cfg = _load_config()
    apply_web_content(
        web_content,
        context,
        addon_package=_ADDON_PACKAGE,
        cfg=cfg,
        dark_mode=_is_dark(),
        uses_native_card=_CONTROLLER.uses_native_card_surface(cfg),
        mw_state=getattr(mw, "state", None),
    )


def _apply_to_secondary_webview(webview: Any, *, cfg: GlassConfig, dark: bool) -> None:
    if webview is None:
        return
    try:
        if not cfg.enabled or not cfg.style_dialogs:
            _CONTROLLER.make_webview_transparent(webview, transparent=False, dark_mode=dark)
            inject_sveltekit_glass(webview, addon_package=_ADDON_PACKAGE, cfg=cfg, dark_mode=dark)
            return
        if _CONTROLLER.window_supports_translucency(webview):
            _CONTROLLER.make_webview_transparent(webview, transparent=True, dark_mode=dark)
        inject_sveltekit_glass(webview, addon_package=_ADDON_PACKAGE, cfg=cfg, dark_mode=dark)
    except RuntimeError:
        pass


def _on_webview_did_inject_style(webview: Any) -> None:
    cfg = _load_config()
    kind = getattr(webview, "kind", None)
    dark = _is_dark()
    if kind in _MAIN_WEBVIEW_KINDS:
        if not cfg.enabled:
            return
        _CONTROLLER.make_webview_transparent(webview, transparent=True, dark_mode=dark)
        inject_live_into_webview(
            webview,
            cfg=cfg,
            dark_mode=dark,
            uses_native_card=_CONTROLLER.uses_native_card_surface(cfg),
            mw_state=getattr(mw, "state", None),
            is_toolbar=(kind == AnkiWebViewKind.TOP_TOOLBAR),
        )
        if kind == AnkiWebViewKind.MAIN:
            inject_sveltekit_glass_if_needed(
                webview,
                addon_package=_ADDON_PACKAGE,
                cfg=cfg,
                dark_mode=dark,
            )
    elif kind is not None and kind not in _MAIN_WEBVIEW_KINDS:
        _SECONDARY_WEBVIEWS.add(webview)
        _apply_to_secondary_webview(webview, cfg=cfg, dark=dark)


def _on_editor_web_view_did_init(editor_web_view: Any) -> None:
    cfg = _load_config()
    if not cfg.enabled or not cfg.style_dialogs:
        return
    _SECONDARY_WEBVIEWS.add(editor_web_view)
    if _CONTROLLER.window_supports_translucency(editor_web_view):
        _CONTROLLER.make_webview_transparent(editor_web_view, transparent=True, dark_mode=_is_dark())


def _on_top_toolbar_did_redraw(_toolbar: Any) -> None:
    cfg = _load_config()
    if not cfg.enabled:
        return
    dark = _is_dark()
    tweb = getattr(mw, "toolbarWeb", None)
    if tweb is not None:
        _CONTROLLER.make_webview_transparent(tweb, transparent=True, dark_mode=dark)
        inject_live_into_webview(
            tweb,
            cfg=cfg,
            dark_mode=dark,
            uses_native_card=_CONTROLLER.uses_native_card_surface(cfg),
            mw_state=getattr(mw, "state", None),
            is_toolbar=True,
        )
    QTimer.singleShot(0, _safe_sync_main_card)


def _safe_sync_main_card() -> None:
    try:
        _CONTROLLER.sync_main_card_geometry(mw)
    except RuntimeError:
        pass


def _on_browser_will_show(browser: Any) -> None:
    cfg = _load_config()
    card_target = getattr(getattr(browser, "table", None), "_view", None)
    _CONTROLLER.attach_secondary_window(browser, cfg, dark_mode=_is_dark(), card_widget=card_target)


def _on_add_cards_did_init(add_cards: Any) -> None:
    cfg = _load_config()
    card_target = getattr(getattr(add_cards, "editor", None), "web", None)
    _CONTROLLER.attach_secondary_window(add_cards, cfg, dark_mode=_is_dark(), card_widget=card_target)


def _on_stats_dialog_will_show(stats: Any) -> None:
    cfg = _load_config()
    card_target = getattr(stats, "web", None)
    _CONTROLLER.attach_secondary_window(stats, cfg, dark_mode=_is_dark(), card_widget=card_target)


def _on_dialog_did_open(_dm: Any, _name: str, dialog: Any) -> None:
    cfg = _load_config()
    _CONTROLLER.attach_secondary_window(dialog, cfg, dark_mode=_is_dark())


def _on_profile_will_close() -> None:
    _SECONDARY_WEBVIEWS.clear()
    _CONTROLLER.cleanup_secondary_windows(dark_mode=_is_dark())


def open_settings_dialog() -> None:
    global _SETTINGS_DIALOG
    from .settings_dialog import GlassSettingsDialog

    if _SETTINGS_DIALOG is not None:
        try:
            _SETTINGS_DIALOG.raise_()
            _SETTINGS_DIALOG.activateWindow()
            return
        except Exception:
            _SETTINGS_DIALOG = None

    cfg = _load_config()

    def _on_live_apply(new_cfg: GlassConfig) -> None:
        _save_config(new_cfg)
        _refresh_all(new_cfg)

    dlg = GlassSettingsDialog(mw, cfg, _on_live_apply)
    dlg.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, True)
    dlg.finished.connect(lambda _res: _cleanup_dialog())
    _SETTINGS_DIALOG = dlg
    dlg.show()


def _cleanup_dialog() -> None:
    global _SETTINGS_DIALOG
    _SETTINGS_DIALOG = None


def _setup_menu_and_exports() -> None:
    mw.addonManager.setWebExports(__name__, r"web/.*")
    mw.addonManager.setConfigAction(__name__, open_settings_dialog)

    # Set before mw.show() so the backing QWindow gets an 8-bit alpha channel at creation
    # without ever needing to destroy/recreate QWindow later.
    mw.setProperty("silicaGlassMain", _load_config().enabled)
    mw.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
    _CONTROLLER.install_secondary_glass_filter(mw.app, mw, _load_config, _is_dark)

    action = QAction("Liquid Glass Settings...", mw)
    action.triggered.connect(open_settings_dialog)
    mw.form.menuTools.addAction(action)


_setup_menu_and_exports()
gui_hooks.style_did_init.append(_on_style_did_init)
gui_hooks.main_window_did_init.append(_on_main_window_did_init)
gui_hooks.theme_did_change.append(_on_theme_did_change)
gui_hooks.state_did_change.append(_on_state_did_change)
gui_hooks.webview_will_set_content.append(_on_webview_will_set_content)
gui_hooks.webview_did_inject_style_into_page.append(_on_webview_did_inject_style)
gui_hooks.editor_web_view_did_init.append(_on_editor_web_view_did_init)
gui_hooks.top_toolbar_did_redraw.append(_on_top_toolbar_did_redraw)
gui_hooks.browser_will_show.append(_on_browser_will_show)
gui_hooks.add_cards_did_init.append(_on_add_cards_did_init)
gui_hooks.stats_dialog_will_show.append(_on_stats_dialog_will_show)
gui_hooks.dialog_manager_did_open_dialog.append(_on_dialog_did_open)
gui_hooks.profile_will_close.append(_on_profile_will_close)
