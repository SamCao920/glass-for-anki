"""Qt stylesheet generation and native macOS window glass synchronization."""

from __future__ import annotations

import weakref
from typing import Any, Callable

from .config import GlassConfig
from .macos_glass import (
    GlassWindowHandle,
    IS_MACOS,
    attach_window_glass,
    has_native_liquid_glass,
    sync_glass_card_frame,
    update_window_glass,
)


def build_qt_stylesheet(cfg: GlassConfig, *, dark_mode: bool) -> str:
    """Generate a cohesive Liquid Glass Qt stylesheet for Anki windows and dialogs."""
    if not cfg.enabled:
        return ""

    accent = cfg.accent_hex(dark_mode)
    ar, ag, ab = cfg.accent_rgb(dark_mode)
    if dark_mode:
        fg = "#F5F5F7"
        fg_muted = "rgba(255, 255, 255, 0.68)"
        surface = "#242529"
        surface_glass = (
            "qlineargradient(x1:0, y1:0, x2:0, y2:1, "
            "stop:0 rgba(255, 255, 255, 0.11), stop:1 rgba(255, 255, 255, 0.05))"
        )
        surface_elevated = (
            "qlineargradient(x1:0, y1:0, x2:0, y2:1, "
            "stop:0 rgba(255, 255, 255, 0.18), stop:0.55 rgba(255, 255, 255, 0.08), "
            "stop:1 rgba(255, 255, 255, 0.12))"
        )
        surface_input = (
            "qlineargradient(x1:0, y1:0, x2:0, y2:1, "
            "stop:0 rgba(255, 255, 255, 0.10), stop:1 rgba(255, 255, 255, 0.06))"
        )
        surface_hover = (
            "qlineargradient(x1:0, y1:0, x2:0, y2:1, "
            "stop:0 rgba(255, 255, 255, 0.24), stop:1 rgba(255, 255, 255, 0.13))"
        )
        surface_hover_flat = "rgba(255, 255, 255, 0.13)"
        border = "rgba(255, 255, 255, 0.20)"
        border_top = "rgba(255, 255, 255, 0.34)"
        border_subtle = "rgba(255, 255, 255, 0.11)"
        menu_bg = "rgba(32, 34, 40, 0.84)"
        selection_bg = f"rgba({ar}, {ag}, {ab}, 0.34)"
        accent_glass = (
            f"qlineargradient(x1:0, y1:0, x2:0, y2:1, "
            f"stop:0 rgba({ar}, {ag}, {ab}, 0.66), stop:1 rgba({ar}, {ag}, {ab}, 0.46))"
        )
        accent_glass_hover = (
            f"qlineargradient(x1:0, y1:0, x2:0, y2:1, "
            f"stop:0 rgba({ar}, {ag}, {ab}, 0.78), stop:1 rgba({ar}, {ag}, {ab}, 0.56))"
        )
        accent_border = f"rgba({min(255, ar + 70)}, {min(255, ag + 70)}, {min(255, ab + 70)}, 0.52)"
        slider_handle = (
            "qlineargradient(x1:0, y1:0, x2:0, y2:1, "
            "stop:0 rgba(255, 255, 255, 0.96), stop:1 rgba(225, 228, 236, 0.82))"
        )
        scrollbar = "rgba(255, 255, 255, 0.24)"
        scrollbar_hover = "rgba(255, 255, 255, 0.42)"
    else:
        fg = "#1D1D1F"
        fg_muted = "rgba(0, 0, 0, 0.58)"
        surface = "#F5F5F7"
        surface_glass = (
            "qlineargradient(x1:0, y1:0, x2:0, y2:1, "
            "stop:0 rgba(255, 255, 255, 0.62), stop:1 rgba(255, 255, 255, 0.42))"
        )
        surface_elevated = (
            "qlineargradient(x1:0, y1:0, x2:0, y2:1, "
            "stop:0 rgba(255, 255, 255, 0.82), stop:0.55 rgba(255, 255, 255, 0.56), "
            "stop:1 rgba(255, 255, 255, 0.66))"
        )
        surface_input = (
            "qlineargradient(x1:0, y1:0, x2:0, y2:1, "
            "stop:0 rgba(255, 255, 255, 0.70), stop:1 rgba(255, 255, 255, 0.52))"
        )
        surface_hover = (
            "qlineargradient(x1:0, y1:0, x2:0, y2:1, "
            "stop:0 rgba(255, 255, 255, 0.94), stop:1 rgba(255, 255, 255, 0.72))"
        )
        surface_hover_flat = "rgba(0, 0, 0, 0.06)"
        border = "rgba(0, 0, 0, 0.12)"
        border_top = "rgba(255, 255, 255, 0.88)"
        border_subtle = "rgba(0, 0, 0, 0.08)"
        menu_bg = "rgba(250, 250, 254, 0.86)"
        selection_bg = f"rgba({ar}, {ag}, {ab}, 0.22)"
        accent_glass = (
            f"qlineargradient(x1:0, y1:0, x2:0, y2:1, "
            f"stop:0 rgba({ar}, {ag}, {ab}, 0.80), stop:1 rgba({ar}, {ag}, {ab}, 0.64))"
        )
        accent_glass_hover = (
            f"qlineargradient(x1:0, y1:0, x2:0, y2:1, "
            f"stop:0 rgba({ar}, {ag}, {ab}, 0.88), stop:1 rgba({ar}, {ag}, {ab}, 0.74))"
        )
        accent_border = "rgba(255, 255, 255, 0.48)"
        slider_handle = (
            "qlineargradient(x1:0, y1:0, x2:0, y2:1, "
            "stop:0 rgba(255, 255, 255, 0.98), stop:1 rgba(240, 242, 248, 0.88))"
        )
        scrollbar = "rgba(0, 0, 0, 0.20)"
        scrollbar_hover = "rgba(0, 0, 0, 0.36)"

    font_rule = (
        '* { font-family: ".AppleSystemUIFont", "SF Pro Text", "Helvetica Neue"; }\n'
        if IS_MACOS
        else ""
    )

    dialog_rules = ""
    if cfg.style_dialogs:
        dialog_rules = f"""
/* Dialogs, Browser, Add Cards, Stats, and native Qt controls */
QDialog,
QMessageBox,
QMainWindow[silicaGlassMain="false"] {{
    background: {surface};
    color: {fg};
    font-size: 13px;
}}

QDialog[silicaGlassGlass="true"],
QMainWindow[silicaGlassGlass="true"],
QDialog[silicaGlassGlass="true"] > QWidget,
QMainWindow[silicaGlassGlass="true"] > QWidget#centralwidget {{
    background: transparent;
    color: {fg};
    font-size: 13px;
}}

QDockWidget, QDockWidget > QWidget, QFrame, QStackedWidget, QToolBar, QStatusBar, QScrollArea, QScrollArea > QWidget > QWidget {{
    background: transparent;
    border: none;
    color: {fg};
}}

QDockWidget QTreeView {{
    background: transparent;
    border: none;
}}

QLabel {{
    background: transparent;
    color: {fg};
}}

QToolTip {{
    background: {menu_bg};
    color: {fg};
    border: 1px solid {border};
    border-radius: 9px;
    padding: 4px 9px;
}}

QMenuBar {{
    background: transparent;
    border: none;
    color: {fg};
}}
QMenuBar::item {{
    background: transparent;
    padding: 4px 10px;
    border-radius: 8px;
}}
QMenuBar::item:selected {{
    background: {surface_hover_flat};
}}

QMenu {{
    background: {menu_bg};
    color: {fg};
    border: 1px solid {border};
    border-radius: 12px;
    padding: 5px;
}}
QMenu::item {{
    background: transparent;
    padding: 5px 14px;
    border-radius: 7px;
}}
QMenu::item:selected {{
    background: {selection_bg};
    color: {fg};
}}
QMenu::separator {{
    height: 1px;
    background: {border_subtle};
    margin: 4px 8px;
}}

QPushButton, QToolButton {{
    background: {surface_elevated};
    color: {fg};
    border: 1px solid {border};
    border-radius: 10px;
    padding: 5px 15px;
    min-height: 20px;
    margin: 1px;
}}
QToolButton {{
    padding: 4px 9px;
    border-radius: 9px;
}}
QPushButton:hover, QToolButton:hover {{
    background: {surface_hover};
    border: 1px solid {border};
}}
QPushButton:pressed, QPushButton:checked, QToolButton:pressed, QToolButton:checked {{
    background: {selection_bg};
    border: 1px solid {accent_border};
}}
QPushButton:default {{
    background: {accent_glass};
    color: #FFFFFF;
    border: 1px solid {accent_border};
    font-weight: 600;
}}
QPushButton:default:hover {{
    background: {accent_glass_hover};
    border: 1px solid {accent_border};
    margin: 1px;
}}

QLineEdit, QTextEdit, QPlainTextEdit, QSpinBox, QDoubleSpinBox, QDateTimeEdit, QComboBox {{
    background: {surface_input};
    color: {fg};
    border: 1px solid {border};
    border-radius: 9px;
    padding: 4px 9px;
    selection-background-color: {selection_bg};
}}
QSpinBox::up-button, QSpinBox::down-button,
QDoubleSpinBox::up-button, QDoubleSpinBox::down-button {{
    background: transparent;
    border: none;
    width: 16px;
}}
QComboBox:!editable {{
    background: {surface_elevated};
}}
QComboBox > QLineEdit {{
    background: transparent;
    border: none;
    padding: 0px;
    margin: 0px;
}}
QComboBox::drop-down,
QComboBox::drop-down:editable,
QComboBox::drop-down:!editable,
QComboBox::drop-down:hover,
QComboBox::drop-down:hover:editable {{
    background: transparent;
    border: none;
    width: 20px;
    padding-right: 4px;
}}
QComboBox QAbstractItemView, QComboBox::item {{
    background: {menu_bg};
    color: {fg};
    selection-background-color: {selection_bg};
    selection-color: {fg};
    border: 1px solid {border};
    border-radius: 10px;
}}
QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus, QComboBox:focus, QComboBox:editable:focus {{
    border: 1.5px solid {accent};
}}

QCheckBox::indicator, QRadioButton::indicator, QMenu::indicator {{
    background: {surface_input};
    border: 1px solid {border};
    border-radius: 5px;
    width: 15px;
    height: 15px;
}}
QRadioButton::indicator {{
    border-radius: 8px;
}}
QCheckBox::indicator:checked, QRadioButton::indicator:checked {{
    background: {accent_glass};
    border-color: {accent_border};
}}

QSlider::groove:horizontal {{
    height: 6px;
    background: {surface_input};
    border: 1px solid {border_subtle};
    border-radius: 3px;
}}
QSlider::sub-page:horizontal {{
    background: {accent_glass};
    border-radius: 3px;
}}
QSlider::handle:horizontal {{
    background: {slider_handle};
    border: 1px solid {border};
    border-radius: 8px;
    width: 20px;
    height: 16px;
    margin: -5.5px 0;
}}

QProgressBar {{
    background: {surface_input};
    color: {fg};
    border: 1px solid {border};
    border-radius: 7px;
    text-align: center;
    min-height: 12px;
}}
QProgressBar::chunk {{
    background: {accent_glass};
    border-radius: 6px;
}}

QTabWidget::pane {{
    top: 0px;
    background: {surface_glass};
    border: 1px solid {border};
    border-radius: 14px;
    padding: 8px;
}}
QTabBar::tab {{
    background: transparent;
    color: {fg_muted};
    border: 1px solid transparent;
    border-radius: 9px;
    padding: 5px 14px;
    margin: 2px;
}}
QTabBar::tab:hover {{
    background: {surface_hover_flat};
    color: {fg};
}}
QTabBar::tab:selected {{
    background: {surface_elevated};
    color: {fg};
    border: 1px solid {border};
}}

QTreeView, QTreeWidget, QTableView, QListView, QListWidget {{
    background: transparent;
    background-color: transparent;
    alternate-background-color: transparent;
    color: {fg};
    border: none;
    border-radius: 12px;
    gridline-color: {border_subtle};
    selection-background-color: {selection_bg};
    selection-color: {fg};
    outline: none;
}}
QAbstractScrollArea, QAbstractScrollArea > QWidget {{
    background: transparent;
}}
QTreeView::item, QTableView::item, QListView::item {{
    padding: 3px 6px;
    border-radius: 7px;
    background: transparent;
}}
QTreeView::item:hover, QTableView::item:hover, QListView::item:hover {{
    background: {surface_hover_flat};
}}
QTreeView::item:selected, QTableView::item:selected, QListView::item:selected {{
    background: {selection_bg};
    color: {fg};
}}
QHeaderView, QTableCornerButton::section {{
    background: transparent;
    border: none;
}}
QHeaderView::section,
QHeaderView::section:first,
QHeaderView::section:last,
QHeaderView::section:only-one {{
    background: transparent;
    color: {fg_muted};
    border: none;
    border-bottom: 1px solid {border_subtle};
    border-right: 1px solid {border_subtle};
    padding: 5px 8px;
    font-size: 11px;
    font-weight: 600;
}}
QHeaderView::section:hover,
QHeaderView::section:pressed {{
    background: {surface_hover_flat};
}}

QGroupBox {{
    background: {surface_glass};
    border: 1px solid {border};
    border-radius: 14px;
    margin-top: 12px;
    padding-top: 12px;
    color: {fg};
}}
QGroupBox::title {{
    subcontrol-origin: margin;
    left: 12px;
    padding: 0 6px;
    color: {fg_muted};
}}

QSplitter::handle, QMainWindow::separator {{
    background: transparent;
    image: none;
    width: 6px;
    height: 6px;
}}

QScrollBar:vertical {{
    background: transparent;
    width: 8px;
    margin: 2px;
}}
QScrollBar:horizontal {{
    background: transparent;
    height: 8px;
    margin: 2px;
}}
QScrollBar::handle:vertical, QScrollBar::handle:horizontal {{
    background: {scrollbar};
    border-radius: 4px;
    min-height: 24px;
    min-width: 24px;
}}
QScrollBar::handle:vertical:hover, QScrollBar::handle:horizontal:hover {{
    background: {scrollbar_hover};
}}
QScrollBar::add-line, QScrollBar::sub-line,
QScrollBar::add-page, QScrollBar::sub-page {{
    background: transparent;
    height: 0px;
    width: 0px;
}}
"""

    return f"""
/* Silica Glass for Anki — Main Window Transparency & Apple Typography */
{font_rule}QMainWindow[silicaGlassMain="true"],
QMainWindow[silicaGlassMain="true"] > QWidget#centralwidget {{
    background: transparent;
    border: none;
}}
{dialog_rules}
"""


class GlassWindowController:
    """Manages native macOS glass layers and transparent Qt webviews for Anki."""

    def __init__(self) -> None:
        self._main_handle: GlassWindowHandle | None = None
        self._secondary_handles: dict[int, GlassWindowHandle] = {}
        self._secondary_widgets: dict[int, weakref.ref[Any]] = {}
        self._secondary_card_widgets: dict[int, weakref.ref[Any]] = {}
        self._pending_card_widgets: weakref.WeakKeyDictionary[Any, weakref.ref[Any]] = weakref.WeakKeyDictionary()
        self._secondary_sync_filters: dict[int, Any] = {}
        self._app_filter: Any = None
        self._event_filter: Any = None
        self._orig_margins: tuple[int, int, int, int] | None = None
        self._orig_spacing: int | None = None

    def apply_to_main_window(self, mw: Any, cfg: GlassConfig, *, dark_mode: bool) -> None:
        from aqt.qt import QColor, QEvent, QObject, Qt

        if not cfg.enabled:
            self.teardown_main_window(mw, dark_mode=dark_mode)
            return

        # Save original layout spacing/margins once so disabling restores cleanly
        layout = getattr(mw, "mainLayout", None)
        if layout is not None:
            if self._orig_margins is None:
                m = layout.contentsMargins()
                self._orig_margins = (m.left(), m.top(), m.right(), m.bottom())
            if self._orig_spacing is None:
                self._orig_spacing = layout.spacing()

            inset = cfg.card_inset
            top_margin = 0 if cfg.unified_titlebar else max(6, min(inset, 14))
            bottom_margin = max(12, min(inset, 18))
            spacing = max(8, min(inset // 2 + 2, 16))
            layout.setContentsMargins(inset, top_margin, inset, bottom_margin)
            layout.setSpacing(spacing)

        # Make Qt window & all three main webviews transparent without destroying QWindow
        mw.setProperty("silicaGlassMain", True)
        mw.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        mw.setAutoFillBackground(False)
        central = getattr(getattr(mw, "form", None), "centralwidget", None)
        if central is not None:
            central.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
            central.setAutoFillBackground(False)
            central.setStyleSheet("background: transparent;")

        for web_attr in ("toolbarWeb", "web", "bottomWeb"):
            webview = getattr(mw, web_attr, None)
            if webview is not None:
                self.make_webview_transparent(webview, transparent=True, dark_mode=dark_mode)

        # Attach or update native macOS NSVisualEffectView + NSGlassEffectView
        if IS_MACOS:
            if self._main_handle is None:
                self._main_handle = attach_window_glass(
                    int(mw.winId()),
                    material=cfg.window_material,
                    glass_style=cfg.glass_style,
                    use_glass_card=True,
                    corner_radius=float(cfg.card_corner_radius),
                    dark_mode=dark_mode,
                    card_tint_opacity=cfg.card_opacity(dark_mode),
                    blur_level=cfg.blur_level,
                    unified_titlebar=cfg.unified_titlebar,
                    stay_active=cfg.stay_active,
                )
            else:
                update_window_glass(
                    self._main_handle,
                    material=cfg.window_material,
                    glass_style=cfg.glass_style,
                    corner_radius=float(cfg.card_corner_radius),
                    dark_mode=dark_mode,
                    card_tint_opacity=cfg.card_opacity(dark_mode),
                    blur_level=cfg.blur_level,
                    unified_titlebar=cfg.unified_titlebar,
                    stay_active=cfg.stay_active,
                )

            self._ensure_event_filter(mw, QObject, QEvent)
            self.sync_main_card_geometry(mw)

    def teardown_main_window(self, mw: Any, *, dark_mode: bool = False) -> None:
        from aqt.qt import Qt

        if self._main_handle is not None:
            self._main_handle.remove()
            self._main_handle = None

        self.cleanup_secondary_windows(dark_mode=dark_mode)

        if self._event_filter is not None:
            try:
                mw.removeEventFilter(self._event_filter)
                if getattr(mw, "web", None) is not None:
                    mw.web.removeEventFilter(self._event_filter)
            except Exception:
                pass
            self._event_filter = None

        layout = getattr(mw, "mainLayout", None)
        if layout is not None and self._orig_margins is not None:
            layout.setContentsMargins(*self._orig_margins)
            if self._orig_spacing is not None:
                layout.setSpacing(self._orig_spacing)

        mw.setProperty("silicaGlassMain", False)
        central = getattr(getattr(mw, "form", None), "centralwidget", None)
        if central is not None:
            central.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, False)
            central.setAutoFillBackground(True)
            central.setStyleSheet("")

        for web_attr in ("toolbarWeb", "web", "bottomWeb"):
            webview = getattr(mw, web_attr, None)
            if webview is not None:
                self.make_webview_transparent(webview, transparent=False, dark_mode=dark_mode)

    def make_webview_transparent(self, webview: Any, *, transparent: bool, dark_mode: bool) -> None:
        from aqt.qt import QColor, Qt, QWidget

        webview.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, transparent)
        webview.setAutoFillBackground(not transparent)
        webview.setStyleSheet("background: transparent;" if transparent else "")
        for child in webview.findChildren(QWidget):
            child.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, transparent)
            child.setAutoFillBackground(not transparent)
        page = webview.page() if callable(getattr(webview, "page", None)) else None
        if page is not None:
            if transparent:
                page.setBackgroundColor(QColor(0, 0, 0, 0))
            else:
                bg = QColor("#2c2c2c") if dark_mode else QColor("#f5f5f5")
                page.setBackgroundColor(bg)

    def install_secondary_glass_filter(
        self,
        app: Any,
        mw: Any,
        cfg_getter: Callable[[], GlassConfig],
        dark_getter: Callable[[], bool],
    ) -> None:
        """Mark QDialogs/QMainWindows translucent on ChildAdded before QWindow creation."""
        if app is None or self._app_filter is not None:
            return
        from aqt.qt import (
            QColorDialog,
            QDialog,
            QEvent,
            QFileDialog,
            QFontDialog,
            QMainWindow,
            QMessageBox,
            QObject,
            QProgressDialog,
            Qt,
        )

        excluded = (QFileDialog, QColorDialog, QFontDialog, QProgressDialog, QMessageBox)
        controller = self

        class _PreInitSecondaryFilter(QObject):
            def eventFilter(self, obj: Any, event: Any) -> bool:
                if obj is mw or not isinstance(obj, (QDialog, QMainWindow)) or isinstance(obj, excluded):
                    return False
                etype = event.type()
                if etype == QEvent.Type.ChildAdded:
                    cfg = cfg_getter()
                    if cfg.enabled and cfg.style_dialogs:
                        wh = obj.windowHandle() if callable(getattr(obj, "windowHandle", None)) else None
                        if wh is None and not obj.testAttribute(Qt.WidgetAttribute.WA_TranslucentBackground):
                            obj.setProperty("silicaGlassMain", False)
                            obj.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
                            obj.setAutoFillBackground(False)
                elif etype == QEvent.Type.Show:
                    cfg = cfg_getter()
                    if cfg.enabled and cfg.style_dialogs:
                        controller.attach_secondary_window(obj, cfg, dark_mode=dark_getter())
                elif etype == QEvent.Type.Hide:
                    is_min = bool(callable(getattr(obj, "isMinimized", None)) and obj.isMinimized())
                    if not is_min:
                        controller.detach_secondary_window(obj)
                return False

        self._app_filter = _PreInitSecondaryFilter(app)
        app.installEventFilter(self._app_filter)

    def window_supports_translucency(self, widget: Any) -> bool:
        """Return True when widget's top-level window has an 8-bit alpha backing surface."""
        if widget is None:
            return False
        top = widget.window() if callable(getattr(widget, "window", None)) else widget
        wh = top.windowHandle() if callable(getattr(top, "windowHandle", None)) else None
        return bool(wh is not None and wh.format().alphaBufferSize() >= 8)

    @staticmethod
    def _detect_primary_webview(widget: Any) -> Any:
        """Return the single primary AnkiWebView/QWebEngineView child of a dialog, if any."""
        try:
            from aqt.qt import QWidget
        except Exception:
            return None
        matches = [
            child
            for child in widget.findChildren(QWidget)
            if callable(getattr(child, "page", None)) and hasattr(child, "eval")
        ]
        return matches[0] if len(matches) == 1 else None

    def attach_secondary_window(
        self,
        widget: Any,
        cfg: GlassConfig,
        *,
        dark_mode: bool,
        card_widget: Any = None,
    ) -> None:
        """Attach behind-window vibrancy and native Liquid Glass to secondary windows."""
        if widget is None:
            return
        if widget.property("silicaGlassMain") is None:
            widget.setProperty("silicaGlassMain", False)
        if card_widget is not None:
            self._pending_card_widgets[widget] = weakref.ref(card_widget)

        if not cfg.enabled or not cfg.style_dialogs or not IS_MACOS:
            return

        # Style item views early so Browser's SidebarTreeView & Table lose stripes before paint.
        self._style_secondary_item_views(widget, cfg=cfg, dark_mode=dark_mode)

        # Give AddCards generous macOS breathing room around its top bar, editor card, and footer.
        if type(widget).__name__ == "AddCards":
            lay = widget.layout() if callable(getattr(widget, "layout", None)) else None
            if lay is not None:
                inset = max(14, min(cfg.card_inset, 24))
                lay.setContentsMargins(inset, 10, inset, 14)
                lay.setSpacing(10)

        # Never call QWindow.destroy() on windows containing QWebEngineView (AddCards, Browser).
        if not self.window_supports_translucency(widget):
            self._repolish(widget)
            return

        try:
            win_id = int(widget.winId())
        except Exception:
            return
        if not win_id:
            return

        widget.setProperty("silicaGlassGlass", True)
        self._repolish(widget)

        resolved_card = card_widget
        if resolved_card is None and widget in self._pending_card_widgets:
            resolved_card = self._pending_card_widgets[widget]()
        if resolved_card is None:
            resolved_card = self._detect_primary_webview(widget)
        if resolved_card is not None:
            self._secondary_card_widgets[win_id] = weakref.ref(resolved_card)

        if win_id in self._secondary_handles:
            update_window_glass(
                self._secondary_handles[win_id],
                material=cfg.window_material,
                glass_style=cfg.glass_style,
                corner_radius=float(cfg.card_corner_radius),
                dark_mode=dark_mode,
                card_tint_opacity=cfg.card_opacity(dark_mode),
                blur_level=cfg.blur_level,
                stay_active=cfg.stay_active,
            )
            self._sync_secondary_card_geometry(win_id)
            return

        has_sub_card = win_id in self._secondary_card_widgets
        handle = attach_window_glass(
            win_id,
            material=cfg.window_material,
            glass_style=cfg.glass_style,
            use_glass_card=True,
            auto_resize_card=not has_sub_card,
            corner_radius=float(cfg.card_corner_radius),
            dark_mode=dark_mode,
            card_tint_opacity=cfg.card_opacity(dark_mode),
            blur_level=cfg.blur_level,
            unified_titlebar=False,
            stay_active=cfg.stay_active,
        )
        if handle is not None:
            self._secondary_handles[win_id] = handle
            self._secondary_widgets[win_id] = weakref.ref(widget)
            self._install_secondary_sync_filter(win_id, widget, self._secondary_card_widgets.get(win_id))
            self._sync_secondary_card_geometry(win_id)
            if hasattr(widget, "destroyed"):
                controller = self
                try:
                    widget.destroyed.connect(
                        lambda _obj=None, wid=win_id, h=handle: controller._cleanup_secondary(wid, h)
                    )
                except Exception:
                    pass

    def _style_secondary_item_views(self, widget: Any, *, cfg: GlassConfig, dark_mode: bool) -> None:
        """Make QTreeView/QTableView/QListView viewports and Switch knobs clean glass."""
        from aqt.qt import (
            QAbstractItemView,
            QBrush,
            QColor,
            QComboBox,
            QLineEdit,
            QPainter,
            QPalette,
            Qt,
            QTableView,
            QTreeView,
            QWidget,
        )

        accent = QColor(cfg.accent_hex(dark_mode))
        accent.setAlpha(95)
        sel_fg = QColor("#FFFFFF") if dark_mode else QColor("#111113")
        sel_css = (
            f"rgba({accent.red()}, {accent.green()}, {accent.blue()}, 0.34)"
        )
        fg_css = "#FFFFFF" if dark_mode else "#111113"
        clear = QColor(0, 0, 0, 0)

        for view in widget.findChildren(QAbstractItemView):
            view.setAlternatingRowColors(False)
            view.setAutoFillBackground(False)
            pal = view.palette()
            for grp in (
                QPalette.ColorGroup.Active,
                QPalette.ColorGroup.Inactive,
                QPalette.ColorGroup.Disabled,
            ):
                pal.setColor(grp, QPalette.ColorRole.Base, clear)
                pal.setColor(grp, QPalette.ColorRole.AlternateBase, clear)
                pal.setColor(grp, QPalette.ColorRole.Window, clear)
                pal.setColor(grp, QPalette.ColorRole.Highlight, accent)
                pal.setColor(grp, QPalette.ColorRole.HighlightedText, sel_fg)
            view.setPalette(pal)

            vp = view.viewport()
            if vp is not None:
                vp.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
                vp.setAutoFillBackground(False)
                vp.setStyleSheet("background: transparent;")
                vp.setPalette(pal)

            if isinstance(view, QTableView):
                view.setShowGrid(False)
                view.setStyleSheet(
                    f"QTableView {{ background: transparent; alternate-background-color: transparent; "
                    f"border: none; selection-background-color: {sel_css}; selection-color: {fg_css}; }}"
                )
                hdr = view.horizontalHeader()
                if hdr is not None:
                    hdr.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
                    hdr.setStyleSheet("QHeaderView { background: transparent; border: none; }")

            # SidebarTreeView sets an inline QTreeView { background: <hex> } stylesheet;
            # override it so the sidebar renders directly on the behind-window blur.
            if isinstance(view, QTreeView) and type(view).__name__ == "SidebarTreeView":
                view.setStyleSheet(
                    f"QTreeView {{ padding: 3px; padding-right: 0px; border: 0; background: transparent; "
                    f"selection-background-color: {sel_css}; selection-color: {fg_css}; }}"
                )

        # Ensure editable QComboBox inner QLineEdit stays transparent (no double dark box)
        for combo in widget.findChildren(QComboBox):
            le = combo.lineEdit()
            if le is not None:
                le.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
                le.setStyleSheet("QLineEdit { background: transparent; border: none; padding: 0px; }")

        # Fix Anki's Switch knob rendering black in dark mode
        for child in widget.findChildren(QWidget):
            if type(child).__name__ == "Switch" and not getattr(child, "_silica_knob_patched", False):
                sw_ref = weakref.ref(child)

                def _apple_knob(painter: Any, ref: weakref.ref[Any] = sw_ref) -> None:
                    sw = ref()
                    if sw is None:
                        return
                    painter.setPen(Qt.PenStyle.NoPen)
                    painter.setBrush(QBrush(QColor("#FFFFFF")))
                    painter.drawEllipse(sw._current_knob_rectangle())

                child._paint_knob = _apple_knob
                child._silica_knob_patched = True
                child.update()

    def _install_secondary_sync_filter(self, win_id: int, widget: Any, card_ref: weakref.ref[Any] | None) -> None:
        if win_id in self._secondary_sync_filters or card_ref is None:
            return
        from aqt.qt import QEvent, QObject

        controller = self

        class _SecondaryGeoFilter(QObject):
            def eventFilter(self, obj: Any, event: Any) -> bool:
                if event.type() in (
                    QEvent.Type.Resize,
                    QEvent.Type.Move,
                    QEvent.Type.Show,
                    QEvent.Type.LayoutRequest,
                ):
                    controller._sync_secondary_card_geometry(win_id)
                return False

        filt = _SecondaryGeoFilter(widget)
        self._secondary_sync_filters[win_id] = filt
        widget.installEventFilter(filt)
        card = card_ref()
        if card is not None:
            card.installEventFilter(filt)

    def _sync_secondary_card_geometry(self, win_id: int) -> None:
        handle = self._secondary_handles.get(win_id)
        wref = self._secondary_widgets.get(win_id)
        cref = self._secondary_card_widgets.get(win_id)
        if not handle or not handle.glass_card_view or not wref or not cref:
            return
        win = wref()
        card = cref()
        if win is None or card is None:
            return
        from aqt.qt import QPoint

        try:
            if not win.isVisible() or win.windowHandle() is None or not card.isVisible():
                return
            if card.window() is not win:
                return
            top_left = card.mapTo(win, QPoint(0, 0))
            width = float(card.width())
            height = float(card.height())
        except RuntimeError:
            return
        sync_glass_card_frame(
            handle,
            float(top_left.x()),
            float(top_left.y()),
            width,
            height,
        )

    @staticmethod
    def _repolish(widget: Any) -> None:
        if hasattr(widget, "style"):
            try:
                widget.style().unpolish(widget)
                widget.style().polish(widget)
            except Exception:
                pass

    def _pop_secondary_state(self, win_id: int, *, remove_native: bool) -> None:
        wref = self._secondary_widgets.pop(win_id, None)
        cref = self._secondary_card_widgets.pop(win_id, None)
        filt = self._secondary_sync_filters.pop(win_id, None)
        handle = self._secondary_handles.pop(win_id, None)

        if filt is not None:
            win = wref() if wref is not None else None
            card = cref() if cref is not None else None
            for target in (win, card):
                if target is not None:
                    try:
                        target.removeEventFilter(filt)
                    except RuntimeError:
                        pass

        if handle is not None:
            if remove_native:
                handle.remove()
            else:
                handle.invalidate()

    def detach_secondary_window(self, widget: Any) -> None:
        """Detach native glass when a secondary window hides, while NSWindow is still alive."""
        if widget is None:
            return
        matched = [wid for wid, wref in list(self._secondary_widgets.items()) if wref() is widget]
        for wid in matched:
            try:
                wh = widget.windowHandle() if callable(getattr(widget, "windowHandle", None)) else None
            except RuntimeError:
                wh = None
            self._pop_secondary_state(wid, remove_native=(wh is not None))

    def _cleanup_secondary(self, win_id: int, expected_handle: Any = None) -> None:
        # Called on QObject.destroyed: Qt/AppKit have already torn down NSWindow,
        # so clear Python references cleanly with zero Objective-C calls.
        current = self._secondary_handles.get(win_id)
        if expected_handle is not None and current is not expected_handle:
            return
        self._pop_secondary_state(win_id, remove_native=False)

    def update_secondary_windows(self, cfg: GlassConfig, *, dark_mode: bool) -> None:
        if not cfg.enabled or not cfg.style_dialogs:
            self.cleanup_secondary_windows(dark_mode=dark_mode)
            return
        for wid, handle in list(self._secondary_handles.items()):
            wref = self._secondary_widgets.get(wid)
            widget = wref() if wref is not None else None
            if wref is not None and widget is None:
                self._pop_secondary_state(wid, remove_native=False)
                continue
            if widget is not None:
                try:
                    wh = widget.windowHandle() if callable(getattr(widget, "windowHandle", None)) else None
                except RuntimeError:
                    wh = None
                if wh is None:
                    self._pop_secondary_state(wid, remove_native=False)
                    continue
                self._style_secondary_item_views(widget, cfg=cfg, dark_mode=dark_mode)
            update_window_glass(
                handle,
                material=cfg.window_material,
                glass_style=cfg.glass_style,
                corner_radius=float(cfg.card_corner_radius),
                dark_mode=dark_mode,
                card_tint_opacity=cfg.card_opacity(dark_mode),
                blur_level=cfg.blur_level,
                stay_active=cfg.stay_active,
            )
            self._sync_secondary_card_geometry(wid)

    def cleanup_secondary_windows(self, *, dark_mode: bool = False) -> None:
        for wid in list(self._secondary_handles.keys()):
            wref = self._secondary_widgets.get(wid)
            widget = wref() if wref is not None else None
            alive = False
            if widget is not None:
                try:
                    wh = widget.windowHandle() if callable(getattr(widget, "windowHandle", None)) else None
                    alive = wh is not None
                    if alive:
                        widget.setProperty("silicaGlassGlass", False)
                        self._repolish(widget)
                except RuntimeError:
                    alive = False
            self._pop_secondary_state(wid, remove_native=alive)

    def sync_main_card_geometry(self, mw: Any) -> None:
        """Keep the native NSGlassEffectView aligned with mw.web."""
        if not self._main_handle or not self._main_handle.glass_card_view:
            return
        web = getattr(mw, "web", None)
        if web is None:
            return
        from aqt.qt import QPoint

        try:
            if callable(getattr(mw, "isVisible", None)) and not mw.isVisible():
                return
            if callable(getattr(mw, "windowHandle", None)) and mw.windowHandle() is None:
                return
            if not web.isVisible() or web.window() is not mw:
                return
            top_left = web.mapTo(mw, QPoint(0, 0))
            width = float(web.width())
            height = float(web.height())
        except RuntimeError:
            return
        sync_glass_card_frame(
            self._main_handle,
            float(top_left.x()),
            float(top_left.y()),
            width,
            height,
        )

    def uses_native_card_surface(self, cfg: GlassConfig) -> bool:
        return bool(
            IS_MACOS
            and cfg.enabled
            and cfg.glass_style != "frosted"
            and has_native_liquid_glass()
        )

    def _ensure_event_filter(self, mw: Any, QObject: Any, QEvent: Any) -> None:
        if self._event_filter is not None:
            return

        controller = self

        class _GeometrySyncFilter(QObject):
            def eventFilter(self, obj: Any, event: Any) -> bool:
                etype = event.type()
                if etype in (
                    QEvent.Type.Resize,
                    QEvent.Type.Move,
                    QEvent.Type.Show,
                    QEvent.Type.LayoutRequest,
                ):
                    controller.sync_main_card_geometry(mw)
                return False

        self._event_filter = _GeometrySyncFilter(mw)
        mw.installEventFilter(self._event_filter)
        if getattr(mw, "web", None) is not None:
            mw.web.installEventFilter(self._event_filter)
