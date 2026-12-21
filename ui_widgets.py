"""Reusable Pygame UI widgets, font helpers, vector icons, and RTL Urdu rendering."""
import math
import re
import shutil
import subprocess
import pygame

import theme

try:
    from PIL import Image, ImageDraw, ImageFont, features as _pil_features
    _PIL_RTL_OK = bool(_pil_features.check("raqm"))
except Exception:
    Image = ImageDraw = ImageFont = None
    _PIL_RTL_OK = False

_FONT_CACHE = {}
_PIL_FONT_CACHE = {}
_URDU_SURFACE_CACHE = {}
_URDU_FONT_PATHS = {}


def _fc_match(pattern):
    if not shutil.which("fc-match"):
        return None
    try:
        out = subprocess.check_output(["fc-match", "-f", "%{file}", pattern], stderr=subprocess.DEVNULL, timeout=2)
        path = out.decode("utf-8", errors="ignore").strip()
        return path or None
    except Exception:
        return None


def _get_urdu_font_path(prefer_nastaliq=False):
    key = "nastaliq" if prefer_nastaliq else "arabic"
    if key in _URDU_FONT_PATHS:
        return _URDU_FONT_PATHS[key]
    patterns = (
        ["Noto Nastaliq Urdu:style=Regular", "Noto Sans Arabic:style=Regular", "DejaVu Sans:style=Regular"]
        if prefer_nastaliq
        else ["Noto Sans Arabic:style=Regular", "Noto Naskh Arabic:style=Regular", "DejaVu Sans:style=Regular"]
    )
    path = None
    for pat in patterns:
        p = _fc_match(pat)
        if p:
            path = p
            break
    _URDU_FONT_PATHS[key] = path
    return path


def get_font(size, bold=False):
    key = ("sans", size, bold)
    f = _FONT_CACHE.get(key)
    if f is None:
        names = ["Noto Sans", "DejaVu Sans", "Liberation Sans", "Adwaita Sans"]
        f = pygame.font.SysFont(",".join(names), size, bold=bold)
        _FONT_CACHE[key] = f
    return f


def get_mono(size, bold=False):
    key = ("mono", size, bold)
    f = _FONT_CACHE.get(key)
    if f is None:
        names = ["JetBrains Mono", "DejaVu Sans Mono", "Noto Sans Mono", "Liberation Mono"]
        f = pygame.font.SysFont(",".join(names), size, bold=bold)
        _FONT_CACHE[key] = f
    return f


def has_arabic_chars(text):
    return any("\u0600" <= ch <= "\u06ff" or "\u0750" <= ch <= "\u077f" or "\ufb50" <= ch <= "\ufeff" for ch in text)


def render_urdu_surface(text, size, color=theme.TEXT, nastaliq=False):
    """Render properly shaped right-to-left Urdu script to a cached pygame.Surface."""
    if not text:
        return pygame.Surface((1, 1), pygame.SRCALPHA)
    col = (int(color[0]), int(color[1]), int(color[2]))
    key = (text, size, col, nastaliq)
    surf = _URDU_SURFACE_CACHE.get(key)
    if surf is not None:
        return surf

    if len(_URDU_SURFACE_CACHE) > 360:
        _URDU_SURFACE_CACHE.clear()

    if _PIL_RTL_OK:
        path = _get_urdu_font_path(prefer_nastaliq=nastaliq)
        if path:
            try:
                fkey = (path, size)
                pfont = _PIL_FONT_CACHE.get(fkey)
                if pfont is None:
                    pfont = ImageFont.truetype(path, size)
                    _PIL_FONT_CACHE[fkey] = pfont
                pad_x = max(8, size // 3)
                pad_y = max(8, size // 2 if nastaliq else size // 3)
                probe = Image.new("RGBA", (8, 8), (0, 0, 0, 0))
                pdraw = ImageDraw.Draw(probe)
                bbox = pdraw.textbbox((0, 0), text, font=pfont, direction="rtl", language="ur")
                w = max(8, int(bbox[2] - bbox[0]) + pad_x * 2)
                h = max(8, int(bbox[3] - bbox[1]) + pad_y * 2)
                img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
                draw = ImageDraw.Draw(img)
                draw.text(
                    (pad_x - bbox[0], pad_y - bbox[1]),
                    text,
                    font=pfont,
                    fill=(col[0], col[1], col[2], 255),
                    direction="rtl",
                    language="ur",
                )
                # Trim extra empty transparent vertical padding softly
                alpha_box = img.getbbox()
                if alpha_box:
                    x0 = max(0, alpha_box[0] - 2)
                    y0 = max(0, alpha_box[1] - 2)
                    x1 = min(w, alpha_box[2] + 2)
                    y1 = min(h, alpha_box[3] + 2)
                    img = img.crop((x0, y0, x1, y1))
                surf = pygame.image.frombuffer(img.tobytes(), img.size, "RGBA").convert_alpha()
                _URDU_SURFACE_CACHE[key] = surf
                return surf
            except Exception:
                pass

    # Fallback if PIL raqm unavailable
    f = pygame.font.SysFont("Noto Sans Arabic,DejaVu Sans", size)
    if hasattr(f, "set_script"):
        try:
            f.set_script("Arab")
        except Exception:
            pass
    surf = f.render(text, True, col)
    _URDU_SURFACE_CACHE[key] = surf
    return surf


def render_smart_text(text, size, color=theme.TEXT, bold=False, nastaliq=False):
    if has_arabic_chars(text):
        return render_urdu_surface(text, size, color, nastaliq=nastaliq)
    return get_font(size, bold=bold).render(text, True, color)


def draw_panel(surface, rect, fill=(24, 28, 44, 224), border=theme.BORDER, radius=14, border_w=1, shadow=True, glow=None):
    rect = pygame.Rect(rect)
    if shadow:
        sh = pygame.Surface((rect.w + 16, rect.h + 16), pygame.SRCALPHA)
        pygame.draw.rect(sh, (0, 0, 0, 95), (8, 10, rect.w, rect.h), border_radius=radius)
        surface.blit(sh, (rect.x - 8, rect.y - 6))
    if glow is not None:
        gl = pygame.Surface((rect.w + 20, rect.h + 20), pygame.SRCALPHA)
        gc = (glow[0], glow[1], glow[2], glow[3] if len(glow) > 3 else 60)
        pygame.draw.rect(gl, gc, (6, 6, rect.w + 8, rect.h + 8), border_radius=radius + 4)
        pygame.draw.rect(gl, (gc[0], gc[1], gc[2], gc[3] // 2), (2, 2, rect.w + 16, rect.h + 16), border_radius=radius + 7)
        surface.blit(gl, (rect.x - 10, rect.y - 10))
    if len(fill) == 4 and fill[3] < 255:
        body = pygame.Surface((rect.w, rect.h), pygame.SRCALPHA)
        pygame.draw.rect(body, fill, (0, 0, rect.w, rect.h), border_radius=radius)
        surface.blit(body, rect.topleft)
    else:
        pygame.draw.rect(surface, fill[:3], rect, border_radius=radius)
    if border and border_w > 0:
        pygame.draw.rect(surface, border[:3], rect, width=border_w, border_radius=radius)
        if rect.h >= 40 and shadow:
            # Subtle top inner sheen for tactile glass depth
            sheen = pygame.Surface((max(1, rect.w - radius * 2), 1), pygame.SRCALPHA)
            sheen.fill((255, 255, 255, 34))
            surface.blit(sheen, (rect.x + radius, rect.y + 1))


def draw_progress_bar(surface, rect, frac, bg=(42, 48, 72), fill=theme.GREEN, radius=6):
    rect = pygame.Rect(rect)
    frac = max(0.0, min(1.0, frac))
    pygame.draw.rect(surface, bg, rect, border_radius=radius)
    if frac > 0:
        w = max(radius * 2 if frac > 0.03 else 2, int(rect.w * frac))
        w = min(rect.w, w)
        pygame.draw.rect(surface, fill, (rect.x, rect.y, w, rect.h), border_radius=radius)


def draw_icon(surface, kind, cx, cy, size=16, color=theme.TEXT):
    """Crisp vector-drawn icons so we never depend on system emoji fonts."""
    r = size // 2
    if kind in ("sound_on", "sound_off"):
        pts = [(cx - r, cy - r // 3), (cx - r // 3, cy - r // 3), (cx + r // 4, cy - r + 2),
               (cx + r // 4, cy + r - 2), (cx - r // 3, cy + r // 3), (cx - r, cy + r // 3)]
        pygame.draw.polygon(surface, color, pts)
        if kind == "sound_on":
            pygame.draw.arc(surface, color, (cx - 1, cy - r // 2, r - 1, r), -0.9, 0.9, 2)
            pygame.draw.arc(surface, color, (cx + 1, cy - r + 2, r + 2, r * 2 - 4), -0.9, 0.9, 2)
        else:
            pygame.draw.line(surface, theme.RED, (cx + 3, cy - 4), (cx + r, cy + 4), 2)
            pygame.draw.line(surface, theme.RED, (cx + r, cy - 4), (cx + 3, cy + 4), 2)
    elif kind == "check":
        pygame.draw.lines(surface, color, False, [(cx - r + 2, cy + 1), (cx - 2, cy + r - 3), (cx + r - 2, cy - r + 3)], 3)
    elif kind == "play":
        pts = [(cx - r // 2, cy - r + 2), (cx + r - 1, cy), (cx - r // 2, cy + r - 2)]
        pygame.draw.polygon(surface, color, pts)
    elif kind == "book":
        pygame.draw.rect(surface, color, (cx - r + 1, cy - r + 2, size - 2, size - 4), width=2, border_radius=3)
        pygame.draw.line(surface, color, (cx, cy - r + 3), (cx, cy + r - 3), 2)
        pygame.draw.line(surface, color, (cx - r + 4, cy - 2), (cx - 2, cy - 2), 1)
        pygame.draw.line(surface, color, (cx + 2, cy - 2), (cx + r - 4, cy - 2), 1)
    elif kind == "close":
        pygame.draw.line(surface, color, (cx - r + 3, cy - r + 3), (cx + r - 3, cy + r - 3), 2)
        pygame.draw.line(surface, color, (cx + r - 3, cy - r + 3), (cx - r + 3, cy + r - 3), 2)
    elif kind == "back":
        pygame.draw.lines(surface, color, False, [(cx + 2, cy - r + 3), (cx - r + 3, cy), (cx + 2, cy + r - 3)], 2)
        pygame.draw.line(surface, color, (cx - r + 3, cy), (cx + r - 2, cy), 2)
    elif kind == "star":
        pts = []
        for i in range(10):
            ang = -math.pi / 2 + i * math.pi / 5
            rad = r if i % 2 == 0 else r * 0.45
            pts.append((cx + math.cos(ang) * rad, cy + math.sin(ang) * rad))
        pygame.draw.polygon(surface, color, pts)
    elif kind == "bolt":
        pts = [(cx + 1, cy - r + 1), (cx - r + 3, cy + 1), (cx, cy + 1), (cx - 2, cy + r - 1), (cx + r - 3, cy - 1), (cx, cy - 1)]
        pygame.draw.polygon(surface, color, pts)
    elif kind == "left":
        pygame.draw.lines(surface, color, False, [(cx + 3, cy - r + 3), (cx - 3, cy), (cx + 3, cy + r - 3)], 2)
    elif kind == "right":
        pygame.draw.lines(surface, color, False, [(cx - 3, cy - r + 3), (cx + 3, cy), (cx - 3, cy + r - 3)], 2)
    elif kind == "help":
        f = get_font(max(12, size), bold=True)
        s = f.render("?", True, color)
        surface.blit(s, s.get_rect(center=(cx, cy)))


class Button:
    """Rounded interactive pill/button with optional icon and hover animation."""

    def __init__(self, rect, label="", icon=None, bg=(38, 44, 68), hover_bg=(56, 66, 98),
                 border=theme.BORDER, fg=theme.TEXT, active=False, active_bg=(74, 92, 148),
                 active_border=theme.GOLD, font_size=14, radius=10, bold=True, tag=None):
        self.rect = pygame.Rect(rect)
        self.label = label
        self.icon = icon
        self.bg = bg
        self.hover_bg = hover_bg
        self.border = border
        self.fg = fg
        self.active = active
        self.active_bg = active_bg
        self.active_border = active_border
        self.font_size = font_size
        self.radius = radius
        self.bold = bold
        self.tag = tag

    def hit(self, pos):
        return self.rect.collidepoint(pos)

    def draw(self, surface, mouse_pos):
        hovered = self.rect.collidepoint(mouse_pos)
        if self.active:
            bg = self.active_bg
            border = self.active_border
            fg = self.fg
        elif hovered:
            bg = self.hover_bg
            border = theme.BORDER_LIGHT
            fg = theme.TEXT
        else:
            bg = self.bg
            border = self.border
            fg = self.fg
        draw_panel(surface, self.rect, fill=(bg[0], bg[1], bg[2], 235), border=border,
                   radius=self.radius, border_w=2 if self.active else 1, shadow=False,
                   glow=(border[0], border[1], border[2], 36) if hovered or self.active else None)
        txt_surf = render_smart_text(self.label, self.font_size, fg, bold=self.bold) if self.label else None
        icon_w = self.font_size + 2 if self.icon else 0
        gap = 7 if (self.icon and txt_surf) else 0
        total_w = icon_w + gap + (txt_surf.get_width() if txt_surf else 0)
        x = self.rect.centerx - total_w // 2
        cy = self.rect.centery
        if self.icon:
            draw_icon(surface, self.icon, x + icon_w // 2, cy, size=self.font_size, color=fg)
            x += icon_w + gap
        if txt_surf:
            surface.blit(txt_surf, txt_surf.get_rect(midleft=(x, cy)))


def wrap_lines(text, font, max_width):
    """Word-wrap plain text (stripping *stars* only for width measurement)."""
    words = text.split()
    if not words:
        return []
    lines, cur = [], ""
    for w in words:
        cand = f"{cur} {w}" if cur else w
        plain = cand.replace("*", "")
        if cur and font.size(plain)[0] > max_width:
            lines.append(cur)
            cur = w
        else:
            cur = cand
    if cur:
        lines.append(cur)
    return lines


def draw_marked_text(surface, x, y, text, font, base_color=theme.TEXT, hi_color=theme.GOLD, max_width=None):
    """Draw text where *starred* words are rendered highlighted (Merkhilfe hooks)."""
    if max_width is not None:
        lines = wrap_lines(text, font, max_width)
    else:
        lines = [text]
    line_h = font.get_linesize() + 4
    cur_y = y
    for line in lines:
        cur_x = x
        for idx, part in enumerate(re.split(r"\*(.+?)\*", line)):
            if not part:
                continue
            if idx % 2 == 1:
                pad_s = font.render(part, True, hi_color)
                pill = pygame.Rect(cur_x - 3, cur_y - 1, pad_s.get_width() + 6, pad_s.get_height() + 2)
                pygame.draw.rect(surface, (62, 50, 22), pill, border_radius=5)
                pygame.draw.rect(surface, (160, 128, 42), pill, width=1, border_radius=5)
                surface.blit(pad_s, (cur_x, cur_y))
                cur_x += pad_s.get_width() + 2
            else:
                s = font.render(part, True, base_color)
                surface.blit(s, (cur_x, cur_y))
                cur_x += s.get_width()
        cur_y += line_h
    return cur_y
