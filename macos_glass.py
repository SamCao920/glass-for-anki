"""Native macOS AppKit bridge for behind-window vibrancy and Liquid Glass cards.

Uses ctypes and the Objective-C runtime so the add-on works inside Anki's
bundled Python without external dependencies. Falls back gracefully when
NSGlassEffectView (macOS 26+) is unavailable or when running on non-macOS
platforms.
"""

from __future__ import annotations

import ctypes
import ctypes.util
import platform
import sys
from dataclasses import dataclass
from typing import Any

IS_MACOS = sys.platform == "darwin"

# NSVisualEffectView.Material values (AppKit)
MACOS_MATERIALS: dict[str, int] = {
    "titlebar": 3,
    "selection": 4,
    "menu": 5,
    "popover": 6,
    "sidebar": 7,
    "header_view": 10,
    "sheet": 11,
    "window_background": 12,
    "hud": 13,
    "full_screen_ui": 15,
    "tooltip": 17,
    "content_background": 18,
    "under_window": 21,
    "under_page": 22,
}

# NSVisualEffectView.BlendingMode
_BLENDING_BEHIND_WINDOW = 0

# NSVisualEffectView.State
_STATE_FOLLOWS_WINDOW = 0
_STATE_ACTIVE = 1

# NSWindowOrderingMode
_NS_WINDOW_ABOVE = 1
_NS_WINDOW_BELOW = -1

# NSWindowStyleMaskFullSizeContentView
_STYLE_MASK_FULL_SIZE_CONTENT_VIEW = 1 << 15

# NSWindowTitleVisibility
_TITLE_VISIBLE = 0
_TITLE_HIDDEN = 1

# NSViewAutoresizingMask
_AUTORESIZE_WIDTH_HEIGHT = (1 << 1) | (1 << 4)  # NSViewWidthSizable | NSViewHeightSizable

# NSGlassEffectViewStyle (macOS 26+)
GLASS_STYLES: dict[str, int] = {
    "regular": 0,
    "clear": 1,
}


class _NSPoint(ctypes.Structure):
    _fields_ = [("x", ctypes.c_double), ("y", ctypes.c_double)]


class _NSSize(ctypes.Structure):
    _fields_ = [("width", ctypes.c_double), ("height", ctypes.c_double)]


class _NSRect(ctypes.Structure):
    _fields_ = [("origin", _NSPoint), ("size", _NSSize)]


class _ObjCBridge:
    """Thin, typed wrapper over libobjc and AppKit."""

    def __init__(self) -> None:
        self._objc = ctypes.CDLL("/usr/lib/libobjc.A.dylib")
        # Load AppKit and Foundation so their classes are registered.
        self._appkit = ctypes.CDLL("/System/Library/Frameworks/AppKit.framework/AppKit")
        self._foundation = ctypes.CDLL("/System/Library/Frameworks/Foundation.framework/Foundation")

        self._objc.objc_getClass.restype = ctypes.c_void_p
        self._objc.objc_getClass.argtypes = [ctypes.c_char_p]

        self._objc.sel_registerName.restype = ctypes.c_void_p
        self._objc.sel_registerName.argtypes = [ctypes.c_char_p]

        self._objc.objc_allocateClassPair.restype = ctypes.c_void_p
        self._objc.objc_allocateClassPair.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_size_t]

        self._objc.objc_registerClassPair.restype = None
        self._objc.objc_registerClassPair.argtypes = [ctypes.c_void_p]

        self._objc.class_addMethod.restype = ctypes.c_bool
        self._objc.class_addMethod.argtypes = [
            ctypes.c_void_p,
            ctypes.c_void_p,
            ctypes.c_void_p,
            ctypes.c_char_p,
        ]

        msg = self._objc.objc_msgSend
        self._msg_id = ctypes.CFUNCTYPE(ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p)(
            ("objc_msgSend", self._objc)
        )
        self._msg_id_rect = ctypes.CFUNCTYPE(ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, _NSRect)(
            ("objc_msgSend", self._objc)
        )
        self._msg_id_rgba = ctypes.CFUNCTYPE(
            ctypes.c_void_p,
            ctypes.c_void_p,
            ctypes.c_void_p,
            ctypes.c_double,
            ctypes.c_double,
            ctypes.c_double,
            ctypes.c_double,
        )(("objc_msgSend", self._objc))
        self._msg_bool = ctypes.CFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)(
            ("objc_msgSend", self._objc)
        )
        self._msg_long = ctypes.CFUNCTYPE(ctypes.c_long, ctypes.c_void_p, ctypes.c_void_p)(
            ("objc_msgSend", self._objc)
        )
        self._msg_ulong = ctypes.CFUNCTYPE(ctypes.c_ulong, ctypes.c_void_p, ctypes.c_void_p)(
            ("objc_msgSend", self._objc)
        )
        self._msg_void = ctypes.CFUNCTYPE(None, ctypes.c_void_p, ctypes.c_void_p)(
            ("objc_msgSend", self._objc)
        )
        self._msg_void_bool = ctypes.CFUNCTYPE(None, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_bool)(
            ("objc_msgSend", self._objc)
        )
        self._msg_void_ulong = ctypes.CFUNCTYPE(None, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_ulong)(
            ("objc_msgSend", self._objc)
        )
        self._msg_void_long = ctypes.CFUNCTYPE(None, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_long)(
            ("objc_msgSend", self._objc)
        )
        self._msg_void_double = ctypes.CFUNCTYPE(None, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_double)(
            ("objc_msgSend", self._objc)
        )
        self._msg_void_id = ctypes.CFUNCTYPE(None, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p)(
            ("objc_msgSend", self._objc)
        )
        self._msg_void_rect = ctypes.CFUNCTYPE(None, ctypes.c_void_p, ctypes.c_void_p, _NSRect)(
            ("objc_msgSend", self._objc)
        )
        self._msg_add_subview = ctypes.CFUNCTYPE(
            None, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_long, ctypes.c_void_p
        )(("objc_msgSend", self._objc))

        # On x86_64, struct returns >16 bytes use objc_msgSend_stret.
        if platform.machine() == "arm64":
            self._msg_rect = ctypes.CFUNCTYPE(_NSRect, ctypes.c_void_p, ctypes.c_void_p)(
                ("objc_msgSend", self._objc)
            )
            self._use_stret = False
        else:
            self._msg_rect = ctypes.CFUNCTYPE(None, ctypes.POINTER(_NSRect), ctypes.c_void_p, ctypes.c_void_p)(
                ("objc_msgSend_stret", self._objc)
            )
            self._use_stret = True

        self._selectors: dict[bytes, int] = {}
        self._hit_test_imp = None
        self._passthrough_classes: dict[bytes, int] = {}
        self._cgs_conn_fn = None
        self._cgs_blur_fn = None
        try:
            cg = ctypes.CDLL("/System/Library/Frameworks/CoreGraphics.framework/CoreGraphics")
            if hasattr(cg, "CGSMainConnectionID") and hasattr(cg, "CGSSetWindowBackgroundBlurRadius"):
                cg.CGSMainConnectionID.restype = ctypes.c_uint32
                cg.CGSMainConnectionID.argtypes = []
                cg.CGSSetWindowBackgroundBlurRadius.restype = ctypes.c_int32
                cg.CGSSetWindowBackgroundBlurRadius.argtypes = [ctypes.c_uint32, ctypes.c_long, ctypes.c_int32]
                self._cgs_conn_fn = cg.CGSMainConnectionID
                self._cgs_blur_fn = cg.CGSSetWindowBackgroundBlurRadius
        except Exception:
            pass
        del msg

    def cls(self, name: bytes) -> int:
        return int(self._objc.objc_getClass(name) or 0)

    def sel(self, name: bytes) -> int:
        cached = self._selectors.get(name)
        if cached is None:
            cached = int(self._objc.sel_registerName(name))
            self._selectors[name] = cached
        return cached

    def get_rect(self, obj: int, selector: bytes) -> _NSRect:
        if self._use_stret:
            out = _NSRect()
            self._msg_rect(ctypes.byref(out), obj, self.sel(selector))
            return out
        return self._msg_rect(obj, self.sel(selector))

    def passthrough_class(self, base_name: bytes, sub_name: bytes) -> int:
        """Return an NSView subclass whose hitTest: always returns nil.

        Keeping backdrop NSVisualEffectView / NSGlassEffectView transparent to
        hit-testing ensures Qt widgets and window-background dragging continue
        to receive all pointer events normally.
        """
        if sub_name in self._passthrough_classes:
            return self._passthrough_classes[sub_name]

        existing = self.cls(sub_name)
        if existing:
            self._passthrough_classes[sub_name] = existing
            return existing

        base = self.cls(base_name)
        if not base:
            return 0

        if self._hit_test_imp is None:
            hit_cb_type = ctypes.CFUNCTYPE(ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, _NSPoint)

            def _hit_test(_self: int, _cmd: int, _point: _NSPoint) -> None:
                return None

            self._hit_test_imp = hit_cb_type(_hit_test)

        pair = self._objc.objc_allocateClassPair(base, sub_name, 0)
        if not pair:
            return base

        imp_ptr = ctypes.cast(self._hit_test_imp, ctypes.c_void_p)
        self._objc.class_addMethod(pair, self.sel(b"hitTest:"), imp_ptr, b"@:{CGPoint=dd}")
        self._objc.objc_registerClassPair(pair)
        self._passthrough_classes[sub_name] = int(pair)
        return int(pair)


_BRIDGE: _ObjCBridge | None = None


def _bridge() -> _ObjCBridge | None:
    global _BRIDGE
    if not IS_MACOS:
        return None
    if _BRIDGE is None:
        try:
            _BRIDGE = _ObjCBridge()
        except Exception:
            return None
    return _BRIDGE


def has_native_liquid_glass() -> bool:
    """Return True if AppKit exposes NSGlassEffectView (macOS 26+)."""
    b = _bridge()
    return bool(b and b.cls(b"NSGlassEffectView"))


@dataclass
class GlassWindowHandle:
    """Tracks native AppKit glass/vibrancy views attached to a Qt window."""

    ns_window: int
    content_view: int
    host_view: int
    visual_effect_view: int = 0
    glass_card_view: int = 0
    original_style_mask: int = 0
    unified_titlebar: bool = False
    card_enabled: bool = True

    def remove(self) -> None:
        b = _bridge()
        if not b:
            return
        if self.glass_card_view:
            b._msg_void(self.glass_card_view, b.sel(b"removeFromSuperview"))
            self.glass_card_view = 0
        if self.visual_effect_view:
            b._msg_void(self.visual_effect_view, b.sel(b"removeFromSuperview"))
            self.visual_effect_view = 0
        if self.ns_window:
            _apply_blur_level(b, self.ns_window, 0, 0.0)
            b._msg_void_bool(self.ns_window, b.sel(b"setOpaque:"), True)
            win_bg = int(b._msg_id(b.cls(b"NSColor"), b.sel(b"windowBackgroundColor")) or 0)
            if win_bg:
                b._msg_void_id(self.ns_window, b.sel(b"setBackgroundColor:"), win_bg)
            b._msg_void_bool(self.ns_window, b.sel(b"setTitlebarAppearsTransparent:"), False)
            b._msg_void_long(self.ns_window, b.sel(b"setTitleVisibility:"), _TITLE_VISIBLE)
            if self.unified_titlebar and self.original_style_mask:
                b._msg_void_ulong(self.ns_window, b.sel(b"setStyleMask:"), self.original_style_mask)
            b._msg_void_bool(self.ns_window, b.sel(b"setMovableByWindowBackground:"), False)
            self.ns_window = 0
            self.content_view = 0
            self.host_view = 0

    def invalidate(self) -> None:
        """Forget native pointers without calling ObjC (used after NSWindow teardown)."""
        self.glass_card_view = 0
        self.visual_effect_view = 0
        self.ns_window = 0
        self.content_view = 0
        self.host_view = 0


def _ns_color_from_rgba(b: _ObjCBridge, r: float, g: float, b_col: float, a: float) -> int:
    ns_color_cls = b.cls(b"NSColor")
    return int(
        b._msg_id_rgba(
            ns_color_cls,
            b.sel(b"colorWithSRGBRed:green:blue:alpha:"),
            r,
            g,
            b_col,
            a,
        )
        or 0
    )


def _sync_appearance(b: _ObjCBridge, ns_window: int, dark_mode: bool) -> None:
    ns_appearance_cls = b.cls(b"NSAppearance")
    ns_string_cls = b.cls(b"NSString")
    if not ns_appearance_cls or not ns_string_cls:
        return
    name_bytes = b"NSAppearanceNameDarkAqua" if dark_mode else b"NSAppearanceNameAqua"
    msg_str = ctypes.CFUNCTYPE(ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_char_p)(
        ("objc_msgSend", b._objc)
    )
    ns_str = msg_str(ns_string_cls, b.sel(b"stringWithUTF8String:"), name_bytes)
    msg_app = ctypes.CFUNCTYPE(ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p)(
        ("objc_msgSend", b._objc)
    )
    appearance = msg_app(ns_appearance_cls, b.sel(b"appearanceNamed:"), ns_str)
    if appearance:
        b._msg_void_id(ns_window, b.sel(b"setAppearance:"), appearance)


def _apply_blur_level(b: _ObjCBridge, ns_window: int, ve: int, blur_level: float) -> None:
    level = max(0.0, min(1.0, float(blur_level)))
    if ve:
        b._msg_void_double(ve, b.sel(b"setAlphaValue:"), level)
    if b._cgs_conn_fn and b._cgs_blur_fn and ns_window:
        try:
            win_num = int(b._msg_long(ns_window, b.sel(b"windowNumber")))
            if win_num > 0:
                conn = b._cgs_conn_fn()
                b._cgs_blur_fn(conn, win_num, int(round(level * 60.0)))
        except Exception:
            pass


def attach_window_glass(
    win_id: int,
    *,
    material: str = "menu",
    glass_style: str = "regular",
    use_glass_card: bool = True,
    auto_resize_card: bool = False,
    corner_radius: float = 16.0,
    dark_mode: bool = False,
    card_tint_opacity: float = 0.0,
    blur_level: float = 0.65,
    unified_titlebar: bool = True,
    stay_active: bool = True,
) -> GlassWindowHandle | None:
    """Attach behind-window vibrancy and an optional Liquid Glass card to a Qt window."""
    b = _bridge()
    if not b or not win_id:
        return None

    ns_win = int(b._msg_id(int(win_id), b.sel(b"window")) or 0)
    if not ns_win:
        return None

    content_view = int(b._msg_id(ns_win, b.sel(b"contentView")) or 0)
    if not content_view:
        return None

    orig_mask = int(b._msg_ulong(ns_win, b.sel(b"styleMask")))

    # Configure NSWindow transparency & titlebar
    b._msg_void_bool(ns_win, b.sel(b"setOpaque:"), False)
    clear_color = int(b._msg_id(b.cls(b"NSColor"), b.sel(b"clearColor")) or 0)
    if clear_color:
        b._msg_void_id(ns_win, b.sel(b"setBackgroundColor:"), clear_color)

    b._msg_void_bool(ns_win, b.sel(b"setTitlebarAppearsTransparent:"), True)
    if unified_titlebar:
        b._msg_void_long(ns_win, b.sel(b"setTitleVisibility:"), _TITLE_HIDDEN)
        b._msg_void_ulong(ns_win, b.sel(b"setStyleMask:"), orig_mask | _STYLE_MASK_FULL_SIZE_CONTENT_VIEW)
        b._msg_void_bool(ns_win, b.sel(b"setMovableByWindowBackground:"), True)

    _sync_appearance(b, ns_win, dark_mode)

    # Place backdrop views in contentView's superview (NSThemeFrame) *below* QNSView
    # because Qt6 composites QWidgets and QWebEngineViews onto QNSView's backing layer;
    # subviews added inside QNSView itself would paint on top of all Qt content.
    superview = int(b._msg_id(content_view, b.sel(b"superview")) or 0)
    host_view = superview if superview else content_view
    bounds = b.get_rect(host_view, b"bounds")

    # Window-wide behind-window NSVisualEffectView
    ve_cls = b.passthrough_class(b"NSVisualEffectView", b"SilicaAnkiVisualEffectView")
    ve = int(b._msg_id_rect(b._msg_id(ve_cls, b.sel(b"alloc")), b.sel(b"initWithFrame:"), bounds) or 0)
    if ve:
        mat_val = MACOS_MATERIALS.get(material, MACOS_MATERIALS["sidebar"])
        b._msg_void_ulong(ve, b.sel(b"setMaterial:"), mat_val)
        b._msg_void_ulong(ve, b.sel(b"setBlendingMode:"), _BLENDING_BEHIND_WINDOW)
        b._msg_void_ulong(ve, b.sel(b"setState:"), _STATE_ACTIVE if stay_active else _STATE_FOLLOWS_WINDOW)
        b._msg_void_ulong(ve, b.sel(b"setAutoresizingMask:"), _AUTORESIZE_WIDTH_HEIGHT)
        rel_view = content_view if superview else 0
        b._msg_add_subview(host_view, b.sel(b"addSubview:positioned:relativeTo:"), ve, _NS_WINDOW_BELOW, rel_view)
        # Hand sole ownership to host_view so AppKit frees ve cleanly if NSWindow closes.
        b._msg_void(ve, b.sel(b"release"))

    _apply_blur_level(b, ns_win, ve, blur_level)

    # Liquid Glass view above the window backdrop, still below QNSView
    ge = 0
    if use_glass_card and glass_style != "frosted" and has_native_liquid_glass():
        ge_cls = b.passthrough_class(b"NSGlassEffectView", b"SilicaAnkiGlassEffectView")
        if ge_cls:
            ge = int(b._msg_id_rect(b._msg_id(ge_cls, b.sel(b"alloc")), b.sel(b"initWithFrame:"), bounds) or 0)
            if ge:
                b._msg_void_ulong(ge, b.sel(b"setStyle:"), GLASS_STYLES.get(glass_style, 0))
                b._msg_void_double(ge, b.sel(b"setCornerRadius:"), float(corner_radius))
                b._msg_void_bool(ge, b.sel(b"setClipsToBounds:"), True)
                if auto_resize_card:
                    b._msg_void_ulong(ge, b.sel(b"setAutoresizingMask:"), _AUTORESIZE_WIDTH_HEIGHT)
                tint = _create_card_tint(b, dark_mode=dark_mode, opacity=card_tint_opacity)
                if tint:
                    b._msg_void_id(ge, b.sel(b"setTintColor:"), tint)
                ref_view = ve if ve else (content_view if superview else 0)
                pos = _NS_WINDOW_ABOVE if ve else _NS_WINDOW_BELOW
                b._msg_add_subview(host_view, b.sel(b"addSubview:positioned:relativeTo:"), ge, pos, ref_view)
                # Hand sole ownership to host_view so AppKit frees ge cleanly if NSWindow closes.
                b._msg_void(ge, b.sel(b"release"))

    return GlassWindowHandle(
        ns_window=ns_win,
        content_view=content_view,
        host_view=host_view,
        visual_effect_view=ve,
        glass_card_view=ge,
        original_style_mask=orig_mask,
        unified_titlebar=unified_titlebar,
        card_enabled=(glass_style != "frosted"),
    )


def _create_card_tint(b: _ObjCBridge, *, dark_mode: bool, opacity: float) -> int:
    alpha = max(0.0, min(1.0, opacity))
    if alpha <= 0.005:
        return 0
    if dark_mode:
        return _ns_color_from_rgba(b, 0.12, 0.13, 0.15, alpha)
    return _ns_color_from_rgba(b, 0.98, 0.985, 1.0, alpha)


def update_window_glass(
    handle: GlassWindowHandle | None,
    *,
    material: str,
    glass_style: str,
    corner_radius: float,
    dark_mode: bool,
    card_tint_opacity: float,
    blur_level: float = 0.65,
    unified_titlebar: bool | None = None,
    stay_active: bool = True,
) -> None:
    """Update properties of an existing GlassWindowHandle without recreating views."""
    b = _bridge()
    if not b or not handle:
        return

    _sync_appearance(b, handle.ns_window, dark_mode)

    if unified_titlebar is not None and unified_titlebar != handle.unified_titlebar:
        handle.unified_titlebar = unified_titlebar
        if unified_titlebar:
            b._msg_void_long(handle.ns_window, b.sel(b"setTitleVisibility:"), _TITLE_HIDDEN)
            b._msg_void_ulong(
                handle.ns_window,
                b.sel(b"setStyleMask:"),
                handle.original_style_mask | _STYLE_MASK_FULL_SIZE_CONTENT_VIEW,
            )
            b._msg_void_bool(handle.ns_window, b.sel(b"setMovableByWindowBackground:"), True)
        else:
            b._msg_void_long(handle.ns_window, b.sel(b"setTitleVisibility:"), _TITLE_VISIBLE)
            if handle.original_style_mask:
                b._msg_void_ulong(handle.ns_window, b.sel(b"setStyleMask:"), handle.original_style_mask)
            b._msg_void_bool(handle.ns_window, b.sel(b"setMovableByWindowBackground:"), False)

    if handle.visual_effect_view:
        mat_val = MACOS_MATERIALS.get(material, MACOS_MATERIALS["menu"])
        b._msg_void_ulong(handle.visual_effect_view, b.sel(b"setMaterial:"), mat_val)
        b._msg_void_ulong(
            handle.visual_effect_view,
            b.sel(b"setState:"),
            _STATE_ACTIVE if stay_active else _STATE_FOLLOWS_WINDOW,
        )

    _apply_blur_level(b, handle.ns_window, handle.visual_effect_view, blur_level)

    if handle.glass_card_view:
        handle.card_enabled = glass_style != "frosted"
        if not handle.card_enabled:
            b._msg_void_bool(handle.glass_card_view, b.sel(b"setHidden:"), True)
        else:
            b._msg_void_bool(handle.glass_card_view, b.sel(b"setHidden:"), False)
            b._msg_void_ulong(handle.glass_card_view, b.sel(b"setStyle:"), GLASS_STYLES.get(glass_style, 0))
            b._msg_void_double(handle.glass_card_view, b.sel(b"setCornerRadius:"), float(corner_radius))
            tint = _create_card_tint(b, dark_mode=dark_mode, opacity=card_tint_opacity)
            b._msg_void_id(handle.glass_card_view, b.sel(b"setTintColor:"), tint)


def sync_glass_card_frame(
    handle: GlassWindowHandle | None,
    x: float,
    y: float,
    width: float,
    height: float,
) -> None:
    """Position the NSGlassEffectView card to match a Qt widget rectangle (top-left origin)."""
    b = _bridge()
    if not b or not handle or not handle.glass_card_view or not handle.card_enabled:
        return

    if width <= 0 or height <= 0:
        b._msg_void_bool(handle.glass_card_view, b.sel(b"setHidden:"), True)
        return

    if handle.host_view != handle.content_view:
        cv_frame = b.get_rect(handle.content_view, b"frame")
        is_host_flipped = bool(b._msg_bool(handle.host_view, b.sel(b"isFlipped")))
        ns_x = cv_frame.origin.x + float(x)
        if is_host_flipped:
            ns_y = cv_frame.origin.y + float(y)
        else:
            ns_y = cv_frame.origin.y + cv_frame.size.height - (float(y) + float(height))
    else:
        content_bounds = b.get_rect(handle.content_view, b"bounds")
        is_flipped = bool(b._msg_bool(handle.content_view, b.sel(b"isFlipped")))
        ns_x = float(x)
        ns_y = float(y) if is_flipped else content_bounds.size.height - (float(y) + float(height))

    rect = _NSRect(_NSPoint(ns_x, ns_y), _NSSize(float(width), float(height)))
    b._msg_void_rect(handle.glass_card_view, b.sel(b"setFrame:"), rect)
    b._msg_void_bool(handle.glass_card_view, b.sel(b"setHidden:"), False)


def is_macos_dark_mode() -> bool:
    """Query NSApplication effectiveAppearance when available."""
    b = _bridge()
    if not b:
        return False
    ns_app_cls = b.cls(b"NSApplication")
    if not ns_app_cls:
        return False
    app = int(b._msg_id(ns_app_cls, b.sel(b"sharedApplication")) or 0)
    if not app:
        return False
    appearance = int(b._msg_id(app, b.sel(b"effectiveAppearance")) or 0)
    if not appearance:
        return False
    name_obj = int(b._msg_id(appearance, b.sel(b"name")) or 0)
    if not name_obj:
        return False
    utf8 = ctypes.CFUNCTYPE(ctypes.c_char_p, ctypes.c_void_p, ctypes.c_void_p)(("objc_msgSend", b._objc))
    name = utf8(name_obj, b.sel(b"UTF8String"))
    return bool(name and b"Dark" in name)
