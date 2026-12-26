# ==========================================
# Imports and Standard Library Dependencies
# ==========================================
import json
import math
import os
import random
import sys
import time
import tkinter as tk
from tkinter import colorchooser, filedialog, messagebox, ttk, font as tkfont


# Optional PIL support for smooth thumbnail previews and live effects engine
try:
    from PIL import Image, ImageTk, ImageChops, ImageEnhance, ImageFilter
    HAS_PIL = True
except ImportError:
    HAS_PIL = False

# Application metadata synchronized with Launcher core architecture
APP_NAME = "Bazooktailor"
VERSION = "v1.0.1"
BASE_DIR = os.path.dirname(sys.executable) if getattr(sys, "frozen", False) else os.path.dirname(os.path.abspath(__file__))


# ==========================================
# Path and Helper Utility Functions
# ==========================================
def resolve_path(relative_path):
    """Resolves relative layout paths matching launcher workspace directories mapping."""
    if not relative_path:
        return None
    clean_path = relative_path.strip().replace("/", os.sep).replace("\\", os.sep)
    return os.path.join(BASE_DIR, clean_path)


def clamp(val, min_val, max_val):
    """Restricts numerical inputs safely inside boundaries boundaries."""
    return max(min_val, min(val, max_val))


def parse_rgb(rgb_str, default=(255, 51, 51)):
    """Parses standard comma-separated RGB configuration strings safely into numeric tuples."""
    if not rgb_str or not rgb_str.strip():
        return default
    try:
        parts = [p.strip() for p in rgb_str.split(",") if p.strip()]
        if len(parts) != 3:
            return default
        return tuple(clamp(int(p), 0, 255) for p in parts)
    except Exception:
        return default


# ==========================================
# Tooltip Helper Class
# ==========================================
class ToolTip:
    """Attaches reactive floating text boxes overlay hints over any interactive Tkinter widget node."""

    def __init__(self, widget, text_or_func):
        self.widget = widget
        self.text_or_func = text_or_func
        self.tip_window = None
        self.widget.bind("<Enter>", self.show_tip)
        self.widget.bind("<Leave>", self.hide_tip)

    def show_tip(self, event=None):
        if self.tip_window:
            return

        text = self.text_or_func() if callable(self.text_or_func) else self.text_or_func
        if not text:
            return

        x, y, _, cy = self.widget.bbox("insert") or (0, 0, 0, 0)
        x = x + self.widget.winfo_rootx() + 25
        y = y + self.widget.winfo_rooty() + 20

        self.tip_window = tw = tk.Toplevel(self.widget)
        tw.wm_overrideredirect(True)
        tw.wm_geometry(f"+{x}+{y}")

        label = tk.Label(
            tw,
            text=text,
            justify="left",
            background="#FFFFE1",
            relief="solid",
            borderwidth=1,
            font=("tahoma", "8", "normal"),
            padx=5,
            pady=3,
        )
        label.pack(ipadx=1)

    def hide_tip(self, event=None):
        tw = self.tip_window
        self.tip_window = None
        if tw:
            tw.destroy()

# ==========================================
# Visual Effects Functions (Modular & Clean Alpha)
# ==========================================
def draw_outer_rectangle_pil(img_pil, color, line_size, line_distance=0, pure_shape=False):
    """
    Draws a proportional rectangle (pure_shape=False) or a forced square (pure_shape=True)
    strictly outside the opaque logo bounds at exact line_distance.
    """
    # [GUARD]: Bypass if thickness is zero or image is missing
    if line_size <= 0 or img_pil is None:
        return img_pil

    if img_pil.mode != "RGBA":
        img_pil = img_pil.convert("RGBA")

    w, h = img_pil.size
    dist = max(0, line_distance)

    # Use max(w, h) on both axes when Pure Shape forces a square
    base_w = max(w, h) if pure_shape else w
    base_h = max(w, h) if pure_shape else h

    total_offset = line_size + dist
    padded_w = base_w + (total_offset * 2)
    padded_h = base_h + (total_offset * 2)

    # Center source logo inside padded transparent canvas
    canvas_img = Image.new("RGBA", (padded_w, padded_h), (0, 0, 0, 0))
    paste_x = (padded_w - w) // 2
    paste_y = (padded_h - h) // 2
    canvas_img.paste(img_pil, (paste_x, paste_y), img_pil)

    from PIL import ImageDraw
    draw = ImageDraw.Draw(canvas_img)
    color_rgba = color + (255,) if len(color) == 3 else color
    draw.rectangle([0, 0, padded_w - 1, padded_h - 1], outline=color_rgba, width=line_size)

    return canvas_img

def draw_outer_ellipse_pil(img_pil, color, line_size, line_distance=0, pure_shape=False):
    """
    Draws a proportional ellipse (pure_shape=False) or a forced circle (pure_shape=True)
    grazing all 4 corners of the logo bounds at line_distance=0.
    """
    if line_size <= 0 or img_pil is None:
        return img_pil

    if img_pil.mode != "RGBA":
        img_pil = img_pil.convert("RGBA")

    w, h = img_pil.size
    dist = max(0, line_distance)

    if pure_shape:
        # Forced Circle: diameter equals logo diagonal so circle grazes all 4 corners
        diag = int(math.ceil(math.sqrt(w**2 + h**2)))
        ell_inner_w = diag + (dist * 2)
        ell_inner_h = diag + (dist * 2)
    else:
        # Proportional Ellipse: circumscribed radii scaled by sqrt(2)
        sqrt2 = math.sqrt(2.0)
        ell_inner_w = int(math.ceil(w * sqrt2)) + (dist * 2)
        ell_inner_h = int(math.ceil(h * sqrt2)) + (dist * 2)

    padded_w = ell_inner_w + (line_size * 2)
    padded_h = ell_inner_h + (line_size * 2)

    # 2x supersampling for smooth anti-aliased edges
    scale = 2
    hi_w, hi_h = padded_w * scale, padded_h * scale
    hi_overlay = Image.new("RGBA", (hi_w, hi_h), (0, 0, 0, 0))

    from PIL import ImageDraw
    draw = ImageDraw.Draw(hi_overlay)
    color_rgba = color + (255,) if len(color) == 3 else color
    draw.ellipse([0, 0, hi_w - 1, hi_h - 1], outline=color_rgba, width=line_size * scale)
    smooth_ellipse = hi_overlay.resize((padded_w, padded_h), Image.Resampling.LANCZOS)

    canvas_img = Image.new("RGBA", (padded_w, padded_h), (0, 0, 0, 0))
    paste_x = (padded_w - w) // 2
    paste_y = (padded_h - h) // 2
    canvas_img.paste(img_pil, (paste_x, paste_y), img_pil)

    return Image.alpha_composite(canvas_img, smooth_ellipse)

def draw_outer_silhouette_pil(img_pil, color, line_size, line_distance=0, pure_shape=False):
    """
    Draws a morphological silhouette outline hugging the exact alpha shape of the logo.
    pure_shape=False: Exterior silhouette only (ignores inner holes like 'Q').
    pure_shape=True: Full silhouette including both exterior AND interior contours.
    """
    if line_size <= 0 or img_pil is None:
        return img_pil

    if img_pil.mode != "RGBA":
        img_pil = img_pil.convert("RGBA")

    w, h = img_pil.size
    dist = max(0, line_distance)

    total_offset = line_size + dist
    padded_w = w + (total_offset * 2)
    padded_h = h + (total_offset * 2)

    canvas_img = Image.new("RGBA", (padded_w, padded_h), (0, 0, 0, 0))
    canvas_img.paste(img_pil, (total_offset, total_offset), img_pil)
    base_alpha = canvas_img.split()[3]

    if not pure_shape:
        # Exterior only: floodfill exterior background from (0, 0) to fill enclosed interior holes
        from PIL import ImageDraw
        solid_mask = base_alpha.point(lambda p: 255 if p > 128 else 0)
        flood_canvas = solid_mask.copy()
        ImageDraw.floodfill(flood_canvas, (0, 0), 128)
        filled_holes = flood_canvas.point(lambda p: 0 if p == 128 else 255)
        working_alpha = ImageChops.lighter(base_alpha, filled_holes)
    else:
        # Full silhouette: preserve interior transparent holes
        working_alpha = base_alpha

    # Helper to dilate alpha mask outward by radius_px
    def dilate_alpha(alpha_mask, radius_px):
        if radius_px <= 0:
            return alpha_mask
        res_mask = alpha_mask.copy()
        for _ in range(radius_px):
            res_mask = res_mask.filter(ImageFilter.MaxFilter(3))
        return res_mask

    inner_mask = dilate_alpha(working_alpha, dist)
    outer_mask = dilate_alpha(working_alpha, dist + line_size)
    stroke_alpha = ImageChops.subtract(outer_mask, inner_mask)

    color_rgb = color[:3] if len(color) >= 3 else (255, 255, 255)
    silhouette_layer = Image.new("RGBA", (padded_w, padded_h), color_rgb + (255,))
    silhouette_layer.putalpha(stroke_alpha)

    return Image.alpha_composite(silhouette_layer, canvas_img)

def draw_outer_diamond_pil(img_pil, color, line_size, line_distance=0, pure_shape=False):
    """
    Draws a proportional stretched diamond (pure_shape=False) or a regular 45° square-diamond
    (pure_shape=True) enclosing all 4 corners of the logo bounds.
    """
    if line_size <= 0 or img_pil is None:
        return img_pil

    if img_pil.mode != "RGBA":
        img_pil = img_pil.convert("RGBA")

    w, h = img_pil.size
    dist = max(0, line_distance)

    if pure_shape:
        # Regular 45° diamond enclosing (w, h): equal diagonals of length (w + h)
        span = (w + h) + (dist * 2)
        inner_w, inner_h = span, span
    else:
        # Proportional diamond touching all 4 corners of (w, h): diagonals (2*w, 2*h)
        inner_w = (w * 2) + (dist * 2)
        inner_h = (h * 2) + (dist * 2)

    padded_w = inner_w + (line_size * 2)
    padded_h = inner_h + (line_size * 2)

    scale = 2
    hi_w, hi_h = padded_w * scale, padded_h * scale
    hi_overlay = Image.new("RGBA", (hi_w, hi_h), (0, 0, 0, 0))

    from PIL import ImageDraw
    draw = ImageDraw.Draw(hi_overlay)
    color_rgba = color + (255,) if len(color) == 3 else color

    cx, cy = hi_w // 2, hi_h // 2
    pad_px = (line_size * scale) // 2
    pts = [
        (cx, pad_px),
        (hi_w - 1 - pad_px, cy),
        (cx, hi_h - 1 - pad_px),
        (pad_px, cy)
    ]
    draw.polygon(pts, outline=color_rgba, width=line_size * scale)
    smooth_diamond = hi_overlay.resize((padded_w, padded_h), Image.Resampling.LANCZOS)

    canvas_img = Image.new("RGBA", (padded_w, padded_h), (0, 0, 0, 0))
    paste_x = (padded_w - w) // 2
    paste_y = (padded_h - h) // 2
    canvas_img.paste(img_pil, (paste_x, paste_y), img_pil)

    return Image.alpha_composite(canvas_img, smooth_diamond)


def generate_fast_tv_static(img_pil, density=0.5, opacity=180, color=(255, 255, 255), seed=None):
    """Generates pure colored TV static snow grains over the logo without graying out base colors."""
    if img_pil.mode != "RGBA":
        img_pil = img_pil.convert("RGBA")

    width, height = img_pil.size
    alpha = img_pil.split()[3]

    rng = random.Random(seed) if seed is not None else random
    r_col, g_col, b_col = color[:3]

    # Each active snow pixel receives a random alpha intensity between 0 and opacity, keeping pure RGB color
    grain_alpha_bytes = bytes(
        [rng.randint(0, opacity) if rng.random() < density else 0 for _ in range(width * height)]
    )
    grain_mask = Image.frombytes("L", (width, height), grain_alpha_bytes)

    final_alpha = ImageChops.multiply(alpha, grain_mask)
    static_overlay = Image.new("RGBA", (width, height), (r_col, g_col, b_col, 255))
    static_overlay.putalpha(final_alpha)

    return Image.alpha_composite(img_pil, static_overlay)

def apply_slice_distortion(img_pil, intensity=12, slice_count=8, angle=0.0, mode=1, seed=None, seed_next=None, lerp_t=0.0):
    """
    ===========================================================================
    CORE GEOMETRIC LAYER: LOGO SLICE DISTORTION ENGINE
    ===========================================================================
    Slices the image into clean, independent structural segments.
    (+) Positive intensity: Instant glitch displacement.
    (-) Negative intensity: Smooth interpolated progressive displacement.
    """
    # [GUARD]: Abort immediately if image is missing or parameters are neutral
    if img_pil is None or intensity == 0 or slice_count == 0:
        return img_pil

    if img_pil.mode != "RGBA":
        img_pil = img_pil.convert("RGBA")

    # 1. EXTRACT AMPLITUDE AND INTERPOLATION MODE FROM INTENSITY POLARITY
    is_smooth = (intensity < 0)
    abs_intensity = abs(intensity)

    # Instantiate deterministic random generators for current and next step
    rng = random.Random(seed) if seed is not None else random
    rng_next = random.Random(seed_next) if (is_smooth and seed_next is not None) else None

    # 2. THE ROTATION COZY SHIELD: ROTATE TEMPORARILY BY -ANGLE
    if angle != 0.0:
        img_rotated = img_pil.rotate(-angle, resample=Image.Resampling.BICUBIC, expand=True)
    else:
        img_rotated = img_pil.copy()

    w_local, h_local = img_rotated.size
    abs_cuts = abs(slice_count)
    total_pieces = abs_cuts + 1

    # Create a pristine transparent canvas to assemble the clean pieces
    result_local = Image.new("RGBA", (w_local, h_local), (0, 0, 0, 0))

    # Detect tight opaque logo bounds so slices cut directly across the visible logo (ignoring transparent padding)
    opaque_bbox = img_rotated.split()[3].getbbox()
    if opaque_bbox is None:
        return img_pil
    bx0, by0, bx1, by1 = opaque_bbox
    active_w = max(1, bx1 - bx0)
    active_h = max(1, by1 - by0)

    # Determine axis dominance probability for 1D vs 2D modes
    if mode in (3, 4):
        primary_axis_chance = 0.75 if slice_count > 0 else 0.25
    else:
        primary_axis_chance = 1.00

    is_primary_axis = rng.random() < primary_axis_chance

    # Helper to compute either stepped or smoothly interpolated offset
    def get_slice_offset():
        val_curr = rng.randint(-abs_intensity, abs_intensity)
        if is_smooth and rng_next is not None:
            val_next = rng_next.randint(-abs_intensity, abs_intensity)
            smooth_t = (1.0 - math.cos(lerp_t * math.pi)) / 2.0
            return int(round(val_curr + (val_next - val_curr) * smooth_t))
        return val_curr

    # 3. THE CUTS
    if is_primary_axis:
        # --- PRINCIPAL AXIS (HORIZONTAL CUTS -> X DISPLACEMENT) ---
        slice_h = max(1, active_h // total_pieces)
        for idx in range(total_pieces):
            y_start = by0 + (idx * slice_h)
            y_end = by1 if idx == total_pieces - 1 else min(by1, y_start + slice_h)
            if y_end > y_start:
                part = img_rotated.crop((0, y_start, w_local, y_end))
                result_local.paste(part, (get_slice_offset(), y_start), part)
    else:
        # --- PERPENDICULAR AXIS (VERTICAL CUTS -> Y DISPLACEMENT) ---
        slice_w = max(1, active_w // total_pieces)
        for idx in range(total_pieces):
            x_start = bx0 + (idx * slice_w)
            x_end = bx1 if idx == total_pieces - 1 else min(bx1, x_start + slice_w)
            if x_end > x_start:
                part = img_rotated.crop((x_start, 0, x_end, h_local))
                result_local.paste(part, (x_start, get_slice_offset()), part)

    # 4. RESTORE BALANCE: ROTATE BACK BY +ANGLE
    if angle != 0.0:
        result_final = result_local.rotate(angle, resample=Image.Resampling.BICUBIC, expand=True)
        w_orig, h_orig = img_pil.size
        w_new, h_new = result_final.size
        crop_box = ((w_new - w_orig) // 2, (h_new - h_orig) // 2, (w_new + w_orig) // 2, (h_new + h_orig) // 2)
        return result_final.crop(crop_box)
    
    return result_local

def apply_chromatic_aberration(img_pil, intensity=6, palette=0, angle=0.0, mode=1, seed=None, seed_next=None, lerp_t=0.0):
    """
    ===========================================================================
    CORE OPTICAL LAYER: CHROMATIC ABERRATION (RGB CHANNEL SHIFT) ENGINE
    ===========================================================================
    Separates and shifts RGB color channels along the target angle vector.
    (+) Positive intensity: Instant glitch channel shift.
    (-) Negative intensity: Smooth interpolated progressive drift.
    """
    # [GUARD]: Abort immediately if image is missing or parameters are neutral
    if img_pil is None or intensity == 0 or mode <= 0:
        return img_pil

    # Ensure RGBA channel layout
    if img_pil.mode != "RGBA":
        img_pil = img_pil.convert("RGBA")

    w_orig, h_orig = img_pil.size

    # 1. EXTRACT AMPLITUDE AND INTERPOLATION MODE FROM INTENSITY POLARITY
    is_smooth = (intensity < 0)
    abs_intensity = abs(intensity)

    # Instantiate deterministic random generators matching slice clock
    rng = random.Random(seed) if seed is not None else random
    rng_next = random.Random(seed_next) if (is_smooth and seed_next is not None) else None

    # Helper to compute either fixed (Modes 1 & 3) or stepped/interpolated offset (Modes 2 & 4)
    def get_shift_magnitude(is_animated_mode):
        if not is_animated_mode:
            # Static modes (1 & 3): full deterministic amplitude
            return float(abs_intensity)
        
        # Animated modes (2 & 4): random displacement bounded by [-abs_intensity, +abs_intensity]
        val_curr = float(rng.randint(-abs_intensity, abs_intensity))
        if is_smooth and rng_next is not None:
            val_next = float(rng_next.randint(-abs_intensity, abs_intensity))
            # Cosine easing interpolation for smooth drift
            smooth_t = (1.0 - math.cos(lerp_t * math.pi)) / 2.0
            return val_curr + (val_next - val_curr) * smooth_t
        return val_curr

    is_animated = mode in (2, 4)
    is_2d = mode in (3, 4)

    # 2. COMPUTE DIRECTIONAL (DX, DY) VECTOR ALONG ANGLE AND OPTIONAL PERPENDICULAR AXIS
    rad = math.radians(angle)
    cos_a = math.cos(rad)
    sin_a = math.sin(rad)

    mag_primary = get_shift_magnitude(is_animated)
    dx = mag_primary * cos_a
    dy = mag_primary * sin_a

    if is_2d:
        # Add perpendicular axis dispersion for 2D modes (3 & 4)
        mag_perp = get_shift_magnitude(is_animated) * 0.65
        dx += mag_perp * (-sin_a)
        dy += mag_perp * cos_a

    shift_x = int(round(dx))
    shift_y = int(round(dy))

    # Abort early if rounded pixel offset is zero
    if shift_x == 0 and shift_y == 0:
        return img_pil

    # 3. ASSIGN DIRECTION MULTIPLIERS PER CHANNEL ACCORDING TO SELECTED PALETTE
    # Multipliers determine whether each channel shifts positively (+1), negatively (-1), or stays centered (0)
    if palette == 1:
        # Palette 1: Green / Magenta (Green vs Red+Blue)
        mult_r, mult_g, mult_b = -1, 1, -1
    elif palette == 2:
        # Palette 2: Blue / Yellow (Blue vs Red+Green)
        mult_r, mult_g, mult_b = -1, -1, 1
    elif palette == 3:
        # Palette 3: Full RGB Tri-Split (Red negative, Green anchored at 0, Blue positive)
        mult_r, mult_g, mult_b = -1, 0, 1
    else:
        # Palette 0 (Default): Red / Cyan (Red vs Green+Blue)
        mult_r, mult_g, mult_b = 1, -1, -1

    # 4. EXTRACT SOURCE CHANNELS AND BUILD SHIFTED LAYERS WITH EXPANDED SAFE BOUNDS
    r_src, g_src, b_src, a_src = img_pil.split()

    # Helper to paste a single monochrome channel + alpha onto a shifted RGBA canvas
    def build_shifted_channel_layer(chan_l, offset_x, offset_y, target_channel_idx):
        layer = Image.new("RGBA", (w_orig, h_orig), (0, 0, 0, 0))
        zero_chan = Image.new("L", (w_orig, h_orig), 0)
        
        if target_channel_idx == 0:
            # Red channel isolated
            mono_rgba = Image.merge("RGBA", (chan_l, zero_chan, zero_chan, a_src))
        elif target_channel_idx == 1:
            # Green channel isolated
            mono_rgba = Image.merge("RGBA", (zero_chan, chan_l, zero_chan, a_src))
        else:
            # Blue channel isolated
            mono_rgba = Image.merge("RGBA", (zero_chan, zero_chan, chan_l, a_src))
            
        layer.paste(mono_rgba, (offset_x, offset_y), a_src)
        return layer

    # Build the 3 independent shifted RGBA channel layers
    layer_r = build_shifted_channel_layer(r_src, shift_x * mult_r, shift_y * mult_r, 0)
    layer_g = build_shifted_channel_layer(g_src, shift_x * mult_g, shift_y * mult_g, 1)
    layer_b = build_shifted_channel_layer(b_src, shift_x * mult_b, shift_y * mult_b, 2)

    # 5. RECOMBINE CHANNELS ADDITIVELY TO RESTORE PURE WHITE/COLOR CORES AND COLORED FRINGES
    rg_combined = ImageChops.lighter(layer_r, layer_g)
    rgb_combined = ImageChops.lighter(rg_combined, layer_b)

    # Compute unified alpha union so outer chromatic fringes render cleanly on transparent backgrounds
    a_r = layer_r.split()[3]
    a_g = layer_g.split()[3]
    a_b = layer_b.split()[3]
    final_alpha = ImageChops.lighter(ImageChops.lighter(a_r, a_g), a_b)

    r_out, g_out, b_out, _ = rgb_combined.split()
    return Image.merge("RGBA", (r_out, g_out, b_out, final_alpha))

def render_chromatic_layer(img_pil, chromatic_opts, frame_idx=0):
    """
    ===========================================================================
    STEP 4.5: CHROMATIC ABERRATION OPTICAL FILTER LAYER
    ===========================================================================
    Manages dynamic temporal frames synchronization based on speed (ms),
    providing fractional lerp_t progress for smooth negative-intensity drift.
    For a full Gitch effect, it also uses the exact same clock and seed formula as render_slice_layer,
    so both effects stay synchronized when given matching modes and speeds.
    """
    # [GUARD]: Bypass processing if source image or options dictionary is invalid
    if img_pil is None or not isinstance(chromatic_opts, dict):
        return img_pil

    # Extract target mode and abort early if disabled (mode 0)
    c_mode = int(float(chromatic_opts.get("mode", 0)))
    if c_mode <= 0:
        return img_pil

    # 1. EXTRACT SPEED INTERVAL IN MILLISECONDS (Clamped to minimum 10ms safety bound)
    c_speed_ms = max(10.0, float(chromatic_opts.get("speed", 80.0)))
    elapsed_ms = frame_idx * (1000.0 / 60.0)
    
    # Compute integer step and fractional progress [0.0 -> 1.0[ inside current interval
    exact_step = elapsed_ms / c_speed_ms
    tick_step = int(exact_step)
    lerp_t = exact_step - tick_step

    # 2. ASSIGN DETERMINISTIC SEEDS MATCHING RENDER_SLICE_LAYER CLOCK
    if c_mode in (1, 3):
        # Static 1D / 2D footprint (locked seed 42)
        c_seed = 42
        c_seed_next = None
        lerp_t = 0.0
    else:
        # Animated 1D / 2D clock ticking strictly at c_speed_ms
        c_seed = 1000 + tick_step
        c_seed_next = 1000 + tick_step + 1

    # 3. DISPATCH INTO THE CHROMATIC ABERRATION ENGINE
    return apply_chromatic_aberration(
        img_pil=img_pil,
        intensity=int(float(chromatic_opts.get("intensity", 6))),
        palette=int(float(chromatic_opts.get("palette", 0))),
        angle=float(chromatic_opts.get("angle", 0.0)),
        mode=c_mode,
        seed=c_seed,
        seed_next=c_seed_next,
        lerp_t=lerp_t
    )

def create_glow_effect(img_pil, glow_color, glow_size, glow_opacity):
    if glow_size <= 0 or glow_opacity <= 0:
        return img_pil

    alpha = img_pil.split()[3]
    glow_mask = alpha.filter(ImageFilter.GaussianBlur(glow_size))

    glow_image = Image.new("RGBA", img_pil.size, glow_color)
    glow_image.putalpha(glow_mask)

    if glow_opacity < 255:
        r, g, b, a = glow_image.split()
        a = a.point(lambda p: int(p * (glow_opacity / 255.0)))
        glow_image.putalpha(a)

    return Image.alpha_composite(glow_image, img_pil)

def render_matrix_routed_frame(
    raw_logo_rgba, target_w, target_h, base_logo_angle,
    pulse_opts, rot_opts, vibe_opts,
    brightness_opts, glow_opts, static_opts, slice_opts,
    line_opts, targets_map, frame_idx=0, total_frames=60,
    saturation_opts=None, inversion_opts=None, hue_opts=None, chromatic_opts=None,
    override_rot_angle=None
):
    """
    ===========================================================================
    MATRIX-ROUTED MULTI-LAYER COMPOSITOR (LOGO / CONTOUR / MERGED)
    ===========================================================================
    Routes every effect (Pulse, Rotation, Colors, Slice, Chromatic, Glow,
    Static, Vibe) independently onto Logo (bit 1), Contour Line (bit 2),
    or Merged Combined (code 4) according to the Effects Routing Matrix.
    """
    if raw_logo_rgba is None:
        return None

    # 1. Build resting base logo (scaled + initial static angle)
    rest_logo = raw_logo_rgba.resize((max(1, target_w), max(1, target_h)), Image.Resampling.LANCZOS)
    if base_logo_angle != 0.0:
        rest_logo = rest_logo.rotate(-base_logo_angle, resample=Image.Resampling.BICUBIC, expand=True)

    # Helper to check if an effect dictionary is actually enabled (mode > 0)
    def is_fx_on(opts_dict):
        return isinstance(opts_dict, dict) and int(float(opts_dict.get("mode", 0))) > 0
    
    l_mode = int(float(line_opts.get("mode", 0))) if isinstance(line_opts, dict) else 0

    # Fast path when Contour Line is disabled: everything applies directly to Logo on a constant-size canvas
    l_mode = int(float(line_opts.get("mode", 0))) if isinstance(line_opts, dict) else 0

    def is_fx_on(opts_dict):
        return isinstance(opts_dict, dict) and int(float(opts_dict.get("mode", 0))) > 0

    # Fast path when Contour Line is disabled: everything applies directly to Logo on a constant-size canvas
    if l_mode <= 0:
        sc = calculate_pulse_scale(pulse_opts, frame_idx=frame_idx, total_frames=total_frames)
        ang = override_rot_angle if override_rot_angle is not None else calculate_rotation_angle(rot_opts, frame_idx=frame_idx, total_frames=total_frames)
        kin_logo = rest_logo.resize((max(1, int(round(rest_logo.width * sc))), max(1, int(round(rest_logo.height * sc)))), Image.Resampling.LANCZOS)
        if ang != 0.0:
            kin_logo = kin_logo.rotate(-ang, resample=Image.Resampling.BICUBIC, expand=True)

        # Compute constant even host canvas size across all frames to eliminate ±1px centering jitter
        max_p_scale = max(1.0, float(pulse_opts.get("factor", 1.0)) if is_fx_on(pulse_opts) else 1.0)
        max_diag = int(math.ceil(math.hypot(rest_logo.width, rest_logo.height) * max_p_scale))
        pad = 120
        canvas_w = max_diag + pad * 2
        canvas_h = max_diag + pad * 2
        if canvas_w % 2 != 0:
            canvas_w += 1
        if canvas_h % 2 != 0:
            canvas_h += 1

        padded = Image.new("RGBA", (canvas_w, canvas_h), (0, 0, 0, 0))
        padded.paste(kin_logo, ((canvas_w - kin_logo.width) // 2, (canvas_h - kin_logo.height) // 2), kin_logo)
        return apply_combined_effects(
            img_pil=padded, brightness_opts=brightness_opts, glow_opts=glow_opts,
            static_opts=static_opts, slice_opts=slice_opts, max_padding=0,
            line_opts={"mode": 0}, frame_idx=frame_idx, vibe_opts=vibe_opts, total_frames=total_frames,
            saturation_opts=saturation_opts, inversion_opts=inversion_opts, hue_opts=hue_opts,
            chromatic_opts=chromatic_opts
        )

    # 2. Extract pure hollow contour outline layer (subtracting inner logo silhouette)
    blank_sil = Image.new("RGBA", rest_logo.size, (0, 0, 0, 0))
    blank_sil.putalpha(rest_logo.split()[3])
    rest_line = render_contour_line(blank_sil, line_opts, 0, rest_logo.width, rest_logo.height, frame_idx)

    # Subtract inner logo mask so rest_line contains ONLY the hollow outer/inner stroke
    host_w = max(rest_logo.width, rest_line.width)
    host_h = max(rest_logo.height, rest_line.height)

    layer_logo = Image.new("RGBA", (host_w, host_h), (0, 0, 0, 0))
    layer_logo.paste(rest_logo, ((host_w - rest_logo.width) // 2, (host_h - rest_logo.height) // 2), rest_logo)

    layer_line = Image.new("RGBA", (host_w, host_h), (0, 0, 0, 0))
    layer_line.paste(rest_line, ((host_w - rest_line.width) // 2, (host_h - rest_line.height) // 2), rest_line)

    hollow_alpha = ImageChops.subtract(layer_line.split()[3], layer_logo.split()[3])
    layer_line.putalpha(hollow_alpha)

    def get_t(key):
        return int(float(targets_map.get(key, 1)))

    # Helper to apply kinetic scale & rotation to a single layer
    def kinetic_step(img_layer, use_pulse, use_rot):
        sc = calculate_pulse_scale(pulse_opts, frame_idx=frame_idx, total_frames=total_frames) if use_pulse else 1.0
        ang = (override_rot_angle if override_rot_angle is not None else calculate_rotation_angle(rot_opts, frame_idx=frame_idx, total_frames=total_frames)) if use_rot else 0.0
        out = img_layer
        if sc != 1.0:
            out = out.resize((max(1, int(round(out.width * sc))), max(1, int(round(out.height * sc)))), Image.Resampling.LANCZOS)
        if ang != 0.0:
            out = out.rotate(-ang, resample=Image.Resampling.BICUBIC, expand=True)
        return out

    # Step A: Independent Kinetic Transforms (Pulse & Rotation)
    pulse_active = isinstance(pulse_opts, dict) and int(float(pulse_opts.get("mode", 0))) > 0
    rot_active = isinstance(rot_opts, dict) and int(float(rot_opts.get("mode", 0))) > 0
    t_pulse = get_t("pulse") if pulse_active else 0
    t_rot = get_t("rotation") if rot_active else 0

    if t_pulse == 4 or t_rot == 4:
        merged_base = Image.alpha_composite(layer_line, layer_logo)
        merged_base = kinetic_step(merged_base, use_pulse=(t_pulse == 4), use_rot=(t_rot == 4))
        layer_logo = merged_base
        layer_line = Image.new("RGBA", merged_base.size, (0, 0, 0, 0))
    else:
        layer_logo = kinetic_step(layer_logo, use_pulse=bool(t_pulse & 1), use_rot=bool(t_rot & 1))
        layer_line = kinetic_step(layer_line, use_pulse=bool(t_pulse & 2), use_rot=bool(t_rot & 2))

    # Compute a CONSTANT, EVEN host canvas size across all animation frames to eliminate ±1px sub-pixel jitter
    max_p_scale = max(1.0, float(pulse_opts.get("factor", 1.0)) if (isinstance(pulse_opts, dict) and int(float(pulse_opts.get("mode", 0))) > 0) else 1.0)
    max_diag = int(math.ceil(math.hypot(host_w, host_h) * max_p_scale))
    pad = 140
    canvas_w = max_diag + pad * 2
    canvas_h = max_diag + pad * 2
    if canvas_w % 2 != 0:
        canvas_w += 1
    if canvas_h % 2 != 0:
        canvas_h += 1

    # Paste centered relative to exact canvas center (canvas_w // 2, canvas_h // 2)
    c_logo = Image.new("RGBA", (canvas_w, canvas_h), (0, 0, 0, 0))
    c_logo.paste(layer_logo, ((canvas_w - layer_logo.width) // 2, (canvas_h - layer_logo.height) // 2), layer_logo)

    c_line = Image.new("RGBA", (canvas_w, canvas_h), (0, 0, 0, 0))
    c_line.paste(layer_line, ((canvas_w - layer_line.width) // 2, (canvas_h - layer_line.height) // 2), layer_line)

    # Helper to dispatch a single pixel/spatial filter according to its target code
    def route_filter(t_code, fn_apply):
        nonlocal c_logo, c_line
        if t_code == 0:
            return
        if t_code == 4:
            combined = Image.alpha_composite(c_line, c_logo)
            c_logo = fn_apply(combined)
            c_line = Image.new("RGBA", (canvas_w, canvas_h), (0, 0, 0, 0))
        else:
            if t_code & 1:
                c_logo = fn_apply(c_logo)
            if t_code & 2:
                c_line = fn_apply(c_line)

    # Step B: Route Colorization Atoms (only when each effect is actually active)
    if is_fx_on(inversion_opts):
        route_filter(get_t("inverse"), lambda im: render_inversion_layer(im, inversion_opts, frame_idx, total_frames=total_frames))
    if is_fx_on(hue_opts):
        route_filter(get_t("hue"), lambda im: render_hue_layer(im, hue_opts, frame_idx, total_frames=total_frames))
    if is_fx_on(saturation_opts):
        route_filter(get_t("saturation"), lambda im: render_saturation_layer(im, saturation_opts, frame_idx, total_frames=total_frames))
    if is_fx_on(brightness_opts):
        route_filter(get_t("brightness"), lambda im: render_brightness_layer(im, brightness_opts, frame_idx, total_frames=total_frames))

    # Step C: Route Optical, Distortion, Glow, Static & Vibe Filters (only when each effect is actually active)
    if is_fx_on(chromatic_opts):
        route_filter(get_t("chromatic"), lambda im: render_chromatic_layer(im, chromatic_opts, frame_idx))
    if is_fx_on(slice_opts):
        route_filter(get_t("slice"), lambda im: render_slice_layer(im, slice_opts, frame_idx))
    if is_fx_on(glow_opts):
        route_filter(get_t("glow"), lambda im: render_glow_layer(im, glow_opts, frame_idx))
    if is_fx_on(static_opts):
        route_filter(get_t("static"), lambda im: render_tv_static_layer(im, static_opts, frame_idx))
    if is_fx_on(vibe_opts):
        route_filter(get_t("vibe"), lambda im: apply_spatial_vibe_layer(im, vibe_opts, frame_idx))

    # Final composite: Contour beneath Logo
    return Image.alpha_composite(c_line, c_logo)

def apply_combined_effects(
    img_pil, brightness_opts, glow_opts, static_opts, slice_opts, max_padding=0, line_opts=None, frame_idx=0, vibe_opts=None, total_frames=30, saturation_opts=None, inversion_opts=None, hue_opts=None, chromatic_opts=None
):
    # [GUARD]: Abort immediately if input image texture is missing
    if img_pil is None:
        return img_pil

    scaled_w, scaled_h = img_pil.size
    res = img_pil

    # STEP 1: CHROMATIC TRANSFORMATION MATRIX (Inversion -> Hue -> Saturation -> Brightness)
    # 1.1: Base color polarity inversion (Negative / Solarize)
    if inversion_opts is not None:
        res = render_inversion_layer(res, inversion_opts, frame_idx, total_frames=total_frames)

    # 1.2: Chromatic wheel hue rotation (Forced Tint vs Neutral Subtraction)
    if hue_opts is not None:
        res = render_hue_layer(res, hue_opts, frame_idx, total_frames=total_frames)
        
    # 1.3: Color vibrancy intensity adjustment (Grayscale / Neon Pop)
    if saturation_opts is not None:
        res = render_saturation_layer(res, saturation_opts, frame_idx, total_frames=total_frames)
        
    # 1.4: Final luminosity / lighting overlay pass
    res = render_brightness_layer(res, brightness_opts, frame_idx, total_frames=total_frames)

    # STEP 2: HOST CANVAS PADDING ASSEMBLY
    padded_w = scaled_w + (max_padding * 2)
    padded_h = scaled_h + (max_padding * 2)
    canvas_img = Image.new("RGBA", (padded_w, padded_h), (0, 0, 0, 0))
    canvas_img.paste(res, (max_padding, max_padding), res)
    res = canvas_img

    # STEP 3: OPTICAL CHROMATIC ABERRATION LAYER
    if chromatic_opts is not None:
        res = render_chromatic_layer(res, chromatic_opts, frame_idx)

    # STEP 4: GEOMETRIC SLICE DISTORTION MATRIX LAYER
    res = render_slice_layer(res, slice_opts, frame_idx)

    # STEP 5: OUTER LIGHTING FILTERS (Gaussian Aura Bloom wraps around the sliced/shifted shape)
    res = render_glow_layer(res, glow_opts, frame_idx)

    # STEP 6: OUTLINE GEOMETRY FILTERS (Contour Frame Line)
    res = render_contour_line(res, line_opts, max_padding, scaled_w, scaled_h, frame_idx)

    # STEP 7: TV STATIC ANALOG NOISE (Luminance Grain)
    res = render_tv_static_layer(res, static_opts, frame_idx)

    # STEP 8: SPATIAL CAMERA JITTER (Vibe Shake)
    v_opts = vibe_opts if isinstance(vibe_opts, dict) else {"mode": 0}
    res = apply_spatial_vibe_layer(res, v_opts, frame_idx)

    return res

# ==========================================
# Numeric Slider Control Widget
# ==========================================
class NumericSliderControl(ttk.Frame):

    def __init__(
        self,
        parent,
        variable,
        min_val,
        max_val,
        step=1,
        shift_step=10,
        is_float=False,
        **kwargs,
    ):
        super().__init__(parent, **kwargs)

        self.variable = variable
        self.min_val = min_val
        self.max_val = max_val
        self.step = step
        self.shift_step = shift_step
        self.is_float = is_float

        self._repeat_job = None
        self._internal_change = False

        self.entry = ttk.Entry(
            self, textvariable=self.variable, width=6, justify="center"
        )
        self.entry.pack(side="left", padx=(0, 4))
        self.entry.bind("<FocusOut>", self._validate_entry)
        self.entry.bind("<Return>", self._validate_entry)

        self.slider_frame = tk.Frame(self, relief=tk.SUNKEN, borderwidth=1)
        self.slider_frame.pack(side="left", fill="x", expand=True)

        if isinstance(self.variable, tk.BooleanVar):
            btn_minus_tooltip = "Disable"
            btn_plus_tooltip = "Enable"
        else:
            btn_minus_tooltip = (
                f"Click: -{self.step}\nShift + Click: -{self.shift_step}\nHold to scroll"
                if step != shift_step
                else f"Click: -{self.step}\nHold to scroll"
            )
            btn_plus_tooltip = (
                f"Click: +{self.step}\nShift + Click: +{self.shift_step}\nHold to scroll"
                if step != shift_step
                else f"Click: +{self.step}\nHold to scroll"
            )

        self.btn_minus = ttk.Button(self.slider_frame, text="-", width=2)
        self.btn_minus.pack(side="left")
        self.btn_minus.bind(
            "<ButtonPress-1>", lambda e: self._start_auto_change(-1, e)
        )
        self.btn_minus.bind("<ButtonRelease-1>", self._stop_auto_change)
        ToolTip(self.btn_minus, btn_minus_tooltip)

        self.slider_var = tk.DoubleVar()
        self.slider = ttk.Scale(
            self.slider_frame,
            from_=min_val,
            to=max_val,
            orient=tk.HORIZONTAL,
            variable=self.slider_var,
            command=self._on_slider_move,
        )
        self.slider.pack(side="left", fill="x", expand=True, padx=2)

        self.slider.bind("<MouseWheel>", self._on_mouse_wheel)
        self.slider.bind("<Button-4>", lambda e: self._change_val(self.step))
        self.slider.bind("<Button-5>", lambda e: self._change_val(-self.step))

        self.btn_plus = ttk.Button(self.slider_frame, text="+", width=2)
        self.btn_plus.pack(side="left")
        self.btn_plus.bind(
            "<ButtonPress-1>", lambda e: self._start_auto_change(1, e)
        )
        self.btn_plus.bind("<ButtonRelease-1>", self._stop_auto_change)
        ToolTip(self.btn_plus, btn_plus_tooltip)

        self.variable.trace_add("write", lambda *args: self._sync_from_variable())
        self._sync_from_variable()

    def _get_current_val(self):
        try:
            val_str = str(self.variable.get()).strip()
            
            # PARSIMONIOUS FIX (OBJ 1): If the string contains commas, it's an RGB color payload,
            # NOT a slider number. Abort immediately to prevent the widget from wiping the color data.
            if "," in val_str:
                return float(self.min_val)

            if isinstance(self.variable, tk.BooleanVar):
                return 1.0 if self.variable.get() else 0.0
            if val_str.lower() in ("true", "1"):
                return 1.0
            if val_str.lower() in ("false", "0"):
                return 0.0
            return float(val_str) if self.is_float else float(int(float(val_str)))
        except ValueError:
            return float(self.min_val)

    def _format_val(self, val):
        if isinstance(self.variable, tk.BooleanVar):
            return True if val >= 0.5 else False
        if self.is_float:
            return f"{round(val, 2):.2f}".rstrip("0").rstrip(".")
        return str(int(round(val)))

    def _sync_from_variable(self):
        if self._internal_change:
            return
        
        # Safety pass: if the current variable holds an RGB string, skip synchronization 
        # to guarantee the text entry fields and color swatches stay intact.
        try:
            if "," in str(self.variable.get()):
                return
        except Exception:
            pass

        val = self._get_current_val()
        clamped = max(self.min_val, min(self.max_val, val))
        self.slider_var.set(clamped)

    def _validate_entry(self, event=None):
        val = self._get_current_val()
        clamped = max(self.min_val, min(self.max_val, val))
        self._internal_change = True
        formatted = self._format_val(clamped)
        self.variable.set(formatted)
        self.slider_var.set(clamped)
        self._internal_change = False

    def _on_slider_move(self, value):
        val = float(value)
        clamped = max(self.min_val, min(self.max_val, val))
        self._internal_change = True
        formatted = self._format_val(clamped)
        self.variable.set(formatted)
        self._internal_change = False

    def _change_val(self, delta):
        curr = self._get_current_val()
        new_val = curr + delta
        clamped = max(self.min_val, min(self.max_val, new_val))
        self._internal_change = True
        formatted = self._format_val(clamped)
        self.variable.set(formatted)
        self.slider_var.set(clamped)
        self._internal_change = False

    def _on_mouse_wheel(self, event):
        delta = self.step if event.delta > 0 else -self.step
        if event.state & 0x0001:
            delta = self.shift_step if event.delta > 0 else -self.shift_step
        self._change_val(delta)

    def _start_auto_change(self, direction, event):
        step = self.shift_step if (event.state & 0x0001) else self.step
        self._change_val(direction * step)
        self._repeat_job = self.after(400, self._repeat_change, direction, step)

    def _repeat_change(self, direction, step):
        self._change_val(direction * step)
        self._repeat_job = self.after(40, self._repeat_change, direction, step)

    def _stop_auto_change(self, event=None):
        if self._repeat_job:
            self.after_cancel(self._repeat_job)
            self._repeat_job = None

def apply_brightness_distortion(img_pil, factor=0.00, threshold=0, opacity=1.00, angle=0.0, frequency=1.00, wave_factor=1.00, mode=1, progress_ratio=1.0, is_return_trip=False):
    """
    ===========================================================================
    CORE COLOR ATOM 1: BRIGHTNESS / DARKNESS ENGINE
    ===========================================================================
    Applies strict, linear luminance transformations directly onto native dimensions.
    Features a parsemonious switch/case paradigm with decoupled space-time physics.
    """
    # [HOOK 1]: RESTRICT PROCESS PASS-THROUGH ON INACTIVE CHANNELS OR OPACITY LOWER BOUNDS
    if img_pil is None or opacity <= 0.00:
        return img_pil

    # [HOOK 2]: SANITIZE CANVAS IMAGE LAYER STRUCTURE ENFORCING ALPHA SPACE ENVIRONMENT
    if img_pil.mode != "RGBA":
        img_pil = img_pil.convert("RGBA")

    # [HOOK 3]: DECONSTRUCT PILLOW CHANNELS ARRAYS STRAIGHT INTO INDEPENDENT MATRICES
    from PIL import ImageDraw
    w_canvas, h_canvas = img_pil.size
    r, g, b, a = img_pil.split()

    original_pipeline_angle = angle

    # [HOOK 4]: EVALUATE COLORIZATION COEFFICIENTS OVER CURRENT BRIGHTNESS THRESHOLDS
    if factor <= 0.00:
        pillow_factor = 1.00 + factor
        rgb_img = Image.merge("RGB", (r, g, b))
        enhancer = ImageEnhance.Brightness(rgb_img)
        bright_rgb = enhancer.enhance(max(0.00, pillow_factor))
        r2, g2, b2 = bright_rgb.split()
        transformed_layer = Image.merge("RGBA", (r2, g2, b2, a))
    else:
        white_canvas = Image.new("RGBA", (w_canvas, h_canvas), (255, 255, 255, 255))
        white_canvas.putalpha(a)
        transformed_layer = Image.blend(img_pil, white_canvas, factor)

    # [HOOK 5]: ACQUIRE TIMELINE CONVOY INTENTS FROM FREQUENCY POLARITIES VALUES
    is_global_flash = abs(angle) == 360.0
    is_negative_freq = frequency < 0.00
    abs_freq = abs(frequency)

    # [HOOK 6]: DISPATCH GRADIENT MASK CORE ARCHITECTURE (STROBOSCOPIC VS GEOMETRIC REGIMES)
    if is_global_flash:
        # --- STROBOSCOPIC MODE BLINKING FRAME MATRIX ---
        gradient_mask = Image.new("L", (w_canvas, h_canvas), int(wave_factor * 255))
        
    else:
        # --- GEOMETRIC SYSTEM CANVAS BOUNDS RESOLUTION ---
        diagonal_span = int(math.sqrt(w_canvas**2 + h_canvas**2))
        total_span = diagonal_span * 2
        raw_mask = Image.new("L", (total_span, total_span), 0)
        
        # --- DRAW ATOM INSTANTIATION FOR GRADIENT INJECTION ---
        draw_mask = ImageDraw.Draw(raw_mask)
        
        # --- AXIS QUADRANT DEFINITION ---
        # Normalize angle between 0 and 180 to evaluate horizontal vs vertical dominance axis
        analyse_angle = abs(angle) % 180.0
        is_vertical_scan = (90.0 <= analyse_angle <= 180.0)
        
        # Settle active dimensions metrics based on the dominant evaluated quadrant
        real_dim = h_canvas if is_vertical_scan else w_canvas
        
        # --- CONDITIONAL FORWARD LOGIC BRANCHES ROUTING LOOP ---
        if frequency == 0.00:
            # =================================================================
            # CASE 0: LIQUID AQUARIUM WAVE FILLING PATTERN
            # =================================================================
            # Computes the strict visible bounding box edges on the giant canvas
            left_edge = diagonal_span - (real_dim // 2)
            
            # The wave front width scales linearly from 0% (frame 0) to 100% (frame 59)
            wave_front_width = int(wave_factor * real_dim)
            
            # Draw a solid vertical block starting from the left edge over the current width.
            # The sanctuarized rotate(-angle) engine below handles laying this flat horizontally if needed.
            x0 = left_edge
            x1 = left_edge + wave_front_width
            
            # We fill the entire vertical height span to ensure total coverage during rotation
            draw_mask.rectangle([int(x0), 0, int(x1), total_span], fill=255)
                
        else:
            # --- EXTRACT COMPARTMENTS GRID DIMENSIONS (THE PORTIONS LAWS) ---
            frequency_steps = int(max(1, math.floor(abs_freq)))
            total_portions = frequency_steps + 1
            portion_width = max(10, int(real_dim / total_portions))
            convoy_total_length = total_portions * portion_width
            
            # --- [THE LIGNE DE DEPART LAW]: EXTRACT THE MASTER UNIFIED PRE-OFFSET ---
            if total_portions % 2 == 0:
                pre_offset_shift = - int(portion_width / 2)
            else:
                pre_offset_shift = 0

            # --- FIX RIGID ORIGIN: Anchor baseline coordinates to giant canvas center pivot ---
            center_origin_x = diagonal_span - (convoy_total_length // 2)
            # --- FIXED RIGID ORIGIN: Align baseline coordinates directly with the Pillow crop framework pivot ---
            # This locks the center of gravity of the grid onto the visible text boundaries at any angle (-5°, 45°, 264°...)
            #center_origin_x = diagonal_span + ((real_dim - convoy_total_length) // 2)
            #center_origin_x = diagonal_span + ((real_dim - convoy_total_length) // 2)

            # --- SEARCH HIGHEST COMPARTMENT ELEMENT INDEX FOR BOUNDS AUDITING ---
            last_active_step = 1
            for step in range(total_portions):
                if step % 2 == 1:
                    last_active_step = step

            # =================================================================
            # UNBUNDLED SWITCH/CASE PIPELINE PARADIGM (THE DETACHED TIROIRS)
            # =================================================================
            if mode == 1:
                # -------------------------------------------------------------
                # CASE 1: FIXED STATIC BARYCENTER AUDITING POSITION
                # -------------------------------------------------------------
                master_translation = 0
                
                for step in range(total_portions):
                    if step % 2 == 1:
                        x0 = center_origin_x + pre_offset_shift + (step * portion_width) + master_translation
                        x1 = x0 + portion_width
                        #if is_vertical_scan:
                        #    draw_mask.rectangle([0, int(x0), total_span, int(x1)], fill=255)
                        #else:
                        #    draw_mask.rectangle([int(x0), 0, int(x1), total_span], fill=255)
                        draw_mask.rectangle([int(x0), 0, int(x1), total_span], fill=255)

            elif mode == 2 and is_negative_freq:
                # -------------------------------------------------------------
                # CASE 2: SEAMLESS WRAPPING TRAIN LOOP CONTINUOUS ENGINE
                # -------------------------------------------------------------
                # The mathematical period of 1 single link (1 active tranche + 1 neutral tranche)
                pattern_period = portion_width * 2
                
                # --- THE INVARIANT SCROLLING LAW ---
                # To prevent any overshoot or late resets, the total travel distance over the 60 frames cycle 
                # must be strictly equal to exactly one single pattern period.
                master_translation = int(wave_factor * pattern_period)
                
                # Standard unified loop range matching your perfect centered Case 1 blueprint
                for step in range(total_portions):
                    if step % 2 == 1:
                        # --- PATTERN 0: THE CENTER BLOC ---
                        x0_p0 = center_origin_x + pre_offset_shift + (step * portion_width) + master_translation
                        x1_p0 = x0_p0 + portion_width
                        draw_mask.rectangle([int(x0_p0), 0, int(x1_p0), total_span], fill=255)
                        
                        # --- PATTERN -1: THE LEFT WINGS BLOC ---
                        # Explicitly offsets the backup pattern by exactly one pattern period phase
                        x0_p_minus = x0_p0 - pattern_period
                        x1_p_minus = x0_p_minus + portion_width
                        draw_mask.rectangle([int(x0_p_minus), 0, int(x1_p_minus), total_span], fill=255)
                        
                        # --- PATTERN +1: THE RIGHT WINGS BLOC ---
                        # Explicitly offsets the leading pattern by exactly one pattern period phase
                        x0_p_plus = x0_p0 + pattern_period
                        x1_p_plus = x0_p_plus + portion_width
                        draw_mask.rectangle([int(x0_p_plus), 0, int(x1_p_plus), total_span], fill=255)

            elif mode == 2 and not is_negative_freq:
                # -------------------------------------------------------------
                # CASE 3: TRAIN POSITIVE CONVOY (TOTAL EVACUATION EXPLICIT EXIT)
                # -------------------------------------------------------------
                # Compute the absolute spanning runway required to enter hidden and exit hidden.
                #total_runway = real_dim + convoy_total_length

                # Added a 2.50 safety runway multiplier to compensate padding truncation rounding pixel losses ---
                # This guarantees that the trailing second active wagon completely clears out the letters before the 60 FPS reset ticker loops.
                total_runway = int((real_dim + convoy_total_length) * 2.5)
                
                # Symmetrical Slide: Pull the train back into the left wings at frame 0 (wave_factor = 0)
                # and propel it smoothly to the right wings at frame 59 (wave_factor = 1).
                master_translation = int((wave_factor - 0.5) * total_runway)
                
                for step in range(total_portions):
                    if step % 2 == 1:
                        x0 = center_origin_x + pre_offset_shift + (step * portion_width) + master_translation
                        x1 = x0 + portion_width
                        #if is_vertical_scan:
                        #    draw_mask.rectangle([0, int(x0), total_span, int(x1)], fill=255)
                        #else:
                        draw_mask.rectangle([int(x0), 0, int(x1), total_span], fill=255)

            elif mode == 3 and is_negative_freq:
                # -------------------------------------------------------------
                # CASE 4: SCAN NEGATIVE CONFINED DUO SPLIT TIMELINE
                # -------------------------------------------------------------
                if angle < 0.0:

                    # --- UNIFIED QUADRANT AXIS LAW ---
                    norm_abs_global = abs(angle) % 360.0
                    is_vertical_scan = (90.0 <= norm_abs_global < 180.0) or (270.0 <= norm_abs_global < 360.0)
                    real_dim = h_canvas if is_vertical_scan else w_canvas

                    # Normalize drawing angle to its positive Aller counterpart (30° or 120°)
                    abs_raw = abs(angle)
                    angle = abs_raw - 180.0 if abs_raw > 180.0 else abs_raw
                    
                    # Half-logo folding geometry: widths and runway scaled to half_dim
                    half_dim = real_dim // 2
                    local_portion_w = max(4, int(half_dim / total_portions))
                    local_convoy_len = total_portions * local_portion_w
                    local_pre_offset = -int(local_portion_w / 2) if total_portions % 2 == 0 else 0
                    
                    # Full rebound travel on both the outer logo edge and the center reflection axis
                    half_runway = half_dim + (local_portion_w * last_active_step)
                    master_translation_duo = int((wave_factor - 0.5) * half_runway)
                    
                    if is_vertical_scan:
                        half_center_origin = diagonal_span - (half_dim // 2) - (local_convoy_len // 2)
                    else:
                        half_center_origin = diagonal_span + (half_dim // 2) - (local_convoy_len // 2)
                    
                    for step in range(total_portions):
                        if step % 2 == 1:
                            x0 = half_center_origin + local_pre_offset + (step * local_portion_w) + master_translation_duo
                            x1 = x0 + local_portion_w
                            draw_mask.rectangle([int(x0), 0, int(x1), total_span], fill=255)
                else:
                    # Standard positive angle confined rebound
                    validated_runway = real_dim + (portion_width * (last_active_step - 2))
                    master_translation_duo = int((wave_factor - 0.5) * validated_runway)
                    
                    for step in range(total_portions):
                        if step % 2 == 1:
                            x0 = center_origin_x + pre_offset_shift + (step * portion_width) + master_translation_duo
                            x1 = x0 + portion_width
                            draw_mask.rectangle([int(x0), 0, int(x1), total_span], fill=255)

            elif mode == 3 and not is_negative_freq:
                # -------------------------------------------------------------
                # CASE 5: SCAN POSITIVE MATRIX CONVOY ENGINE
                # -------------------------------------------------------------
                # 1. NORMALIZE PIPELINE ANGLE BETWEEN 0 AND 360 DEGREES
                norm_aller = angle % 360.0
                if norm_aller < 0:
                    norm_aller += 360.0
                
                # 2. DETERMINE MOVEMENT AXIS BASED STRICTLY ON YOUR SPECIFICATIONS
                # Verticality quadrant zones are locked to: [90 to 180[ and [270 to 360[
                # We check the absolute positive direct mapping to enforce your axis rules
                local_is_vertical = (90.0 <= norm_aller < 180.0) or (270.0 <= norm_aller < 360.0)
                
                # Settle active dimensions metrics based on the dominant axis
                local_real_dim = h_canvas if local_is_vertical else w_canvas
                local_total_runway = int((local_real_dim + convoy_total_length) * 1.5)
                local_master_translation = int((wave_factor - 0.5) * local_total_runway)

                # 3. ROTATION STATE MUTATION SWITCH (YOUR EXACT MIRROR SYMMETRY MATRICES)
                if angle < 0.0:
                    if not is_return_trip:
                        # --- ALLER PHASE: Apply your explicit Aller Angle rule ---
                        # If angle is beyond -180, we apply your shift mapping translation
                        abs_raw = abs(angle)
                        if abs_raw > 180.0:
                            angle = abs_raw - 180.0
                        else:
                            angle = abs_raw
                    else:
                        # --- RETOUR PHASE: Apply your strict Axis X / Axis Y Mirror rules ---
                        abs_raw = abs(angle)
                        base_val = abs_raw - 180.0 if abs_raw > 180.0 else abs_raw
                        
                        if local_is_vertical:
                            # Mirror over Y-Axis for vertical scan profiles
                            angle = 180.0 - base_val
                        else:
                            # Mirror over X-Axis for horizontal scan profiles
                            angle = 180.0 - base_val

                # --- 4. THE UNIVERSAL DOUBLE-CALL MOTION CORRECTOR ---
                # If the mathematical delta between Aller image angle and Retour image angle 
                # triggers a 180° rotation, we flip the translation vector to force the train backwards.
                if original_pipeline_angle < 0.0 and is_return_trip:
                    # Evaluates if the current compiled matrix structure causes directional lock-ups
                    if local_is_vertical:
                        local_master_translation = -local_master_translation

                # 5. HIGH-PERFORMANCE DRAWING PIPELINE
                for step in range(total_portions):
                    if step % 2 == 1:
                        x0 = center_origin_x + pre_offset_shift + (step * portion_width) + local_master_translation
                        x1 = x0 + portion_width
                        draw_mask.rectangle([int(x0), 0, int(x1), total_span], fill=255)

            else:
                # -------------------------------------------------------------
                # CASE 6: OVERFLOW PROFILE HARMONIZATION FALLBACK NODE
                # -------------------------------------------------------------
                total_runway = real_dim + convoy_total_length
                master_translation = int((wave_factor - 0.5) * total_runway)
                
                for step in range(total_portions):
                    if step % 2 == 1:
                        x0 = center_origin_x + pre_offset_shift + (step * portion_width) + master_translation
                        x1 = x0 + portion_width
                        if is_vertical_scan:
                            draw_mask.rectangle([0, int(x0), total_span, int(x1)], fill=255)
                        else:
                            draw_mask.rectangle([int(x0), 0, int(x1), total_span], fill=255)

        # --- THE INVARIANT SYMMETRICAL CROP SHIELD ---
        # Extracts the 175x75 frame strictly centered around the rotation pivot point
        if angle != 0.0:
            raw_mask = raw_mask.rotate(-angle, resample=Image.Resampling.BICUBIC, expand=False)
            gradient_mask = raw_mask.crop((
                diagonal_span - (w_canvas // 2),
                diagonal_span - (h_canvas // 2),
                diagonal_span + (w_canvas // 2) + (w_canvas % 2),
                diagonal_span + (h_canvas // 2) + (h_canvas % 2)
            ))
        else:
            # If angle is 0, we can crop centered as well to maintain flawless coordinate pairing
            gradient_mask = raw_mask.crop((
                diagonal_span - (w_canvas // 2),
                diagonal_span - (h_canvas // 2),
                diagonal_span + (w_canvas // 2) + (w_canvas % 2),
                diagonal_span + (h_canvas // 2) + (h_canvas % 2)
            ))

    # [HOOK 7]: THE ALPHA GRADIENT KALEIDOSCOPE SHIELD
    # Must execute BEFORE threshold/alpha masking so we mirror pure scan bands, 
    # preventing the right-side letter silhouettes (I, T) from punching holes into the left letters (Q, U).
    # [HOOK 7.5]: THE ALPHA GRADIENT KALEIDOSCOPE SHIELD
    if mode == 3 and is_negative_freq and original_pipeline_angle < 0.0:
        from PIL import ImageOps
        draw_split = ImageDraw.Draw(gradient_mask)
        
        norm_check = abs(original_pipeline_angle) % 360.0
        hook_is_vertical = (90.0 <= norm_check < 180.0) or (270.0 <= norm_check < 360.0)
        
        if not hook_is_vertical:
            # Horizontal scan -> Vertical reflection axis (Left/Right mirror)
            half_w = w_canvas // 2
            draw_split.rectangle([0, 0, max(0, half_w - 1), h_canvas], fill=0)
            mirrored_mask = ImageOps.mirror(gradient_mask)
        else:
            # Vertical scan -> Horizontal reflection axis (Top/Bottom flip)
            half_h = h_canvas // 2
            draw_split.rectangle([0, 0, w_canvas, max(0, half_h - 1)], fill=0)
            mirrored_mask = ImageOps.flip(gradient_mask)
        
        gradient_mask = ImageChops.lighter(gradient_mask, mirrored_mask)
        gradient_mask = gradient_mask.point(lambda p: 255 if p >= 128 else 0)

    # [HOOK 7.5]: EVALUATE AND INTERCEPT INTEGRATED LUMINANCE THRESHOLD SHIELDS
    # Now applies each letter's native silhouette and luminance threshold onto the symmetrical mask
    if threshold > 0:
        grayscale_map = img_pil.convert("L")
        thresh_mask = grayscale_map.point(lambda p: 255 if p >= threshold else 0)
        final_thresh_mask = ImageChops.multiply(thresh_mask, a)
        gradient_mask = ImageChops.multiply(gradient_mask, final_thresh_mask)

    # [HOOK 8]: ATOMIC BLENDING EXECUTION GENERATING GRAPHIC COMPOSITE WIPE SHEET
    wipe_composite = Image.composite(transformed_layer, img_pil, gradient_mask)

    # [HOOK 9]: INTERPOLATE DRY MIX RATIOS AND DISPATCH COMPOSITED RESULTS UP PIPELINE
    if opacity < 1.00:
        return Image.blend(img_pil, wipe_composite, opacity)

    return wipe_composite

def render_brightness_layer(img_pil, brightness_opts, frame_idx=0, total_frames=60):
    """
    ===========================================================================
    STEP 1.1: ATOMIC BRIGHTNESS LAYER ENCAPSULATION
    ===========================================================================
    Routes parameters registries straight into the decoupled space-time clock 
    matrix drivers. Standardizes velocities perceptions across kinetic models.
    """
    if img_pil is None or not isinstance(brightness_opts, dict):
        return img_pil

    b_mode = int(float(brightness_opts.get("mode", 0)))
    if b_mode <= 0:
        return img_pil

    b_factor = float(brightness_opts.get("factor", 0.00))
    b_threshold = int(float(brightness_opts.get("threshold", 0)))
    b_opacity = float(brightness_opts.get("opacity", 1.00))
    b_angle = float(brightness_opts.get("angle", 0.0))
    b_speed = float(brightness_opts.get("speed", 1.00))
    b_frequency = float(brightness_opts.get("frequency", 1.00))

    frames_ref = float(max(1, total_frames))
    progress_ratio = frame_idx / frames_ref

    active_factor = b_factor
    is_global_flash = abs(b_angle) == 360.0

    if b_mode == 1:
        # --- STATIC PREVIEW: Centered footprint ---
        wave_factor = 1.00
    elif b_mode in (2, 3, 4):
        if is_global_flash:
            if b_frequency == 0.00:
                if b_mode == 3:
                    # Scan 0.00 (Filling): Smooth linear 0% -> 100% -> 0%
                    cy = (progress_ratio * max(1.0, round(b_speed))) % 1.00
                    wave_factor = (cy * 2.0) if cy < 0.5 else (2.0 - cy * 2.0)
                else:
                    # Train 0.00 (Filling): Linear 0% -> 100% ramp then instant reset to 0%
                    linear_p = (frame_idx / max(1.0, float(total_frames - 1))) if total_frames > 1 else 0.0
                    wave_factor = min(1.00, linear_p * max(0.1, b_speed))
            elif b_frequency > 0.00:
                pulses = max(1.00, round(b_frequency * max(1.00, b_speed)))
                phase = (progress_ratio * pulses) % 1.00
                if b_mode == 3:
                    # Scan (+) (Terminus): Smooth 0% -> 100% -> 0% with brief neutral pause at 0%
                    if phase < 0.80:
                        sub = phase / 0.80
                        wave_factor = (sub * 2.0) if sub < 0.5 else (2.0 - sub * 2.0)
                    else:
                        wave_factor = 0.00
                else:
                    # Train (+) (Terminus): Linear 0% -> 100% ramp, hard reset, brief pause at 0%
                    wave_factor = min(1.00, phase / 0.75) if phase < 0.75 else 0.00
            else:
                pulses = max(1.00, round(abs(b_frequency) * max(1.00, b_speed)))
                if b_mode == 3:
                    # Scan (-) (Seamless): Confined smooth wave between 35% and 100% (never reaches 0%)
                    osc = (1.0 - math.cos(progress_ratio * pulses * 2.0 * math.pi)) / 2.0
                    wave_factor = 0.35 + (0.65 * osc)
                else:
                    # Train (-) (Seamless): Continuous 0% -> 100% ramp + instant snap reset (no pause)
                    wave_factor = (progress_ratio * pulses) % 1.00

            if b_angle == -360.0:
                wave_factor = 1.00 - wave_factor
        else:
            if b_mode == 3:
                # =============================================================
                # THE UNIFIED RECTILINEAR SCAN TIMELINE ENGINE
                # =============================================================
                # We use a solid baseline where 1 full Aller-Retour cycle fits 
                # inside the 60 frames. The speed factor scales the frequency 
                # by completing whole synchronized cycles to prevent premature truncation cuts.
                quantized_cycles = max(1.0, float(round(max(0.1, b_speed))))
                scan_progress = (progress_ratio * quantized_cycles) % 1.00
                
                if scan_progress < 0.5:
                    wave_factor = scan_progress * 2.0
                    is_return_trip = False
                else:
                    wave_factor = 2.0 - (scan_progress * 2.0)
                    is_return_trip = True
                
                # Return shield pass active
                return apply_brightness_distortion(
                    img_pil, factor=b_factor, threshold=b_threshold, opacity=b_opacity,
                    angle=b_angle, frequency=b_frequency, wave_factor=wave_factor, 
                    mode=b_mode, is_return_trip=is_return_trip
                )
            elif b_mode == 2 and b_frequency < 0.00:
                # =============================================================
                # THE PERFECT TIMELINE RE-SYNCHRONIZATION
                # =============================================================
                # We uncouple time from progress_ratio to bind it straight onto 
                # the 60 frames grid steps loop. This closes the 1.67% gaps loss.
                #wave_factor = (frame_idx / 60.0) % 1.00
                #wave_factor = (frame_idx / 59.0) if total_frames > 1 else 0.0

                # 1. We force the speed to be a strict integer multiplier of full cycles (1, 2, 3...)
                # to guarantee that the final frame 59 always lands EXACTLY at the end of a pattern.
                #num_cycles = max(1, round(max(0.1, b_speed)))
                
                # 2. We use your preferred frame_idx / 60.0 baseline to eradicate the 1.67% gaps loss
                # and multiply it by our integer cycles to accelerate the train safely.
                #wave_factor = ((frame_idx / 60.0) * num_cycles) % 1.00
                wave_factor = ((frame_idx / 60.0) * max(0.1, b_speed)) % 1.00
            elif b_mode == 2 and b_frequency == 0.00:
                # =============================================================
                # THE NATIVE AQUARIUM LIQUID FILLING LAW
                # =============================================================
                # The filling speed directly scales with the user's velocity input factor,
                # but the wave front is strictly forced to clip perfectly at 1.00 (100% full)
                # on the absolute final frame 59 to guarantee a clean outbound reset.
                linear_progress = (frame_idx / 59.0) if total_frames > 1 else 0.0
                
                # Apply the speed multiplier natively, then strictly cap the upper bound at 1.00
                wave_factor = min(1.00, linear_progress * max(0.1, b_speed))
            else:
                wave_factor = (progress_ratio * max(0.1, b_speed)) % 1.00

        if b_mode == 4:
            if progress_ratio < 0.5:
                wave_factor = progress_ratio * 2.0
                active_factor = b_factor
            else:
                wave_factor = (1.0 + math.cos((progress_ratio - 0.5) * 2.0 * math.pi)) / 2.0
                active_factor = -b_factor
                b_frequency = 0.00
                
            if b_angle == -360.0:
                wave_factor = 1.00 - wave_factor
                active_factor = -active_factor
    else:
        wave_factor = 0.00

    return apply_brightness_distortion(
        img_pil=img_pil,
        factor=active_factor,
        threshold=b_threshold,
        opacity=b_opacity,
        angle=b_angle,
        frequency=b_frequency,
        wave_factor=wave_factor,
        mode=b_mode
    )

def apply_saturation_distortion(img_pil, factor=0.00, threshold=0, opacity=1.00, angle=0.0, frequency=1.00, wave_factor=1.00, mode=1, progress_ratio=1.0, is_return_trip=False):
    """
    ===========================================================================
    CORE COLOR ATOM: PROGRESSIVE SATURATION / INTENSITY ENGINE
    ===========================================================================
    Applies strict, linear color intensity transformations onto native dimensions.
    (-) Desaturates toward grayscale | (+) Boosts color vibrancy (Neon Pop).
    """
    # [HOOK 1]: RESTRICT PROCESS PASS-THROUGH ON INACTIVE CHANNELS OR OPACITY LOWER BOUNDS
    if img_pil is None or opacity <= 0.00:
        return img_pil

    # [HOOK 2]: SANITIZE CANVAS IMAGE LAYER STRUCTURE ENFORCING ALPHA SPACE ENVIRONMENT
    if img_pil.mode != "RGBA":
        img_pil = img_pil.convert("RGBA")

    # [HOOK 3]: DECONSTRUCT PILLOW CHANNELS ARRAYS STRAIGHT INTO INDEPENDENT MATRICES
    from PIL import ImageDraw
    w_canvas, h_canvas = img_pil.size
    r, g, b, a = img_pil.split()

    original_pipeline_angle = angle

    # [HOOK 4]: EVALUATE SATURATION COEFFICIENTS OVER CURRENT THRESHOLDS
    rgb_img = Image.merge("RGB", (r, g, b))
    enhancer = ImageEnhance.Color(rgb_img)
    if factor <= 0.00:
        # -1.00 -> 0.00 (Pure Grayscale) | 0.00 -> 1.00 (Original Color)
        sat_pillow_factor = max(0.00, 1.00 + factor)
    else:
        # +1.00 -> 3.50 (High-intensity Neon Pop saturation boost)
        sat_pillow_factor = 1.00 + (factor * 2.50)

    sat_rgb = enhancer.enhance(sat_pillow_factor)
    r2, g2, b2 = sat_rgb.split()
    transformed_layer = Image.merge("RGBA", (r2, g2, b2, a))

    # [HOOK 5]: ACQUIRE TIMELINE CONVOY INTENTS FROM FREQUENCY POLARITIES VALUES
    is_global_flash = abs(angle) == 360.0
    is_negative_freq = frequency < 0.00
    abs_freq = abs(frequency)

    # [HOOK 6]: DISPATCH GRADIENT MASK CORE ARCHITECTURE (STROBOSCOPIC VS GEOMETRIC REGIMES)
    if is_global_flash:
        # --- STROBOSCOPIC MODE BLINKING FRAME MATRIX ---
        gradient_mask = Image.new("L", (w_canvas, h_canvas), int(wave_factor * 255))
        
    else:
        # --- GEOMETRIC SYSTEM CANVAS BOUNDS RESOLUTION ---
        diagonal_span = int(math.sqrt(w_canvas**2 + h_canvas**2))
        total_span = diagonal_span * 2
        raw_mask = Image.new("L", (total_span, total_span), 0)
        
        # --- DRAW ATOM INSTANTIATION FOR GRADIENT INJECTION ---
        draw_mask = ImageDraw.Draw(raw_mask)
        
        # --- [UNIFIED QUADRANT MATRIX LAW] ---
        norm_abs_global = abs(angle) % 360.0
        is_vertical_scan = (90.0 <= norm_abs_global < 180.0) or (270.0 <= norm_abs_global < 360.0)
        real_dim = h_canvas if is_vertical_scan else w_canvas
        
        # --- CONDITIONAL FORWARD LOGIC BRANCHES ROUTING LOOP ---
        if frequency == 0.00:
            # =================================================================
            # CASE 0: LIQUID AQUARIUM WAVE FILLING PATTERN
            # =================================================================
            left_edge = diagonal_span - (real_dim // 2)
            wave_front_width = int(wave_factor * real_dim)
            
            x0 = left_edge
            x1 = left_edge + wave_front_width
            draw_mask.rectangle([int(x0), 0, int(x1), total_span], fill=255)
                
        else:
            # --- EXTRACT COMPARTMENTS GRID DIMENSIONS (THE PORTIONS LAWS) ---
            frequency_steps = int(max(1, math.floor(abs_freq)))
            total_portions = frequency_steps + 1
            portion_width = max(10, int(real_dim / total_portions))
            convoy_total_length = total_portions * portion_width
            
            # --- [THE LIGNE DE DEPART LAW]: EXTRACT THE MASTER UNIFIED PRE-OFFSET ---
            if total_portions % 2 == 0:
                pre_offset_shift = -int(portion_width / 2)
            else:
                pre_offset_shift = 0

            # --- FIX RIGID ORIGIN: Anchor baseline coordinates to giant canvas center pivot ---
            center_origin_x = diagonal_span - (convoy_total_length // 2)

            # --- SEARCH HIGHEST COMPARTMENT ELEMENT INDEX FOR BOUNDS AUDITING ---
            last_active_step = 1
            for step in range(total_portions):
                if step % 2 == 1:
                    last_active_step = step

            # =================================================================
            # UNBUNDLED SWITCH/CASE PIPELINE PARADIGM
            # =================================================================
            if mode == 1:
                # -------------------------------------------------------------
                # CASE 1: FIXED STATIC BARYCENTER AUDITING POSITION
                # -------------------------------------------------------------
                master_translation = 0
                
                for step in range(total_portions):
                    if step % 2 == 1:
                        x0 = center_origin_x + pre_offset_shift + (step * portion_width) + master_translation
                        x1 = x0 + portion_width
                        draw_mask.rectangle([int(x0), 0, int(x1), total_span], fill=255)

            elif mode == 2 and is_negative_freq:
                # -------------------------------------------------------------
                # CASE 2: SEAMLESS WRAPPING TRAIN LOOP CONTINUOUS ENGINE
                # -------------------------------------------------------------
                pattern_period = portion_width * 2
                master_translation = int(wave_factor * pattern_period)
                
                for step in range(total_portions):
                    if step % 2 == 1:
                        # --- PATTERN 0: THE CENTER BLOC ---
                        x0_p0 = center_origin_x + pre_offset_shift + (step * portion_width) + master_translation
                        x1_p0 = x0_p0 + portion_width
                        draw_mask.rectangle([int(x0_p0), 0, int(x1_p0), total_span], fill=255)
                        
                        # --- PATTERN -1: THE LEFT WINGS BLOC ---
                        x0_p_minus = x0_p0 - pattern_period
                        x1_p_minus = x0_p_minus + portion_width
                        draw_mask.rectangle([int(x0_p_minus), 0, int(x1_p_minus), total_span], fill=255)
                        
                        # --- PATTERN +1: THE RIGHT WINGS BLOC ---
                        x0_p_plus = x0_p0 + pattern_period
                        x1_p_plus = x0_p_plus + portion_width
                        draw_mask.rectangle([int(x0_p_plus), 0, int(x1_p_plus), total_span], fill=255)

            elif mode == 2 and not is_negative_freq:
                # -------------------------------------------------------------
                # CASE 3: TRAIN POSITIVE CONVOY (TOTAL EVACUATION EXPLICIT EXIT)
                # -------------------------------------------------------------
                total_runway = int((real_dim + convoy_total_length) * 2.5)
                master_translation = int((wave_factor - 0.5) * total_runway)
                
                for step in range(total_portions):
                    if step % 2 == 1:
                        x0 = center_origin_x + pre_offset_shift + (step * portion_width) + master_translation
                        x1 = x0 + portion_width
                        draw_mask.rectangle([int(x0), 0, int(x1), total_span], fill=255)

            elif mode == 3 and is_negative_freq:
                # -------------------------------------------------------------
                # CASE 4: SCAN NEGATIVE CONFINED DUO SPLIT TIMELINE
                # -------------------------------------------------------------
                if angle < 0.0:
                    abs_raw = abs(angle)
                    angle = abs_raw - 180.0 if abs_raw > 180.0 else abs_raw
                    
                    half_dim = real_dim // 2
                    local_portion_w = max(4, int(half_dim / total_portions))
                    local_convoy_len = total_portions * local_portion_w
                    local_pre_offset = -int(local_portion_w / 2) if total_portions % 2 == 0 else 0
                    
                    half_runway = half_dim + (local_portion_w * last_active_step)
                    master_translation_duo = int((wave_factor - 0.5) * half_runway)
                    
                    if is_vertical_scan:
                        half_center_origin = diagonal_span - (half_dim // 2) - (local_convoy_len // 2)
                    else:
                        half_center_origin = diagonal_span + (half_dim // 2) - (local_convoy_len // 2)
                    
                    for step in range(total_portions):
                        if step % 2 == 1:
                            x0 = half_center_origin + local_pre_offset + (step * local_portion_w) + master_translation_duo
                            x1 = x0 + local_portion_w
                            draw_mask.rectangle([int(x0), 0, int(x1), total_span], fill=255)
                else:
                    validated_runway = real_dim + (portion_width * (last_active_step - 2))
                    master_translation_duo = int((wave_factor - 0.5) * validated_runway)
                    
                    for step in range(total_portions):
                        if step % 2 == 1:
                            x0 = center_origin_x + pre_offset_shift + (step * portion_width) + master_translation_duo
                            x1 = x0 + portion_width
                            draw_mask.rectangle([int(x0), 0, int(x1), total_span], fill=255)

            elif mode == 3 and not is_negative_freq:
                # -------------------------------------------------------------
                # CASE 5: SCAN POSITIVE MATRIX CONVOY ENGINE
                # -------------------------------------------------------------
                norm_aller = angle % 360.0
                if norm_aller < 0:
                    norm_aller += 360.0
                
                local_is_vertical = (90.0 <= norm_aller < 180.0) or (270.0 <= norm_aller < 360.0)
                local_real_dim = h_canvas if local_is_vertical else w_canvas
                local_total_runway = int((local_real_dim + convoy_total_length) * 1.5)
                local_master_translation = int((wave_factor - 0.5) * local_total_runway)

                if angle < 0.0:
                    if not is_return_trip:
                        abs_raw = abs(angle)
                        angle = abs_raw - 180.0 if abs_raw > 180.0 else abs_raw
                    else:
                        abs_raw = abs(angle)
                        base_val = abs_raw - 180.0 if abs_raw > 180.0 else abs_raw
                        angle = 180.0 - base_val

                if original_pipeline_angle < 0.0 and is_return_trip:
                    if local_is_vertical:
                        local_master_translation = -local_master_translation

                for step in range(total_portions):
                    if step % 2 == 1:
                        x0 = center_origin_x + pre_offset_shift + (step * portion_width) + local_master_translation
                        x1 = x0 + portion_width
                        draw_mask.rectangle([int(x0), 0, int(x1), total_span], fill=255)

            else:
                # -------------------------------------------------------------
                # CASE 6: OVERFLOW PROFILE HARMONIZATION FALLBACK NODE
                # -------------------------------------------------------------
                total_runway = real_dim + convoy_total_length
                master_translation = int((wave_factor - 0.5) * total_runway)
                
                for step in range(total_portions):
                    if step % 2 == 1:
                        x0 = center_origin_x + pre_offset_shift + (step * portion_width) + master_translation
                        x1 = x0 + portion_width
                        if is_vertical_scan:
                            draw_mask.rectangle([0, int(x0), total_span, int(x1)], fill=255)
                        else:
                            draw_mask.rectangle([int(x0), 0, int(x1), total_span], fill=255)

        # --- THE INVARIANT SYMMETRICAL CROP SHIELD ---
        if angle != 0.0:
            raw_mask = raw_mask.rotate(-angle, resample=Image.Resampling.BICUBIC, expand=False)
            gradient_mask = raw_mask.crop((
                diagonal_span - (w_canvas // 2),
                diagonal_span - (h_canvas // 2),
                diagonal_span + (w_canvas // 2) + (w_canvas % 2),
                diagonal_span + (h_canvas // 2) + (h_canvas % 2)
            ))
        else:
            gradient_mask = raw_mask.crop((
                diagonal_span - (w_canvas // 2),
                diagonal_span - (h_canvas // 2),
                diagonal_span + (w_canvas // 2) + (w_canvas % 2),
                diagonal_span + (h_canvas // 2) + (h_canvas % 2)
            ))

    # [HOOK 7]: THE ALPHA GRADIENT KALEIDOSCOPE SHIELD
    if mode == 3 and is_negative_freq and original_pipeline_angle < 0.0:
        from PIL import ImageOps
        draw_split = ImageDraw.Draw(gradient_mask)
        
        norm_check = abs(original_pipeline_angle) % 360.0
        hook_is_vertical = (90.0 <= norm_check < 180.0) or (270.0 <= norm_check < 360.0)
        
        if not hook_is_vertical:
            half_w = w_canvas // 2
            draw_split.rectangle([0, 0, max(0, half_w - 1), h_canvas], fill=0)
            mirrored_mask = ImageOps.mirror(gradient_mask)
        else:
            half_h = h_canvas // 2
            draw_split.rectangle([0, 0, w_canvas, max(0, half_h - 1)], fill=0)
            mirrored_mask = ImageOps.flip(gradient_mask)
        
        gradient_mask = ImageChops.lighter(gradient_mask, mirrored_mask)
        gradient_mask = gradient_mask.point(lambda p: 255 if p >= 128 else 0)

    # [HOOK 7.5]: EVALUATE AND INTERCEPT INTEGRATED LUMINANCE THRESHOLD SHIELDS
    if threshold > 0:
        grayscale_map = img_pil.convert("L")
        thresh_mask = grayscale_map.point(lambda p: 255 if p >= threshold else 0)
        final_thresh_mask = ImageChops.multiply(thresh_mask, a)
        gradient_mask = ImageChops.multiply(gradient_mask, final_thresh_mask)

    # [HOOK 8]: ATOMIC BLENDING EXECUTION GENERATING GRAPHIC COMPOSITE WIPE SHEET
    wipe_composite = Image.composite(transformed_layer, img_pil, gradient_mask)

    # [HOOK 9]: INTERPOLATE DRY MIX RATIOS AND DISPATCH COMPOSITED RESULTS UP PIPELINE
    if opacity < 1.00:
        return Image.blend(img_pil, wipe_composite, opacity)

    return wipe_composite


def render_saturation_layer(img_pil, saturation_opts, frame_idx=0, total_frames=60):
    """
    ===========================================================================
    STEP 1.2: ATOMIC SATURATION LAYER ENCAPSULATION
    ===========================================================================
    Routes saturation parameters straight into the decoupled space-time clock 
    matrix drivers. Standardizes velocity perceptions across kinetic models.
    """
    if img_pil is None or not isinstance(saturation_opts, dict):
        return img_pil

    s_mode = int(float(saturation_opts.get("mode", 0)))
    if s_mode <= 0:
        return img_pil

    s_factor = float(saturation_opts.get("factor", 0.00))
    s_threshold = int(float(saturation_opts.get("threshold", 0)))
    s_opacity = float(saturation_opts.get("opacity", 1.00))
    s_angle = float(saturation_opts.get("angle", 0.0))
    s_speed = float(saturation_opts.get("speed", 1.00))
    s_frequency = float(saturation_opts.get("frequency", 1.00))

    frames_ref = float(max(1, total_frames))
    progress_ratio = frame_idx / frames_ref

    active_factor = s_factor
    is_global_flash = abs(s_angle) == 360.0

    if s_mode == 1:
        # --- STATIC PREVIEW: Centered footprint ---
        wave_factor = 1.00
    elif s_mode in (2, 3, 4):
        if is_global_flash:
            if s_frequency == 0.00:
                if s_mode == 3:
                    # Scan 0.00 (Filling): Smooth linear 0% -> 100% -> 0%
                    cy = (progress_ratio * max(1.0, round(s_speed))) % 1.00
                    wave_factor = (cy * 2.0) if cy < 0.5 else (2.0 - cy * 2.0)
                else:
                    # Train 0.00 (Filling): Linear 0% -> 100% ramp then instant reset to 0%
                    linear_p = (frame_idx / max(1.0, float(total_frames - 1))) if total_frames > 1 else 0.0
                    wave_factor = min(1.00, linear_p * max(0.1, s_speed))
            elif s_frequency > 0.00:
                pulses = max(1.00, round(s_frequency * max(1.00, s_speed)))
                phase = (progress_ratio * pulses) % 1.00
                if s_mode == 3:
                    # Scan (+) (Terminus): Smooth 0% -> 100% -> 0% with brief neutral pause at 0%
                    if phase < 0.80:
                        sub = phase / 0.80
                        wave_factor = (sub * 2.0) if sub < 0.5 else (2.0 - sub * 2.0)
                    else:
                        wave_factor = 0.00
                else:
                    # Train (+) (Terminus): Linear 0% -> 100% ramp, hard reset, brief pause at 0%
                    wave_factor = min(1.00, phase / 0.75) if phase < 0.75 else 0.00
            else:
                pulses = max(1.00, round(abs(s_frequency) * max(1.00, s_speed)))
                if s_mode == 3:
                    # Scan (-) (Seamless): Confined smooth wave between 35% and 100% (never reaches 0%)
                    osc = (1.0 - math.cos(progress_ratio * pulses * 2.0 * math.pi)) / 2.0
                    wave_factor = 0.35 + (0.65 * osc)
                else:
                    # Train (-) (Seamless): Continuous 0% -> 100% ramp + instant snap reset (no pause)
                    wave_factor = (progress_ratio * pulses) % 1.00

            if s_angle == -360.0:
                wave_factor = 1.00 - wave_factor
        else:
            if s_mode == 3:
                # =============================================================
                # THE UNIFIED RECTILINEAR SCAN TIMELINE ENGINE
                # =============================================================
                quantized_cycles = max(1.0, float(round(max(0.1, s_speed))))
                scan_progress = (progress_ratio * quantized_cycles) % 1.00
                
                if scan_progress < 0.5:
                    wave_factor = scan_progress * 2.0
                    is_return_trip = False
                else:
                    wave_factor = 2.0 - (scan_progress * 2.0)
                    is_return_trip = True
                
                return apply_saturation_distortion(
                    img_pil, factor=s_factor, threshold=s_threshold, opacity=s_opacity,
                    angle=s_angle, frequency=s_frequency, wave_factor=wave_factor, 
                    mode=s_mode, is_return_trip=is_return_trip
                )
            elif s_mode == 2 and s_frequency < 0.00:
                wave_factor = ((frame_idx / 60.0) * max(0.1, s_speed)) % 1.00
            elif s_mode == 2 and s_frequency == 0.00:
                linear_progress = (frame_idx / 59.0) if total_frames > 1 else 0.0
                wave_factor = min(1.00, linear_progress * max(0.1, s_speed))
            else:
                wave_factor = (progress_ratio * max(0.1, s_speed)) % 1.00

        if s_mode == 4:
            if progress_ratio < 0.5:
                wave_factor = progress_ratio * 2.0
                active_factor = s_factor
            else:
                wave_factor = (1.0 + math.cos((progress_ratio - 0.5) * 2.0 * math.pi)) / 2.0
                active_factor = -s_factor
                s_frequency = 0.00
                
            if s_angle == -360.0:
                wave_factor = 1.00 - wave_factor
                active_factor = -active_factor
    else:
        wave_factor = 0.00

    return apply_saturation_distortion(
        img_pil=img_pil,
        factor=active_factor,
        threshold=s_threshold,
        opacity=s_opacity,
        angle=s_angle,
        frequency=s_frequency,
        wave_factor=wave_factor,
        mode=s_mode
    )

def apply_inversion_distortion(img_pil, factor=0.00, threshold=0, opacity=1.00, angle=0.0, frequency=1.00, wave_factor=1.00, mode=1, progress_ratio=1.0, is_return_trip=False):
    """
    ===========================================================================
    CORE COLOR ATOM: PROGRESSIVE INVERSION / NEGATIVE BINARY ENGINE
    ===========================================================================
    Applies strict, linear color inversion transformations onto native dimensions.
    (+) Blends toward pure RGB negative | (-) Blends toward solarized negative.
    """
    # [HOOK 1]: RESTRICT PROCESS PASS-THROUGH ON INACTIVE CHANNELS OR OPACITY LOWER BOUNDS
    if img_pil is None or opacity <= 0.00:
        return img_pil

    # [HOOK 2]: SANITIZE CANVAS IMAGE LAYER STRUCTURE ENFORCING ALPHA SPACE ENVIRONMENT
    if img_pil.mode != "RGBA":
        img_pil = img_pil.convert("RGBA")

    # [HOOK 3]: DECONSTRUCT PILLOW CHANNELS ARRAYS STRAIGHT INTO INDEPENDENT MATRICES
    from PIL import ImageDraw
    w_canvas, h_canvas = img_pil.size
    r, g, b, a = img_pil.split()

    # Store original inbound angle before any quadrant mutation
    original_pipeline_angle = angle

    # [HOOK 4]: EVALUATE INVERSION COEFFICIENTS OVER CURRENT THRESHOLDS
    rgb_img = Image.merge("RGB", (r, g, b))
    if factor == 0.00:
        # Neutral state: keep original RGB channels untouched
        transformed_layer = img_pil.copy()
    elif factor > 0.00:
        # Positive factor: blend linearly from original image toward pure RGB negative (255 - channel)
        inverted_rgb = ImageChops.invert(rgb_img)
        r2, g2, b2 = inverted_rgb.split()
        full_neg_rgba = Image.merge("RGBA", (r2, g2, b2, a))
        transformed_layer = Image.blend(img_pil, full_neg_rgba, min(1.00, factor))
    else:
        # Negative factor: apply solarized/high-contrast negative inversion
        from PIL import ImageOps
        solar_rgb = ImageOps.solarize(rgb_img, threshold=128)
        r2, g2, b2 = solar_rgb.split()
        solar_rgba = Image.merge("RGBA", (r2, g2, b2, a))
        transformed_layer = Image.blend(img_pil, solar_rgba, min(1.00, abs(factor)))

    # [HOOK 5]: ACQUIRE TIMELINE CONVOY INTENTS FROM FREQUENCY POLARITIES VALUES
    is_global_flash = abs(angle) == 360.0
    is_negative_freq = frequency < 0.00
    abs_freq = abs(frequency)

    # [HOOK 6]: DISPATCH GRADIENT MASK CORE ARCHITECTURE (STROBOSCOPIC VS GEOMETRIC REGIMES)
    if is_global_flash:
        # --- STROBOSCOPIC MODE BLINKING FRAME MATRIX ---
        gradient_mask = Image.new("L", (w_canvas, h_canvas), int(wave_factor * 255))
        
    else:
        # --- GEOMETRIC SYSTEM CANVAS BOUNDS RESOLUTION ---
        diagonal_span = int(math.sqrt(w_canvas**2 + h_canvas**2))
        total_span = diagonal_span * 2
        raw_mask = Image.new("L", (total_span, total_span), 0)
        
        # Instantiate Pillow drawing context on oversized canvas
        draw_mask = ImageDraw.Draw(raw_mask)
        
        # --- [UNIFIED QUADRANT MATRIX LAW] ---
        # Determine horizontal vs vertical dominance based on [90 to 180[ and [270 to 360[
        norm_abs_global = abs(angle) % 360.0
        is_vertical_scan = (90.0 <= norm_abs_global < 180.0) or (270.0 <= norm_abs_global < 360.0)
        real_dim = h_canvas if is_vertical_scan else w_canvas
        
        # --- CONDITIONAL FORWARD LOGIC BRANCHES ROUTING LOOP ---
        if frequency == 0.00:
            # =================================================================
            # CASE 0: LIQUID AQUARIUM WAVE FILLING PATTERN
            # =================================================================
            left_edge = diagonal_span - (real_dim // 2)
            wave_front_width = int(wave_factor * real_dim)
            
            # Draw solid progressive rectangle expanding from left edge
            x0 = left_edge
            x1 = left_edge + wave_front_width
            draw_mask.rectangle([int(x0), 0, int(x1), total_span], fill=255)
                
        else:
            # --- EXTRACT COMPARTMENTS GRID DIMENSIONS (THE PORTIONS LAWS) ---
            frequency_steps = int(max(1, math.floor(abs_freq)))
            total_portions = frequency_steps + 1
            portion_width = max(10, int(real_dim / total_portions))
            convoy_total_length = total_portions * portion_width
            
            # Apply half-portion centering pre-offset for even portion counts
            if total_portions % 2 == 0:
                pre_offset_shift = -int(portion_width / 2)
            else:
                pre_offset_shift = 0

            # Anchor baseline coordinates to giant canvas center pivot
            center_origin_x = diagonal_span - (convoy_total_length // 2)

            # Identify highest active odd step index for confined rebound bounds
            last_active_step = 1
            for step in range(total_portions):
                if step % 2 == 1:
                    last_active_step = step

            # =================================================================
            # UNBUNDLED SWITCH/CASE PIPELINE PARADIGM
            # =================================================================
            if mode == 1:
                # -------------------------------------------------------------
                # CASE 1: FIXED STATIC BARYCENTER AUDITING POSITION
                # -------------------------------------------------------------
                master_translation = 0
                
                # Draw centered static active compartments
                for step in range(total_portions):
                    if step % 2 == 1:
                        x0 = center_origin_x + pre_offset_shift + (step * portion_width) + master_translation
                        x1 = x0 + portion_width
                        draw_mask.rectangle([int(x0), 0, int(x1), total_span], fill=255)

            elif mode == 2 and is_negative_freq:
                # -------------------------------------------------------------
                # CASE 2: SEAMLESS WRAPPING TRAIN LOOP CONTINUOUS ENGINE
                # -------------------------------------------------------------
                pattern_period = portion_width * 2
                master_translation = int(wave_factor * pattern_period)
                
                # Draw center block alongside left (-1) and right (+1) wrapping clones
                for step in range(total_portions):
                    if step % 2 == 1:
                        # Pattern 0: Center block
                        x0_p0 = center_origin_x + pre_offset_shift + (step * portion_width) + master_translation
                        x1_p0 = x0_p0 + portion_width
                        draw_mask.rectangle([int(x0_p0), 0, int(x1_p0), total_span], fill=255)
                        
                        # Pattern -1: Left wing backup block
                        x0_p_minus = x0_p0 - pattern_period
                        x1_p_minus = x0_p_minus + portion_width
                        draw_mask.rectangle([int(x0_p_minus), 0, int(x1_p_minus), total_span], fill=255)
                        
                        # Pattern +1: Right wing leading block
                        x0_p_plus = x0_p0 + pattern_period
                        x1_p_plus = x0_p_plus + portion_width
                        draw_mask.rectangle([int(x0_p_plus), 0, int(x1_p_plus), total_span], fill=255)

            elif mode == 2 and not is_negative_freq:
                # -------------------------------------------------------------
                # CASE 3: TRAIN POSITIVE CONVOY (TOTAL EVACUATION EXPLICIT EXIT)
                # -------------------------------------------------------------
                total_runway = int((real_dim + convoy_total_length) * 2.5)
                master_translation = int((wave_factor - 0.5) * total_runway)
                
                # Slide full convoy across the 2.5x safety runway
                for step in range(total_portions):
                    if step % 2 == 1:
                        x0 = center_origin_x + pre_offset_shift + (step * portion_width) + master_translation
                        x1 = x0 + portion_width
                        draw_mask.rectangle([int(x0), 0, int(x1), total_span], fill=255)

            elif mode == 3 and is_negative_freq:
                # -------------------------------------------------------------
                # CASE 4: SCAN NEGATIVE CONFINED DUO SPLIT TIMELINE
                # -------------------------------------------------------------
                if angle < 0.0:
                    # Normalize drawing angle to its positive Aller counterpart (30° or 120°)
                    abs_raw = abs(angle)
                    angle = abs_raw - 180.0 if abs_raw > 180.0 else abs_raw
                    
                    # Half-logo folding geometry: widths and runway scaled to half_dim
                    half_dim = real_dim // 2
                    local_portion_w = max(4, int(half_dim / total_portions))
                    local_convoy_len = total_portions * local_portion_w
                    local_pre_offset = -int(local_portion_w / 2) if total_portions % 2 == 0 else 0
                    
                    # Full rebound travel on both the outer logo edge and the center reflection axis
                    half_runway = half_dim + (local_portion_w * last_active_step)
                    master_translation_duo = int((wave_factor - 0.5) * half_runway)
                    
                    # Select anchor origin based on vertical vs horizontal quadrant dominance
                    if is_vertical_scan:
                        half_center_origin = diagonal_span - (half_dim // 2) - (local_convoy_len // 2)
                    else:
                        half_center_origin = diagonal_span + (half_dim // 2) - (local_convoy_len // 2)
                    
                    # Draw active half-logo convoy compartments
                    for step in range(total_portions):
                        if step % 2 == 1:
                            x0 = half_center_origin + local_pre_offset + (step * local_portion_w) + master_translation_duo
                            x1 = x0 + local_portion_w
                            draw_mask.rectangle([int(x0), 0, int(x1), total_span], fill=255)
                else:
                    # Standard positive angle confined rebound
                    validated_runway = real_dim + (portion_width * (last_active_step - 2))
                    master_translation_duo = int((wave_factor - 0.5) * validated_runway)
                    
                    # Draw confined convoy rebounding at half-band on logo edges
                    for step in range(total_portions):
                        if step % 2 == 1:
                            x0 = center_origin_x + pre_offset_shift + (step * portion_width) + master_translation_duo
                            x1 = x0 + portion_width
                            draw_mask.rectangle([int(x0), 0, int(x1), total_span], fill=255)

            elif mode == 3 and not is_negative_freq:
                # -------------------------------------------------------------
                # CASE 5: SCAN POSITIVE MATRIX CONVOY ENGINE
                # -------------------------------------------------------------
                norm_aller = angle % 360.0
                if norm_aller < 0:
                    norm_aller += 360.0
                
                # Evaluate movement axis strictly on [90 to 180[ and [270 to 360[
                local_is_vertical = (90.0 <= norm_aller < 180.0) or (270.0 <= norm_aller < 360.0)
                local_real_dim = h_canvas if local_is_vertical else w_canvas
                local_total_runway = int((local_real_dim + convoy_total_length) * 1.5)
                local_master_translation = int((wave_factor - 0.5) * local_total_runway)

                # Mutate angle during return phase for negative user inputs (Axis X / Axis Y mirror)
                if angle < 0.0:
                    if not is_return_trip:
                        abs_raw = abs(angle)
                        angle = abs_raw - 180.0 if abs_raw > 180.0 else abs_raw
                    else:
                        abs_raw = abs(angle)
                        base_val = abs_raw - 180.0 if abs_raw > 180.0 else abs_raw
                        angle = 180.0 - base_val

                # Invert translation vector on vertical return trip to prevent directional lock-up
                if original_pipeline_angle < 0.0 and is_return_trip:
                    if local_is_vertical:
                        local_master_translation = -local_master_translation

                # Draw full-traversing scan compartments
                for step in range(total_portions):
                    if step % 2 == 1:
                        x0 = center_origin_x + pre_offset_shift + (step * portion_width) + local_master_translation
                        x1 = x0 + portion_width
                        draw_mask.rectangle([int(x0), 0, int(x1), total_span], fill=255)

            else:
                # -------------------------------------------------------------
                # CASE 6: OVERFLOW PROFILE HARMONIZATION FALLBACK NODE
                # -------------------------------------------------------------
                total_runway = real_dim + convoy_total_length
                master_translation = int((wave_factor - 0.5) * total_runway)
                
                # Draw overflow bands aligned with dominant scan orientation
                for step in range(total_portions):
                    if step % 2 == 1:
                        x0 = center_origin_x + pre_offset_shift + (step * portion_width) + master_translation
                        x1 = x0 + portion_width
                        if is_vertical_scan:
                            draw_mask.rectangle([0, int(x0), total_span, int(x1)], fill=255)
                        else:
                            draw_mask.rectangle([int(x0), 0, int(x1), total_span], fill=255)

        # --- THE INVARIANT SYMMETRICAL CROP SHIELD ---
        # Rotate giant mask and extract centered logo bounding box
        if angle != 0.0:
            raw_mask = raw_mask.rotate(-angle, resample=Image.Resampling.BICUBIC, expand=False)
            gradient_mask = raw_mask.crop((
                diagonal_span - (w_canvas // 2),
                diagonal_span - (h_canvas // 2),
                diagonal_span + (w_canvas // 2) + (w_canvas % 2),
                diagonal_span + (h_canvas // 2) + (h_canvas % 2)
            ))
        else:
            gradient_mask = raw_mask.crop((
                diagonal_span - (w_canvas // 2),
                diagonal_span - (h_canvas // 2),
                diagonal_span + (w_canvas // 2) + (w_canvas % 2),
                diagonal_span + (h_canvas // 2) + (h_canvas % 2)
            ))

    # [HOOK 7]: THE ALPHA GRADIENT KALEIDOSCOPE SHIELD
    # Executes BEFORE threshold/alpha masking so pure scan bands are mirrored cleanly
    if mode == 3 and is_negative_freq and original_pipeline_angle < 0.0:
        from PIL import ImageOps
        draw_split = ImageDraw.Draw(gradient_mask)
        
        # Check reflection axis dominance
        norm_check = abs(original_pipeline_angle) % 360.0
        hook_is_vertical = (90.0 <= norm_check < 180.0) or (270.0 <= norm_check < 360.0)
        
        if not hook_is_vertical:
            # Horizontal scan -> Vertical reflection axis (Left/Right mirror)
            half_w = w_canvas // 2
            draw_split.rectangle([0, 0, max(0, half_w - 1), h_canvas], fill=0)
            mirrored_mask = ImageOps.mirror(gradient_mask)
        else:
            # Vertical scan -> Horizontal reflection axis (Top/Bottom flip)
            half_h = h_canvas // 2
            draw_split.rectangle([0, 0, w_canvas, max(0, half_h - 1)], fill=0)
            mirrored_mask = ImageOps.flip(gradient_mask)
        
        # Merge both halves and enforce strict binary threshold
        gradient_mask = ImageChops.lighter(gradient_mask, mirrored_mask)
        gradient_mask = gradient_mask.point(lambda p: 255 if p >= 128 else 0)

    # [HOOK 7.5]: EVALUATE AND INTERCEPT INTEGRATED LUMINANCE THRESHOLD SHIELDS
    if threshold > 0:
        grayscale_map = img_pil.convert("L")
        thresh_mask = grayscale_map.point(lambda p: 255 if p >= threshold else 0)
        final_thresh_mask = ImageChops.multiply(thresh_mask, a)
        gradient_mask = ImageChops.multiply(gradient_mask, final_thresh_mask)

    # [HOOK 8]: ATOMIC BLENDING EXECUTION GENERATING GRAPHIC COMPOSITE WIPE SHEET
    wipe_composite = Image.composite(transformed_layer, img_pil, gradient_mask)

    # [HOOK 9]: INTERPOLATE DRY MIX RATIOS AND DISPATCH COMPOSITED RESULTS UP PIPELINE
    if opacity < 1.00:
        return Image.blend(img_pil, wipe_composite, opacity)

    return wipe_composite

def render_inversion_layer(img_pil, inversion_opts, frame_idx=0, total_frames=60):
    """
    ===========================================================================
    STEP 1.3: ATOMIC INVERSION / NEGATIVE LAYER ENCAPSULATION
    ===========================================================================
    Routes inversion parameters straight into the decoupled space-time clock
    matrix drivers. Standardizes velocity perceptions across kinetic models.
    """
    # [GUARD]: Bypass processing if source image or options dictionary is invalid
    if img_pil is None or not isinstance(inversion_opts, dict):
        return img_pil

    # Extract target mode and abort early if disabled (mode 0)
    inv_mode = int(float(inversion_opts.get("mode", 0)))
    if inv_mode <= 0:
        return img_pil

    # Extract atomic parameters from options payload
    inv_factor = float(inversion_opts.get("factor", 0.00))
    inv_threshold = int(float(inversion_opts.get("threshold", 0)))
    inv_opacity = float(inversion_opts.get("opacity", 1.00))
    inv_angle = float(inversion_opts.get("angle", 0.0))
    inv_speed = float(inversion_opts.get("speed", 1.00))
    inv_frequency = float(inversion_opts.get("frequency", 1.00))

    # Compute normalized timeline progress ratio [0.0 -> 1.0[
    frames_ref = float(max(1, total_frames))
    progress_ratio = frame_idx / frames_ref

    active_factor = inv_factor
    is_global_flash = abs(inv_angle) == 360.0

    # --- MODE 1: STATIC FOOTPRINT ---
    if inv_mode == 1:
        # Full 1.00 intensity for 360° global inversion, centered 0.50 footprint for geometric bands
        wave_factor = 1.00 if is_global_flash else 0.50

    # --- MODES 2, 3, 4: DYNAMIC TIMELINE ENGINES ---
    elif inv_mode in (2, 3, 4):
        if is_global_flash:
            if inv_frequency == 0.00:
                if inv_mode == 3:
                    # Scan 0.00 (Filling): Smooth linear 0% -> 100% -> 0%
                    cy = (progress_ratio * max(1.0, round(inv_speed))) % 1.00
                    wave_factor = (cy * 2.0) if cy < 0.5 else (2.0 - cy * 2.0)
                else:
                    # Train 0.00 (Filling): Linear 0% -> 100% ramp then instant reset to 0%
                    linear_p = (frame_idx / max(1.0, float(total_frames - 1))) if total_frames > 1 else 0.0
                    wave_factor = min(1.00, linear_p * max(0.1, inv_speed))
            elif inv_frequency > 0.00:
                pulses = max(1.00, round(inv_frequency * max(1.00, inv_speed)))
                phase = (progress_ratio * pulses) % 1.00
                if inv_mode == 3:
                    # Scan (+) (Terminus): Smooth 0% -> 100% -> 0% with brief neutral pause at 0%
                    if phase < 0.80:
                        sub = phase / 0.80
                        wave_factor = (sub * 2.0) if sub < 0.5 else (2.0 - sub * 2.0)
                    else:
                        wave_factor = 0.00
                else:
                    # Train (+) (Terminus): Linear 0% -> 100% ramp, hard reset, brief pause at 0%
                    wave_factor = min(1.00, phase / 0.75) if phase < 0.75 else 0.00
            else:
                pulses = max(1.00, round(abs(inv_frequency) * max(1.00, inv_speed)))
                if inv_mode == 3:
                    # Scan (-) (Seamless): Confined smooth wave between 35% and 100% (never reaches 0%)
                    osc = (1.0 - math.cos(progress_ratio * pulses * 2.0 * math.pi)) / 2.0
                    wave_factor = 0.35 + (0.65 * osc)
                else:
                    # Train (-) (Seamless): Continuous 0% -> 100% ramp + instant snap reset (no pause)
                    wave_factor = (progress_ratio * pulses) % 1.00

            if inv_angle == -360.0:
                wave_factor = 1.00 - wave_factor
        else:
            if inv_mode == 3:
                # =============================================================
                # THE UNIFIED RECTILINEAR SCAN TIMELINE ENGINE
                # =============================================================
                quantized_cycles = max(1.0, float(round(max(0.1, inv_speed))))
                scan_progress = (progress_ratio * quantized_cycles) % 1.00
                
                # Split cycle symmetrically into Aller (0.0 -> 0.5) and Retour (0.5 -> 1.0)
                if scan_progress < 0.5:
                    wave_factor = scan_progress * 2.0
                    is_return_trip = False
                else:
                    wave_factor = 2.0 - (scan_progress * 2.0)
                    is_return_trip = True
                
                # Direct return prevents downstream duplicate compositing leaks
                return apply_inversion_distortion(
                    img_pil=img_pil, factor=inv_factor, threshold=inv_threshold, opacity=inv_opacity,
                    angle=inv_angle, frequency=inv_frequency, wave_factor=wave_factor, 
                    mode=inv_mode, is_return_trip=is_return_trip
                )
            elif inv_mode == 2 and inv_frequency < 0.00:
                # Mode 2 Negative Frequency: Seamless wrapping train loop
                wave_factor = ((frame_idx / 60.0) * max(0.1, inv_speed)) % 1.00
            elif inv_mode == 2 and inv_frequency == 0.00:
                # Mode 2 Zero Frequency: Aquarium liquid progressive filling
                linear_progress = (frame_idx / 59.0) if total_frames > 1 else 0.0
                wave_factor = min(1.00, linear_progress * max(0.1, inv_speed))
            else:
                # Mode 2 Positive Frequency: Standard total evacuation loop
                wave_factor = (progress_ratio * max(0.1, inv_speed)) % 1.00

        # --- MODE 4: OVERFLOW ASYMMETRIC DOUBLE-PHASE TIMELINE ---
        if inv_mode == 4:
            if progress_ratio < 0.5:
                # Phase 1: Linear forward build-up with primary factor
                wave_factor = progress_ratio * 2.0
                active_factor = inv_factor
            else:
                # Phase 2: Harmonic return with inverted factor polarity
                wave_factor = (1.0 + math.cos((progress_ratio - 0.5) * 2.0 * math.pi)) / 2.0
                active_factor = -inv_factor
                inv_frequency = 0.00
                
            # Reverse polarities if angle is strictly -360°
            if inv_angle == -360.0:
                wave_factor = 1.00 - wave_factor
                active_factor = -active_factor
    else:
        wave_factor = 0.00

    # Dispatch computed wave state into the geometric distortion matrix
    return apply_inversion_distortion(
        img_pil=img_pil,
        factor=active_factor,
        threshold=inv_threshold,
        opacity=inv_opacity,
        angle=inv_angle,
        frequency=inv_frequency,
        wave_factor=wave_factor,
        mode=inv_mode
    )

def apply_hue_distortion(img_pil, angle_shift=0.0, threshold=0, opacity=1.00, angle=0.0, frequency=1.00, wave_factor=1.00, mode=1, progress_ratio=1.0, is_return_trip=False):
    """
    ===========================================================================
    CORE COLOR ATOM: HUE COLOR WHEEL ROTATION ENGINE
    ===========================================================================
    Rotates pixel colors across the 360° chromatic HSV wheel.
    (+) Forces hue tint onto all pixels including neutral whites/grays.
    (-) Subtracts neutral tones, rotating only pre-existing saturated colors.
    """
    # [HOOK 1]: RESTRICT PROCESS PASS-THROUGH ON INACTIVE CHANNELS OR OPACITY LOWER BOUNDS
    if img_pil is None or opacity <= 0.00:
        return img_pil

    # [HOOK 2]: SANITIZE CANVAS IMAGE LAYER STRUCTURE ENFORCING ALPHA SPACE ENVIRONMENT
    if img_pil.mode != "RGBA":
        img_pil = img_pil.convert("RGBA")

    # [HOOK 3]: DECONSTRUCT PILLOW CHANNELS ARRAYS STRAIGHT INTO INDEPENDENT MATRICES
    from PIL import ImageDraw
    w_canvas, h_canvas = img_pil.size
    r, g, b, a = img_pil.split()

    # Store original inbound angle before any quadrant mutation
    original_pipeline_angle = angle

    # [HOOK 4]: EVALUATE HUE WHEEL ROTATION COEFFICIENTS (HSV SPACE)
    if angle_shift == 0.0:
        # Neutral state: keep original RGB channels untouched
        transformed_layer = img_pil.copy()
    else:
        # Convert RGB channels into HSV chromatic space
        rgb_img = Image.merge("RGB", (r, g, b))
        hsv_img = rgb_img.convert("HSV")
        h_chan, s_chan, v_chan = hsv_img.split()

        # Map degrees [-360..360] into Pillow's 8-bit hue byte scale [0..255]
        hue_byte_shift = int(round((abs(angle_shift) % 360.0) / 360.0 * 255.0)) % 256
        h_shifted = h_chan.point(lambda p: (p + hue_byte_shift) % 256)

        if angle_shift > 0.0:
            # (+) POSITIVE POLARITY: Force hue tint onto ALL colors including neutral whites/grays
            # Boost low-saturation pixels so neutral tones visibly acquire the target hue
            s_forced = s_chan.point(lambda s: max(s, 180))
            shifted_rgb = Image.merge("HSV", (h_shifted, s_forced, v_chan)).convert("RGB")
        else:
            # (-) NEGATIVE POLARITY: Subtract neutral tones (keep native saturation intact)
            # Pixels with s ≈ 0 (black, gray, white) remain completely neutral
            shifted_rgb = Image.merge("HSV", (h_shifted, s_chan, v_chan)).convert("RGB")

        r2, g2, b2 = shifted_rgb.split()
        transformed_layer = Image.merge("RGBA", (r2, g2, b2, a))

    # [HOOK 5]: ACQUIRE TIMELINE CONVOY INTENTS FROM FREQUENCY POLARITIES VALUES
    is_global_flash = abs(angle) == 360.0
    is_negative_freq = frequency < 0.00
    abs_freq = abs(frequency)

    # [HOOK 6]: DISPATCH GRADIENT MASK CORE ARCHITECTURE (STROBOSCOPIC VS GEOMETRIC REGIMES)
    if is_global_flash:
        # --- STROBOSCOPIC MODE BLINKING FRAME MATRIX ---
        gradient_mask = Image.new("L", (w_canvas, h_canvas), int(wave_factor * 255))
        
    else:
        # --- GEOMETRIC SYSTEM CANVAS BOUNDS RESOLUTION ---
        diagonal_span = int(math.sqrt(w_canvas**2 + h_canvas**2))
        total_span = diagonal_span * 2
        raw_mask = Image.new("L", (total_span, total_span), 0)
        
        # Instantiate Pillow drawing context on oversized canvas
        draw_mask = ImageDraw.Draw(raw_mask)
        
        # --- [UNIFIED QUADRANT MATRIX LAW] ---
        # Determine horizontal vs vertical dominance based on [90 to 180[ and [270 to 360[
        norm_abs_global = abs(angle) % 360.0
        is_vertical_scan = (90.0 <= norm_abs_global < 180.0) or (270.0 <= norm_abs_global < 360.0)
        real_dim = h_canvas if is_vertical_scan else w_canvas
        
        # --- CONDITIONAL FORWARD LOGIC BRANCHES ROUTING LOOP ---
        if frequency == 0.00:
            # =================================================================
            # CASE 0: LIQUID AQUARIUM WAVE FILLING PATTERN
            # =================================================================
            left_edge = diagonal_span - (real_dim // 2)
            wave_front_width = int(wave_factor * real_dim)
            
            # Draw solid progressive rectangle expanding from left edge
            x0 = left_edge
            x1 = left_edge + wave_front_width
            draw_mask.rectangle([int(x0), 0, int(x1), total_span], fill=255)
                
        else:
            # --- EXTRACT COMPARTMENTS GRID DIMENSIONS (THE PORTIONS LAWS) ---
            frequency_steps = int(max(1, math.floor(abs_freq)))
            total_portions = frequency_steps + 1
            portion_width = max(10, int(real_dim / total_portions))
            convoy_total_length = total_portions * portion_width
            
            # Apply half-portion centering pre-offset for even portion counts
            if total_portions % 2 == 0:
                pre_offset_shift = -int(portion_width / 2)
            else:
                pre_offset_shift = 0

            # Anchor baseline coordinates to giant canvas center pivot
            center_origin_x = diagonal_span - (convoy_total_length // 2)

            # Identify highest active odd step index for confined rebound bounds
            last_active_step = 1
            for step in range(total_portions):
                if step % 2 == 1:
                    last_active_step = step

            # =================================================================
            # UNBUNDLED SWITCH/CASE PIPELINE PARADIGM
            # =================================================================
            if mode == 1:
                # -------------------------------------------------------------
                # CASE 1: FIXED STATIC BARYCENTER AUDITING POSITION
                # -------------------------------------------------------------
                master_translation = 0
                
                # Draw centered static active compartments
                for step in range(total_portions):
                    if step % 2 == 1:
                        x0 = center_origin_x + pre_offset_shift + (step * portion_width) + master_translation
                        x1 = x0 + portion_width
                        draw_mask.rectangle([int(x0), 0, int(x1), total_span], fill=255)

            elif mode == 2 and is_negative_freq:
                # -------------------------------------------------------------
                # CASE 2: SEAMLESS WRAPPING TRAIN LOOP CONTINUOUS ENGINE
                # -------------------------------------------------------------
                pattern_period = portion_width * 2
                master_translation = int(wave_factor * pattern_period)
                
                # Draw center block alongside left (-1) and right (+1) wrapping clones
                for step in range(total_portions):
                    if step % 2 == 1:
                        # Pattern 0: Center block
                        x0_p0 = center_origin_x + pre_offset_shift + (step * portion_width) + master_translation
                        x1_p0 = x0_p0 + portion_width
                        draw_mask.rectangle([int(x0_p0), 0, int(x1_p0), total_span], fill=255)
                        
                        # Pattern -1: Left wing backup block
                        x0_p_minus = x0_p0 - pattern_period
                        x1_p_minus = x0_p_minus + portion_width
                        draw_mask.rectangle([int(x0_p_minus), 0, int(x1_p_minus), total_span], fill=255)
                        
                        # Pattern +1: Right wing leading block
                        x0_p_plus = x0_p0 + pattern_period
                        x1_p_plus = x0_p_plus + portion_width
                        draw_mask.rectangle([int(x0_p_plus), 0, int(x1_p_plus), total_span], fill=255)

            elif mode == 2 and not is_negative_freq:
                # -------------------------------------------------------------
                # CASE 3: TRAIN POSITIVE CONVOY (TOTAL EVACUATION EXPLICIT EXIT)
                # -------------------------------------------------------------
                total_runway = int((real_dim + convoy_total_length) * 2.5)
                master_translation = int((wave_factor - 0.5) * total_runway)
                
                # Slide full convoy across the 2.5x safety runway
                for step in range(total_portions):
                    if step % 2 == 1:
                        x0 = center_origin_x + pre_offset_shift + (step * portion_width) + master_translation
                        x1 = x0 + portion_width
                        draw_mask.rectangle([int(x0), 0, int(x1), total_span], fill=255)

            elif mode == 3 and is_negative_freq:
                # -------------------------------------------------------------
                # CASE 4: SCAN NEGATIVE CONFINED DUO SPLIT TIMELINE
                # -------------------------------------------------------------
                if angle < 0.0:
                    # Normalize drawing angle to its positive Aller counterpart (30° or 120°)
                    abs_raw = abs(angle)
                    angle = abs_raw - 180.0 if abs_raw > 180.0 else abs_raw
                    
                    # Half-logo folding geometry: widths and runway scaled to half_dim
                    half_dim = real_dim // 2
                    local_portion_w = max(4, int(half_dim / total_portions))
                    local_convoy_len = total_portions * local_portion_w
                    local_pre_offset = -int(local_portion_w / 2) if total_portions % 2 == 0 else 0
                    
                    # Full rebound travel on both the outer logo edge and the center reflection axis
                    half_runway = half_dim + (local_portion_w * last_active_step)
                    master_translation_duo = int((wave_factor - 0.5) * half_runway)
                    
                    # Select anchor origin based on vertical vs horizontal quadrant dominance
                    if is_vertical_scan:
                        half_center_origin = diagonal_span - (half_dim // 2) - (local_convoy_len // 2)
                    else:
                        half_center_origin = diagonal_span + (half_dim // 2) - (local_convoy_len // 2)
                    
                    # Draw active half-logo convoy compartments
                    for step in range(total_portions):
                        if step % 2 == 1:
                            x0 = half_center_origin + local_pre_offset + (step * local_portion_w) + master_translation_duo
                            x1 = x0 + local_portion_w
                            draw_mask.rectangle([int(x0), 0, int(x1), total_span], fill=255)
                else:
                    # Standard positive angle confined rebound
                    validated_runway = real_dim + (portion_width * (last_active_step - 2))
                    master_translation_duo = int((wave_factor - 0.5) * validated_runway)
                    
                    # Draw confined convoy rebounding at half-band on logo edges
                    for step in range(total_portions):
                        if step % 2 == 1:
                            x0 = center_origin_x + pre_offset_shift + (step * portion_width) + master_translation_duo
                            x1 = x0 + portion_width
                            draw_mask.rectangle([int(x0), 0, int(x1), total_span], fill=255)

            elif mode == 3 and not is_negative_freq:
                # -------------------------------------------------------------
                # CASE 5: SCAN POSITIVE MATRIX CONVOY ENGINE
                # -------------------------------------------------------------
                norm_aller = angle % 360.0
                if norm_aller < 0:
                    norm_aller += 360.0
                
                # Evaluate movement axis strictly on [90 to 180[ and [270 to 360[
                local_is_vertical = (90.0 <= norm_aller < 180.0) or (270.0 <= norm_aller < 360.0)
                local_real_dim = h_canvas if local_is_vertical else w_canvas
                local_total_runway = int((local_real_dim + convoy_total_length) * 1.5)
                local_master_translation = int((wave_factor - 0.5) * local_total_runway)

                # Mutate angle during return phase for negative user inputs (Axis X / Axis Y mirror)
                if angle < 0.0:
                    if not is_return_trip:
                        abs_raw = abs(angle)
                        angle = abs_raw - 180.0 if abs_raw > 180.0 else abs_raw
                    else:
                        abs_raw = abs(angle)
                        base_val = abs_raw - 180.0 if abs_raw > 180.0 else abs_raw
                        angle = 180.0 - base_val

                # Invert translation vector on vertical return trip to prevent directional lock-up
                if original_pipeline_angle < 0.0 and is_return_trip:
                    if local_is_vertical:
                        local_master_translation = -local_master_translation

                # Draw full-traversing scan compartments
                for step in range(total_portions):
                    if step % 2 == 1:
                        x0 = center_origin_x + pre_offset_shift + (step * portion_width) + local_master_translation
                        x1 = x0 + portion_width
                        draw_mask.rectangle([int(x0), 0, int(x1), total_span], fill=255)

            else:
                # -------------------------------------------------------------
                # CASE 6: OVERFLOW PROFILE HARMONIZATION FALLBACK NODE
                # -------------------------------------------------------------
                total_runway = real_dim + convoy_total_length
                master_translation = int((wave_factor - 0.5) * total_runway)
                
                # Draw overflow bands aligned with dominant scan orientation
                for step in range(total_portions):
                    if step % 2 == 1:
                        x0 = center_origin_x + pre_offset_shift + (step * portion_width) + master_translation
                        x1 = x0 + portion_width
                        if is_vertical_scan:
                            draw_mask.rectangle([0, int(x0), total_span, int(x1)], fill=255)
                        else:
                            draw_mask.rectangle([int(x0), 0, int(x1), total_span], fill=255)

        # --- THE INVARIANT SYMMETRICAL CROP SHIELD ---
        # Rotate giant mask and extract centered logo bounding box
        if angle != 0.0:
            raw_mask = raw_mask.rotate(-angle, resample=Image.Resampling.BICUBIC, expand=False)
            gradient_mask = raw_mask.crop((
                diagonal_span - (w_canvas // 2),
                diagonal_span - (h_canvas // 2),
                diagonal_span + (w_canvas // 2) + (w_canvas % 2),
                diagonal_span + (h_canvas // 2) + (h_canvas % 2)
            ))
        else:
            gradient_mask = raw_mask.crop((
                diagonal_span - (w_canvas // 2),
                diagonal_span - (h_canvas // 2),
                diagonal_span + (w_canvas // 2) + (w_canvas % 2),
                diagonal_span + (h_canvas // 2) + (h_canvas % 2)
            ))

    # [HOOK 7]: THE ALPHA GRADIENT KALEIDOSCOPE SHIELD
    # Executes BEFORE threshold/alpha masking so pure scan bands are mirrored cleanly
    if mode == 3 and is_negative_freq and original_pipeline_angle < 0.0:
        from PIL import ImageOps
        draw_split = ImageDraw.Draw(gradient_mask)
        
        # Check reflection axis dominance
        norm_check = abs(original_pipeline_angle) % 360.0
        hook_is_vertical = (90.0 <= norm_check < 180.0) or (270.0 <= norm_check < 360.0)
        
        if not hook_is_vertical:
            # Horizontal scan -> Vertical reflection axis (Left/Right mirror)
            half_w = w_canvas // 2
            draw_split.rectangle([0, 0, max(0, half_w - 1), h_canvas], fill=0)
            mirrored_mask = ImageOps.mirror(gradient_mask)
        else:
            # Vertical scan -> Horizontal reflection axis (Top/Bottom flip)
            half_h = h_canvas // 2
            draw_split.rectangle([0, 0, w_canvas, max(0, half_h - 1)], fill=0)
            mirrored_mask = ImageOps.flip(gradient_mask)
        
        # Merge both halves and enforce strict binary threshold
        gradient_mask = ImageChops.lighter(gradient_mask, mirrored_mask)
        gradient_mask = gradient_mask.point(lambda p: 255 if p >= 128 else 0)

    # [HOOK 7.5]: EVALUATE AND INTERCEPT INTEGRATED LUMINANCE THRESHOLD SHIELDS
    if threshold > 0:
        grayscale_map = img_pil.convert("L")
        thresh_mask = grayscale_map.point(lambda p: 255 if p >= threshold else 0)
        final_thresh_mask = ImageChops.multiply(thresh_mask, a)
        gradient_mask = ImageChops.multiply(gradient_mask, final_thresh_mask)

    # [HOOK 8]: ATOMIC BLENDING EXECUTION GENERATING GRAPHIC COMPOSITE WIPE SHEET
    wipe_composite = Image.composite(transformed_layer, img_pil, gradient_mask)

    # [HOOK 9]: INTERPOLATE DRY MIX RATIOS AND DISPATCH COMPOSITED RESULTS UP PIPELINE
    if opacity < 1.00:
        return Image.blend(img_pil, wipe_composite, opacity)

    return wipe_composite

def render_hue_layer(img_pil, hue_opts, frame_idx=0, total_frames=60):
    """
    ===========================================================================
    STEP 1.4: ATOMIC HUE COLOR WHEEL LAYER ENCAPSULATION
    ===========================================================================
    Routes hue rotation parameters straight into the decoupled space-time clock
    matrix drivers. Standardizes velocity perceptions across kinetic models.
    """
    # [GUARD]: Bypass processing if source image or options dictionary is invalid
    if img_pil is None or not isinstance(hue_opts, dict):
        return img_pil

    # Extract target mode and abort early if disabled (mode 0)
    h_mode = int(float(hue_opts.get("mode", 0)))
    if h_mode <= 0:
        return img_pil

    # Extract atomic parameters from options payload
    h_angle_shift = float(hue_opts.get("angle_shift", 0.0))
    h_threshold = int(float(hue_opts.get("threshold", 0)))
    h_opacity = float(hue_opts.get("opacity", 1.00))
    h_angle = float(hue_opts.get("angle", 0.0))
    h_speed = float(hue_opts.get("speed", 1.00))
    h_frequency = float(hue_opts.get("frequency", 1.00))

    # Compute normalized timeline progress ratio [0.0 -> 1.0[
    frames_ref = float(max(1, total_frames))
    progress_ratio = frame_idx / frames_ref

    active_angle_shift = h_angle_shift
    is_global_flash = abs(h_angle) == 360.0

    # --- MODE 1: STATIC FOOTPRINT ---
    if h_mode == 1:
        # Full 1.00 intensity for 360° global rotation, centered 0.50 footprint for geometric bands
        wave_factor = 1.00 #if is_global_flash else 0.50

    # --- MODES 2, 3, 4: DYNAMIC TIMELINE ENGINES ---
    elif h_mode in (2, 3, 4):
        if is_global_flash:
            if h_frequency == 0.00:
                if h_mode == 3:
                    # Scan 0.00 (Filling): Smooth linear 0% -> 100% -> 0%
                    cy = (progress_ratio * max(1.0, round(h_speed))) % 1.00
                    wave_factor = (cy * 2.0) if cy < 0.5 else (2.0 - cy * 2.0)
                else:
                    # Train 0.00 (Filling): Linear 0% -> 100% ramp then instant reset to 0%
                    linear_p = (frame_idx / max(1.0, float(total_frames - 1))) if total_frames > 1 else 0.0
                    wave_factor = min(1.00, linear_p * max(0.1, h_speed))
            elif h_frequency > 0.00:
                pulses = max(1.00, round(h_frequency * max(1.00, h_speed)))
                phase = (progress_ratio * pulses) % 1.00
                if h_mode == 3:
                    # Scan (+) (Terminus): Smooth 0% -> 100% -> 0% with brief neutral pause at 0%
                    if phase < 0.80:
                        sub = phase / 0.80
                        wave_factor = (sub * 2.0) if sub < 0.5 else (2.0 - sub * 2.0)
                    else:
                        wave_factor = 0.00
                else:
                    # Train (+) (Terminus): Linear 0% -> 100% ramp, hard reset, brief pause at 0%
                    wave_factor = min(1.00, phase / 0.75) if phase < 0.75 else 0.00
            else:
                pulses = max(1.00, round(abs(h_frequency) * max(1.00, h_speed)))
                if h_mode == 3:
                    # Scan (-) (Seamless): Confined smooth wave between 35% and 100% (never reaches 0%)
                    osc = (1.0 - math.cos(progress_ratio * pulses * 2.0 * math.pi)) / 2.0
                    wave_factor = 0.35 + (0.65 * osc)
                else:
                    # Train (-) (Seamless): Continuous 0% -> 100% ramp + instant snap reset (no pause)
                    wave_factor = (progress_ratio * pulses) % 1.00

            if h_angle == -360.0:
                wave_factor = 1.00 - wave_factor
        else:
            if h_mode == 3:
                # =============================================================
                # THE UNIFIED RECTILINEAR SCAN TIMELINE ENGINE
                # =============================================================
                quantized_cycles = max(1.0, float(round(max(0.1, h_speed))))
                scan_progress = (progress_ratio * quantized_cycles) % 1.00
                
                # Split cycle symmetrically into Aller (0.0 -> 0.5) and Retour (0.5 -> 1.0)
                if scan_progress < 0.5:
                    wave_factor = scan_progress * 2.0
                    is_return_trip = False
                else:
                    wave_factor = 2.0 - (scan_progress * 2.0)
                    is_return_trip = True
                
                # Direct return prevents downstream duplicate compositing leaks
                return apply_hue_distortion(
                    img_pil=img_pil, angle_shift=h_angle_shift, threshold=h_threshold, opacity=h_opacity,
                    angle=h_angle, frequency=h_frequency, wave_factor=wave_factor, 
                    mode=h_mode, is_return_trip=is_return_trip
                )
            elif h_mode == 2 and h_frequency < 0.00:
                # Mode 2 Negative Frequency: Seamless wrapping train loop
                wave_factor = ((frame_idx / 60.0) * max(0.1, h_speed)) % 1.00
            elif h_mode == 2 and h_frequency == 0.00:
                # Mode 2 Zero Frequency: Aquarium liquid progressive filling
                linear_progress = (frame_idx / 59.0) if total_frames > 1 else 0.0
                wave_factor = min(1.00, linear_progress * max(0.1, h_speed))
            else:
                # Mode 2 Positive Frequency: Standard total evacuation loop
                wave_factor = (progress_ratio * max(0.1, h_speed)) % 1.00

        # --- MODE 4: OVERFLOW ASYMMETRIC DOUBLE-PHASE TIMELINE ---
        if h_mode == 4:
            if progress_ratio < 0.5:
                # Phase 1: Linear forward build-up with primary hue angle shift
                wave_factor = progress_ratio * 2.0
                active_angle_shift = h_angle_shift
            else:
                # Phase 2: Harmonic return with inverted hue shift polarity
                wave_factor = (1.0 + math.cos((progress_ratio - 0.5) * 2.0 * math.pi)) / 2.0
                active_angle_shift = -h_angle_shift
                h_frequency = 0.00
                
            # Reverse polarities if angle is strictly -360°
            if h_angle == -360.0:
                wave_factor = 1.00 - wave_factor
                active_angle_shift = -active_angle_shift
    else:
        wave_factor = 0.00

    # Dispatch computed wave state into the geometric distortion matrix
    return apply_hue_distortion(
        img_pil=img_pil,
        angle_shift=active_angle_shift,
        threshold=h_threshold,
        opacity=h_opacity,
        angle=h_angle,
        frequency=h_frequency,
        wave_factor=wave_factor,
        mode=h_mode
    )

def calculate_pulse_scale(pulse_opts, frame_idx=0, total_frames=30):
    """
    ===========================================================================
    STEP 2.1: PULSE SCALE MATHEMATICAL INTERPOLATOR
    ===========================================================================
    Computes the precise kinetic proportional magnification scale multiplier factor 
    tracking the master clock timeline across 4 synchronized specialized wave states.
    Returns a float factor anchor (where 1.00 represents raw restful static bounds).
    """
    if not isinstance(pulse_opts, dict):
        return 1.0

    p_mode = pulse_opts.get("mode", 0)
    if p_mode == 0:
        return 1.0

    p_factor = float(pulse_opts.get("factor", 1.00))
    p_speed = float(pulse_opts.get("speed", 1.00))
    
    # Establish total frames baseline safety to prevent dividing by zero errors
    frames_ref = float(max(1, total_frames))
    amplitude = p_factor - 1.00
    current_scale = 1.0

    if p_mode == 1:
        # Mode 1: Pure Static Scale Offset Frame
        current_scale = p_factor
    elif p_mode == 4:
        # Mode 4: Kinetic Asynchronous Heartbeat Jolt (Sinusoidal attenuation curve)
        period = 2.0 * math.pi
        cycle_time = (frame_idx / frames_ref) * period
        if cycle_time < (period * 0.8):
            pulse_wave = math.sin((cycle_time / 0.8) * 2.0) * math.exp(-3.0 * (cycle_time / (period * 0.8)))
            current_scale = 1.0 + (amplitude * pulse_wave)
        else:
            current_scale = 1.0
    else:
        # Mode 2 & Mode 3: Symmetrical Cyclic Waveforms Tracking Master Time Clocks
        cycle = (frame_idx / frames_ref) * (2 * math.pi)
        if p_mode == 2:
            # Mode 2: Simple Continuous Throbbing Loop
            current_scale = 1.0 + (amplitude * ((1.0 - math.cos(cycle)) / 2.0))
        elif p_mode == 3:
            # Mode 3: Fluid Respiratory Breathing Wave
            current_scale = 1.0 + (amplitude * math.sin(cycle))

    return current_scale

def calculate_rotation_angle(rotation_opts, frame_idx=0, total_frames=60, current_spin_state=None):
    """
    ===========================================================================
    ROTATION, SPIN AND OSCILLATION ANGLE CALCULATOR
    ===========================================================================
    Computes the precise angular rotation tilt with clock pace tracking.
    SPIN engine with variable inertia mapped directly onto the angle parameter bounds.
    """
    if not isinstance(rotation_opts, dict):
        return 0.0

    rot_mode = int(float(rotation_opts.get("mode", 0)))
    if rot_mode == 0:
        return 0.0

    rot_angle = float(rotation_opts.get("angle", 0.0))
    rot_speed = float(rotation_opts.get("speed", 1.00))
    rot_freq = float(rotation_opts.get("frequency", 1.0))

    if rot_mode == 1:
        # Mode 1: Static angular tilt locked to the target slider value
        return rot_angle

    if rot_mode == 2:
        if rot_freq > 0.0:
            # =================================================================
            # MODE OSCILLATION: QUANTIZED RATIO PERFECT TIMELINE LOOP
            # =================================================================
            # Establish dynamic total frames safety to protect dividing tasks
            frames_ref = float(max(1, total_frames))
            
            # Normalizes the progress ratio from 0.0 to strictly near 1.0
            progress_ratio = frame_idx / frames_ref
            
            # Cycle Quantization for harmonic oscillation
            # I had to force the frequency wave multiplier to round to the nearest whole integer
            # cycle over the calculated frame pool duration. This guarantees that the 
            # sin() function will land on an exact multiple of PI at the final frame of the cycle.
            quantized_cycles = max(1.0, round(rot_freq * rot_speed))
            
            # Execute continuous periodic sinusoidal waves tracking full cycles
            return rot_angle * math.sin(progress_ratio * quantized_cycles * (2 * math.pi))
        else:
            # =================================================================
            # MODE SPIN: ACCELERATION / DECELERATION INERTIA ENGINE
            # =================================================================
            # Mapped to a state persistence dictionary to mutate values smoothly
            if current_spin_state is None:
                return 0.0
                
            return current_spin_state.get("current_angle", 0.0)

    return 0.0

def render_contour_line(img_pil, line_opts, max_padding, scaled_w, scaled_h, frame_idx=0):
    """
    ===========================================================================
    OUTLINE GEOMETRY FILTERS (EXTRA OUTER LINE)
    ===========================================================================
    Extracts the tight opaque bounding box of the logo and dispatches shape generation.
    """
    if img_pil is None or not isinstance(line_opts, dict):
        return img_pil

    l_mode = int(float(line_opts.get("mode", 0)))
    if l_mode <= 0:
        return img_pil

    l_size = int(float(line_opts.get("size", 3)))
    l_distance = int(float(line_opts.get("distance", 0)))
    l_color = line_opts.get("color", (255, 255, 255))
    l_pure = bool(int(float(line_opts.get("pure_shape", 0))))

    if l_size <= 0:
        return img_pil

    padded_w, padded_h = img_pil.size

    # Extract tight bounding box of visible opaque pixels
    alpha_chan = img_pil.split()[3]
    tight_bbox = alpha_chan.getbbox()
    if tight_bbox is None:
        return img_pil

    bx0, by0, bx1, by1 = tight_bbox
    cropped_logo = img_pil.crop(tight_bbox)

    # Dispatch shape generator
    if l_mode == 1:
        bordered_logo = draw_outer_rectangle_pil(cropped_logo, l_color, l_size, l_distance, pure_shape=l_pure)
    elif l_mode == 2:
        bordered_logo = draw_outer_ellipse_pil(cropped_logo, l_color, l_size, l_distance, pure_shape=l_pure)
    elif l_mode == 3:
        bordered_logo = draw_outer_silhouette_pil(cropped_logo, l_color, l_size, l_distance, pure_shape=l_pure)
    elif l_mode == 4:
        bordered_logo = draw_outer_diamond_pil(cropped_logo, l_color, l_size, l_distance, pure_shape=l_pure)
    else:
        return img_pil

    bw, bh = bordered_logo.size
    center_x = (bx0 + bx1) // 2
    center_y = (by0 + by1) // 2
    paste_x = center_x - (bw // 2)
    paste_y = center_y - (bh // 2)

    final_w = max(padded_w, bw + 20)
    final_h = max(padded_h, bh + 20)
    if final_w > padded_w or final_h > padded_h:
        res = Image.new("RGBA", (final_w, final_h), (0, 0, 0, 0))
        orig_offset_x = (final_w - padded_w) // 2
        orig_offset_y = (final_h - padded_h) // 2
        res.paste(bordered_logo, (paste_x + orig_offset_x, paste_y + orig_offset_y), bordered_logo)
        return res

    res = Image.new("RGBA", (padded_w, padded_h), (0, 0, 0, 0))
    res.paste(bordered_logo, (paste_x, paste_y), bordered_logo)
    return res

def render_glow_layer(img_pil, glow_opts, frame_idx=0):
    """
    ===========================================================================
    OUTER LIGHTING FILTERS (GLOW MODULE)
    ===========================================================================
    Generates a smooth, diffused Gaussian blur aura bloom overlay surrounding 
    the active alpha boundaries channels of the composite target image.
    Supports a 60 FPS 4-phase kinetic time-shaping timeline driven by speed
    and frequency sliders to execute 5 distinct structural blending profiles.
    """
    if img_pil is None or not isinstance(glow_opts, dict):
        return img_pil

    g_mode = int(float(glow_opts.get("mode", 0)))
    if g_mode <= 0:
        return img_pil

    base_size = int(float(glow_opts.get("size", 15)))
    base_opacity = int(float(glow_opts.get("opacity", 200)))
    r1, g1, b1 = parse_rgb(str(glow_opts.get("color", "255,255,255")), (255, 255, 255))

    # --- KINETIC BICOLOR / MONOCHROME INTERVAL INTERPOLATOR ENGINE (MODE 2) ---
    if g_mode == 2:
        t = frame_idx / 60.0  # Rigid 60 FPS base timeline synchronization clock
        speed_hz = float(glow_opts.get("speed", 1.0))
        freq_val = float(glow_opts.get("frequency", 0.0))
        
        # Master angular tracking loop completing 1 full cycle every (1.0 / speed) seconds
        cycle = (t * speed_hz * (2 * math.pi)) % (2 * math.pi)
        
        # Primary counter-phased sine waves drivers
        sin_raw = math.sin(cycle)
        
        # Extract operational behaviors metrics from absolute values mapping triggers
        abs_freq = abs(freq_val)
        
        if freq_val == 0.0:
            # =================================================================
            # SCENARIO 3: PERFECT EQUAL ALTERNATION (EXTINCTION NEUTRAL 50/50)
            # =================================================================
            # Symmetrically splits the 60 frames timeline into identical quadrants:
            # 20fr Active Color 1 -> 10fr Dark -> 20fr Active Color 2 -> 10fr Dark
            c1_intensity = max(0.0, sin_raw)
            c2_intensity = max(0.0, -sin_raw)
            cur_opacity = int(base_opacity * max(c1_intensity, c2_intensity))
            
        elif freq_val < 0.0:
            # =================================================================
            # CÔTÉ GAUCHE (FUSION BLOCKS - PURPLE SPECTRUM OVERLAPPING)
            # =================================================================
            # Global opacity is sustained to allow safe pixel interpolation.
            c1_base = max(0.0, sin_raw)
            c2_base = max(0.0, -sin_raw)
            
            if abs_freq <= 1.0:
                # -------------------------------------------------------------
                # SCENARIO 2: SUBTLE STANDARD FUSION (Ex: -1.0 to -0.1)
                # -------------------------------------------------------------
                # Color 1 (20fr) -> Gradual Mauve Blend (10fr) -> Color 2 (20fr)
                shape_pow = 1.0 + (abs_freq * 1.5)
                c1_intensity = math.pow(c1_base, shape_pow) if sin_raw > 0 else math.pow((sin_raw + 1.0), 1.0 / shape_pow) - 1.0
                c2_intensity = math.pow(c2_base, shape_pow) if sin_raw < 0 else math.pow((-sin_raw + 1.0), 1.0 / shape_pow) - 1.0
                c1_intensity = max(0.0, c1_intensity)
                c2_intensity = max(0.0, c2_intensity)
            else:
                # -------------------------------------------------------------
                # SCENARIO 1: FUSION FLASH LONG / EXTINCTION SHORT (Ex: -2.0)
                # -------------------------------------------------------------
                # Stretches core colors up, crushing the mix phase into a fast flash.
                shape_pow = 1.0 + ((abs_freq - 1.0) * 4.0)
                c1_intensity = math.pow((sin_raw + 1.0) / 2.0, 1.0 / shape_pow)
                c2_intensity = math.pow((-sin_raw + 1.0) / 2.0, 1.0 / shape_pow)
                
            cur_opacity = base_opacity
            
        else:
            # =================================================================
            # CÔTÉ DROIT (EXTINCTION BLOCKS - BLACK CUTS SEPARATION)
            # =================================================================
            # Forces individual channels to remain strictly isolated by black states.
            if freq_val <= 1.0:
                # -------------------------------------------------------------
                # SCENARIO 4: EXTINCTION FLASH LONG / NOIR SHORT (Ex: 0.1 to 1.0)
                # -------------------------------------------------------------
                # Inflates time scales up, dropping down instantly via a sharp dark cut.
                shape_pow = 1.0 + (freq_val * 3.0)
                c1_intensity = math.pow(max(0.0, sin_raw), 1.0 / shape_pow)
                c2_intensity = math.pow(max(0.0, -sin_raw), 1.0 / shape_pow)
                cur_opacity = int(base_opacity * max(c1_intensity, c2_intensity))
            else:
                # -------------------------------------------------------------
                # SCENARIO 5: EXTINCTION LONG / FLASH SHORT (Ex: 2.0 STROBE)
                # -------------------------------------------------------------
                # Compresses active illumination. Aura stays dead dark most of the cycle.
                shape_pow = 1.0 + ((freq_val - 1.0) * 4.0)
                c1_intensity = math.pow(max(0.0, sin_raw), shape_pow)
                c2_intensity = math.pow(max(0.0, -sin_raw), shape_pow)
                cur_opacity = int(base_opacity * max(c1_intensity, c2_intensity))

        # --- DYNAMIC COLOR MIXING ARRANGEMENT MATRIX ---
        total_int = c1_intensity + c2_intensity
        r2, g2, b2 = parse_rgb(str(glow_opts.get("color_2", f"{r1},{g1},{b1}")), (r1, g1, b1))
        
        if total_int > 0.0:
            # Re-normalize variables vectors to prevent any math luminance leaks
            cur_r = int((r1 * c1_intensity + r2 * c2_intensity) / total_int)
            cur_g = int((g1 * c1_intensity + g2 * c2_intensity) / total_int)
            cur_b = int((b1 * c1_intensity + b2 * c2_intensity) / total_int)
        else:
            cur_r, cur_g, cur_b = r1, g1, b1
            
        cur_color = (max(0, min(255, cur_r)), max(0, min(255, cur_g)), max(0, min(255, cur_b)))
        cur_size = base_size
    else:
        # Mode 1: Restful static layout signature mode
        cur_color = (r1, g1, b1)
        cur_opacity = base_opacity
        cur_size = base_size

    # --- PILLOW MASK GENERATION & FINAL COMPOSITING DISPATCH ---
    if cur_size > 0 and cur_opacity > 0:
        return create_glow_effect(img_pil, cur_color, cur_size, cur_opacity)

    return img_pil

def render_slice_layer(img_pil, slice_opts, frame_idx=0):
    """
    ===========================================================================
    STEP 5: LOGO SLICE DISTORTION FILTER LAYER
    ===========================================================================
    Manages dynamic temporal ticker frames synchronization based on speed (ms),
    providing fractional lerp_t progress for smooth negative-intensity drift.
    """
    if img_pil is None or not isinstance(slice_opts, dict):
        return img_pil

    s_mode = int(float(slice_opts.get("mode", 0)))
    if s_mode <= 0:
        return img_pil

    s_speed_ms = max(10.0, float(slice_opts.get("speed", 80.0)))
    elapsed_ms = frame_idx * (1000.0 / 60.0)
    
    # Compute integer step and fractional progress [0.0 -> 1.0[ inside current interval
    exact_step = elapsed_ms / s_speed_ms
    tick_step = int(exact_step)
    lerp_t = exact_step - tick_step

    if s_mode in (1, 3):
        # Static footprint
        s_seed = 42
        s_seed_next = None
        lerp_t = 0.0
    else:
        # Animated clock ticking at s_speed_ms
        s_seed = 1000 + tick_step
        s_seed_next = 1000 + tick_step + 1

    return apply_slice_distortion(
        img_pil=img_pil,
        intensity=int(float(slice_opts.get("intensity", 12))),
        slice_count=int(float(slice_opts.get("count", 8))),
        angle=float(slice_opts.get("angle", 0.0)),
        mode=s_mode,
        seed=s_seed,
        seed_next=s_seed_next,
        lerp_t=lerp_t
    )

def render_tv_static_layer(img_pil, static_opts, frame_idx=0):
    """
    ===========================================================================
    STEP 6: TV STATIC ANALOG NOISE GRAIN LAYER
    ===========================================================================
    Stamps an overlay layer of colored snow grain artifacts over the logo.
    """
    if img_pil is None or not isinstance(static_opts, dict):
        return img_pil

    s_mode = int(float(static_opts.get("mode", 0)))
    if s_mode <= 0:
        return img_pil

    s_speed_ms = max(10.0, float(static_opts.get("speed", 50.0)))
    tick_step = int((frame_idx * (1000.0 / 60.0)) / s_speed_ms)
    s_seed = 99 if s_mode == 1 else (5000 + tick_step)
    s_color = parse_rgb(str(static_opts.get("color", "255,255,255")), (255, 255, 255))
    
    res = generate_fast_tv_static(
        img_pil, 
        density=float(static_opts.get("density", 0.5)), 
        opacity=int(float(static_opts.get("opacity", 180))), 
        color=s_color,
        seed=s_seed
    )
    return res

def apply_spatial_vibe_layer(img_pil, vibe_opts, frame_idx=0):
    """
    ===========================================================================
    STEP 7: SPATIAL HIGH-FREQUENCY VIBRATION (JITTER) LAYER
    ===========================================================================
    Displaces the target layer pixels randomly according to vibe intensity and speed.
    """
    if img_pil is None or not isinstance(vibe_opts, dict):
        return img_pil

    v_mode = int(float(vibe_opts.get("mode", 0)))
    v_int = int(float(vibe_opts.get("intensity", 0)))
    if v_mode <= 0 or v_int <= 0:
        return img_pil

    v_speed_ms = max(10.0, float(vibe_opts.get("speed", 30.0)))
    if v_mode == 1:
        rng = random.Random(42)
    else:
        tick_step = int((frame_idx * (1000.0 / 60.0)) / v_speed_ms)
        rng = random.Random(9000 + tick_step)

    dx = rng.randint(-v_int, v_int)
    dy = rng.randint(-v_int, v_int)

    if dx == 0 and dy == 0:
        return img_pil

    shifted = Image.new("RGBA", img_pil.size, (0, 0, 0, 0))
    shifted.paste(img_pil, (dx, dy))
    return shifted

def generate_background_mosaic(canvas_w, canvas_h, mosaic_items, mosaic_opts, fallback_rgb=(0, 0, 0), coord_scale=1.0, src_cache=None, fast_preview=False, default_bg_pil=None):
    """
    ===========================================================================
    CORE BACKGROUND MOSAIC COMPOSITOR ENGINE (PIE / DONUT / BANDS / GRID)
    ===========================================================================
    Features automatic visible-screen arc detection around custom anchor points,
    negative-angle mirror symmetry, 0-15 polygon/chevron geometry, and per-slice
    image rotation/zoom/crop framing.
    """
    from PIL import ImageDraw

    # Base canvas uses default wallpaper if provided (visible outside polygonal Pie frames), else fallback_rgb
    if default_bg_pil is not None:
        base_canvas = default_bg_pil.convert("RGBA").resize((canvas_w, canvas_h), Image.Resampling.BILINEAR if fast_preview else Image.Resampling.LANCZOS)
    else:
        base_canvas = Image.new("RGBA", (canvas_w, canvas_h), fallback_rgb + (255,))

    hit_map = Image.new("L", (canvas_w, canvas_h), 0)

    count = len(mosaic_items)
    if count == 0:
        return base_canvas.convert("RGB"), hit_map

    m_mode = int(float(mosaic_opts.get("mode", 0)))
    raw_angle = float(mosaic_opts.get("angle", 0.0))
    is_symmetric = (raw_angle < 0.0)
    m_angle = abs(raw_angle) % 360.0
    m_poly = max(0, min(15, int(float(mosaic_opts.get("polygon", 0)))))
    m_center_ratio = max(0, min(50, int(float(mosaic_opts.get("center_ratio", 25)))))
    m_border_size = max(0, int(round(float(mosaic_opts.get("border_size", 0)) * coord_scale)))
    m_border_color = mosaic_opts.get("border_color", (255, 255, 255)) + (255,)
    raw_feather = int(round(float(mosaic_opts.get("feather", 0)) * coord_scale))
    m_feather = 0 if fast_preview else raw_feather

    default_cx, default_cy = canvas_w / 2.0, canvas_h / 2.0
    cx = float(mosaic_opts.get("origin_x", default_cx))
    cy = float(mosaic_opts.get("origin_y", default_cy))
    diag = math.sqrt(canvas_w**2 + canvas_h**2) * 1.5
    draw_hit = ImageDraw.Draw(hit_map)

    # Collects (src_layer_rgb, raw_mask_l) pairs for bleed-free normalized alpha blending
    blend_slices = []
    divider_segments = []
    divider_polygons = []
    divider_clip_mask = None

    def apply_mask_feather(mask_l):
        """Applies (+) GaussianBlur or (-) linear BoxBlur edge feathering."""
        if m_feather > 0:
            return mask_l.filter(ImageFilter.GaussianBlur(m_feather))
        if m_feather < 0:
            return mask_l.filter(ImageFilter.BoxBlur(abs(m_feather)))
        return mask_l

    # Helper to build a closed polygon point list for shapes 0..15 around (px, py)
    def build_shape_polygon(px, py, radius_px, rot_deg, sides):
        rad_rot = math.radians(rot_deg)
        pts = []
        if sides == 0:
            # Smooth circle (72 segments)
            for s in range(72):
                a = rad_rot + (2.0 * math.pi * s / 72.0)
                pts.append((px + radius_px * math.cos(a), py + radius_px * math.sin(a)))
        elif sides == 1:
            # Half-circle (D-shape) centered around (px, py) so outer Donut slices wrap 360° around both flat and curved edges
            shift_cx = px - (radius_px * 0.42 * math.cos(rad_rot))
            shift_cy = py - (radius_px * 0.42 * math.sin(rad_rot))
            for s in range(37):
                a = rad_rot - (math.pi / 2.0) + (math.pi * s / 36.0)
                pts.append((shift_cx + radius_px * math.cos(a), shift_cy + radius_px * math.sin(a)))
        elif sides == 2:
            # Pointed Lens / Eye shape (2 sharp tips along rot_deg and rot_deg + 180°)
            for s in range(48):
                t = (2.0 * math.pi * s) / 48.0
                r_local = radius_px * (0.62 + 0.48 * abs(math.cos(t)))
                a = rad_rot + t
                pts.append((px + r_local * math.cos(a), py + r_local * math.sin(a)))
        else:
            # Regular N-sided polygon (3=Triangle, 4=Square, 6=Hexagon, 8=Octagon...)
            offset_ang = math.pi / sides if sides % 2 == 0 else 0.0
            for k in range(sides):
                a = rad_rot + offset_ang + (2.0 * math.pi * k / sides)
                pts.append((px + radius_px * math.cos(a), py + radius_px * math.sin(a)))
        return pts

    # Helper to render a single button's background framed with rotation, zoom & offset
    def render_framed_source(item):
        layer = Image.new("RGBA", (canvas_w, canvas_h), fallback_rgb + (255,))
        img_path = item.get("full_path")
        if img_path and os.path.exists(img_path) and not os.path.isdir(img_path):
            try:
                cache_key = (img_path, canvas_w, canvas_h)
                if src_cache is not None and cache_key in src_cache:
                    src = src_cache[cache_key]
                else:
                    raw_src = Image.open(img_path).convert("RGBA")
                    base_cover = max(canvas_w / max(1, raw_src.width), canvas_h / max(1, raw_src.height))
                    pre_w = max(1, int(round(raw_src.width * base_cover)))
                    pre_h = max(1, int(round(raw_src.height * base_cover)))
                    src = raw_src.resize((pre_w, pre_h), Image.Resampling.LANCZOS)
                    if src_cache is not None:
                        src_cache[cache_key] = src

                zoom = max(0.10, float(item.get("zoom", 1.0)))
                rot = float(item.get("rotation", 0.0))
                target_w = max(1, int(round(src.width * zoom)))
                target_h = max(1, int(round(src.height * zoom)))
                resample_filter = Image.Resampling.BILINEAR if fast_preview else Image.Resampling.LANCZOS
                resized = src.resize((target_w, target_h), resample_filter)

                if rot != 0.0:
                    resized = resized.rotate(-rot, resample=Image.Resampling.BICUBIC, expand=True)

                rw, rh = resized.size
                off_x = int(round(float(item.get("offset_x", 0)) * coord_scale))
                off_y = int(round(float(item.get("offset_y", 0)) * coord_scale))
                paste_x = ((canvas_w - rw) // 2) + off_x
                paste_y = ((canvas_h - rh) // 2) + off_y
                layer.paste(resized, (paste_x, paste_y), resized)
            except Exception:
                pass
        return layer

    # =========================================================================
    # MODE 1 & MODE 2: PIE (CIRCULAR/POLYGONAL) AND DONUT (RING + POLYGON HUB)
    # =========================================================================
    if m_mode in (1, 2):
        has_hub = (m_mode == 2 and count >= 2 and m_center_ratio > 0)
        outer_count = (count - 1) if has_hub else count

        # Auto-detect the exact visible angular arc outside the hub polygon perimeter
        hub_r_check = (min(canvas_w, canvas_h) * (m_center_ratio / 100.0)) if has_hub else 0.0
        if has_hub:
            # Sample the actual polygon perimeter + 4px outward margin to find every visible exterior contact angle
            poly_probe = build_shape_polygon(cx, cy, hub_r_check + 4.0, m_angle, m_poly)
            # Subdivide polygon edges into 360 dense perimeter points
            dense_pts = []
            n_p = len(poly_probe)
            for idx_p in range(n_p):
                xA, yA = poly_probe[idx_p]
                xB, yB = poly_probe[(idx_p + 1) % n_p]
                steps_edge = max(1, int(math.hypot(xB - xA, yB - yA) / 3.0))
                for st_e in range(steps_edge):
                    t_e = st_e / steps_edge
                    dense_pts.append((xA + (xB - xA) * t_e, yA + (yB - yA) * t_e))

            # Map each visible perimeter point to its angle [0..359] around (cx, cy)
            visible_bins = [False] * 360
            for px, py in dense_pts:
                if 0.0 <= px < canvas_w and 0.0 <= py < canvas_h:
                    ang_deg = int(round(math.degrees(math.atan2(py - cy, px - cx)))) % 360
                    # Mark a small ±3° neighborhood so continuous polygon sides never leave 1° gaps
                    for off_d in range(-3, 4):
                        visible_bins[(ang_deg + off_d) % 360] = True

            if all(visible_bins) or not any(visible_bins):
                auto_start, auto_spread = m_angle, 360.0
            else:
                best_start_idx = 0
                best_len = 0
                for i in range(360):
                    if visible_bins[i] and not visible_bins[(i - 1) % 360]:
                        cur_len = 0
                        while cur_len < 360 and visible_bins[(i + cur_len) % 360]:
                            cur_len += 1
                        if cur_len > best_len:
                            best_len = cur_len
                            best_start_idx = i
                auto_start = float(best_start_idx)
                auto_spread = float(best_len)
        else:
            # Pie mode (no hub): check if anchor (cx, cy) sits on an edge or corner
            edge_tol = 4.0
            if cx <= edge_tol and cy <= edge_tol:
                auto_start, auto_spread = 0.0, 90.0
            elif cx >= canvas_w - edge_tol and cy <= edge_tol:
                auto_start, auto_spread = 90.0, 90.0
            elif cx >= canvas_w - edge_tol and cy >= canvas_h - edge_tol:
                auto_start, auto_spread = 180.0, 90.0
            elif cx <= edge_tol and cy >= canvas_h - edge_tol:
                auto_start, auto_spread = 270.0, 90.0
            elif cy >= canvas_h - edge_tol:
                auto_start, auto_spread = 180.0, 180.0
            elif cy <= edge_tol:
                auto_start, auto_spread = 0.0, 180.0
            elif cx <= edge_tol:
                auto_start, auto_spread = 270.0, 180.0
            elif cx >= canvas_w - edge_tol:
                auto_start, auto_spread = 90.0, 180.0
            else:
                auto_start, auto_spread = m_angle, 360.0

        # Build true bilateral mirror symmetry when Split Angle is negative
        ordered_indices = list(range(outer_count))
        if is_symmetric and outer_count >= 3:
            left_side, right_side = [], []
            if outer_count % 2 == 0:
                # Even count (e.g. 4: [0.5, 2, 1, 1]): item 0 at axis, item 1 opposite (180°), others mirrored
                opposite_item = [1]
                remaining = list(range(2, outer_count))
                for pos, idx_val in enumerate(remaining):
                    (right_side.append(idx_val) if pos % 2 == 0 else left_side.insert(0, idx_val))
                ordered_indices = left_side + [0] + right_side + opposite_item
            else:
                # Odd count (e.g. 3 or 5): item 0 at axis, all remaining mirrored left/right
                for pos, idx_val in enumerate(range(1, outer_count)):
                    (right_side.append(idx_val) if pos % 2 == 0 else left_side.insert(0, idx_val))
                ordered_indices = left_side + [0] + right_side

        # Optional outer polygonal frame mask for Pie mode (m_mode == 1 and m_poly > 0)
        pie_outer_frame_mask = None
        pie_outer_pts = None
        if m_mode == 1 and m_poly > 0:
            scale_ratio = max(0.05, m_center_ratio / 35.0)
            frame_radius = (min(canvas_w, canvas_h) * 0.5) * scale_ratio
            pie_outer_pts = build_shape_polygon(cx, cy, frame_radius, m_angle, m_poly)
            pie_outer_frame_mask = Image.new("L", (canvas_w, canvas_h), 0)
            ImageDraw.Draw(pie_outer_frame_mask).polygon(pie_outer_pts, fill=255)
            if m_poly == 1:
                auto_start = (m_angle - 90.0) % 360.0
                auto_spread = 180.0

        if outer_count == 1:
            src_layer = render_framed_source(mosaic_items[0])
            if pie_outer_frame_mask is not None:
                #base_canvas = Image.composite(src_layer, base_canvas, apply_mask_feather(pie_outer_frame_mask))
                blend_slices.append((src_layer.convert("RGB"), pie_outer_frame_mask))
                draw_hit.polygon(pie_outer_pts, fill=1)
            else:
                base_canvas = src_layer
                draw_hit.rectangle([0, 0, canvas_w, canvas_h], fill=1)
        elif outer_count > 1:
            weights = [max(0.10, float(mosaic_items[i].get("weight", 1.0))) for i in ordered_indices]
            total_w = sum(weights)
            radius = diag * 1.2

            if is_symmetric and auto_spread == 360.0:
                idx_of_zero = ordered_indices.index(0)
                before_deg = sum(auto_spread * (weights[j] / total_w) for j in range(idx_of_zero))
                zero_deg = auto_spread * (weights[idx_of_zero] / total_w)
                cur_angle = m_angle - before_deg - (zero_deg / 2.0)
            else:
                cur_angle = auto_start

            boundary_angles = [cur_angle]
            for local_pos, real_idx in enumerate(ordered_indices):
                step_deg = auto_spread * (weights[local_pos] / total_w)
                a_start = cur_angle
                pts = [(cx, cy)]
                sub_steps = max(2, int(step_deg / 5))
                for s in range(sub_steps + 1):
                    r_cur = math.radians(a_start + (step_deg * s / sub_steps))
                    pts.append((cx + radius * math.cos(r_cur), cy + radius * math.sin(r_cur)))

                slice_mask = Image.new("L", (canvas_w, canvas_h), 0)
                ImageDraw.Draw(slice_mask).polygon(pts, fill=255)

                if pie_outer_frame_mask is not None:
                    slice_mask = ImageChops.multiply(slice_mask, pie_outer_frame_mask)

                hit_slice = slice_mask.point(lambda p: (real_idx + 1) if p > 128 else 0)
                hit_map = ImageChops.lighter(hit_map, hit_slice)

                src_layer = render_framed_source(mosaic_items[real_idx])
                #base_canvas = Image.composite(src_layer, base_canvas, apply_mask_feather(slice_mask))
                blend_slices.append((src_layer.convert("RGB"), slice_mask))

                cur_angle += step_deg
                boundary_angles.append(cur_angle)

            
            if m_border_size > 0:
                lines_to_draw = boundary_angles if auto_spread == 360.0 else boundary_angles[:-1]
                for ang_deg in lines_to_draw:
                    rad_line = math.radians(ang_deg)
                    ex = cx + radius * math.cos(rad_line)
                    ey = cy + radius * math.sin(rad_line)
                    divider_segments.append(((cx, cy), (ex, ey)))
                if pie_outer_frame_mask is not None:
                    divider_clip_mask = pie_outer_frame_mask

        if pie_outer_pts is not None and m_border_size > 0:
            divider_polygons.append(pie_outer_pts)

        # Render Donut Center Hub (0=Circle, 1=Half-Circle, 2=Lens, 3-15=Polygon)
        if has_hub:
            hub_idx = count - 1
            hub_layer = render_framed_source(mosaic_items[hub_idx])
            hub_mask = Image.new("L", (canvas_w, canvas_h), 0)
            hub_radius = min(canvas_w, canvas_h) * (m_center_ratio / 100.0)
            hub_pts = build_shape_polygon(cx, cy, hub_radius, m_angle, m_poly)

            ImageDraw.Draw(hub_mask).polygon(hub_pts, fill=255)
            ImageDraw.Draw(hit_map).polygon(hub_pts, fill=hub_idx + 1)
            blend_slices.append((hub_layer.convert("RGB"), hub_mask))
            if m_border_size > 0:
                divider_polygons.append(hub_pts)

    # =========================================================================
    # MODE 3: PARALLEL BANDS (WITH OPTIONAL POLYGONAL CONTAINER FRAME)
    # =========================================================================
    elif m_mode == 3:
        # Build optional outer polygonal container when Polygon Sides > 0 (matching Pie mode)
        outer_frame_mask = None
        outer_frame_pts = None
        if m_poly > 0:
            scale_ratio = max(0.05, m_center_ratio / 35.0)
            frame_radius = (min(canvas_w, canvas_h) * 0.5) * scale_ratio
            outer_frame_pts = build_shape_polygon(cx, cy, frame_radius, m_angle, m_poly)
            outer_frame_mask = Image.new("L", (canvas_w, canvas_h), 0)
            ImageDraw.Draw(outer_frame_mask).polygon(outer_frame_pts, fill=255)

        if count == 1:
            src_layer = render_framed_source(mosaic_items[0])
            if outer_frame_mask is not None:
                #base_canvas = Image.composite(src_layer, base_canvas, apply_mask_feather(outer_frame_mask))
                blend_slices.append((src_layer.convert("RGB"), outer_frame_mask))
                ImageDraw.Draw(hit_map).polygon(outer_frame_pts, fill=1)
            else:
                base_canvas = src_layer
                ImageDraw.Draw(hit_map).rectangle([0, 0, canvas_w, canvas_h], fill=1)
        else:
            ordered_indices = list(range(count))
            if is_symmetric and count >= 3:
                left_side, right_side = [], []
                for k in range(1, count):
                    (right_side.append(k) if k % 2 == 1 else left_side.insert(0, k))
                ordered_indices = left_side + [0] + right_side

            rad = math.radians(m_angle)
            ux, uy = math.cos(rad), math.sin(rad)
            vx, vy = -uy, ux

            # Project either the polygon vertices or the 4 screen corners onto the normal axis
            ref_points = outer_frame_pts if outer_frame_pts is not None else [(0, 0), (canvas_w, 0), (canvas_w, canvas_h), (0, canvas_h)]
            projs = [(x - cx) * ux + (y - cy) * uy for (x, y) in ref_points]
            tang_projs = [(x - cx) * vx + (y - cy) * vy for (x, y) in ref_points]
            min_p, max_p = min(projs), max(projs)
            min_v, max_v = min(tang_projs) - 20.0, max(tang_projs) + 20.0
            total_p = max(1.0, max_p - min_p)

            weights = [max(0.10, float(mosaic_items[i].get("weight", 1.0))) for i in ordered_indices]
            total_w = sum(weights)

            cur_p = min_p
            divider_lines = []
            for local_pos, real_idx in enumerate(ordered_indices):
                band_w = total_p * (weights[local_pos] / total_w)
                p0 = cur_p - (diag if local_pos == 0 else 0.0)
                p1 = cur_p + band_w + (diag if local_pos == count - 1 else 0.0)

                quad = [
                    (cx + p0 * ux + min_v * vx, cy + p0 * uy + min_v * vy),
                    (cx + p1 * ux + min_v * vx, cy + p1 * uy + min_v * vy),
                    (cx + p1 * ux + max_v * vx, cy + p1 * uy + max_v * vy),
                    (cx + p0 * ux + max_v * vx, cy + p0 * uy + max_v * vy),
                ]
                band_mask = Image.new("L", (canvas_w, canvas_h), 0)
                ImageDraw.Draw(band_mask).polygon(quad, fill=255)

                if outer_frame_mask is not None:
                    band_mask = ImageChops.multiply(band_mask, outer_frame_mask)

                hit_map.paste(real_idx + 1, mask=band_mask)
                src_layer = render_framed_source(mosaic_items[real_idx])
                #base_canvas = Image.composite(src_layer, base_canvas, apply_mask_feather(band_mask))
                blend_slices.append((src_layer.convert("RGB"), band_mask))

                cur_p += band_w
                if local_pos < count - 1:
                    divider_lines.append([
                        (cx + cur_p * ux + min_v * vx, cy + cur_p * uy + min_v * vy),
                        (cx + cur_p * ux + max_v * vx, cy + cur_p * uy + max_v * vy)
                    ])

            if m_border_size > 0:
                for p1, p2 in divider_lines:
                    divider_segments.append((p1, p2))
                if outer_frame_mask is not None:
                    divider_clip_mask = outer_frame_mask

        if outer_frame_pts is not None and m_border_size > 0:
            divider_polygons.append(outer_frame_pts)

    # =========================================================================
    # MODE 4: MATRIX GRID (WITH OPTIONAL POLYGONAL CONTAINER FRAME)
    # =========================================================================
    elif m_mode == 4:
        outer_frame_mask = None
        outer_frame_pts = None
        if m_poly > 0:
            scale_ratio = max(0.05, m_center_ratio / 35.0)
            frame_radius = (min(canvas_w, canvas_h) * 0.5) * scale_ratio
            outer_frame_pts = build_shape_polygon(cx, cy, frame_radius, m_angle, m_poly)
            outer_frame_mask = Image.new("L", (canvas_w, canvas_h), 0)
            ImageDraw.Draw(outer_frame_mask).polygon(outer_frame_pts, fill=255)

        if count == 1:
            src_layer = render_framed_source(mosaic_items[0])
            if outer_frame_mask is not None:
                #base_canvas = Image.composite(src_layer, base_canvas, apply_mask_feather(outer_frame_mask))
                blend_slices.append((src_layer.convert("RGB"), outer_frame_mask))
                ImageDraw.Draw(hit_map).polygon(outer_frame_pts, fill=1)
            else:
                base_canvas = src_layer
                ImageDraw.Draw(hit_map).rectangle([0, 0, canvas_w, canvas_h], fill=1)
        else:
            aspect = canvas_w / max(1.0, float(canvas_h))
            cols = max(1, int(round(math.sqrt(count * aspect))))
            rows = max(1, int(math.ceil(count / cols)))

            rad = math.radians(m_angle)
            cos_a, sin_a = math.cos(rad), math.sin(rad)

            ref_points = outer_frame_pts if outer_frame_pts is not None else [(0, 0), (canvas_w, 0), (canvas_w, canvas_h), (0, canvas_h)]
            local_x_vals = [(x - cx) * cos_a + (y - cy) * sin_a for (x, y) in ref_points]
            local_y_vals = [-(x - cx) * sin_a + (y - cy) * cos_a for (x, y) in ref_points]

            min_lx, max_lx = min(local_x_vals), max(local_x_vals)
            min_ly, max_ly = min(local_y_vals), max(local_y_vals)
            grid_w = max(1.0, max_lx - min_lx)
            grid_h = max(1.0, max_ly - min_ly)
            cell_h = grid_h / rows

            def to_screen(lx, ly):
                return (cx + lx * cos_a - ly * sin_a, cy + lx * sin_a + ly * cos_a)

            divider_polylines = []
            for r_div in range(1, rows):
                y_div = min_ly + (r_div * cell_h)
                divider_polylines.append([to_screen(min_lx, y_div), to_screen(max_lx, y_div)])

            for r_idx in range(rows):
                row_start = r_idx * cols
                row_end = min(count, row_start + cols)
                row_items = mosaic_items[row_start:row_end]
                row_weights = [max(0.10, float(it.get("weight", 1.0))) for it in row_items]
                row_total_w = sum(row_weights)
                row_widths = [grid_w * (w / row_total_w) for w in row_weights]

                y0 = min_ly + (r_idx * cell_h)
                y1 = y0 + cell_h
                cur_x = min_lx

                for local_c, item in enumerate(row_items):
                    global_idx = row_start + local_c
                    cell_w = row_widths[local_c]
                    x0 = cur_x
                    x1 = x0 + cell_w
                    cur_x = x1

                    if local_c < len(row_items) - 1:
                        divider_polylines.append([to_screen(x1, y0), to_screen(x1, y1)])

                    quad = [to_screen(x0, y0), to_screen(x1, y0), to_screen(x1, y1), to_screen(x0, y1)]
                    cell_mask = Image.new("L", (canvas_w, canvas_h), 0)
                    ImageDraw.Draw(cell_mask).polygon(quad, fill=255)

                    if outer_frame_mask is not None:
                        cell_mask = ImageChops.multiply(cell_mask, outer_frame_mask)

                    hit_map.paste(global_idx + 1, mask=cell_mask)
                    src_layer = render_framed_source(item)
                    #base_canvas = Image.composite(src_layer, base_canvas, apply_mask_feather(cell_mask))
                    blend_slices.append((src_layer.convert("RGB"), cell_mask))

            if m_border_size > 0:
                for p1, p2 in divider_polylines:
                    divider_segments.append((p1, p2))
                if outer_frame_mask is not None:
                    divider_clip_mask = outer_frame_mask

        if outer_frame_pts is not None and m_border_size > 0:
            divider_polygons.append(outer_frame_pts)
    
    # =========================================================================
    # BLEED-FREE NORMALIZED ALPHA ACCUMULATOR (HIGH-SPEED C IMAGEMATH)
    # =========================================================================
    if blend_slices:
        if m_feather == 0:
            for s_rgb, s_mask in blend_slices:
                base_canvas = Image.composite(s_rgb.convert("RGBA"), base_canvas, s_mask)
        else:
            from PIL import ImageMath
            acc_r = Image.new("F", (canvas_w, canvas_h), 0.0)
            acc_g = Image.new("F", (canvas_w, canvas_h), 0.0)
            acc_b = Image.new("F", (canvas_w, canvas_h), 0.0)
            acc_w = Image.new("F", (canvas_w, canvas_h), 0.0)

            for s_rgb, raw_m in blend_slices:
                f_mask = apply_mask_feather(raw_m).convert("F")
                sr, sg, sb = [c.convert("F") for c in s_rgb.split()]
                acc_r = ImageMath.lambda_eval(lambda d: d["a"] + d["b"] * d["w"], a=acc_r, b=sr, w=f_mask)
                acc_g = ImageMath.lambda_eval(lambda d: d["a"] + d["b"] * d["w"], a=acc_g, b=sg, w=f_mask)
                acc_b = ImageMath.lambda_eval(lambda d: d["a"] + d["b"] * d["w"], a=acc_b, b=sb, w=f_mask)
                acc_w = ImageMath.lambda_eval(lambda d: d["a"] + d["w"], a=acc_w, w=f_mask)

            norm_r = ImageMath.lambda_eval(lambda d: d["r"] / (d["w"] + 0.001), r=acc_r, w=acc_w).convert("L")
            norm_g = ImageMath.lambda_eval(lambda d: d["g"] / (d["w"] + 0.001), g=acc_g, w=acc_w).convert("L")
            norm_b = ImageMath.lambda_eval(lambda d: d["b"] / (d["w"] + 0.001), b=acc_b, w=acc_w).convert("L")

            merged_rgb = Image.merge("RGBA", (norm_r, norm_g, norm_b, Image.new("L", (canvas_w, canvas_h), 255)))
            coverage_mask = acc_w.convert("L")
            base_canvas = Image.composite(merged_rgb, base_canvas, coverage_mask)

    # =========================================================================
    # 2. COMPOSITE CRISP DIVIDER BORDERS ON TOP OF THE BLENDED MOSAIC
    # =========================================================================
    if m_border_size > 0:
        lines_layer = Image.new("RGBA", (canvas_w, canvas_h), (0, 0, 0, 0))
        draw_b = ImageDraw.Draw(lines_layer)
        for p1, p2 in divider_segments:
            draw_b.line([p1, p2], fill=m_border_color, width=m_border_size)
        if divider_clip_mask is not None:
            r_l, g_l, b_l, a_l = lines_layer.split()
            lines_layer.putalpha(ImageChops.multiply(a_l, divider_clip_mask))
        for poly_pts in divider_polygons:
            draw_b.polygon(poly_pts, outline=m_border_color, width=m_border_size)
        if not (m_mode in (1, 3, 4) and m_poly > 0):
            draw_b.rectangle([0, 0, canvas_w - 1, canvas_h - 1], outline=m_border_color, width=m_border_size)
        base_canvas = Image.alpha_composite(base_canvas, lines_layer)

    return base_canvas.convert("RGB"), hit_map

# ==========================================
# Main Configurator Application Class
# ==========================================
class ConfiguratorApp:

    # =======================================================================================
    # MASTER EFFECTS REGISTRY - Definition of parameters with Default and boundary values
    # =======================================================================================
    MASTER_REGISTRY = {
        # --- GLOBAL SETTINGS PARAMETERS ---
        "fullscreen": {"scope": "SETTINGS", "type": "bool", "default": "1", "min": 0, "max": 1, "path": ["fullscreen"]},
        "window_width": {"scope": "SETTINGS", "type": "num_slider", "default": "1280", "min": 640, "max": 3840, "path": ["window_width"]},
        "window_height": {"scope": "SETTINGS", "type": "num_slider", "default": "720", "min": 480, "max": 2160, "path": ["window_height"]},
        "virtual_width": {"scope": "SETTINGS", "type": "num_slider", "default": "1920", "min": 640, "max": 3840, "path": ["virtual_width"]},
        "virtual_height": {"scope": "SETTINGS", "type": "num_slider", "default": "1080", "min": 480, "max": 2160, "path": ["virtual_height"]},
        "launcher_name": {"scope": "SETTINGS", "type": "text", "default": "Bazooktail", "path": ["launcher_name"]},
        "launcher_version": {"scope": "SETTINGS", "type": "text", "default": "v1.0.1", "path": ["launcher_version"]},
        "hide_mouse": {"scope": "SETTINGS", "type": "bool", "default": "0", "min": 0, "max": 1, "path": ["hide_mouse"]},
        "close_on_launch": {"scope": "SETTINGS", "type": "bool", "default": "0", "min": 0, "max": 1, "path": ["close_on_launch"]},
        "enable_refresh": {"scope": "SETTINGS", "type": "bool", "default": "1", "min": 0, "max": 1, "path": ["enable_refresh"]},
        "debug_mode": {"scope": "SETTINGS", "type": "bool", "default": "0", "min": 0, "max": 1, "path": ["debug_mode"]},
        "bg_image": {"scope": "SETTINGS", "type": "file", "default": "", "path": ["bg_global", "default_image"]},
        "bg_color_rgb": {"scope": "SETTINGS", "type": "color", "default": "0,0,0", "path": ["bg_global", "fallback_color_rgb"]},
        "bg_keep_aspect_ratio": {"scope": "SETTINGS", "type": "bool", "default": "0", "min": 0, "max": 1, "path": ["bg_global", "keep_aspect_ratio"]},
        "bg_mosaic_mode": {"scope": "SETTINGS", "type": "num_dropdown", "default": "0", "min": 0, "max": 4, "path": ["bg_global", "mosaic", "mode"]},
        "bg_mosaic_angle": {"scope": "SETTINGS", "type": "num_slider", "default": "0.0", "min": -360.0, "max": 360.0, "is_float": True, "path": ["bg_global", "mosaic", "angle"]},
        "bg_mosaic_polygon": {"scope": "SETTINGS", "type": "num_slider", "default": "0", "min": 0, "max": 15, "path": ["bg_global", "mosaic", "polygon"]},
        "bg_mosaic_center_ratio": {"scope": "SETTINGS", "type": "num_slider", "default": "25", "min": 0, "max": 50, "path": ["bg_global", "mosaic", "center_ratio"]},
        "bg_mosaic_border_size": {"scope": "SETTINGS", "type": "num_slider", "default": "0", "min": 0, "max": 20, "path": ["bg_global", "mosaic", "border_size"]},
        "bg_mosaic_border_color": {"scope": "SETTINGS", "type": "color", "default": "255,255,255", "path": ["bg_global", "mosaic", "border_color_rgb"]},
        "bg_mosaic_origin_x": {"scope": "SETTINGS", "type": "num_slider", "default": "960", "min": 0, "max": 3840, "path": ["bg_global", "mosaic", "origin_x"]},
        "bg_mosaic_origin_y": {"scope": "SETTINGS", "type": "num_slider", "default": "540", "min": 0, "max": 2160, "path": ["bg_global", "mosaic", "origin_y"]},
        "bg_mosaic_feather": {"scope": "SETTINGS", "type": "num_slider", "default": "0", "min": -250, "max": 250, "path": ["bg_global", "mosaic", "feather"]},
        "bg_transition": {"scope": "SETTINGS", "type": "bool", "default": "1", "min": 0, "max": 1, "path": ["bg_global", "enable_transition"]},
        "bg_fade_duration": {"scope": "SETTINGS", "type": "num_slider", "default": "200", "min": 0, "max": 2000, "path": ["bg_global", "fade_duration_ms"]},
        "bg_fade_steps": {"scope": "SETTINGS", "type": "num_slider", "default": "10", "min": 1, "max": 50, "path": ["bg_global", "fade_steps"]},
        "show_errors": {"scope": "SETTINGS", "type": "bool", "default": "0", "min": 0, "max": 1, "path": ["error_display", "show_errors"]},
        "error_size": {"scope": "SETTINGS", "type": "num_slider", "default": "14", "min": 8, "max": 48, "path": ["error_display", "font_size"]},
        "error_color_rgb": {"scope": "SETTINGS", "type": "color", "default": "255,51,51", "path": ["error_display", "color_rgb"]},
        "show_loading": {"scope": "SETTINGS", "type": "bool", "default": "0", "min": 0, "max": 1, "path": ["progressbar", "show_loading"]},
        "loading_style": {"scope": "SETTINGS", "type": "num_slider", "default": "0", "min": 0, "max": 1, "path": ["progressbar", "style"]},
        "loading_position": {"scope": "SETTINGS", "type": "text", "default": "center", "path": ["progressbar", "position"]},
        "loading_show_text": {"scope": "SETTINGS", "type": "bool", "default": "0", "min": 0, "max": 1, "path": ["progressbar", "show_text"]},
        "loading_percent_mode": {"scope": "SETTINGS", "type": "text", "default": "text", "path": ["progressbar", "percent_mode"]},
        "loading_font_name": {"scope": "SETTINGS", "type": "text", "default": "Arial", "path": ["progressbar", "font_name"]},
        "loading_font_size": {"scope": "SETTINGS", "type": "num_slider", "default": "14", "min": 8, "max": 48, "path": ["progressbar", "font_size"]},
        "loading_bar_rgb": {"scope": "SETTINGS", "type": "color", "default": "0,220,255", "path": ["progressbar", "bar_color_rgb"]},
        "loading_border_rgb": {"scope": "SETTINGS", "type": "color", "default": "100,100,100", "path": ["progressbar", "border_color_rgb"]},
        "loading_text_rgb": {"scope": "SETTINGS", "type": "color", "default": "255,255,255", "path": ["progressbar", "text_color_rgb"]},

        # --- INDIVIDUAL LOGO BUTTON PARAMETERS ---
        "name": {"scope": "BUTTON", "type": "text", "default": "New Button", "path": ["name"]},
        "exe_path": {"scope": "BUTTON", "type": "combobox", "default": "", "path": ["exe_path"]},
        "exe_args": {"scope": "BUTTON", "type": "text", "default": "", "path": ["exe_args"]},
        "logo_path": {"scope": "BUTTON", "type": "file", "default": "", "path": ["logo_path"]},
        "bg_hover": {"scope": "BUTTON", "type": "file", "default": "", "path": ["bg_hover"]},
        "hide_button": {"scope": "BUTTON", "type": "bool", "default": "0", "min": 0, "max": 1, "path": ["hide_button"]},
        "in_mosaic": {"scope": "BUTTON", "type": "bool", "default": "1", "min": 0, "max": 1, "path": ["mosaic", "in_mosaic"]},
        "mosaic_offset_x": {"scope": "BUTTON", "type": "num_slider", "default": "0", "min": -1000, "max": 1000, "path": ["mosaic", "offset_x"]},
        "mosaic_offset_y": {"scope": "BUTTON", "type": "num_slider", "default": "0", "min": -1000, "max": 1000, "path": ["mosaic", "offset_y"]},
        "mosaic_zoom": {"scope": "BUTTON", "type": "num_slider", "default": "1.00", "min": 0.10, "max": 3.00, "is_float": True, "path": ["mosaic", "zoom"]},
        "mosaic_rotation": {"scope": "BUTTON", "type": "num_slider", "default": "0.0", "min": -360.0, "max": 360.0, "is_float": True, "path": ["mosaic", "rotation"]},
        "mosaic_weight": {"scope": "BUTTON", "type": "num_slider", "default": "1.00", "min": 0.10, "max": 5.00, "is_float": True, "path": ["mosaic", "weight"]},
        "logo_x": {"scope": "BUTTON", "type": "num_slider", "default": "0", "min": 0, "max": 4000, "path": ["layout", "x"]},
        "logo_y": {"scope": "BUTTON", "type": "num_slider", "default": "0", "min": 0, "max": 4000, "path": ["layout", "y"]},
        "logo_width": {"scope": "BUTTON", "type": "num_slider", "default": "200", "min": 1, "max": 2000, "path": ["layout", "width"]},
        "logo_height": {"scope": "BUTTON", "type": "num_slider", "default": "100", "min": 1, "max": 2000, "path": ["layout", "height"]},
        "logo_angle": {"scope": "BUTTON", "type": "num_slider", "default": "0.0", "min": -360.0, "max": 360.0, "is_float": True, "path": ["layout", "angle"]},
        "logo_keep_aspect_ratio": {"scope": "BUTTON", "type": "bool", "default": "1", "min": 0, "max": 1, "path": ["layout", "keep_aspect_ratio"]},
        "auto_resize": {"scope": "BUTTON", "type": "bool", "default": "1", "min": 0, "max": 1, "path": ["layout", "auto_resize"]},
        
        #PULSING
        "hover_pulse": {"scope": "BUTTON", "type": "num_dropdown", "default": "0", "min": 0, "max": 4, "path": ["effects", "pulse", "mode"]},
        "pulse_factor": {"scope": "BUTTON", "type": "num_slider", "default": "1.00", "min": 0.01, "max": 3.00, "is_float": True, "path": ["effects", "pulse", "factor"]},
        "pulse_speed": {"scope": "BUTTON", "type": "num_slider", "default": "1.00", "min": 0.1, "max": 10.0, "is_float": True, "path": ["effects", "pulse", "speed"]},
        "pulse_frequency": {"scope": "BUTTON", "type": "num_slider", "default": "1.00", "min": 0.1, "max": 10.0, "is_float": True, "path": ["effects", "pulse", "frequency"]},
        
        #OSCILLATION and SPIN
        "hover_rotation": {"scope": "BUTTON", "type": "num_dropdown", "default": "0", "min": 0, "max": 2, "path": ["effects", "rotation", "mode"]},
        "rotation_angle": {"scope": "BUTTON", "type": "num_slider", "default": "0.0", "min": -360.0, "max": 360.0, "is_float": True, "path": ["effects", "rotation", "angle"]},
        "rotation_speed": {"scope": "BUTTON", "type": "num_slider", "default": "1.00", "min": 0.1, "max": 10.0, "is_float": True, "path": ["effects", "rotation", "speed"]},
        "rotation_frequency": {"scope": "BUTTON", "type": "num_slider", "default": "1.00", "min": 0.0, "max": 10.0, "is_float": True, "path": ["effects", "rotation", "frequency"]},
        
        #VIBRATION and JITTER
        "hover_vibe": {"scope": "BUTTON", "type": "num_dropdown", "default": "0", "min": 0, "max": 2, "path": ["effects", "vibe", "mode"]},
        "vibe_intensity": {"scope": "BUTTON", "type": "num_slider", "default": "0", "min": 0, "max": 20, "path": ["effects", "vibe", "intensity"]},
        "vibe_speed": {"scope": "BUTTON", "type": "num_slider", "default": "30", "min": 10, "max": 1000, "path": ["effects", "vibe", "speed"]},
        
        #EXTRA LINE EFFECT
        "hover_line": {"scope": "BUTTON", "type": "num_dropdown", "default": "0", "min": 0, "max": 4, "path": ["effects", "line", "mode"]},
        "line_pure_shape": {"scope": "BUTTON", "type": "bool", "default": "0", "min": 0, "max": 1, "path": ["effects", "line", "pure_shape"]},
        "line_color_rgb": {"scope": "BUTTON", "type": "color", "default": "255,255,255", "path": ["effects", "line", "color_rgb"]},
        "line_size": {"scope": "BUTTON", "type": "num_slider", "default": "3", "min": 1, "max": 20, "path": ["effects", "line", "size"]},
        "line_distance": {"scope": "BUTTON", "type": "num_slider", "default": "0", "min": 0, "max": 40, "path": ["effects", "line", "distance"]},
        "line_onstart": {"scope": "BUTTON", "type": "bool", "default": "0", "min": 0, "max": 1, "path": ["effects", "line", "onstart"]},

        #TARGET MIXER
        "target_pulse": {"scope": "BUTTON", "type": "num_slider", "default": "1", "min": 0, "max": 4, "path": ["effects", "line", "targets", "pulse"]},
        "target_rotation": {"scope": "BUTTON", "type": "num_slider", "default": "1", "min": 0, "max": 4, "path": ["effects", "line", "targets", "rotation"]},
        "target_vibe": {"scope": "BUTTON", "type": "num_slider", "default": "1", "min": 0, "max": 4, "path": ["effects", "line", "targets", "vibe"]},
        "target_glow": {"scope": "BUTTON", "type": "num_slider", "default": "1", "min": 0, "max": 4, "path": ["effects", "line", "targets", "glow"]},
        "target_brightness": {"scope": "BUTTON", "type": "num_slider", "default": "1", "min": 0, "max": 4, "path": ["effects", "line", "targets", "brightness"]},
        "target_saturation": {"scope": "BUTTON", "type": "num_slider", "default": "1", "min": 0, "max": 4, "path": ["effects", "line", "targets", "saturation"]},
        "target_hue": {"scope": "BUTTON", "type": "num_slider", "default": "1", "min": 0, "max": 4, "path": ["effects", "line", "targets", "hue"]},
        "target_inverse": {"scope": "BUTTON", "type": "num_slider", "default": "1", "min": 0, "max": 4, "path": ["effects", "line", "targets", "inverse"]},
        "target_static": {"scope": "BUTTON", "type": "num_slider", "default": "1", "min": 0, "max": 4, "path": ["effects", "line", "targets", "static"]},
        "target_slice": {"scope": "BUTTON", "type": "num_slider", "default": "1", "min": 0, "max": 4, "path": ["effects", "line", "targets", "slice"]},
        "target_chromatic": {"scope": "BUTTON", "type": "num_slider", "default": "1", "min": 0, "max": 4, "path": ["effects", "line", "targets", "chromatic"]},
        
        #GLOW
        "hover_glow": {"scope": "BUTTON", "type": "num_dropdown", "default": "0", "min": 0, "max": 2, "path": ["effects", "glow", "mode"]},
        "glow_color_rgb": {"scope": "BUTTON", "type": "color", "default": "255,255,255", "path": ["effects", "glow", "color_rgb"]},
        "glow_color_2_rgb": {"scope": "BUTTON", "type": "color", "default": "255,255,255", "path": ["effects", "glow", "color_2_rgb"]},
        "glow_size": {"scope": "BUTTON", "type": "num_slider", "default": "15", "min": 0, "max": 50, "path": ["effects", "glow", "size"]},
        "glow_opacity": {"scope": "BUTTON", "type": "num_slider", "default": "200", "min": 0, "max": 255, "path": ["effects", "glow", "opacity"]},
        "glow_speed": {"scope": "BUTTON", "type": "num_slider", "default": "1.00", "min": 0.1, "max": 10.0, "is_float": True, "path": ["effects", "glow", "speed"]},
        "glow_frequency": {"scope": "BUTTON", "type": "num_slider", "default": "0.0", "min": -2.0, "max": 2.0, "is_float": True, "path": ["effects", "glow", "frequency"]},
        
        #TV STATIC
        "hover_static": {"scope": "BUTTON", "type": "num_dropdown", "default": "0", "min": 0, "max": 2, "path": ["effects", "static", "mode"]},
        "static_color_rgb": {"scope": "BUTTON", "type": "color", "default": "255,255,255", "path": ["effects", "static", "color_rgb"]},
        "static_density": {"scope": "BUTTON", "type": "num_slider", "default": "0.50", "min": 0.0, "max": 1.0, "is_float": True, "path": ["effects", "static", "density"]},
        "static_opacity": {"scope": "BUTTON", "type": "num_slider", "default": "180", "min": 0, "max": 255, "path": ["effects", "static", "opacity"]},
        "static_speed": {"scope": "BUTTON", "type": "num_slider", "default": "50", "min": 10, "max": 1000, "path": ["effects", "static", "speed"]},

        #SLICING + RANDOM SHIFTING
        "hover_slice": {"scope": "BUTTON", "type": "num_dropdown", "default": "0", "min": 0, "max": 4, "path": ["effects", "slice", "mode"]},
        "slice_intensity": {"scope": "BUTTON", "type": "num_slider", "default": "12", "min": -50, "max": 50, "path": ["effects", "slice", "intensity"]},
        "slice_count": {"scope": "BUTTON", "type": "num_slider", "default": "8", "min": -30, "max": 30, "path": ["effects", "slice", "count"]},
        "slice_speed": {"scope": "BUTTON", "type": "num_slider", "default": "80", "min": 10, "max": 1000, "path": ["effects", "slice", "speed"]},
        "slice_angle": {"scope": "BUTTON", "type": "num_slider", "default": "0.0", "min": -360.0, "max": 360.0, "is_float": True, "path": ["effects", "slice", "angle"]},

        #CHROMATIC ABERRATION
        "hover_chromatic": {"scope": "BUTTON", "type": "num_dropdown", "default": "0", "min": 0, "max": 4, "path": ["effects", "chromatic", "mode"]},
        "chromatic_intensity": {"scope": "BUTTON", "type": "num_slider", "default": "6", "min": -50, "max": 50, "path": ["effects", "chromatic", "intensity"]},
        "chromatic_palette": {"scope": "BUTTON", "type": "num_dropdown", "default": "0", "min": 0, "max": 3, "path": ["effects", "chromatic", "palette"]},
        "chromatic_angle": {"scope": "BUTTON", "type": "num_slider", "default": "0.0", "min": -360.0, "max": 360.0, "is_float": True, "path": ["effects", "chromatic", "angle"]},
        "chromatic_speed": {"scope": "BUTTON", "type": "num_slider", "default": "80", "min": 10, "max": 1000, "path": ["effects", "chromatic", "speed"]},

        #CHROMATIC TRANSFORMATION
        # --- MODULE 1: BRIGHTNESS / LUMINOSITY ATOM ---
        "hover_brightness": {"scope": "BUTTON", "type": "num_dropdown", "default": "0", "min": 0, "max": 4, "path": ["effects", "brightness", "mode"]},
        "brightness_factor": {"scope": "BUTTON", "type": "num_slider", "default": "0.00", "min": -1.00, "max": 1.00, "is_float": True, "path": ["effects", "brightness", "factor"]},
        "brightness_threshold": {"scope": "BUTTON", "type": "num_slider", "default": "0", "min": 0, "max": 255, "path": ["effects", "brightness", "threshold"]},
        "brightness_opacity": {"scope": "BUTTON", "type": "num_slider", "default": "1.00", "min": 0.00, "max": 1.00, "is_float": True, "path": ["effects", "brightness", "opacity"]},
        "brightness_angle": {"scope": "BUTTON", "type": "num_slider", "default": "0.0", "min": -360.0, "max": 360.0, "is_float": True, "path": ["effects", "brightness", "angle"]},
        "brightness_speed": {"scope": "BUTTON", "type": "num_slider", "default": "1.00", "min": 0.10, "max": 10.00, "is_float": True, "path": ["effects", "brightness", "speed"]},
        "brightness_frequency": {"scope": "BUTTON", "type": "num_slider", "default": "1.00", "min": -10.00, "max": 10.00, "is_float": True, "path": ["effects", "brightness", "frequency"]},
        
        # --- MODULE 2: SATURATION / INTENSITY ATOM ---
        "hover_saturation": {"scope": "BUTTON", "type": "num_dropdown", "default": "0", "min": 0, "max": 4, "path": ["effects", "saturation", "mode"]},
        "saturation_factor": {"scope": "BUTTON", "type": "num_slider", "default": "0.00", "min": -1.00, "max": 1.00, "is_float": True, "path": ["effects", "saturation", "factor"]},
        "saturation_threshold": {"scope": "BUTTON", "type": "num_slider", "default": "0", "min": 0, "max": 255, "path": ["effects", "saturation", "threshold"]},
        "saturation_opacity": {"scope": "BUTTON", "type": "num_slider", "default": "1.00", "min": 0.00, "max": 1.00, "is_float": True, "path": ["effects", "saturation", "opacity"]},
        "saturation_angle": {"scope": "BUTTON", "type": "num_slider", "default": "0.0", "min": -360.0, "max": 360.0, "is_float": True, "path": ["effects", "saturation", "angle"]},
        "saturation_speed": {"scope": "BUTTON", "type": "num_slider", "default": "1.00", "min": 0.10, "max": 10.00, "is_float": True, "path": ["effects", "saturation", "speed"]},
        "saturation_frequency": {"scope": "BUTTON", "type": "num_slider", "default": "1.00", "min": -10.00, "max": 10.00, "is_float": True, "path": ["effects", "saturation", "frequency"]},
        
        # --- MODULE 3: HUE ROTATION WHEEL ATOM ---
        "hover_hue": {"scope": "BUTTON", "type": "num_dropdown", "default": "0", "min": 0, "max": 4, "path": ["effects", "hue", "mode"]},
        "hue_angle_shift": {"scope": "BUTTON", "type": "num_slider", "default": "0.0", "min": -360.0, "max": 360.0, "is_float": True, "path": ["effects", "hue", "angle_shift"]},
        "hue_threshold": {"scope": "BUTTON", "type": "num_slider", "default": "0", "min": 0, "max": 255, "path": ["effects", "hue", "threshold"]},
        "hue_opacity": {"scope": "BUTTON", "type": "num_slider", "default": "1.00", "min": 0.00, "max": 1.00, "is_float": True, "path": ["effects", "hue", "opacity"]},
        "hue_angle": {"scope": "BUTTON", "type": "num_slider", "default": "0.0", "min": -360.0, "max": 360.0, "is_float": True, "path": ["effects", "hue", "angle"]},
        "hue_speed": {"scope": "BUTTON", "type": "num_slider", "default": "1.00", "min": 0.10, "max": 10.00, "is_float": True, "path": ["effects", "hue", "speed"]},
        "hue_frequency": {"scope": "BUTTON", "type": "num_slider", "default": "1.00", "min": -10.00, "max": 10.00, "is_float": True, "path": ["effects", "hue", "frequency"]},
        
        # --- MODULE 4: INVERSION / NEGATIVE BINARY ATOM ---
        "hover_inverse": {"scope": "BUTTON", "type": "num_dropdown", "default": "0", "min": 0, "max": 4, "path": ["effects", "inverse", "mode"]},
        "inverse_factor": {"scope": "BUTTON", "type": "num_slider", "default": "0.00", "min": -1.00, "max": 1.00, "is_float": True, "path": ["effects", "inverse", "factor"]},
        "inverse_threshold": {"scope": "BUTTON", "type": "num_slider", "default": "0", "min": 0, "max": 255, "path": ["effects", "inverse", "threshold"]},
        "inverse_opacity": {"scope": "BUTTON", "type": "num_slider", "default": "1.00", "min": 0.00, "max": 1.00, "is_float": True, "path": ["effects", "inverse", "opacity"]},
        "inverse_angle": {"scope": "BUTTON", "type": "num_slider", "default": "0.0", "min": -360.0, "max": 360.0, "is_float": True, "path": ["effects", "inverse", "angle"]},
        "inverse_speed": {"scope": "BUTTON", "type": "num_slider", "default": "1.00", "min": 0.10, "max": 10.00, "is_float": True, "path": ["effects", "inverse", "speed"]},
        "inverse_frequency": {"scope": "BUTTON", "type": "num_slider", "default": "1.00", "min": -10.00, "max": 10.00, "is_float": True, "path": ["effects", "inverse", "frequency"]}
    }

    def _get_nested_json_value(self, source_dict, path_list, default_value):
        """Descends systematically inside the tree to extract the requested leaf parameter."""
        current = source_dict
        for node in path_list:
            if isinstance(current, dict) and node in current:
                current = current[node]
            else:
                return default_value
        return current

    def _set_nested_json_value(self, target_dict, path_list, value):
        """Injects a parameter leaf value at its exact target path layout node."""
        current = target_dict
        for node in path_list[:-1]:
            if node not in current or not isinstance(current[node], dict):
                current[node] = {}
            current = current[node]
        current[path_list[-1]] = value

    def __init__(self, root):

        self.root = root

        self.root.withdraw()
        self.root.title(f"{APP_NAME} - {VERSION}")

        self.center_window(1280, 880)
        self.root.minsize(1100, 780)

        try:
            self.root.state("zoomed")
        except Exception:
            pass

        # Support both .json and .cfg extensions mapping seamlessly
        if os.path.exists(os.path.join(BASE_DIR, "Launcher.json")):
            self.cfg_path = os.path.join(BASE_DIR, "Launcher.json")
        else:
            self.cfg_path = os.path.join(BASE_DIR, "Launcher.cfg")

        self.current_selected_section = None
        self._preview_selected_kind = None

        # Live animation state pointers
        self.is_animating = False
        self.anim_job = None
        self.anim_frame_idx = 0

        # Preview texture reference pointers
        self.logo_preview_ref = None
        self.bg_hover_preview_ref = None
        self.global_bg_preview_ref = None

        # --- FIXED SPIN PHYSICS STATE CONTROLLERS CONTAINER ---
        self.spin_physics_state = {
            "current_angle": 0.0,
            "current_speed": 0.0,
            "is_hovered": False
        }

        self._resize_timer = None

        self.create_widgets()

        # ==========================================
        # SECURE INITIALIZATION: Single-Source JSON/CFG Startup Lifecycle
        # ==========================================
        self.root.bind("<Configure>", self.on_window_configure)
        
        # Enforce total silence on background threads before parsing memory registries
        self.stop_all_prerenders()

        # UPGRADE: Check for the new JSON configuration file first to ensure active boot synchronization
        default_json = os.path.join(BASE_DIR, "Launcher.json")
        default_cfg = os.path.join(BASE_DIR, "Launcher.cfg")

        if os.path.exists(default_json):
            self.load_config_file(default_json)
        elif os.path.exists(default_cfg):
            self.load_config_file(default_cfg)
        else:
            # Fallback straight onto a clean sterile workspace if no files exist on disk
            self.reset_to_sterile_state()

        # Display the fully-populated and cached interface window layout to the user
        self.root.deiconify()

    def center_window(self, width, height):
        self.root.update_idletasks()
        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        x = (screen_width // 2) - (width // 2)
        y = (screen_height // 2) - (height // 2)
        self.root.geometry(f"{width}x{height}+{x}+{y}")

    # ==========================================
    # User Interface Construction
    # ==========================================
    def create_widgets(self):
        toolbar = ttk.Frame(self.root, padding=5)
        toolbar.pack(fill="x", side="top")

        btn_new_cfg = ttk.Button(toolbar, text="New Config", command=self.new_config)
        btn_new_cfg.pack(side="left", padx=2)
        ToolTip(btn_new_cfg, "Create a new config file from a blank template.")

        btn_load_cfg = ttk.Button(toolbar, text="Load Config", command=self.browse_load_config)
        btn_load_cfg.pack(side="left", padx=2)
        ToolTip(btn_load_cfg, "Select a config file to load.")

        btn_save_cfg = ttk.Button(toolbar, text="Save Config", command=self.save_config)
        btn_save_cfg.pack(side="left", padx=2)
        ToolTip(btn_save_cfg, "Quick save the current config file.")

        btn_saveas_cfg = ttk.Button(toolbar, text="Save Config As...", command=self.save_config_as)
        btn_saveas_cfg.pack(side="left", padx=2)
        ToolTip(btn_saveas_cfg, "Save the current config into a new file.")

        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill="both", expand=True, padx=5, pady=5)
        self.notebook.bind("<<NotebookTabChanged>>", self.on_tab_changed)

        # Tab 1: Global Settings (Host for Screen parameters and Launcher Miniature Canvas Preview)
        self.tab_settings = ttk.Frame(self.notebook, padding=10)
        self.notebook.add(self.tab_settings, text="Global Settings")
        self.build_settings_tab()

        # Tab 2: Buttons Manager (Host for buttons array data tracking matrices forms)
        self.tab_buttons = ttk.Frame(self.notebook, padding=5)
        self.notebook.add(self.tab_buttons, text="Logo Buttons")
        self.build_buttons_tab()

        # ==========================================
        # 3-Slot StatusBar
        # ==========================================
        self.statusbar = ttk.Frame(self.root, padding=(3, 2))
        self.statusbar.pack(side="bottom", fill="x")

        # Configure columns priorities to stretch the left file slot safely
        self.statusbar.grid_columnconfigure(0, weight=1)
        self.statusbar.grid_columnconfigure(1, weight=0)
        self.statusbar.grid_columnconfigure(2, weight=0)

        # Slot 1: Active Configuration File Path (Expanded to 65 characters)
        self.status_file_lbl = ttk.Label(self.statusbar, text="📁 No config file loaded", relief="sunken", anchor="w", width=55, padding=3)
        self.status_file_lbl.grid(row=0, column=0, sticky="ew", padx=1)

        # Slot 2: Real-time Telemetry Metrics (Calibrated to 42 characters)
        self.status_stats_lbl = ttk.Label(self.statusbar, text="🎮 0 button(s) | ✨ 0 active effect(s) (0 on selected)", relief="sunken", anchor="center", width=50, padding=3)
        self.status_stats_lbl.grid(row=0, column=1, sticky="ew", padx=1)

        # Slot 3: State & Live ASCII Progress Tracker (Frozen to 35 characters, Left-aligned)
        self.status_msg_lbl = ttk.Label(self.statusbar, text="💤 Idle", relief="sunken", anchor="w", width=35, padding=3, font=("Consolas", 9))
        self.status_msg_lbl.grid(row=0, column=2, sticky="ew", padx=1)

    def get_full_path_str(self, var):
        rel_or_abs = var.get().strip()
        if not rel_or_abs:
            return "No file selected"
        if os.path.isabs(rel_or_abs):
            return rel_or_abs
        return os.path.abspath(os.path.join(BASE_DIR, rel_or_abs))

    def build_settings_tab(self):
        """Builds a compact sub-notebook layout for global forms while keeping a single shared canvas preview on the right."""
        # --- ROOT CONTAINER FOR THE SETTINGS TAB ---
        main_settings_frame = ttk.Frame(self.tab_settings)
        main_settings_frame.pack(fill="both", expand=True)

        # ==========================================
        # 1. LEFT PANE: Intermediate Sub-Notebook Configuration
        # ==========================================
        self.global_sub_notebook = ttk.Notebook(main_settings_frame, width=380)
        self.global_sub_notebook.pack(side="left", fill="both", expand=False, padx=(0, 10))

        # --- SUB-NOTEBOOK TABS DECLARATION ---
        self.global_sub_tab_system = ttk.Frame(self.global_sub_notebook, padding=8)
        self.global_sub_tab_visual = ttk.Frame(self.global_sub_notebook, padding=8)
        self.global_sub_tab_other = ttk.Frame(self.global_sub_notebook, padding=8)

        self.global_sub_notebook.add(self.global_sub_tab_system, text="System Settings")
        self.global_sub_notebook.add(self.global_sub_tab_visual, text="Background Effects")
        self.global_sub_notebook.add(self.global_sub_tab_other, text="Other Settings")

        # ==========================================
        # 2. RIGHT PANE: Shared Live Layout Preview Canvas Fixed Node
        # ==========================================
        right_preview_frame = ttk.LabelFrame(main_settings_frame, text="Launcher Layout Preview", padding=5)
        right_preview_frame.pack(side="right", fill="both", expand=True)

        self.global_bg_box = ttk.Frame(right_preview_frame)
        self.global_bg_box.pack(fill="both", expand=True)
        self.global_bg_box.pack_propagate(False)

        self.preview_canvas = tk.Canvas(self.global_bg_box, bg="#1a1a1a", highlightthickness=0)
        self.preview_canvas.pack(fill="both", expand=True)

        # Interactive drag & keyboard editing state for Launcher Layout Preview
        self._preview_drag_state = {"active": False, "action": None, "section": None, "item_id": None, "start_x": 0, "start_y": 0, "orig_val1": 0.0, "orig_val2": 0.0}
        self._preview_metrics = {"off_x": 0, "off_y": 0, "final_w": 1920, "final_h": 1080, "scale": 1.0}
        self._preview_logo_rects = []

        # Unified Left-Click + MouseWheel + CTRL controls (Right-Click reserved for future context menu)
        self.preview_canvas.bind("<ButtonPress-1>", lambda e: self._on_preview_mouse_down(e, is_alt=False))
        self.preview_canvas.bind("<Alt-ButtonPress-1>", lambda e: self._on_preview_mouse_down(e, is_alt=True))
        self.preview_canvas.bind("<B1-Motion>", self._on_preview_mouse_drag)
        self.preview_canvas.bind("<ButtonRelease-1>", self._on_preview_mouse_up)

        # MouseWheel while Left-Click is held = Resize / Zoom | CTRL + MouseWheel = Rotate | ALT + Wheel = Hub/Split
        self.preview_canvas.bind("<MouseWheel>", lambda e: self._on_preview_mouse_wheel(e, mod="none"))
        self.preview_canvas.bind("<Control-MouseWheel>", lambda e: self._on_preview_mouse_wheel(e, mod="ctrl"))
        self.preview_canvas.bind("<Alt-MouseWheel>", lambda e: self._on_preview_mouse_wheel(e, mod="alt"))

        # Clean keyboard arrow bindings: Arrows alone = Move (1px) | Shift+Arrows = Resize/Zoom | Alt+Arrows = Anchor
        for key_name, (dx, dy) in [("Up", (0, -1)), ("Down", (0, 1)), ("Left", (-1, 0)), ("Right", (1, 0))]:
            self.root.bind(f"<{key_name}>", lambda e, x=dx, y=dy: self._on_preview_arrow_key(e, x, y, mod="move"))
            self.root.bind(f"<Shift-{key_name}>", lambda e, x=dx, y=dy: self._on_preview_arrow_key(e, x, y, mod="resize"))
            self.root.bind(f"<Alt-{key_name}>", lambda e, x=dx, y=dy: self._on_preview_arrow_key(e, x, y, mod="alt"))

        # ==========================================
        # 3. CORE PAYLOAD VARIABLES DEFINITIONS
        # ==========================================
        self.settings_vars = {
            "fullscreen": tk.BooleanVar(value=True),
            "debug_mode": tk.BooleanVar(value=False),
            "window_width": tk.StringVar(value="1280"),
            "window_height": tk.StringVar(value="720"),
            "virtual_width": tk.StringVar(value="1920"),
            "virtual_height": tk.StringVar(value="1080"),
            "launcher_name": tk.StringVar(value=APP_NAME),
            "launcher_version": tk.StringVar(value=VERSION),
            "show_errors": tk.BooleanVar(value=True),
            "error_color_rgb": tk.StringVar(value="255,51,51"),
            "error_size": tk.StringVar(value="14"),
            "bg_color_rgb": tk.StringVar(value="0,0,0"),
            "bg_image": tk.StringVar(value=""),
            "bg_transition": tk.BooleanVar(value=True),
            "bg_fade_duration": tk.StringVar(value="200"),
            "bg_fade_steps": tk.StringVar(value="10"),
            "bg_keep_aspect_ratio": tk.BooleanVar(value=False),
            "bg_mosaic_mode": tk.StringVar(value="0"),
            "bg_mosaic_angle": tk.StringVar(value="0.0"),
            "bg_mosaic_polygon": tk.StringVar(value="0"),
            "bg_mosaic_center_ratio": tk.StringVar(value="25"),
            "bg_mosaic_border_size": tk.StringVar(value="0"),
            "bg_mosaic_border_color": tk.StringVar(value="255,255,255"),
            "bg_mosaic_origin_x": tk.StringVar(value="960"),
            "bg_mosaic_origin_y": tk.StringVar(value="540"),
            "bg_mosaic_feather": tk.StringVar(value="0"),
            "hide_mouse": tk.BooleanVar(value=False),
            "close_on_launch": tk.BooleanVar(value=False),
            "hide_exit": tk.BooleanVar(value=False),
            "enable_refresh": tk.BooleanVar(value=True),
            "show_loading": tk.BooleanVar(value=False),
            "loading_style": tk.StringVar(value="0"),
            "loading_position": tk.StringVar(value="center"),
            "loading_show_text": tk.BooleanVar(value=True),
            "loading_percent_mode": tk.StringVar(value="text"),
            "loading_font_name": tk.StringVar(value="Arial"),
            "loading_font_size": tk.StringVar(value="14"),
            "loading_bar_rgb": tk.StringVar(value="0,220,255"),
            "loading_border_rgb": tk.StringVar(value="100,100,100"),
            "loading_text_rgb": tk.StringVar(value="255,255,255")
        }

        self.settings_vars["bg_image"].trace_add("write", lambda *args: self.refresh_launcher_preview())

        LABEL_WIDTH = 20

        # ==========================================
        # 4. SUB-TAB 1 CONTENT: SYSTEM SETTINGS FORM
        # ==========================================
        
        # --- CONTAINER FRAME: SCREEN OPTIONS ---
        frame_screen = ttk.LabelFrame(self.global_sub_tab_system, text="Screen Settings", padding=8)
        frame_screen.pack(fill="x", pady=(0, 6))

        row = 0
        lbl_fs = ttk.Label(frame_screen, text="Fullscreen Mode:", width=LABEL_WIDTH, anchor="w")
        lbl_fs.grid(row=row, column=0, sticky="w", pady=2)
        cb1 = ttk.Checkbutton(frame_screen, variable=self.settings_vars["fullscreen"])
        cb1.grid(row=row, column=1, sticky="w", pady=2)
        ctrl_fs = NumericSliderControl(frame_screen, variable=self.settings_vars["fullscreen"], min_val=0, max_val=1, step=1, shift_step=1)
        ctrl_fs.grid(row=row, column=2, sticky="ew", pady=2)
        ToolTip(lbl_fs, "Fullscreen mode for launcher window.\n[0: Disabled, 1: Enabled]")
        row += 1

        lbl_ww = ttk.Label(frame_screen, text="Window Width:", width=LABEL_WIDTH, anchor="w")
        lbl_ww.grid(row=row, column=0, sticky="w", pady=2)
        ctrl_ww = NumericSliderControl(frame_screen, variable=self.settings_vars["window_width"], min_val=640, max_val=3840, step=1, shift_step=10)
        ctrl_ww.grid(row=row, column=2, sticky="ew", pady=2)
        ToolTip(lbl_ww, "Window width in pixels (Windowed mode only).\n[Min: 640, Max: 3840]")
        row += 1

        lbl_wh = ttk.Label(frame_screen, text="Window Height:", width=LABEL_WIDTH, anchor="w")
        lbl_wh.grid(row=row, column=0, sticky="w", pady=2)
        ctrl_wh = NumericSliderControl(frame_screen, variable=self.settings_vars["window_height"], min_val=480, max_val=2160, step=1, shift_step=10)
        ctrl_wh.grid(row=row, column=2, sticky="ew", pady=2)
        ToolTip(lbl_wh, "Window height in pixels (Windowed mode only).\n[Min: 480, Max: 2160]")
        row += 1

        lbl_vw = ttk.Label(frame_screen, text="Virtual Width:", width=LABEL_WIDTH, anchor="w")
        lbl_vw.grid(row=row, column=0, sticky="w", pady=2)
        ctrl_vw = NumericSliderControl(frame_screen, variable=self.settings_vars["virtual_width"], min_val=640, max_val=3840, step=1, shift_step=10)
        ctrl_vw.grid(row=row, column=2, sticky="ew", pady=2)
        ToolTip(lbl_vw, "Virtual width the logos can be based on.\nAllows to toggle from Fullscreen to Windowed without changing the logo settings.\nUse BG or native screen width for best results.\n[Min: 640, Max: 3840]")
        row += 1

        lbl_vh = ttk.Label(frame_screen, text="Virtual Height:", width=LABEL_WIDTH, anchor="w")
        lbl_vh.grid(row=row, column=0, sticky="w", pady=2)
        ctrl_vh = NumericSliderControl(frame_screen, variable=self.settings_vars["virtual_height"], min_val=480, max_val=2160, step=1, shift_step=10)
        ctrl_vh.grid(row=row, column=2, sticky="ew", pady=2)
        ToolTip(lbl_vh, "Virtual height the logos can be based on.\nAllows to toggle from Fullscreen to Windowed without changing the logo settings.\nUse BG or native screen height for best results.\n[Min: 480, Max: 2160]")

        # --- CONTAINER FRAME: CORE LAUNCHER PROCESS & BEHAVIOUR ---
        frame_system = ttk.LabelFrame(self.global_sub_tab_system, text="System Settings", padding=8)
        frame_system.pack(fill="x", pady=(0, 6))

        row = 0
        lbl_ln = ttk.Label(frame_system, text="Launcher Title:", width=LABEL_WIDTH, anchor="w")
        lbl_ln.grid(row=row, column=0, sticky="w", pady=2)
        ent_ln = ttk.Entry(frame_system, textvariable=self.settings_vars["launcher_name"], width=20)
        ent_ln.grid(row=row, column=2, sticky="ew", pady=2)
        ToolTip(lbl_ln, "Displays a customized launcher name in the window title.\nThis a fake one to match with whatever the purpose is.")
        row += 1

        lbl_lv = ttk.Label(frame_system, text="Version Tracker:", width=LABEL_WIDTH, anchor="w")
        lbl_lv.grid(row=row, column=0, sticky="w", pady=2)
        ent_lv = ttk.Entry(frame_system, textvariable=self.settings_vars["launcher_version"], width=20)
        ent_lv.grid(row=row, column=2, sticky="ew", pady=2)
        ToolTip(lbl_lv, "Displays a customized launcher version in the window title.\nThis is also a fake version.\nIt might help you keep track.")
        row += 1

        lbl_hm = ttk.Label(frame_system, text="Hide Mouse Cursor:", width=LABEL_WIDTH, anchor="w")
        lbl_hm.grid(row=row, column=0, sticky="w", pady=2)
        cb_hm = ttk.Checkbutton(frame_system, variable=self.settings_vars["hide_mouse"])
        cb_hm.grid(row=row, column=1, sticky="w", pady=2)
        ctrl_hm = NumericSliderControl(frame_system, variable=self.settings_vars["hide_mouse"], min_val=0, max_val=1, step=1, shift_step=1)
        ctrl_hm.grid(row=row, column=2, sticky="ew", pady=2)
        ToolTip(lbl_hm, "Hide the cursor but it's still active. Keyboard arrows can be used regardless.\n[0: Disabled, 1: Enabled]")
        row += 1

        lbl_cl = ttk.Label(frame_system, text="Close on Launch:", width=LABEL_WIDTH, anchor="w")
        lbl_cl.grid(row=row, column=0, sticky="w", pady=2)
        cb_cl = ttk.Checkbutton(frame_system, variable=self.settings_vars["close_on_launch"])
        cb_cl.grid(row=row, column=1, sticky="w", pady=2)
        ctrl_cl = NumericSliderControl(frame_system, variable=self.settings_vars["close_on_launch"], min_val=0, max_val=1, step=1, shift_step=1)
        ctrl_cl.grid(row=row, column=2, sticky="ew", pady=2)
        ToolTip(lbl_cl, "Closes the launcher if a button is clicked.\nWARNING: This option might cause a crash if used in a Wine Prefix.\n[0: Disabled, 1: Enabled]")
        row += 1

        lbl_er = ttk.Label(frame_system, text="Enable F5 Refresh:", width=LABEL_WIDTH, anchor="w")
        lbl_er.grid(row=row, column=0, sticky="w", pady=2)
        cb_er = ttk.Checkbutton(frame_system, variable=self.settings_vars["enable_refresh"])
        cb_er.grid(row=row, column=1, sticky="w", pady=2)
        ctrl_er = NumericSliderControl(frame_system, variable=self.settings_vars["enable_refresh"], min_val=0, max_val=1, step=1, shift_step=1)
        ctrl_er.grid(row=row, column=2, sticky="ew", pady=2)
        ToolTip(lbl_er, "Enables a Refresh of the launcher.\nUseful if you modify the config and don't want to restart the launcher.\n[0: Disabled, 1: Enabled]")

        lbl_db = ttk.Label(frame_system, text="Debug Mode:", width=LABEL_WIDTH, anchor="w")
        lbl_db.grid(row=row, column=0, sticky="w", pady=2)
        cb_db = ttk.Checkbutton(frame_system, variable=self.settings_vars["debug_mode"])
        cb_db.grid(row=row, column=1, sticky="w", pady=2)
        ctrl_db = NumericSliderControl(frame_system, variable=self.settings_vars["debug_mode"], min_val=0, max_val=1, step=1, shift_step=1)
        ctrl_db.grid(row=row, column=2, sticky="ew", pady=2)
        ToolTip(lbl_db, "Enables simple logging.\nGenerates a raw 'launcher_debug.log' file on startup. It's still WIP though.\n[0: Disabled, 1: Enabled]")
        row += 1

        # --- CONTAINER FRAME: DIAGNOSTICS & LOGGING ERRORS OPTIONS ---
        frame_error = ttk.LabelFrame(self.global_sub_tab_system, text="Launcher Error Display Settings", padding=8)
        frame_error.pack(fill="x", pady=(0, 4))
        
        row = 0
        lbl_se = ttk.Label(frame_error, text="Show Error Messages:", width=LABEL_WIDTH, anchor="w")
        lbl_se.grid(row=row, column=0, sticky="w", pady=2)
        ToolTip(lbl_se, "Toggles system error messages.\nJust in case you forgot to set up an image or an executable.\nCompletely useless if everything is set up correctly.\n[0: Disabled, 1: Enabled]")
        cb_se = ttk.Checkbutton(frame_error, variable=self.settings_vars["show_errors"])
        cb_se.grid(row=row, column=1, sticky="w", pady=2)
        ctrl_se = NumericSliderControl(frame_error, variable=self.settings_vars["show_errors"], min_val=0, max_val=1, step=1, shift_step=1)
        ctrl_se.grid(row=row, column=2, sticky="ew", pady=2)
        row += 1
        
        lbl_es = ttk.Label(frame_error, text="Error Text Size:", width=LABEL_WIDTH, anchor="w")
        lbl_es.grid(row=row, column=0, sticky="w", pady=2)
        ToolTip(lbl_es, "Allows to change the text size of the error. Nothing special.")
        ctrl_es = NumericSliderControl(frame_error, variable=self.settings_vars["error_size"], min_val=8, max_val=48, step=1, shift_step=2)
        ctrl_es.grid(row=row, column=2, sticky="ew", pady=2)
        row += 1

        lbl_ec = ttk.Label(frame_error, text="Error Text Color RGB:", width=LABEL_WIDTH, anchor="w")
        lbl_ec.grid(row=row, column=0, sticky="w", pady=2)
        ToolTip(lbl_ec, "Allows to change the color of the error message.\nRed is usually used for errors but the choice is yours.\n[Values: 0-255 per channel]")
        ec_frame = ttk.Frame(frame_error)
        ec_frame.grid(row=row, column=2, sticky="ew", pady=2)
        ent_ec = ttk.Entry(ec_frame, textvariable=self.settings_vars["error_color_rgb"], width=14)
        ent_ec.pack(side="left")
        self.error_color_swatch = tk.Button(ec_frame, width=3, bg="#ff3333", command=lambda: self.pick_color(self.settings_vars["error_color_rgb"], self.error_color_swatch))
        self.error_color_swatch.pack(side="left", padx=(5, 0))
        self.settings_vars["error_color_rgb"].trace_add("write", lambda *args: self.update_swatch(self.settings_vars["error_color_rgb"].get(), self.error_color_swatch))

        # ==========================================
        # 5. SUB-TAB 2 CONTENT: VISUAL SETTINGS FORM
        # ==========================================
        
        # --- CONTAINER FRAME: FALLBACK BG AND IMAGE ASSETS ---
        frame_bg = ttk.LabelFrame(self.global_sub_tab_visual, text="Background Settings", padding=8)
        frame_bg.pack(fill="x", pady=(0, 6))

        row = 0
        lbl_rgb = ttk.Label(frame_bg, text="Fallback BG Color:", width=LABEL_WIDTH, anchor="w")
        lbl_rgb.grid(row=row, column=0, sticky="w", pady=2)
        rgb_frame = ttk.Frame(frame_bg)
        rgb_frame.grid(row=row, column=2, sticky="ew", pady=2)
        ent_rgb = ttk.Entry(rgb_frame, textvariable=self.settings_vars["bg_color_rgb"], width=14)
        ent_rgb.pack(side="left")
        self.bg_color_swatch = tk.Button(rgb_frame, width=3, bg="#000000", command=lambda: self.pick_color(self.settings_vars["bg_color_rgb"], self.bg_color_swatch))
        self.bg_color_swatch.pack(side="left", padx=(5, 0))
        ToolTip(lbl_rgb, "Default/fallback background color.\nUsed when the default background image is missing.\n[Values: 0-255 per channel]")
        self.settings_vars["bg_color_rgb"].trace_add("write", lambda *args: self.update_swatch(self.settings_vars["bg_color_rgb"].get(), self.bg_color_swatch))
        row += 1

        lbl_bg = ttk.Label(frame_bg, text="Default BG Image:", width=LABEL_WIDTH, anchor="w")
        lbl_bg.grid(row=row, column=0, sticky="w", pady=2)
        bg_entry_frame = ttk.Frame(frame_bg)
        bg_entry_frame.grid(row=row, column=2, sticky="ew", pady=2)
        ent_bg = ttk.Entry(bg_entry_frame, textvariable=self.settings_vars["bg_image"], width=25)
        ent_bg.pack(side="left", fill="x", expand=True)
        ToolTip(lbl_bg, "Default/fallback background image displayed at launcher startup.")
        ttk.Button(bg_entry_frame, text="...", width=3, command=lambda: self.browse_file(self.settings_vars["bg_image"])).pack(side="left", padx=(2, 0))
        row += 1

        lbl_tr = ttk.Label(frame_bg, text="Enable BG Transition:", width=LABEL_WIDTH, anchor="w")
        lbl_tr.grid(row=row, column=0, sticky="w", pady=2)
        cb_tr = ttk.Checkbutton(frame_bg, variable=self.settings_vars["bg_transition"])
        cb_tr.grid(row=row, column=1, sticky="w", pady=2)
        ctrl_tr = NumericSliderControl(frame_bg, variable=self.settings_vars["bg_transition"], min_val=0, max_val=1, step=1, shift_step=1)
        ctrl_tr.grid(row=row, column=2, sticky="ew", pady=2)
        ToolTip(lbl_tr, "Enables the default/fallback background image between logo hovering.\n"
            "If disabled, the global background will only be displayed at startup,\n"
            "but will be ignored when hovering from one logo to another.\n[0: Disabled, 1: Enabled]")
        row += 1

        lbl_fd = ttk.Label(frame_bg, text="Fade Duration (ms):", width=LABEL_WIDTH, anchor="w")
        lbl_fd.grid(row=row, column=0, sticky="w", pady=2)
        ctrl_fd = NumericSliderControl(frame_bg, variable=self.settings_vars["bg_fade_duration"], min_val=0, max_val=2000, step=1, shift_step=10)
        ctrl_fd.grid(row=row, column=2, sticky="ew", pady=2)
        ToolTip(lbl_fd, "Fading transition duration in milliseconds.\n[Min: 0, Max: 2000]")
        row += 1

        lbl_fs_step = ttk.Label(frame_bg, text="Fade Steps:", width=LABEL_WIDTH, anchor="w")
        lbl_fs_step.grid(row=row, column=0, sticky="w", pady=2)
        ctrl_fs = NumericSliderControl(frame_bg, variable=self.settings_vars["bg_fade_steps"], min_val=1, max_val=50, step=1, shift_step=5)
        ctrl_fs.grid(row=row, column=2, sticky="ew", pady=2)
        ToolTip(lbl_fs_step, "Number of animation frames during transition fade.\nTry to keep it small for best results. [Min: 1, Max: 50]")
        row += 1

        lbl_bkar = ttk.Label(frame_bg, text="Keep Aspect Ratio:", width=LABEL_WIDTH, anchor="w")
        lbl_bkar.grid(row=row, column=0, sticky="w", pady=2)
        cb_bkar = ttk.Checkbutton(frame_bg, variable=self.settings_vars["bg_keep_aspect_ratio"])
        cb_bkar.grid(row=row, column=1, sticky="w", pady=2)
        ctrl_bkar = NumericSliderControl(frame_bg, variable=self.settings_vars["bg_keep_aspect_ratio"], min_val=0, max_val=1, step=1, shift_step=1)
        ctrl_bkar.grid(row=row, column=2, sticky="ew", pady=2)
        ToolTip(lbl_bkar, "Allows to keep the original aspect ratio of the background.\nDisabling it will stretch the image to fit the screen.\n[0: Disabled, 1: Enabled]")

        # --- CONTAINER FRAME: BACKGROUND MOSAIC SETTINGS ---
        frame_mosaic = ttk.LabelFrame(self.global_sub_tab_visual, text="Background Mosaic Settings", padding=8)
        frame_mosaic.pack(fill="x", pady=(0, 6))

        row = 0
        lbl_mmode = ttk.Label(frame_mosaic, text="Mosaic Mode:", width=LABEL_WIDTH, anchor="w")
        lbl_mmode.grid(row=row, column=0, sticky="w", pady=2)
        mosaic_modes_labels = ["0 - Disabled", "1 - Pie (Circular)", "2 - Donut (Hub)", "3 - Bands (Parallel)", "4 - Grid (Matrix)"]
        cb_mmode = ttk.Combobox(frame_mosaic, values=mosaic_modes_labels, state="readonly", width=18)
        cb_mmode.grid(row=row, column=2, sticky="ew", pady=2)
        ToolTip(lbl_mmode, "Splits screen into portions based on active buttons:\n[0: Off | 1: Pie | 2: Donut | 3: Bands | 4: Grid]")
        row += 1

        lbl_mox = ttk.Label(frame_mosaic, text="Anchor Origin X:", width=LABEL_WIDTH, anchor="w")
        lbl_mox.grid(row=row, column=0, sticky="w", pady=2)
        ctrl_mox = NumericSliderControl(frame_mosaic, variable=self.settings_vars["bg_mosaic_origin_x"], min_val=0, max_val=3840, step=1, shift_step=20)
        ctrl_mox.grid(row=row, column=2, sticky="ew", pady=2)
        ToolTip(lbl_mox, "Horizontal mosaic anchor position in virtual pixels (0 = Left, 960 = Center on 1920w).")
        row += 1

        lbl_moy = ttk.Label(frame_mosaic, text="Anchor Origin Y:", width=LABEL_WIDTH, anchor="w")
        lbl_moy.grid(row=row, column=0, sticky="w", pady=2)
        ctrl_moy = NumericSliderControl(frame_mosaic, variable=self.settings_vars["bg_mosaic_origin_y"], min_val=0, max_val=2160, step=1, shift_step=20)
        ctrl_moy.grid(row=row, column=2, sticky="ew", pady=2)
        ToolTip(lbl_moy, "Vertical mosaic anchor position in virtual pixels (0 = Top, 540 = Center on 1080h).")
        row += 1

        lbl_mfeath = ttk.Label(frame_mosaic, text="Edge Blend (px):", width=LABEL_WIDTH, anchor="w")
        lbl_mfeath.grid(row=row, column=0, sticky="w", pady=2)
        ctrl_mfeath = NumericSliderControl(frame_mosaic, variable=self.settings_vars["bg_mosaic_feather"], min_val=-250, max_val=250, step=1, shift_step=5)
        ctrl_mfeath.grid(row=row, column=2, sticky="ew", pady=2)
        ToolTip(lbl_mfeath, "Blends the borders where mosaic images meet.\nThis avoids bothering an AI to generate a similar image.\n[0: Sharp edge | (+): Smooth Gaussian | (-): Linear Box blend]")

        # Sync combobox index with settings_vars["bg_mosaic_mode"]
        def on_mosaic_mode_select(event):
            idx = cb_mmode.current()
            if idx >= 0:
                self.settings_vars["bg_mosaic_mode"].set(str(idx))

        def sync_mosaic_combo(*args):
            val = str(self.settings_vars["bg_mosaic_mode"].get()).strip()
            for item in mosaic_modes_labels:
                if item.startswith(val):
                    cb_mmode.set(item)
                    break

        cb_mmode.bind("<<ComboboxSelected>>", on_mosaic_mode_select)
        self.settings_vars["bg_mosaic_mode"].trace_add("write", sync_mosaic_combo)
        sync_mosaic_combo()
        row += 1

        lbl_mang = ttk.Label(frame_mosaic, text="Split Angle (°):", width=LABEL_WIDTH, anchor="w")
        lbl_mang.grid(row=row, column=0, sticky="w", pady=2)
        ctrl_mang = NumericSliderControl(frame_mosaic, variable=self.settings_vars["bg_mosaic_angle"], min_val=-360.0, max_val=360.0, step=1.0, shift_step=15.0, is_float=True)
        ctrl_mang.grid(row=row, column=2, sticky="ew", pady=2)
        ToolTip(lbl_mang, "Defines the entry angle all portions will be based on.\n(+) Sequential split angle | (-) Automatic symmetry centered on axis.")
        row += 1

        lbl_mpoly = ttk.Label(frame_mosaic, text="Polygon Sides:", width=LABEL_WIDTH, anchor="w")
        lbl_mpoly.grid(row=row, column=0, sticky="w", pady=2)
        ctrl_mpoly = NumericSliderControl(frame_mosaic, variable=self.settings_vars["bg_mosaic_polygon"], min_val=0, max_val=15, step=1, shift_step=1)
        ctrl_mpoly.grid(row=row, column=2, sticky="ew", pady=2)
        ToolTip(lbl_mpoly, "Defines the anchor shape.\n0: Circle | 1: Half-Circle | 2: Peanut | 3-15: Regular Polygon")
        row += 1

        lbl_mhub = ttk.Label(frame_mosaic, text="Center Hub Size:", width=LABEL_WIDTH, anchor="w")
        lbl_mhub.grid(row=row, column=0, sticky="w", pady=2)
        ctrl_mhub = NumericSliderControl(frame_mosaic, variable=self.settings_vars["bg_mosaic_center_ratio"], min_val=0, max_val=50, step=1, shift_step=5)
        ctrl_mhub.grid(row=row, column=2, sticky="ew", pady=2)
        ToolTip(lbl_mhub, "Defines the anchor size. (% of screen height).\n[0: Disabled | 1-50: Active]")
        row += 1

        lbl_mbord = ttk.Label(frame_mosaic, text="Divider Size (px):", width=LABEL_WIDTH, anchor="w")
        lbl_mbord.grid(row=row, column=0, sticky="w", pady=2)
        ctrl_mbord = NumericSliderControl(frame_mosaic, variable=self.settings_vars["bg_mosaic_border_size"], min_val=0, max_val=20, step=1, shift_step=2)
        ctrl_mbord.grid(row=row, column=2, sticky="ew", pady=2)
        ToolTip(lbl_mbord, "Thickness of the border line separating mosaic slices.\nBorders will still appear if Edge Blending is used\n[0: Seamless edge-to-edge]")
        row += 1

        lbl_mcol = ttk.Label(frame_mosaic, text="Divider Color RGB:", width=LABEL_WIDTH, anchor="w")
        lbl_mcol.grid(row=row, column=0, sticky="w", pady=2)
        mcol_frame = ttk.Frame(frame_mosaic)
        mcol_frame.grid(row=row, column=2, sticky="ew", pady=2)
        ent_mcol = ttk.Entry(mcol_frame, textvariable=self.settings_vars["bg_mosaic_border_color"], width=12)
        ent_mcol.pack(side="left")
        self.mosaic_border_swatch = tk.Button(mcol_frame, width=2, bg="#ffffff", command=lambda: self.pick_color(self.settings_vars["bg_mosaic_border_color"], self.mosaic_border_swatch))
        self.mosaic_border_swatch.pack(side="left", padx=(4, 0))
        self.settings_vars["bg_mosaic_border_color"].trace_add("write", lambda *args: self.update_swatch(self.settings_vars["bg_mosaic_border_color"].get(), self.mosaic_border_swatch))
        ToolTip(lbl_mcol, "Color of the dividing borders between mosaic slices.\nCompletely irrelevent if Divider Size = 0.")

        # --- CONTAINER FRAME: PROGRESS BAR DESIGNS & STYLES (IN OTHER SETTINGS) ---
        frame_loader = ttk.LabelFrame(self.global_sub_tab_other, text="Loading ProgressBar Options", padding=8)
        frame_loader.pack(fill="x", pady=(0, 6))

        row = 0
        lbl_sl = ttk.Label(frame_loader, text="Show Loading Screen:", width=LABEL_WIDTH, anchor="w")
        lbl_sl.grid(row=row, column=0, sticky="w", pady=2)
        cb_sl = ttk.Checkbutton(frame_loader, variable=self.settings_vars["show_loading"])
        cb_sl.grid(row=row, column=1, sticky="w", pady=2)
        ctrl_sl = NumericSliderControl(frame_loader, variable=self.settings_vars["show_loading"], min_val=0, max_val=1, step=1, shift_step=1)
        ctrl_sl.grid(row=row, column=2, sticky="ew", pady=2)
        ToolTip(lbl_sl, "Enables a loading progression bar if that's your thing.\nIt's not a fake one, it actually loads the stuff to load.\n[0: Disabled, 1: Enabled]")
        row += 1

        lbl_lst = ttk.Label(frame_loader, text="Loading Style:", width=LABEL_WIDTH, anchor="w")
        lbl_lst.grid(row=row, column=0, sticky="w", pady=2)
        ctrl_lst = NumericSliderControl(frame_loader, variable=self.settings_vars["loading_style"], min_val=0, max_val=1, step=1, shift_step=1)
        ctrl_lst.grid(row=row, column=2, sticky="ew", pady=2)
        ToolTip(lbl_lst, "Progression bar style.\n[0: Smooth Continuous Line, 1: Retro Arcade Blocks]")
        row += 1

        lbl_lpos = ttk.Label(frame_loader, text="Screen Position:", width=LABEL_WIDTH, anchor="w")
        lbl_lpos.grid(row=row, column=0, sticky="w", pady=2)
        cb_lpos = ttk.Combobox(frame_loader, textvariable=self.settings_vars["loading_position"], values=["top", "center", "bottom"], state="readonly", width=12)
        cb_lpos.grid(row=row, column=2, sticky="w", pady=2)
        ToolTip(lbl_lpos, "Allows you to choose where to display the loading bar.\n[top, center, bottom]")
        row += 1

        lbl_sltx = ttk.Label(frame_loader, text="Show Loading Text:", width=LABEL_WIDTH, anchor="w")
        lbl_sltx.grid(row=row, column=0, sticky="w", pady=2)
        cb_sltx = ttk.Checkbutton(frame_loader, variable=self.settings_vars["loading_show_text"])
        cb_sltx.grid(row=row, column=1, sticky="w", pady=2)
        ctrl_sltx = NumericSliderControl(frame_loader, variable=self.settings_vars["loading_show_text"], min_val=0, max_val=1, step=1, shift_step=1)
        ctrl_sltx.grid(row=row, column=2, sticky="ew", pady=2)
        ToolTip(lbl_sltx, "Allows you to display the loading text, if you're interested.\n[0: Hidden, 1: Displayed]")
        row += 1

        lbl_lpcm = ttk.Label(frame_loader, text="Percentage Mode:", width=LABEL_WIDTH, anchor="w")
        lbl_lpcm.grid(row=row, column=0, sticky="w", pady=2)
        cb_lpcm = ttk.Combobox(frame_loader, textvariable=self.settings_vars["loading_percent_mode"], values=["left", "right", "text"], state="readonly", width=12)
        cb_lpcm.grid(row=row, column=2, sticky="w", pady=2)
        ToolTip(lbl_lpcm, "Allows you to choose where the loading percentage is displayed.\n[left/right: Next to the bar, text: Embedded inside bar]")
        row += 1

        lbl_lfn = ttk.Label(frame_loader, text="Font Name:", width=LABEL_WIDTH, anchor="w")
        lbl_lfn.grid(row=row, column=0, sticky="w", pady=2)
        
        # DYNAMIC FIX: Enumerate, filter, and sort every available OS system font family string
        try:
            available_fonts = list(tkfont.families())
            # Clean duplicate family pointers and ignore internal symbol charts
            available_fonts = sorted(list(set([f for f in available_fonts if f and not f.startswith("@")])))
        except Exception:
            available_fonts = ["Arial", "Courier New", "Impact", "Segoe UI", "Times New Roman", "Verdana"]

        # Instantiate a read-only drop-down menu with auto-scrolling list box
        cb_lfn = ttk.Combobox(frame_loader, textvariable=self.settings_vars["loading_font_name"], values=available_fonts, state="readonly", width=28)
        cb_lfn.grid(row=row, column=2, sticky="ew", pady=2)
        ToolTip(lbl_lfn, "You can choose any font you like here.")
        row += 1

        lbl_lfs = ttk.Label(frame_loader, text="Font Size:", width=LABEL_WIDTH, anchor="w")
        lbl_lfs.grid(row=row, column=0, sticky="w", pady=2)
        ctrl_lfs = NumericSliderControl(frame_loader, variable=self.settings_vars["loading_font_size"], min_val=8, max_val=48, step=1, shift_step=2)
        ctrl_lfs.grid(row=row, column=2, sticky="ew", pady=2)
        ToolTip(lbl_lfs, "The font size of the loading text.")
        row += 1

        lbl_lbrg = ttk.Label(frame_loader, text="Bar Color RGB:", width=LABEL_WIDTH, anchor="w")
        lbl_lbrg.grid(row=row, column=0, sticky="w", pady=2)
        lbrg_frame = ttk.Frame(frame_loader)
        lbrg_frame.grid(row=row, column=2, sticky="ew", pady=2)
        ent_lbrg = ttk.Entry(lbrg_frame, textvariable=self.settings_vars["loading_bar_rgb"], width=12)
        ent_lbrg.pack(side="left")
        self.lbar_swatch = tk.Button(lbrg_frame, width=2, bg="#00dcff", command=lambda: self.pick_color(self.settings_vars["loading_bar_rgb"], self.lbar_swatch))
        self.lbar_swatch.pack(side="left", padx=(4, 0))
        self.settings_vars["loading_bar_rgb"].trace_add("write", lambda *args: self.update_swatch(self.settings_vars["loading_bar_rgb"].get(), self.lbar_swatch))
        ToolTip(lbl_lbrg, "Here you can choose the color of the progression bar.")
        row += 1

        lbl_lbdg = ttk.Label(frame_loader, text="Border Color RGB:", width=LABEL_WIDTH, anchor="w")
        lbl_lbdg.grid(row=row, column=0, sticky="w", pady=2)
        lbdg_frame = ttk.Frame(frame_loader)
        lbdg_frame.grid(row=row, column=2, sticky="ew", pady=2)
        ent_lbdg = ttk.Entry(lbdg_frame, textvariable=self.settings_vars["loading_border_rgb"], width=12)
        ent_lbdg.pack(side="left")

        self.lbd_swatch = tk.Button(lbdg_frame, width=2, bg="#646464", command=lambda: self.pick_color(self.settings_vars["loading_border_rgb"], self.lbd_swatch))
        self.lbd_swatch.pack(side="left", padx=(4, 0))
        self.settings_vars["loading_border_rgb"].trace_add("write", lambda *args: self.update_swatch(self.settings_vars["loading_border_rgb"].get(), self.lbd_swatch))
        ToolTip(lbl_lbdg, "Here you can choose the color of the loading grid.")
        row += 1
        lbl_ltxg = ttk.Label(frame_loader, text="Text Color RGB:", width=LABEL_WIDTH, anchor="w")
        lbl_ltxg.grid(row=row, column=0, sticky="w", pady=2)
        ltxg_frame = ttk.Frame(frame_loader)
        ltxg_frame.grid(row=row, column=2, sticky="ew", pady=2)
        ent_ltxg = ttk.Entry(ltxg_frame, textvariable=self.settings_vars["loading_text_rgb"], width=12)
        ent_ltxg.pack(side="left")
        self.ltx_swatch = tk.Button(ltxg_frame, width=2, bg="#ffffff", command=lambda: self.pick_color(self.settings_vars["loading_text_rgb"], self.ltx_swatch))
        self.ltx_swatch.pack(side="left", padx=(4, 0))
        self.settings_vars["loading_text_rgb"].trace_add("write", lambda *args: self.update_swatch(self.settings_vars["loading_text_rgb"].get(), self.ltx_swatch))
        ToolTip(lbl_ltxg, "And here you can choose the color of the loading text.")

        # ==========================================
        # 6. INTERACTIVE AUTO-REFRESH SIGNALS HOOKS (WITH 400MS DEBOUNCE SHIELD)
        # ==========================================
        self._global_preview_debounce_job = None

        def trigger_global_canvas_refresh(*args):
            if getattr(self, "_internal_loading", False) or getattr(self, "_is_fast_dragging", False):
                return
            if self._global_preview_debounce_job is not None:
                self.root.after_cancel(self._global_preview_debounce_job)
            
            def _exec_delayed_refresh():
                self._global_preview_debounce_job = None
                if not getattr(self, "_is_fast_dragging", False):
                    self.root.update_idletasks()
                    self.refresh_launcher_preview()

            self._global_preview_debounce_job = self.root.after(400, _exec_delayed_refresh)

        if hasattr(self, "settings_vars"):
            for var_key, var_obj in self.settings_vars.items():
                try:
                    for info in var_obj.trace_info():
                        if "trigger_global_canvas_refresh" in str(info):
                            var_obj.trace_remove(*info[:2])
                except Exception:
                    pass
                var_obj.trace_add("write", trigger_global_canvas_refresh)


    def update_statusbar_metrics(self, custom_msg=None):
        """Calculates parameters registries tallies directly out of JSON mapping data schemas."""
        if getattr(self, "_internal_loading", False) and not custom_msg:
            return

        if hasattr(self, "cfg_path") and self.cfg_path and os.path.exists(self.cfg_path):
            self.status_file_lbl.config(text=f"📁 Active File: {self.cfg_path}")
        else:
            self.status_file_lbl.config(text="📁 No configuration file loaded")

        buttons_count = 0
        active_effects_count = 0
        selected_effects_count = 0

        if hasattr(self, "raw_json_data") and isinstance(self.raw_json_data, dict):
            button_sections = [s for s in self.raw_json_data.keys() if s != "SETTINGS"]
            buttons_count = len(button_sections)

            for sec in button_sections:
                sec_dict = self.raw_json_data[sec]
                for key, meta in self.MASTER_REGISTRY.items():
                    if meta["scope"] == "BUTTON" and key.startswith("hover_") and meta["path"][-1] == "mode":
                        try:
                            val = float(self._get_nested_json_value(sec_dict, meta["path"], 0))
                            if val > 0:
                                active_effects_count += 1
                                if sec == self.current_selected_section:
                                    selected_effects_count += 1
                        except (ValueError, TypeError):
                            pass

        self.status_stats_lbl.config(text=f"🎮 {buttons_count} button(s) | ✨ {active_effects_count} active effect(s) ({selected_effects_count} on selected)")

        if custom_msg:
          if hasattr(self, "status_msg_lbl") and self.status_msg_lbl.winfo_exists():
              self.status_msg_lbl.config(text=custom_msg, foreground="")
              self.status_msg_lbl.update_idletasks()
        else:
            if hasattr(self, "status_msg_lbl") and self.status_msg_lbl.winfo_exists():
                self.status_msg_lbl.config(text="💤 Idle", foreground="")

        if custom_msg in ("Ready", "💤 Idle"):
            self.status_file_lbl.config(foreground="")

    def build_buttons_tab(self):
        """Builds the layout panels with an all-inclusive sub-notebook and a shared image preview footer."""
        main_frame = ttk.Frame(self.tab_buttons)
        main_frame.pack(fill="both", expand=True)

        # 1. Left Sidebar: Sections selection listbox with Vertical Scrollbar
        left_frame = ttk.Frame(main_frame, padding=5, width=170)
        left_frame.pack(side="left", fill="y")
        left_frame.pack_propagate(False)

        ttk.Label(left_frame, text="Sections:", font=("Segoe UI", 9, "bold")).pack(anchor="w")
        
        list_container = ttk.Frame(left_frame)
        list_container.pack(fill="x", side="top", pady=(2, 4))

        list_scroll = ttk.Scrollbar(list_container, orient="vertical")
        self.sections_listbox = tk.Listbox(list_container, width=16, height=10, exportselection=False, yscrollcommand=list_scroll.set)
        list_scroll.config(command=self.sections_listbox.yview)

        list_scroll.pack(side="right", fill="y")
        self.sections_listbox.pack(side="left", fill="both", expand=True)
        
        self.sections_listbox.bind("<<ListboxSelect>>", self.on_section_select)
        self.sections_listbox.bind("<B1-Motion>", lambda e: "break")

        btn_bar = ttk.Frame(left_frame, padding=2)
        btn_bar.pack(fill="x", side="top", pady=2)

        # Row of Up / Down arrow buttons to reorder buttons and mosaic slices
        order_bar = ttk.Frame(btn_bar)
        order_bar.pack(fill="x", pady=(0, 3))
        order_bar.grid_columnconfigure(0, weight=1)
        order_bar.grid_columnconfigure(1, weight=1)

        self.btn_move_up = ttk.Button(order_bar, text="▲", command=lambda: self.move_section_order(-1))
        self.btn_move_up.grid(row=0, column=0, sticky="ew", padx=(0, 1))
        ToolTip(self.btn_move_up, "Move selected button UP (changes mosaic slice order).")

        self.btn_move_down = ttk.Button(order_bar, text="▼", command=lambda: self.move_section_order(1))
        self.btn_move_down.grid(row=0, column=1, sticky="ew", padx=(1, 0))
        ToolTip(self.btn_move_down, "Move selected button DOWN (changes mosaic slice order).")

        self.btn_add_game = ttk.Button(btn_bar, text="Add Button", command=self.add_custom_section)
        self.btn_add_game.pack(side="top", fill="x", pady=1)
        ToolTip(self.btn_add_game, "That's the button to create a new button.")

        self.btn_delete_sec = ttk.Button(btn_bar, text="Delete Selected", command=self.delete_selected_section)
        self.btn_delete_sec.pack(side="top", fill="x", pady=1)
        ToolTip(self.btn_delete_sec, "That's the button to delete the selected button.")

        # 2. Right Workspace Container
        right_frame = ttk.Frame(main_frame, padding=5)
        right_frame.pack(side="right", fill="both", expand=True)

        # THE NEW ALL-INCLUSIVE SUB-NOTEBOOK (Renders at the very top of the right frame)
        self.effects_notebook = ttk.Notebook(right_frame)
        self.effects_notebook.pack(fill="both", expand=True, side="top", pady=2)

        def on_effects_subtab_changed(event):
            if getattr(self, "_internal_loading", False):
                return
            if hasattr(self, "bg_render_job") and self.bg_render_job:
                self.root.after_cancel(self.bg_render_job)
                self.bg_render_job = None
            self.trigger_silent_prerender()

        self.effects_notebook.bind("<<NotebookTabChanged>>", on_effects_subtab_changed)

        # Declaration of the 5 clean synchronized sub-tabs sheets
        self.sub_tab_behaviour = ttk.Frame(self.effects_notebook, padding=5)
        self.sub_tab_geometry = ttk.Frame(self.effects_notebook, padding=5)
        self.sub_tab_color = ttk.Frame(self.effects_notebook, padding=5)
        self.sub_tab_interference = ttk.Frame(self.effects_notebook, padding=5)
        
        # UPGRADE: Added the universal extensible "Extra Effects" sub-tab sheet container
        self.sub_tab_extra = ttk.Frame(self.effects_notebook, padding=5)

        self.effects_notebook.add(self.sub_tab_behaviour, text="Global Behaviour")
        self.effects_notebook.add(self.sub_tab_geometry, text="Geometry & Layout")
        self.effects_notebook.add(self.sub_tab_color, text="Colorization & Light")
        self.effects_notebook.add(self.sub_tab_interference, text="Interference & Corruption")
        self.effects_notebook.add(self.sub_tab_extra, text="Extra Effects")

        # BOTTOM PART: Fixed Shared Image Previews frame (Anchored safely at the bottom)
        previews_container = ttk.LabelFrame(right_frame, text="Button Image Previews", padding=5)
        previews_container.pack(fill="x", side="bottom", pady=(4, 0))

        previews_container.grid_columnconfigure(0, weight=0)
        previews_container.grid_columnconfigure(1, weight=1, uniform="preview_cols")
        previews_container.grid_columnconfigure(2, weight=1, uniform="preview_cols")

        # COLUMN 0: Action Controls Stack (Play Effects & Export GIF)
        actions_col = ttk.Frame(previews_container, padding=(2, 10))
        actions_col.grid(row=0, column=0, sticky="ns", padx=(2, 6), pady=2)

        self.btn_play_effects = ttk.Button(
            actions_col, 
            text="Play Effects", 
            width=14,
            command=self.toggle_effects_preview
        )
        self.btn_play_effects.pack(side="top", fill="x", pady=(0, 6), ipady=4)
        ToolTip(self.btn_play_effects, "Starts or stops the live visual preview. Useful if you want to experiment.")

        self.btn_export_gif = ttk.Button(
            actions_col,
            text="Export GIF...",
            width=14,
            command=self.export_logo_animated_gif
        )
        self.btn_export_gif.pack(side="top", fill="x", pady=2, ipady=4)
        ToolTip(self.btn_export_gif, "Generates an animated GIF file with all enabled. Useful if you want to show off.")

        # COLUMN 1: Logo Box with integrated Light/Dark toggle controller (Taller 235px height)
        logo_box_frame = ttk.LabelFrame(previews_container, text="Logo Preview", padding=3)
        logo_box_frame.grid(row=0, column=1, sticky="nsew", padx=5, pady=2)

        self.logo_bg_mode = "dark"
        self.show_alpha_zone = tk.BooleanVar(value=False)

        self.logo_box = tk.Frame(logo_box_frame, height=235, bg="#2b2b2b")
        self.logo_box.pack(fill="both", expand=True)
        self.logo_box.pack_propagate(False)

        self.logo_preview_lbl = tk.Label(self.logo_box, text="No Logo Image", bg="#2b2b2b", fg="#888888")
        self.logo_preview_lbl.place(relx=0.5, rely=0.5, anchor="center", x=0, y=0)

        def toggle_logo_background():
            if self.logo_bg_mode == "dark":
                self.logo_bg_mode = "light"
                btn_toggle.config(text="☀️")
                self.logo_preview_lbl.config(bg="#e0e0e0")
                self.logo_box.config(bg="#e0e0e0")
                toggle_tip.text_or_func = "Click to switch preview background to Dark Mode.\nUseful for light-colored logos contrast."
            else:
                self.logo_bg_mode = "dark"
                btn_toggle.config(text="🌙")
                self.logo_preview_lbl.config(bg="#2b2b2b")
                self.logo_box.config(bg="#2b2b2b")
                toggle_tip.text_or_func = "Click to switch preview background to Light Mode.\nUseful for dark-colored logos contrast."
            
            if hasattr(self, "btn_vars") and "logo_path" in self.btn_vars:
                self.update_image_preview(self.btn_vars["logo_path"].get(), self.logo_preview_lbl, "logo")

        def toggle_alpha_zone_visibility():
            self.show_alpha_zone.set(not self.show_alpha_zone.get())
            if hasattr(self, "btn_vars") and "logo_path" in self.btn_vars:
                self.update_image_preview(self.btn_vars["logo_path"].get(), self.logo_preview_lbl, "logo")

        btn_toggle = tk.Button(self.logo_box, text="🌙", font=("Segoe UI Emoji", 9), bg="#1e1e1e", fg="#ffffff", relief="flat", activebackground="#333333", command=toggle_logo_background)
        btn_toggle.place(relx=1.0, rely=0.0, anchor="ne", x=-2, y=2)
        toggle_tip = ToolTip(btn_toggle, "Click to switch preview background to Light Mode.\nUseful for dark-colored logos contrast.")

        btn_alpha_toggle = tk.Button(self.logo_box, text="👁️", font=("Segoe UI Emoji", 9), bg="#1e1e1e", fg="#ffffff", relief="flat", activebackground="#333333", command=toggle_alpha_zone_visibility)
        btn_alpha_toggle.place(relx=0.0, rely=0.0, anchor="nw", x=2, y=2)
        ToolTip(btn_alpha_toggle, "Click to show/hide the transparency boundaries. Who knows, you might need it.")

        # COLUMN 2: Hover Background remains independent (Matching 235px height)
        bg_hover_box_frame = ttk.LabelFrame(previews_container, text="Hover Background Preview", padding=3)
        bg_hover_box_frame.grid(row=0, column=2, sticky="nsew", padx=5, pady=2)

        self.bg_hover_box = tk.Frame(bg_hover_box_frame, height=235, bg="#2b2b2b")
        self.bg_hover_box.pack(fill="both", expand=True)
        self.bg_hover_box.pack_propagate(False)

        self.bg_hover_preview_lbl = tk.Label(self.bg_hover_box, text="No Hover BG Image", bg="#2b2b2b", fg="#888888")
        self.bg_hover_preview_lbl.pack(fill="both", expand=True)

        self.btn_vars = {}
        self.btn_row_frames = {}
        self.btn_row_widgets = {}
        self.btn_field_configs = {}
        
        self.build_grouped_form()

    def _validate_section_tag_input(self, char_inserted):
        """Strict structural guard: Blocks spaces and special characters, allowing only alphanumeric, underscores, and dashes."""
        # Accept letters, numbers, underscore and dash. Reject anything else in real-time.
        return all(c.isalnum() or c in ("_", "-") for c in char_inserted)

    def _create_scrollable_tab_frame(self, parent_notebook_tab):
        """Helper matrix subroutine wrapping any sub-tab inside a dual-axis scrollable canvas."""
        canvas = tk.Canvas(parent_notebook_tab, borderwidth=0, highlightthickness=0)
        v_scroll = ttk.Scrollbar(parent_notebook_tab, orient="vertical", command=canvas.yview)
        h_scroll = ttk.Scrollbar(parent_notebook_tab, orient="horizontal", command=canvas.xview)
        
        scroll_content_frame = ttk.Frame(canvas, padding=6)
        
        scroll_content_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        # Create persistent windows node binding
        canvas.create_window((0, 0), window=scroll_content_frame, anchor="nw")
        canvas.configure(xscrollcommand=h_scroll.set, yscrollcommand=v_scroll.set)
        
        # Layout pack geometry dispatch
        h_scroll.pack(side="bottom", fill="x")
        v_scroll.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)
        
        # Enforce universal mouse wheel propagation bindings
        def _on_mouse_wheel(event):
            if event.state & 0x0001:  # Shift + Scroll -> Horizontal track
                canvas.xview_scroll(int(-1 * (event.delta / 120)), "units")
            else:
                canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
                
        canvas.bind("<MouseWheel>", _on_mouse_wheel)
        scroll_content_frame.bind("<MouseWheel>", _on_mouse_wheel)
        
        return scroll_content_frame

    def build_grouped_form(self):
        """Dispatches all colorization and kinetic slider blocks across 4 synchronized homogenous columns layout grids."""
        
        # ===============================================================================
        # 1. SUB-TAB: GLOBAL BEHAVIOUR (Identity - Dimensions & Layout - Mosaic Settings)
        # ===============================================================================
        self.sub_tab_behaviour.grid_columnconfigure(0, weight=1, uniform="beh_cols")
        self.sub_tab_behaviour.grid_columnconfigure(1, weight=1, uniform="beh_cols")
        self.sub_tab_behaviour.grid_columnconfigure(2, weight=1, uniform="beh_cols")

        beh_c1 = ttk.Frame(self.sub_tab_behaviour)
        beh_c1.grid(row=0, column=0, sticky="nsew", padx=4)
        beh_c2 = ttk.Frame(self.sub_tab_behaviour)
        beh_c2.grid(row=0, column=1, sticky="nsew", padx=4)
        beh_c3 = ttk.Frame(self.sub_tab_behaviour)
        beh_c3.grid(row=0, column=2, sticky="nsew", padx=4)

        # --- COLUMN 1: IDENTITY, PROCESS & ASSETS ---
        f_id = ttk.LabelFrame(beh_c1, text="Identity & Process", padding=4)
        f_id.pack(fill="x", side="top", pady=2)
        
        self.section_tag_var = tk.StringVar(value="")
        row_tag = ttk.Frame(f_id)
        row_tag.pack(fill="x", pady=1)
        lbl_tag = ttk.Label(row_tag, text="[SECTION_TAG]:", width=16, anchor="w")
        lbl_tag.pack(side="left")
        
        val_cmd = (self.root.register(self._validate_section_tag_input), "%S")
        self.entry_section_tag = ttk.Entry(row_tag, textvariable=self.section_tag_var, width=12, validate="key", validatecommand=val_cmd)
        self.entry_section_tag.pack(side="left", fill="x", expand=True)
        ToolTip(lbl_tag, "Allows you to name the button's section tag in the config.")
        
        self.entry_section_tag.bind("<FocusOut>", lambda e: self.update_config_section_tag())
        self.entry_section_tag.bind("<Return>", lambda e: self.update_config_section_tag())
        
        self.add_field(f_id, "name", "Display Name:", "text", "Name or title for the button profile.")
        
        # Synchronize Display Name edits in real time with the left sections listbox
        self.btn_row_widgets["name"][-1].bind("<FocusOut>", lambda e: self.update_listbox_row_name())
        self.btn_row_widgets["name"][-1].bind("<Return>", lambda e: self.update_listbox_row_name())
        
        self.add_field(f_id, "exe_path", "Exec / Action:", "combobox", "Path to game executable, or system action keyword (quit, exit, bye, leave).")
        self.add_field(f_id, "exe_args", "Arguments:", "text", "Command line arguments passed to the application's executable.")
        self.add_field(f_id, "logo_path", "Logo Image:", "file", "Logo image path.")
        self.add_field(f_id, "bg_hover", "Hover BG Image:", "file", "Background image path.")
        self.add_field(f_id, "hide_button", "Hide Button:", "bool", "Hides the logo, but why do that ?")

        # --- COLUMN 2: DIMENSIONS & LAYOUT ---
        f_pos = ttk.LabelFrame(beh_c2, text="Dimensions & Layout", padding=4)
        f_pos.pack(fill="x", side="top", pady=2)
        self.add_field(f_pos, "logo_x", "Logo X:", "num_slider", "Horizontal position based on top-left pixel.", min_val=0, max_val=4000)
        self.add_field(f_pos, "logo_y", "Logo Y:", "num_slider", "Vertical position based on top-left pixel.", min_val=0, max_val=4000)
        self.add_field(f_pos, "logo_width", "Logo Width:", "num_slider", "Width of the logo in pixels.\nIf Auto Resize is enabled, the width is automatically calculated.", min_val=1, max_val=2000)
        self.add_field(f_pos, "logo_height", "Logo Height:", "num_slider", "Height of the logo in pixels.\nIf Auto Resize is enabled, the width is automatically calculated.", min_val=1, max_val=2000)
        self.add_field(f_pos, "logo_angle", "Initial Angle:", "num_slider", "Initial angle of the logo (-360° to 360°).", min_val=-360.0, max_val=360.0, step=1.0, shift_step=15.0, is_float=True)
        self.add_field(f_pos, "logo_keep_aspect_ratio", "Keep Aspect Ratio:", "bool", "Preserve original aspect ratio when resizing.")
        self.add_field(f_pos, "auto_resize", "Auto Resize:", "bool", "Scales dimensions automatically to match active screen.\nIf enabled, only the height needs to be set up.")

        # --- COLUMN 3: MOSAIC SETTINGS ---
        f_mosaic_btn = ttk.LabelFrame(beh_c3, text="Mosaic Settings", padding=4)
        f_mosaic_btn.pack(fill="x", side="top", pady=2)
        self.add_field(f_mosaic_btn, "in_mosaic", "Include in Mosaic:", "bool", "Includes this button in the global mosaic layout.\nThis options does not hide the logo but it will be ignored for the mosaic layout.")
        
        # Place Area Weight slider inline to the right of Include in Mosaic
        w_var = tk.StringVar(value="1.00")
        self.btn_field_configs["mosaic_weight"] = {"type": "num_slider", "min_val": 0.10, "is_float": True}
        lbl_w = ttk.Label(self.btn_row_frames["in_mosaic"], text="Area Weight:", anchor="w")
        lbl_w.pack(side="left", padx=(6, 2))
        ctrl_w = NumericSliderControl(self.btn_row_frames["in_mosaic"], variable=w_var, min_val=0.10, max_val=5.00, step=0.10, shift_step=0.50, is_float=True)
        ctrl_w.pack(side="left", fill="x", expand=True)
        ToolTip(lbl_w, "Relative area weight inside the mosaic.\nE.g.: 2.0 doubles the slice's share vs. a 1.0.")

        self.btn_vars["mosaic_weight"] = w_var
        self.btn_row_widgets["mosaic_weight"] = [lbl_w, ctrl_w]
        self.add_field(f_mosaic_btn, "mosaic_offset_x", "Mosaic Crop X (px):", "num_slider", "Horizontal position offset inside its mosaic slice.", min_val=-1000, max_val=1000)
        self.add_field(f_mosaic_btn, "mosaic_offset_y", "Mosaic Crop Y (px):", "num_slider", "Vertical position offset inside its mosaic slice.", min_val=-1000, max_val=1000)
        self.add_field(f_mosaic_btn, "mosaic_zoom", "Mosaic Zoom:", "num_slider", "Zoom factor inside the mosaic slice (1.00 = 100%).", min_val=0.10, max_val=3.00, step=0.05, shift_step=0.25, is_float=True)
        self.add_field(f_mosaic_btn, "mosaic_rotation", "Mosaic Angle (°):", "num_slider", "Rotates the background image inside its mosaic slice (-360° to 360°).\nThis helps when fitting an image into a mosaic layout.", min_val=-360.0, max_val=360.0, step=1.0, shift_step=15.0, is_float=True)
        
        # =====================================================================
        # EFFECT TABS
        # =====================================================================
        # Build double-scroll containers anchors for the 4 shader tabs sheets
        grid_geo = self._create_scrollable_tab_frame(self.sub_tab_geometry)
        grid_color = self._create_scrollable_tab_frame(self.sub_tab_color)
        grid_inter = self._create_scrollable_tab_frame(self.sub_tab_interference)
        grid_extra = self._create_scrollable_tab_frame(self.sub_tab_extra)

        # Apply rigid width constraints mapping across all 4-column sheets unities
        for sheet in (grid_geo, grid_color, grid_inter, grid_extra):
            for col in range(4):
                sheet.grid_columnconfigure(col, weight=1, minsize=260, uniform="cols_unsplit")

        # Generic modular timeline modes labels array definition node
        anim_modes_labels = ["0 - Disabled", "1 - Static Shift", "2 - Train Loop", "3 - Scan Wave", "4 - Overflow"]

        # =====================================================================
        # 2. SUB-TAB: GEOMETRY & LAYOUT
        # =====================================================================
        # Column 0: Vibration Jitter
        f_vibe = ttk.LabelFrame(grid_geo, text="Vibration & Jitter Effect", padding=4)
        f_vibe.grid(row=0, column=0, sticky="nsew", padx=4, pady=2)
        self.add_field(f_vibe, "hover_vibe", "Vibration Mode:", "num_dropdown", "0: Off, 1: Single Static Jitter, 2: Dynamic Vibration", min_val=0, max_val=2)
        self.add_field(f_vibe, "vibe_intensity", "Intensity:", "num_slider", "Maximum displacement boundaries.", min_val=0, max_val=20)
        self.add_field(f_vibe, "vibe_speed", "Speed (ms):", "num_slider", "Time between each displacement.\n[Lower = Faster]", min_val=10, max_val=1000)

        # Column 1: Pulse Scale
        f_pulse = ttk.LabelFrame(grid_geo, text="Pulse / Scale Effect", padding=4)
        f_pulse.grid(row=0, column=1, sticky="nsew", padx=4, pady=2)
        pulse_modes_simplified = ["0 - Disabled", "1 - Static", "2 - Simple Throbbing", "3 - Breathing", "4 - Heartbeat"]
        self.add_field(f_pulse, "hover_pulse", "Pulse Mode:", "num_dropdown", "0: Off, 1: Static, 2: Throbbing, 3: Respiration, 4: Heartbeat", min_val=0, max_val=4, dropdown_values=anim_modes_labels)
        self.add_field(f_pulse, "pulse_factor", "Scale Factor:", "num_slider", "Size scaling factor.\n[0.30 = 3x smaller, 3.0 = 3x bigger]", min_val=0.01, max_val=3.00, step=0.01, shift_step=0.1, is_float=True)
        self.add_field(f_pulse, "pulse_speed", "Speed:", "num_slider", "Pulsation time multiplier.\n[Higher = Faster]", min_val=0.1, max_val=10.0, step=0.01, shift_step=0.1, is_float=True)
        self.add_field(f_pulse, "pulse_frequency", "Frequency:", "num_slider", "Alternating size frequency wave.", min_val=0.1, max_val=10.0, step=0.01, shift_step=0.1, is_float=True)

        # Column 2: Oscillation Rotation
        f_rot = ttk.LabelFrame(grid_geo, text="Oscillation & Rotation", padding=4)
        f_rot.grid(row=0, column=2, sticky="nsew", padx=4, pady=2)
        self.add_field(f_rot, "hover_rotation", "Oscillation Mode:", "num_dropdown", "0: Off, 1: Static Tilt, 2: Animated", min_val=0, max_val=2)
        self.add_field(f_rot, "rotation_angle", "Max Angle (°):", "num_slider", "Maximum rotation tilt angle.", min_val=-360.0, max_val=360.0, step=1.0, shift_step=10.0, is_float=True)
        self.add_field(f_rot, "rotation_speed", "Speed:", "num_slider", "Rotation time multiplier.\n[Higher = Faster]", min_val=0.1, max_val=10.0, step=0.01, shift_step=0.1, is_float=True)
        self.add_field(f_rot, "rotation_frequency", "Frequency:", "num_slider", "Balancement frequency.\n[0.0 for unidirectional spin]", min_val=0.0, max_val=10.0, step=0.01, shift_step=0.1, is_float=True)

        # Column 3: Reserved (1/3 slots available) - 3D Mirror / Skew / Shift /

        # =====================================================================
        # 3. SUB-TAB: COLORIZATION & LIGHT (The 4 Atoms Multi-Grids)
        # =====================================================================
        anim_modes_labels = ["0 - Disabled", "1 - Static", "2 - Train", "3 - Scan", "4 - Overflow"]
        # --- COLUMN 0 : BRIGHTNESS & HUE (VERTICAL STACK) ---
        f_bright = ttk.LabelFrame(grid_color, text="Brightness / Luminosity Effect", padding=4)
        f_bright.grid(row=0, column=0, sticky="ew", padx=4, pady=2)
        self.add_field(f_bright, "hover_brightness", "Bright Mode:", "num_dropdown", "0 - Disabled\n1 - Static : Single frame change.\n2 - Train : Animation goes one way.\n3 - Scan : Animation goes both ways.\n4 - Overflow : Goes past the selected spectrum to reach the opposite side.", min_val=0, max_val=4, dropdown_values=anim_modes_labels)
        self.add_field(f_bright, "brightness_factor", "Luminosity Pad:", "num_slider", "(-) Darkens | (+) Brightens.", min_val=-1.00, max_val=1.00, step=0.01, shift_step=0.1, is_float=True)
        self.add_field(f_bright, "brightness_threshold", "Luminance Thresh:", "num_slider", "Filters clartity based on original pixels.", min_val=0, max_val=255)
        self.add_field(f_bright, "brightness_opacity", "Mix Opacity:", "num_slider", "Filters global transparency based on original pixels. [1.0 = All pixels]", min_val=0.00, max_val=1.00, step=0.01, shift_step=0.1, is_float=True)
        self.add_field(f_bright, "brightness_angle", "Scan Angle (°):", "num_slider", "Entry angle. [360 for full logo]", min_val=-360.0, max_val=360.0, step=1.0, shift_step=15.0, is_float=True)
        self.add_field(f_bright, "brightness_speed", "Speed Factor:", "num_slider", "Animation time multiplier.\n[Higher = Faster]", min_val=0.10, max_val=10.00, step=0.05, shift_step=0.5, is_float=True)
        self.add_field(f_bright, "brightness_frequency", "Wave Frequency:", "num_slider", "(-) Seamless Loop / Bouncing | 0.00: Filling | (+) Terminus Loop", min_val=-10.00, max_val=10.00, step=0.05, shift_step=0.5, is_float=True)
        
        f_hue = ttk.LabelFrame(grid_color, text="Hue Color Wheel Rotation", padding=4)
        f_hue.grid(row=1, column=0, sticky="ew", padx=4, pady=2)
        self.add_field(f_hue, "hover_hue", "Hue Mode:", "num_dropdown", "0 - Disabled\n1 - Static : Single frame change.\n2 - Train : Animation goes one way.\n3 - Scan : Animation goes both ways.\n4 - Overflow : Goes past the selected spectrum to reach the opposite side.", min_val=0, max_val=4, dropdown_values=anim_modes_labels)
        self.add_field(f_hue, "hue_angle_shift", "Hue Rotation (°):", "num_slider", "Moves the colors along the chromatic spectrum wheel.\nResults depend on the colors of the logo.\n[(+) All pixels | (-) Colored pixels only]", min_val=-360.0, max_val=360.0, step=1.0, shift_step=15.0, is_float=True)
        self.add_field(f_hue, "hue_threshold", "Luminance Thresh:", "num_slider", "Filters clartity based on original pixels.", min_val=0, max_val=255)
        self.add_field(f_hue, "hue_opacity", "Mix Opacity:", "num_slider", "Filters global transparency based on original pixels. [1.0 = All pixels]", min_val=0.00, max_val=1.00, step=0.01, shift_step=0.1, is_float=True)
        self.add_field(f_hue, "hue_angle", "Scan Angle (°):", "num_slider", "Entry angle. [360 for full logo]", min_val=-360.0, max_val=360.0, step=1.0, shift_step=15.0, is_float=True)
        self.add_field(f_hue, "hue_speed", "Speed Factor:", "num_slider", "Animation time multiplier.\n[Higher = Faster]", min_val=0.10, max_val=10.00, step=0.05, shift_step=0.5, is_float=True)
        self.add_field(f_hue, "hue_frequency", "Wave Frequency:", "num_slider", "(-) Seamless Loop / Bouncing | 0.00: Filling | (+) Terminus Loop", min_val=-10.00, max_val=10.00, step=0.05, shift_step=0.5, is_float=True)
        
        # --- COLUMN 1 : SATURATION & INVERSION (VERTICAL STACK) ---
        f_sat = ttk.LabelFrame(grid_color, text="Saturation / Intensity Effect", padding=4)
        f_sat.grid(row=0, column=1, sticky="ew", padx=4, pady=2)
        self.add_field(f_sat, "hover_saturation", "Sat Mode:", "num_dropdown", "0 - Disabled\n1 - Static : Single frame change.\n2 - Train : Animation goes one way.\n3 - Scan : Animation goes both ways.\n4 - Overflow : Goes past the selected spectrum to reach the opposite side.", min_val=0, max_val=4, dropdown_values=anim_modes_labels)
        self.add_field(f_sat, "saturation_factor", "Color Intensity:", "num_slider", "(-) Grayscale | (+) Color Saturation (Neon Pop).", min_val=-1.00, max_val=1.00, step=0.01, shift_step=0.1, is_float=True)
        self.add_field(f_sat, "saturation_threshold", "Luminance Thresh:", "num_slider", "Filters clartity based on original pixels.", min_val=0, max_val=255)
        self.add_field(f_sat, "saturation_opacity", "Mix Opacity:", "num_slider", "Filters global transparency based on original pixels. [1.0 = All pixels]", min_val=0.00, max_val=1.00, step=0.01, shift_step=0.1, is_float=True)
        self.add_field(f_sat, "saturation_angle", "Scan Angle (°):", "num_slider", "Entry angle. [360 for full logo]", min_val=-360.0, max_val=360.0, step=1.0, shift_step=15.0, is_float=True)
        self.add_field(f_sat, "saturation_speed", "Speed Factor:", "num_slider", "Animation time multiplier.\n[Higher = Faster]", min_val=0.10, max_val=10.00, step=0.05, shift_step=0.5, is_float=True)
        self.add_field(f_sat, "saturation_frequency", "Wave Frequency:", "num_slider", "(-) Seamless Loop / Bouncing | 0.00: Filling | (+) Terminus Loop", min_val=-10.00, max_val=10.00, step=0.05, shift_step=0.5, is_float=True)
        
        f_inv = ttk.LabelFrame(grid_color, text="Inversion / Negative Filter", padding=4)
        f_inv.grid(row=1, column=1, sticky="ew", padx=4, pady=2)
        self.add_field(f_inv, "hover_inverse", "Inverse Mode:", "num_dropdown", "0 - Disabled\n1 - Static : Single frame change.\n2 - Train : Animation goes one way.\n3 - Scan : Animation goes both ways.\n4 - Overflow : Goes past the selected spectrum to reach the opposite side.", min_val=0, max_val=4, dropdown_values=anim_modes_labels)
        self.add_field(f_inv, "inverse_factor", "Inverse Factor:", "num_slider", "(+) Pure RGB negative | (-) Solarized high-contrast negative", min_val=-1.00, max_val=1.00, step=0.01, shift_step=0.1, is_float=True)
        self.add_field(f_inv, "inverse_threshold", "Luminance Thresh:", "num_slider", "Filters clartity based on original pixels.", min_val=0, max_val=255)
        self.add_field(f_inv, "inverse_opacity", "Mix Opacity:", "num_slider", "Filters global transparency based on original pixels. [1.0 = All pixels]", min_val=0.00, max_val=1.00, step=0.01, shift_step=0.1, is_float=True)
        self.add_field(f_inv, "inverse_angle", "Scan Angle (°):", "num_slider", "Entry angle. [360 for full logo]", min_val=-360.0, max_val=360.0, step=1.0, shift_step=15.0, is_float=True)
        self.add_field(f_inv, "inverse_speed", "Speed Factor:", "num_slider", "Animation time multiplier.\n[Higher = Faster]", min_val=0.10, max_val=10.00, step=0.05, shift_step=0.5, is_float=True)
        self.add_field(f_inv, "inverse_frequency", "Wave Frequency:", "num_slider", "(-) Seamless Loop / Bouncing | 0.00: Filling | (+) Terminus Loop", min_val=-10.00, max_val=10.00, step=0.05, shift_step=0.5, is_float=True)
        
        # --- COLUMN 2 : OUTER GLOW (TRONES ALONE IN HIGHER SLOT) ---
        f_glow = ttk.LabelFrame(grid_color, text="Outer Glow Effect", padding=4)
        f_glow.grid(row=0, column=2, rowspan=2, sticky="nsew", padx=4, pady=2)
        self.add_field(f_glow, "hover_glow", "Glow Mode:", "num_dropdown", "0: Off, 1: Static aura, 2: Glowing loop wave.", min_val=0, max_val=2)
        self.add_field(f_glow, "glow_color_rgb", "Glow Color 1 RGB:", "color", "Primary Glow Color.")
        self.add_field(f_glow, "glow_color_2_rgb", "Glow Color 2 RGB:", "color", "Secondary Glow Color.")
        self.add_field(f_glow, "glow_size", "Glow Size:", "num_slider", "Aura Size.", min_val=0, max_val=50)
        self.add_field(f_glow, "glow_opacity", "Glow Opacity:", "num_slider", "Aura transparency channel.", min_val=0, max_val=255)
        self.add_field(f_glow, "glow_speed", "Pulse Speed (Hz):", "num_slider", "Animation time multiplier.\n[Higher = Faster]", min_val=0.1, max_val=10.0, step=0.1, shift_step=1.0, is_float=True)
        self.add_field(f_glow, "glow_frequency", "Glow Frequency:", "num_slider", "(-) Fusion | (0): Perfect Pitch | (+): Asynchrone.", min_val=-2.0, max_val=2.0, step=0.1, shift_step=0.5, is_float=True)
        
        # --- COLUMN 3 : RESERVED (2/3 slots available) - Emplacement libre pour futur CGA ---
        # =====================================================================
        # 4. SUB-TAB: INTERFERENCE & CORRUPTION (Analog Destructive Filters)
        # =====================================================================
        # Column 0: TV Static Noise
        f_static = ttk.LabelFrame(grid_inter, text="TV Static Noise Effect", padding=4)
        f_static.grid(row=0, column=0, sticky="nsew", padx=4, pady=2)
        self.add_field(f_static, "hover_static", "Static Mode:", "num_dropdown", "0: Off, 1: Fixed grain, 2: Animated TV noise.", min_val=0, max_val=2)
        self.add_field(f_static, "static_color_rgb", "Static Color RGB:", "color", "Color of the TV static snow grains.")
        self.add_field(f_static, "static_density", "Density:", "num_slider", "TV noise grain density.", min_val=0.0, max_val=1.0, step=0.05, shift_step=0.1, is_float=True)
        self.add_field(f_static, "static_opacity", "Opacity:", "num_slider", "TV noise grain transparency ratio.", min_val=0, max_val=255)
        self.add_field(f_static, "static_speed", "Speed (ms):", "num_slider", "Randomness speed.", min_val=10, max_val=1000)
        
        # Column 1: Logo Slice Distortion
        # Injected your 5 synchronized modular modes parameters directly inside the Dropdown
        slice_modes_labels = ["0 - Disabled", "1 - Static 1D", "2 - Animated 1D", "3 - Static 2D", "4 - Animated 2D"]
        f_slice = ttk.LabelFrame(grid_inter, text="Logo Slice Distortion Effect", padding=4)
        f_slice.grid(row=0, column=1, sticky="nsew", padx=4, pady=2)
        self.add_field(f_slice, "hover_slice", "Slice Mode:", "num_dropdown", "0: Off\n1/2: Slicing 1D along angle\n3/4: Slicing 2D along angle and perpendicular axes", min_val=0, max_val=4, dropdown_values=slice_modes_labels)
        self.add_field(f_slice, "slice_intensity", "Intensity:", "num_slider", "(+) Instant Drift | (-) Smooth Drift", min_val=-50, max_val=50)
        self.add_field(f_slice, "slice_count", "Slice Count:", "num_slider", "Number of slices. 1D: Along angle | 2D: (+) Principal | (-) Perpendicular.", min_val=-30, max_val=30)
        self.add_field(f_slice, "slice_speed", "Speed (ms):", "num_slider", "Randomness speed.", min_val=10, max_val=1000)
        self.add_field(f_slice, "slice_angle", "Slice Angle (°):", "num_slider", "Entry angle that also defines the 2D dominance.", min_val=-360.0, max_val=360.0, step=1.0, shift_step=15.0, is_float=True)
        
        # Column 2: Chromatic Aberration Distortion
        chromatic_modes_labels = ["0 - Disabled", "1 - Static 1D", "2 - Animated 1D", "3 - Static 2D", "4 - Animated 2D"]
        chromatic_palette_labels = ["0 - Red / Cyan", "1 - Green / Magenta", "2 - Blue / Yellow", "3 - RGB Tri-Split"]
        f_chromatic = ttk.LabelFrame(grid_inter, text="Chromatic Aberration Effect", padding=4)
        f_chromatic.grid(row=0, column=2, sticky="nsew", padx=4, pady=2)
        self.add_field(f_chromatic, "hover_chromatic", "Chromatic Mode:", "num_dropdown", "0: Off\n1/2: 1D channel shift along angle\n3/4: 2D channel shift along principal and perpendicular axes", min_val=0, max_val=4, dropdown_values=chromatic_modes_labels)
        self.add_field(f_chromatic, "chromatic_intensity", "Intensity:", "num_slider", "(+) Instant Drift | (-) Smooth Drift", min_val=-50, max_val=50)
        self.add_field(f_chromatic, "chromatic_palette", "Color Pair:", "num_dropdown", "0: Red/Cyan | 1: Green/Magenta | 2: Blue/Yellow | 3: Full RGB Tri-Split", min_val=0, max_val=3, dropdown_values=chromatic_palette_labels)
        self.add_field(f_chromatic, "chromatic_speed", "Speed (ms):", "num_slider", "Randomness speed.", min_val=10, max_val=1000)
        self.add_field(f_chromatic, "chromatic_angle", "Shift Angle (°):", "num_slider", "Entry angle that also defines the 2D dominance.", min_val=-360.0, max_val=360.0, step=1.0, shift_step=15.0, is_float=True)
        

        
        # =====================================================================
        # 5. SUB-TAB: EXTRA EFFECTS (Extensible Vectors Frame Elements)
        # =====================================================================
        
        # Column 0: Outer Frame Line Box
        line_shapes = ["0 - No Line", "1 - Rectangle / Square", "2 - Ellipse / Circle", "3 - Silhouette", "4 - Diamond"]
        f_line = ttk.LabelFrame(grid_extra, text="Outer Frame Line Effect", padding=4)
        f_line.grid(row=0, column=0, sticky="nsew", padx=4, pady=2)
        self.add_field(f_line, "hover_line", "Line Mode:", "num_dropdown", "0: Off | 1: Rectangle | 2: Ellipse | 3: Silhouette | 4: Diamond", min_val=0, max_val=4, dropdown_values=line_shapes)
        self.add_field(f_line, "line_pure_shape", "Pure Shape:", "bool", "Forces Square, Circle, Regular Diamond, or Internal Silhouette.")
        self.add_field(f_line, "line_onstart", "Display on Start:", "bool", "Displays outer line on launcher boot.")
        self.add_field(f_line, "line_color_rgb", "Line Color RGB:", "color", "Line Color.")
        self.add_field(f_line, "line_size", "Line Size Pixels:", "num_slider", "Line Thickness.", min_val=1, max_val=20)
        self.add_field(f_line, "line_distance", "Line Distance Pad:", "num_slider", "Distance between logo and line.", min_val=0, max_val=40)

        # Column 1..3 (spanning 3 columns): Interactive Effects Target Routing Matrix
        # Row 1 (spanning all 4 columns below Outer Frame Line): Native Light-Theme Routing Matrix
        f_matrix = ttk.LabelFrame(grid_extra, text="Target Mixer (Effect Routing Matrix)", padding=6)
        f_matrix.grid(row=1, column=0, columnspan=4, sticky="ew", padx=4, pady=(8, 4))

        grid_box = tk.Frame(f_matrix, bg="#b0b0b0", bd=1, relief="solid")
        grid_box.pack(fill="x", expand=True)

        categories = [
            ("Geometry & Motion", 1, 3),
            ("Colorization & Light", 4, 5),
            ("Interference & Corruption", 9, 3),
        ]

        # Exact mode names matching each effect's dropdown menu
        anim_names = {0: "0 - Disabled", 1: "1 - Static", 2: "2 - Train", 3: "3 - Scan", 4: "4 - Overflow"}
        pulse_names = {0: "0 - Disabled", 1: "1 - Static", 2: "2 - Simple Throbbing", 3: "3 - Breathing", 4: "4 - Heartbeat"}
        rot_names = {0: "0 - Disabled", 1: "1 - Static Tilt", 2: "2 - Animated Oscillation / Spin"}
        vibe_names = {0: "0 - Disabled", 1: "1 - Static Jitter", 2: "2 - Dynamic Vibration"}
        glow_names = {0: "0 - Disabled", 1: "1 - Static Aura", 2: "2 - Animated Wave"}
        static_names = {0: "0 - Disabled", 1: "1 - Static Grain", 2: "2 - Animated TV Noise"}
        slice_names = {0: "0 - Disabled", 1: "1 - Static 1D", 2: "2 - Animated 1D", 3: "3 - Static 2D", 4: "4 - Animated 2D"}

        matrix_effects = [
            ("pulse", "Pulse", "hover_pulse", pulse_names, ["pulse_factor", "pulse_speed", "pulse_frequency"], False),
            ("rotation", "Rotation", "hover_rotation", rot_names, ["rotation_angle", "rotation_speed", "rotation_frequency"], False),
            ("vibe", "Jitter", "hover_vibe", vibe_names, ["vibe_intensity", "vibe_speed"], True),
            ("glow", "Glow", "hover_glow", glow_names, ["glow_color_rgb", "glow_color_2_rgb", "glow_size", "glow_opacity", "glow_speed"], False),
            ("brightness", "Brightness", "hover_brightness", anim_names, ["brightness_factor", "brightness_opacity", "brightness_angle", "brightness_speed"], False),
            ("saturation", "Saturation", "hover_saturation", anim_names, ["saturation_factor", "saturation_opacity", "saturation_angle", "saturation_speed"], False),
            ("hue", "Hue", "hover_hue", anim_names, ["hue_angle_shift", "hue_opacity", "hue_angle", "hue_speed"], False),
            ("inverse", "Inversion", "hover_inverse", anim_names, ["inverse_factor", "inverse_opacity", "inverse_angle", "inverse_speed"], True),
            ("static", "TV Noise", "hover_static", static_names, ["static_color_rgb", "static_density", "static_opacity", "static_speed"], False),
            ("slice", "Slice", "hover_slice", slice_names, ["slice_intensity", "slice_count", "slice_angle", "slice_speed"], False),
            ("chromatic", "Aberration", "hover_chromatic", slice_names, ["chromatic_intensity", "chromatic_palette", "chromatic_angle", "chromatic_speed"], False),
        ]

        # Top-Left Corner (Native Light Palette)
        corner_cell = tk.Frame(grid_box, bg="#e4e4e4")
        corner_cell.grid(row=0, column=0, rowspan=2, sticky="nsew", padx=(0, 2), pady=(0, 2))
        tk.Label(corner_cell, text="Target \\ Effect", bg="#e4e4e4", fg="#222222", font=("Segoe UI", 8, "bold"), padx=8).pack(expand=True)

        # Row 0: Category Super-Headers
        for cat_title, start_col, span_cols in categories:
            cat_cell = tk.Frame(grid_box, bg="#dcdcdc")
            cat_cell.grid(row=0, column=start_col, columnspan=span_cols, sticky="nsew", padx=(0, 2), pady=(0, 1))
            tk.Label(cat_cell, text=cat_title, bg="#dcdcdc", fg="#005a9e", font=("Segoe UI", 8, "bold"), pady=2).pack()

        # Row Headers (Rows 2, 3, 4)
        row_titles = [(2, "1. Logo"), (3, "2. Contour"), (4, "3. Merged")]
        for r_num, r_text in row_titles:
            r_cell = tk.Frame(grid_box, bg="#eaeaea")
            r_cell.grid(row=r_num, column=0, sticky="nsew", padx=(0, 2), pady=(0, 1))
            tk.Label(r_cell, text=r_text, bg="#eaeaea", fg="#111111", font=("Segoe UI", 8, "bold"), anchor="w", padx=8, pady=3).pack(fill="both", expand=True)

        self._matrix_status_labels = {}
        self._matrix_cb_vars = {}

        for col_idx, (fx_id, full_name, mode_key, mode_labels_map, param_keys, is_cat_end) in enumerate(matrix_effects, start=1):
            grid_box.grid_columnconfigure(col_idx, weight=1)
            right_pad = 2 if is_cat_end else 1

            target_key = f"target_{fx_id}"
            master_var = tk.StringVar(value="1")
            self.btn_vars[target_key] = master_var
            self.btn_field_configs[target_key] = {"type": "num_slider", "min_val": 0, "is_float": False}

            # Row 1: Effect Header + Status Dot + Tooltip with real mode name
            hdr_cell = tk.Frame(grid_box, bg="#ececec")
            hdr_cell.grid(row=1, column=col_idx, sticky="nsew", padx=(0, right_pad), pady=(0, 2))
            led_lbl = tk.Label(hdr_cell, text="●", bg="#ececec", fg="#999999", font=("Arial", 9, "bold"))
            led_lbl.pack(pady=(1, 0))
            name_lbl = tk.Label(hdr_cell, text=full_name, bg="#ececec", fg="#444444", font=("Segoe UI", 8, "bold"), padx=4, pady=1)
            name_lbl.pack()
            self._matrix_status_labels[mode_key] = led_lbl

            def make_tooltip_fn(s_name=full_name, m_key=mode_key, m_map=mode_labels_map, p_keys=param_keys):
                def _tip():
                    raw_m = self.btn_vars[m_key].get() if m_key in self.btn_vars else "0"
                    try:
                        m_int = int(float(raw_m or 0))
                    except ValueError:
                        m_int = 0
                    mode_label = m_map.get(m_int, f"Mode {m_int}")
                    status_str = f"DISABLED ({mode_label})" if m_int == 0 else f"ACTIVE ({mode_label})"
                    lines = [f"=== {s_name.upper()} : {status_str} ==="]
                    for pk in p_keys:
                        if pk in self.btn_vars:
                            lines.append(f"• {pk}: {self.btn_vars[pk].get()}")
                    return "\n".join(lines)
                return _tip

            tip_fn = make_tooltip_fn()
            ToolTip(hdr_cell, tip_fn)
            ToolTip(led_lbl, tip_fn)
            ToolTip(name_lbl, tip_fn)

            # Rows 2, 3, 4: Checkboxes inside native light cells
            v_logo = tk.BooleanVar(value=True)
            v_line = tk.BooleanVar(value=False)
            v_merged = tk.BooleanVar(value=False)
            self._matrix_cb_vars[target_key] = (v_logo, v_line, v_merged)

            cell_logo = tk.Frame(grid_box, bg="#f5f5f5")
            cell_line = tk.Frame(grid_box, bg="#f5f5f5")
            cell_merged = tk.Frame(grid_box, bg="#f5f5f5")
            cell_logo.grid(row=2, column=col_idx, sticky="nsew", padx=(0, right_pad), pady=(0, 1))
            cell_line.grid(row=3, column=col_idx, sticky="nsew", padx=(0, right_pad), pady=(0, 1))
            cell_merged.grid(row=4, column=col_idx, sticky="nsew", padx=(0, right_pad), pady=(0, 0))

            cb_logo = ttk.Checkbutton(cell_logo, variable=v_logo)
            cb_line = ttk.Checkbutton(cell_line, variable=v_line)
            cb_merged = ttk.Checkbutton(cell_merged, variable=v_merged)
            cb_logo.pack(expand=True, pady=2)
            cb_line.pack(expand=True, pady=2)
            cb_merged.pack(expand=True, pady=2)

            self.btn_row_widgets[target_key] = [cb_logo, cb_line, cb_merged]

            def make_cb_handlers(m_var=master_var, vl=v_logo, vc=v_line, vm=v_merged):
                lock = {"busy": False}

                def on_check(source):
                    if lock["busy"]:
                        return
                    lock["busy"] = True
                    try:
                        if source == "merged" and vm.get():
                            vl.set(False)
                            vc.set(False)
                            m_var.set("4")
                        else:
                            if source in ("logo", "line") and (vl.get() or vc.get()):
                                vm.set(False)
                            code = (1 if vl.get() else 0) + (2 if vc.get() else 0)
                            m_var.set(str(code))
                            self.on_live_parameter_changed()
                    finally:
                        lock["busy"] = False

                def on_var_write(*args):
                    if lock["busy"]:
                        return
                    lock["busy"] = True
                    try:
                        code = int(float(m_var.get() or 1))
                        if code == 4:
                            vl.set(False)
                            vc.set(False)
                            vm.set(True)
                        else:
                            vm.set(False)
                            vl.set(bool(code & 1))
                            vc.set(bool(code & 2))
                    finally:
                        lock["busy"] = False

                cb_logo.config(command=lambda: on_check("logo"))
                cb_line.config(command=lambda: on_check("line"))
                cb_merged.config(command=lambda: on_check("merged"))
                m_var.trace_add("write", on_var_write)
                on_var_write()

            make_cb_handlers()

            # Sync full header green highlight + lock checkboxes (preserving check state) when effect is Mode 0
            def bind_led_trace(mk=mode_key, h_cell=hdr_cell, l_dot=led_lbl, n_lbl=name_lbl, cbs=(cb_logo, cb_line, cb_merged)):
                def _upd_led(*args):
                    val = str(self.btn_vars[mk].get()).strip() if mk in self.btn_vars else "0"
                    is_on = val not in ("", "0")
                    if is_on:
                        h_cell.config(bg="#c8e6c9")
                        l_dot.config(bg="#c8e6c9", fg="#00a152")
                        n_lbl.config(bg="#c8e6c9", fg="#1b5e20")
                        for cb in cbs:
                            cb.config(state="normal")
                    else:
                        h_cell.config(bg="#ececec")
                        l_dot.config(bg="#ececec", fg="#999999")
                        n_lbl.config(bg="#ececec", fg="#666666")
                        for cb in cbs:
                            cb.config(state="disabled")

                self.btn_vars[mk].trace_add("write", _upd_led)
                _upd_led()

            bind_led_trace()

        # ==========================================
        # Insulated with animation gates to prevent overwrite bugs
        # ==========================================
        def on_geometry_widget_change(*args):
            if not getattr(self, "_internal_loading", False):
                if hasattr(self, "_mini_logo_photos_cache") and self.current_selected_section in self._mini_logo_photos_cache:
                    del self._mini_logo_photos_cache[self.current_selected_section]
                self.update_image_preview(self.btn_vars["logo_path"].get(), self.logo_preview_lbl, "logo")
                self.refresh_launcher_preview()
                
                # Force the live background pre-rendering engine to instantly clear 
                self.on_live_parameter_changed()

        self.btn_vars["logo_width"].trace_add("write", on_geometry_widget_change)
        self.btn_vars["logo_height"].trace_add("write", on_geometry_widget_change)
        self.btn_vars["logo_angle"].trace_add("write", on_geometry_widget_change)
        self.btn_vars["logo_keep_aspect_ratio"].trace_add("write", on_geometry_widget_change)
        for line_rest_key in ("hover_line", "line_pure_shape", "line_onstart", "line_size", "line_distance", "line_color_rgb"):
            self.btn_vars[line_rest_key].trace_add("write", on_geometry_widget_change)

    def add_field(
        self,
        parent_frame,
        key,
        label_text,
        field_type,
        tip_text,
        min_val=0,
        max_val=100,
        step=1,
        shift_step=10,
        is_float=False,
        **kwargs,
    ):
        self.btn_field_configs[key] = {
            "type": field_type,
            "min_val": min_val,
            "is_float": is_float,
        }

        row_frame = ttk.Frame(parent_frame)
        row_frame.pack(fill="x", pady=1)

        self.btn_row_frames[key] = row_frame

        lbl = ttk.Label(row_frame, text=label_text, width=16, anchor="w")
        lbl.pack(side="left")

        widgets_in_row = [lbl]

        if field_type == "bool":
            var = tk.BooleanVar(value=False)
            cb = ttk.Checkbutton(row_frame, variable=var)
            cb.pack(side="left", anchor="w")
            ctrl = NumericSliderControl(row_frame, variable=var, min_val=0, max_val=1, step=1, shift_step=1)
            ctrl.pack(side="left", fill="x", expand=True)
            ToolTip(lbl, tip_text)
            widgets_in_row.extend([cb, ctrl])

        elif field_type == "color":
            var = tk.StringVar(value="255,255,255")
            c_frame = ttk.Frame(row_frame)
            c_frame.pack(side="left", fill="x", expand=True)
            entry = ttk.Entry(c_frame, textvariable=var, width=10)
            entry.pack(side="left", fill="x", expand=True)
            ToolTip(lbl, tip_text)
            swatch = tk.Button(c_frame, width=2, bg="#ffffff", command=lambda v=var: self.pick_color(v, swatch))
            swatch.pack(side="right", padx=(2, 0))
            ToolTip(swatch, "Click to open color picker.")
            
            # Pure original background swatch update logic
            var.trace_add("write", lambda *args: self.update_swatch(var.get(), swatch))
            widgets_in_row.append(c_frame)

        elif field_type == "combobox" and key == "exe_path":
            var = tk.StringVar(value="")
            cb_frame = ttk.Frame(row_frame)
            cb_frame.pack(side="left", fill="x", expand=True)
            combo = ttk.Combobox(cb_frame, textvariable=var, values=["quit", "exit", "bye", "leave"], width=12)
            combo.pack(side="left", fill="x", expand=True)
            ToolTip(lbl, tip_text)
            btn = ttk.Button(cb_frame, text="...", width=2, command=lambda v=var: self.browse_file(v))
            btn.pack(side="right")
            widgets_in_row.append(cb_frame)

        elif field_type == "file":
            var = tk.StringVar(value="")
            f_frame = ttk.Frame(row_frame)
            f_frame.pack(side="left", fill="x", expand=True)
            entry = ttk.Entry(f_frame, textvariable=var, width=12)
            entry.pack(side="left", fill="x", expand=True)
            ToolTip(lbl, tip_text)
            ToolTip(entry, lambda v=var: self.get_full_path_str(v))

            if key == "logo_path":
                var.trace_add("write", lambda *args: self.update_image_preview(var.get(), self.logo_preview_lbl, "logo"))
                #def _on_logo_path_write(*args):
                #    if hasattr(self, "_mini_logo_photos_cache") and self.current_selected_section in self._mini_logo_photos_cache:
                #        del self._mini_logo_photos_cache[self.current_selected_section]
                #    self.update_image_preview(var.get(), self.logo_preview_lbl, "logo")
                #var.trace_add("write", _on_logo_path_write)
            elif key == "bg_hover":
                var.trace_add("write", lambda *args: self.update_image_preview(var.get(), self.bg_hover_preview_lbl, "bg_hover"))

            btn = ttk.Button(f_frame, text="...", width=2, command=lambda v=var: self.browse_file(v))
            btn.pack(side="right")
            widgets_in_row.append(f_frame)

        elif field_type == "num_slider":
            var = tk.StringVar(value=str(min_val))
            ctrl = NumericSliderControl(row_frame, variable=var, min_val=min_val, max_val=max_val, step=step, shift_step=shift_step, is_float=is_float)
            ctrl.pack(side="left", fill="x", expand=True)
            ToolTip(lbl, tip_text)
            widgets_in_row.append(ctrl)

        elif field_type == "num_dropdown":
            # 1. BASELINE DEFAULT LIST: Extract keyword value safely or fallback to default standard layout array
            dropdown_values = kwargs.get("dropdown_values", ["0 - Disabled", "1 - Static Effect", "2 - Animated Loop"])
            
            var = tk.StringVar(value=str(min_val))
            
            # 2. DIGITAL TEXTBOX: Maintain the native numeric entry widget for manual key inputs
            entry = ttk.Entry(row_frame, textvariable=var, width=6, justify="center")
            entry.pack(side="left", padx=(0, 4))
            
            slider_frame = tk.Frame(row_frame, relief=tk.SUNKEN, borderwidth=1)
            slider_frame.pack(side="left", fill="x", expand=True)
            
            # 3. INTERACTIVE MINUS BUTTON: Decrements the mode variable on single click
            btn_minus = ttk.Button(slider_frame, text="-", width=2,
                                   command=lambda: self.adjust_numeric_field_dropdown(key, -step, min_val, max_val))
            btn_minus.pack(side="left")
            ToolTip(btn_minus, f"Click: -{step}")
            
            # 4. HYBRID DROPDOWN: Replaces the slider canvas widget while locking identical spacing constraints
            combo = ttk.Combobox(slider_frame, values=dropdown_values, state="readonly", width=18)
            combo.pack(side="left", fill="x", expand=True, padx=2)
            
            # 5. INTERACTIVE PLUS BUTTON: Increments the mode variable on single click
            btn_plus = ttk.Button(slider_frame, text="+", width=2,
                                  command=lambda: self.adjust_numeric_field_dropdown(key, step, min_val, max_val))
            btn_plus.pack(side="left")
            ToolTip(btn_plus, f"Click: +{step}")
            
            # UPGRADE: Explicitly re-bind the tooltips handlers to both the text label and the combobox surface area
            ToolTip(lbl, tip_text)
            ToolTip(combo, tip_text)
            
            # Align the widgets list array order to match the original structure expectation down the pipeline
            widgets_in_row.append(slider_frame)
            
            # ==========================================
            # DUAL-WAY TRACE SYNCHRONIZATION MATRIX
            # ==========================================
            self._internal_dropdown_lock = False
            
            # Action A: Combobox selection handler targets native index position to write numeric digit safely
            def on_combo_select(event, c=combo, v=var):
                # Fetch the exact integer index of the selected row line (0, 1, 2...)
                selected_idx = c.current()
                if selected_idx >= 0:
                    self._internal_dropdown_lock = True
                    v.set(str(selected_idx))
                    self._internal_dropdown_lock = False
            
            combo.bind("<<ComboboxSelected>>", on_combo_select)
            
            # Action B: Dynamic variable observer trace updates combobox view layout upon textbox changes
            def update_combo_from_var(*args, c=combo, v=var, vals=dropdown_values):
                if self._internal_dropdown_lock:
                    return
                current_val = str(v.get()).strip()
                for item in vals:
                    if item.startswith(current_val):
                        c.set(item)
                        break
            
            var.trace_add("write", update_combo_from_var)
            
            # Execute immediate fallback synchronization pass to settle initial row data states
            update_combo_from_var()

        else:
            var = tk.StringVar(value="")
            entry = ttk.Entry(row_frame, textvariable=var, width=8)
            entry.pack(side="left", fill="x", expand=True)
            ToolTip(lbl, tip_text)
            widgets_in_row.append(entry)

        # Standard field registry mapping without recursive write triggers conflicts
        self.btn_vars[key] = var
        self.btn_row_widgets[key] = widgets_in_row

    def adjust_numeric_field_dropdown(self, key, delta, min_val, max_val):
        """Universal helper routine incrementing and clamping numerical integer modes variables safely."""
        try:
            curr = int(float(self.btn_vars[key].get()))
            new_val = curr + delta
            clamped = max(min_val, min(max_val, new_val))
            self.btn_vars[key].set(str(clamped))
        except (ValueError, KeyError):
            self.btn_vars[key].set(str(min_val))

    # ==========================================
    # Dynamic Resize Handlers
    # ==========================================
    def on_window_configure(self, event):
        if event.widget == self.root:
            if self._resize_timer is not None:
                self.root.after_cancel(self._resize_timer)
            self._resize_timer = self.root.after(100, self.refresh_all_previews)

    def _process_live_vibe_layer(self):
        """
        Internal sub-renderer: Isolates and processes chaotic coordinate jitter translations
        at the Tkinter widget level ONLY when Contour Line is disabled (mode 0).
        When Contour Line is active, spatial vibe is handled per-layer inside render_matrix_routed_frame.
        """
        try:
            l_mode = int(float(self.btn_vars["hover_line"].get() or 0))
            vibe_mode = int(float(self.btn_vars["hover_vibe"].get() or 0))
            vibe_int = int(float(self.btn_vars["vibe_intensity"].get() or 0))
        except (ValueError, KeyError, AttributeError):
            l_mode, vibe_mode, vibe_int = 0, 0, 0

        # When Contour Line is active, per-layer spatial vibe handles Logo vs Contour isolation
        if l_mode > 0:
            if hasattr(self, "logo_preview_lbl") and self.logo_preview_lbl.winfo_exists():
                self.logo_preview_lbl.place(relx=0.5, rely=0.5, anchor="center", x=0, y=0)
            return

        vibe_dx, vibe_dy = 0, 0
        if vibe_int > 0:
            if vibe_mode == 1:
                vibe_dx = getattr(self, "vibe_static_dx", 0)
                vibe_dy = getattr(self, "vibe_static_dy", 0)
            elif vibe_mode == 2:
                vibe_dx = random.randint(-vibe_int, vibe_int)
                vibe_dy = random.randint(-vibe_int, vibe_int)

        if hasattr(self, "logo_preview_lbl") and self.logo_preview_lbl.winfo_exists():
            self.logo_preview_lbl.place(relx=0.5, rely=0.5, anchor="center", x=vibe_dx, y=vibe_dy)

    def _get_matrix_targets_map(self):
        """Extracts current routing targets (0..4) for all 11 effects from btn_vars."""
        fx_keys = ["pulse", "rotation", "vibe", "glow", "brightness", "saturation", "hue", "inverse", "static", "slice", "chromatic"]
        res = {}
        for k in fx_keys:
            var = self.btn_vars.get(f"target_{k}")
            try:
                res[k] = int(float(var.get() or 1)) if var is not None else 1
            except (ValueError, TypeError):
                res[k] = 1
        return res

    def _process_live_spin_layer(self):
        """
        Internal sub-renderer: Isolates and processes the interactive physics-driven 
        SPIN inertia engine, color blending arrangements, and PIL compositing pipelines.
        """
        # 1. EXTRACT ROTATION ANGLE AND SPEED PARAMETERS SAFELY
        try:
            rot_angle = float(self.btn_vars["rotation_angle"].get() or 0.0)
            rot_speed = float(self.btn_vars["rotation_speed"].get() or 1.0)
        except (ValueError, KeyError, AttributeError):
            rot_angle, rot_speed = 0.0, 1.0

        # Compute physics acceleration and deceleration curves
        abs_angle = max(1.0, abs(rot_angle))
        direction = 1.0 if rot_angle >= 0.0 else -1.0
        max_angular_velocity = rot_speed * 6.0
        
        acceleration_factor = max_angular_velocity / (abs_angle * 0.15)
        deceleration_factor = max_angular_velocity / (abs_angle * 0.35)

        current_v = self.spin_physics_state["current_speed"]

        # 2. EVALUATE ACCELERATION VS BRAKING INERTIA STATE
        if self.is_animating:
            # Playback active: accelerate up to velocity ceiling
            current_v += acceleration_factor
            if current_v > max_angular_velocity:
                current_v = max_angular_velocity
        else:
            # Playback stopped: apply gradual friction braking down to halt
            current_v -= deceleration_factor
            if current_v < 0.0:
                current_v = 0.0

        self.spin_physics_state["current_speed"] = current_v

        # Update cumulative angular position or snap back to 0° when halted
        if current_v > 0.0:
            self.spin_physics_state["current_angle"] = (self.spin_physics_state["current_angle"] + (current_v * direction)) % 360.0
        else:
            self.spin_physics_state["current_angle"] = 0.0

        # 3. RESOLVE TARGET SCALED DIMENSIONS FOR LIVE PREVIEW
        full_logo_path = resolve_path(self.btn_vars["logo_path"].get())
        try:
            raw_w = int(float(self.btn_vars["logo_width"].get() or 200))
            raw_h = int(float(self.btn_vars["logo_height"].get() or 100))
            keep_aspect = bool(self.btn_vars["logo_keep_aspect_ratio"].get())
        except (ValueError, KeyError):
            raw_w, raw_h, keep_aspect = 200, 100, True

        # Preserve aspect ratio if enabled and source file exists
        if keep_aspect and full_logo_path and os.path.exists(full_logo_path):
            try:
                with Image.open(full_logo_path) as img_ref:
                    src_w, src_h = img_ref.size
                raw_w = int(raw_h * (src_w / src_h))
            except Exception:
                pass

        preview_cozy_factor = 0.75
        target_w = max(1, int(raw_w * preview_cozy_factor))
        target_h = max(1, int(raw_h * preview_cozy_factor))

        # 4. LOAD BASE TRANSFORMED PIL IMAGE AND APPLY ACTIVE SHADERS
        if full_logo_path and os.path.exists(full_logo_path):
            try:
                g_size = int(float(self.btn_vars["glow_size"].get() or 0))
                g_mode = int(float(self.btn_vars["hover_glow"].get() or 0))
                l_size = int(float(self.btn_vars["line_size"].get() or 0))
                l_distance = int(float(self.btn_vars["line_distance"].get() or 0))
                l_mode = int(float(self.btn_vars["hover_line"].get() or 0))
                
                g_color = self.btn_vars["glow_color_rgb"].get() or "255,255,255"
                g_color_2 = self.btn_vars["glow_color_2_rgb"].get() or g_color
                g_opacity = int(float(self.btn_vars["glow_opacity"].get() or 200))
                g_speed = float(self.btn_vars["glow_speed"].get() or 1.0)
                g_freq = float(self.btn_vars["glow_frequency"].get() or 0.0)
                
                b_mode = int(float(self.btn_vars["hover_brightness"].get() or 0))
                b_factor = float(self.btn_vars["brightness_factor"].get() or 0.00)
                b_threshold = int(float(self.btn_vars["brightness_threshold"].get() or 0))
                b_opacity = float(self.btn_vars["brightness_opacity"].get() or 1.00)
                b_angle = float(self.btn_vars["brightness_angle"].get() or 0.0)
                b_speed = float(self.btn_vars["brightness_speed"].get() or 1.00)
                b_frequency = float(self.btn_vars["brightness_frequency"].get() or 1.00)

                sat_mode = int(float(self.btn_vars["hover_saturation"].get() or 0))
                sat_factor = float(self.btn_vars["saturation_factor"].get() or 0.00)
                sat_threshold = int(float(self.btn_vars["saturation_threshold"].get() or 0))
                sat_opacity = float(self.btn_vars["saturation_opacity"].get() or 1.00)
                sat_angle = float(self.btn_vars["saturation_angle"].get() or 0.0)
                sat_speed = float(self.btn_vars["saturation_speed"].get() or 1.00)
                sat_frequency = float(self.btn_vars["saturation_frequency"].get() or 1.00)

                inv_mode = int(float(self.btn_vars["hover_inverse"].get() or 0))
                inv_factor = float(self.btn_vars["inverse_factor"].get() or 0.00)
                inv_threshold = int(float(self.btn_vars["inverse_threshold"].get() or 0))
                inv_opacity = float(self.btn_vars["inverse_opacity"].get() or 1.00)
                inv_angle = float(self.btn_vars["inverse_angle"].get() or 0.0)
                inv_speed = float(self.btn_vars["inverse_speed"].get() or 1.00)
                inv_frequency = float(self.btn_vars["inverse_frequency"].get() or 1.00)

                h_mode = int(float(self.btn_vars["hover_hue"].get() or 0))
                h_angle_shift = float(self.btn_vars["hue_angle_shift"].get() or 0.0)
                h_threshold = int(float(self.btn_vars["hue_threshold"].get() or 0))
                h_opacity = float(self.btn_vars["hue_opacity"].get() or 1.00)
                h_angle = float(self.btn_vars["hue_angle"].get() or 0.0)
                h_speed = float(self.btn_vars["hue_speed"].get() or 1.00)
                h_frequency = float(self.btn_vars["hue_frequency"].get() or 1.00)

                ch_mode = int(float(self.btn_vars["hover_chromatic"].get() or 0))
                ch_intensity = int(float(self.btn_vars["chromatic_intensity"].get() or 6))
                ch_palette = int(float(self.btn_vars["chromatic_palette"].get() or 0))
                ch_angle = float(self.btn_vars["chromatic_angle"].get() or 0.0)
                ch_speed = float(self.btn_vars["chromatic_speed"].get() or 80.0)
                
                v_mode = int(float(self.btn_vars["hover_vibe"].get() or 0))
                v_intensity = int(float(self.btn_vars["vibe_intensity"].get() or 0))
                v_speed = float(self.btn_vars["vibe_speed"].get() or 30.0)
            except (ValueError, KeyError):
                g_size, g_mode, l_size, l_distance, l_mode = 15, 0, 3, 0, 0
                g_color, g_color_2, g_opacity, g_speed, g_freq = "255,255,255", "255,255,255", 200, 1.0, 0.0
                b_mode, b_factor, b_threshold, b_opacity, b_angle, b_speed, b_frequency = 0, 0.00, 0, 1.00, 0.0, 1.00, 1.00
                sat_mode, sat_factor, sat_threshold, sat_opacity, sat_angle, sat_speed, sat_frequency = 0, 0.00, 0, 1.00, 0.0, 1.00, 1.00
                inv_mode, inv_factor, inv_threshold, inv_opacity, inv_angle, inv_speed, inv_frequency = 0, 0.00, 0, 1.00, 0.0, 1.00, 1.00
                h_mode, h_angle_shift, h_threshold, h_opacity, h_angle, h_speed, h_frequency = 0, 0.0, 0, 1.00, 0.0, 1.00, 1.00
                ch_mode, ch_intensity, ch_palette, ch_angle, ch_speed = 0, 6, 0, 0.0, 80.0
                v_mode, v_intensity, v_speed = 0, 0, 30.0

            p_opts = {"mode": int(float(self.btn_vars["hover_pulse"].get() or 0)), "factor": float(self.btn_vars["pulse_factor"].get() or 1.0), "speed": float(self.btn_vars["pulse_speed"].get() or 1.0), "frequency": float(self.btn_vars["pulse_frequency"].get() or 1.0)}
            rot_opts = {"mode": 2, "angle": rot_angle, "speed": rot_speed, "frequency": 0.0}
            g_opts = {"mode": g_mode, "color": g_color, "color_2": g_color_2, "size": g_size, "opacity": g_opacity, "speed": g_speed, "frequency": g_freq}
            b_opts = {"mode": b_mode, "factor": b_factor, "threshold": b_threshold, "opacity": b_opacity, "angle": b_angle, "speed": b_speed, "frequency": b_frequency}
            sat_opts = {"mode": sat_mode, "factor": sat_factor, "threshold": sat_threshold, "opacity": sat_opacity, "angle": sat_angle, "speed": sat_speed, "frequency": sat_frequency}
            inv_opts = {"mode": inv_mode, "factor": inv_factor, "threshold": inv_threshold, "opacity": inv_opacity, "angle": inv_angle, "speed": inv_speed, "frequency": inv_frequency}
            h_opts = {"mode": h_mode, "angle_shift": h_angle_shift, "threshold": h_threshold, "opacity": h_opacity, "angle": h_angle, "speed": h_speed, "frequency": h_frequency}
            ch_opts = {"mode": ch_mode, "intensity": ch_intensity, "palette": ch_palette, "angle": ch_angle, "speed": ch_speed}
            st_opts = {"mode": int(float(self.btn_vars["hover_static"].get() or 0)), "color": self.btn_vars["static_color_rgb"].get(), "density": float(self.btn_vars["static_density"].get() or 0.5), "opacity": int(float(self.btn_vars["static_opacity"].get() or 180)), "speed": int(float(self.btn_vars["static_speed"].get() or 50))}
            sl_opts = {"mode": int(float(self.btn_vars["hover_slice"].get() or 0)), "intensity": int(float(self.btn_vars["slice_intensity"].get() or 12)), "count": int(float(self.btn_vars["slice_count"].get() or 8)), "speed": int(float(self.btn_vars["slice_speed"].get() or 80)), "angle": float(self.btn_vars["slice_angle"].get() or 0.0)}
            l_opts = {"mode": l_mode, "pure_shape": int(float(self.btn_vars["line_pure_shape"].get() or 0)), "onstart": int(float(self.btn_vars["line_onstart"].get() or 0)), "color": parse_rgb(self.btn_vars["line_color_rgb"].get(), (255, 255, 255)), "color_rgb": self.btn_vars["line_color_rgb"].get(), "size": l_size, "distance": l_distance}
            v_opts = {"mode": v_mode, "intensity": v_intensity, "speed": v_speed}

            raw_logo_img = Image.open(full_logo_path).convert("RGBA")
            base_logo_angle = float(self.btn_vars["logo_angle"].get() or 0.0)
            targets_map = self._get_matrix_targets_map()

            frame_pil = render_matrix_routed_frame(
                raw_logo_rgba=raw_logo_img, target_w=target_w, target_h=target_h,
                base_logo_angle=base_logo_angle, pulse_opts=p_opts, rot_opts=rot_opts, vibe_opts=v_opts,
                brightness_opts=b_opts, glow_opts=g_opts, static_opts=st_opts, slice_opts=sl_opts,
                line_opts=l_opts, targets_map=targets_map, frame_idx=self.anim_idx, total_frames=60,
                saturation_opts=sat_opts, inversion_opts=inv_opts, hue_opts=h_opts,
                chromatic_opts=ch_opts, override_rot_angle=self.spin_physics_state["current_angle"]
            )
            
            # Push rendered frame onto Tkinter preview label
            self.live_spin_photo = ImageTk.PhotoImage(frame_pil)
            if hasattr(self, "logo_preview_lbl") and self.logo_preview_lbl.winfo_exists():
                self.logo_preview_lbl.config(image=self.live_spin_photo)
            self.anim_idx += 1

    def refresh_all_previews(self):
        self.root.update_idletasks()

        # Update the standalone effects preview panel if a section is active
        if hasattr(self, "btn_vars"):
            if "logo_path" in self.btn_vars:
                self.update_image_preview(
                    self.btn_vars["logo_path"].get(),
                    self.logo_preview_lbl,
                    "logo",
                )
            if "bg_hover" in self.btn_vars:
                self.update_image_preview(
                    self.btn_vars["bg_hover"].get(),
                    self.bg_hover_preview_lbl,
                    "bg_hover",
                )
                
        # Trigger the miniature layout canvas redraw to update the global preview blueprint
        self.refresh_launcher_preview()

    # ==========================================
    # Color Picker and Swatch Logic
    # ==========================================
    def pick_color(self, target_var, swatch_btn):
        color_code = colorchooser.askcolor(title="Select Color")
        if color_code and color_code[0]:
            r, g, b = [int(x) for x in color_code[0]]
            rgb_str = f"{r},{g},{b}"
            target_var.set(rgb_str)
            hex_code = color_code[1]
            swatch_btn.config(bg=hex_code)

    def update_swatch(self, rgb_str, swatch_btn):
        try:
            parts = [int(x.strip()) for x in rgb_str.split(",")]
            if len(parts) == 3:
                r, g, b = [max(0, min(255, x)) for x in parts]
                hex_code = f"#{r:02x}{g:02x}{b:02x}"
                swatch_btn.config(bg=hex_code)
        except Exception:
            pass

    # ==========================================
    # Logic and Event Handlers
    # ==========================================
    def on_tab_changed(self, event):
        """Monitors tab switching to persist current button edits in RAM and manage CPU usage."""
        if getattr(self, "_internal_loading", False):
            return

        selected_tab = self.notebook.index(self.notebook.select())
        
        if selected_tab == 0:
            # Persist active button parameters into raw_json_data before switching to Global Settings
            if self.current_selected_section:
                self.save_current_section_fields(self.current_selected_section)
            self.stop_all_prerenders()
            self.refresh_launcher_preview()
        elif selected_tab == 1:
            # 3. Moving to Buttons Manager: Clear old images loops context and refresh selections safely
            # Stops prerendering to save CPU
            self.stop_all_prerenders()
            if self.current_selected_section:
                sec_to_load = self.current_selected_section
                self.current_selected_section = None
                self.on_section_select(None)
            self.logo_preview_lbl.config(image="", text="Select a section to view logo")
            self.bg_hover_preview_lbl.config(image="", text="Select a section to view hover background")
            
            if self.sections_listbox.size() > 0 and not self.sections_listbox.curselection():
                self.sections_listbox.select_set(0)
                self.on_section_select(None)
            self.refresh_all_previews()

            # ==========================================
            # TAB CONFIGURATION AWAKENING HOOK
            # ==========================================
            # Automatically start building the 30-frame RAM cache for the active logo 
            # as soon as the user enters the Logo Buttons workspace tab panel.
            self.trigger_silent_prerender()

    def update_image_preview(self, rel_or_abs_path, target_lbl, ref_key, max_size=None, force_path=None):
        """Loads and scales textures snippets previews, enforcing active sliders geometry constraints at rest."""
        # 1. RESOLVE AND VALIDATE INPUT FILE PATH
        path_to_use = force_path if force_path is not None else rel_or_abs_path
        if not path_to_use:
            target_lbl.config(image="", text="No Image Specified")
            self.set_ref(ref_key, None)
            if ref_key == "logo":
                self.stop_all_prerenders()
                if hasattr(self, "btn_play_effects") and self.btn_play_effects.winfo_exists():
                    self.btn_play_effects.config(state="disabled")
            return

        full_path = path_to_use if os.path.isabs(path_to_use) else os.path.join(BASE_DIR, path_to_use)

        if not os.path.exists(full_path) or os.path.isdir(full_path):
            target_lbl.config(image="", text="Asset Not Found")
            self.set_ref(ref_key, None)
            if ref_key == "logo":
                self.stop_all_prerenders()
                if hasattr(self, "btn_play_effects") and self.btn_play_effects.winfo_exists():
                    self.btn_play_effects.config(state="disabled")
            return

        # 2. COMPUTE TARGET CONTAINER BOUNDING BOX
        w_lbl = max(10, target_lbl.master.winfo_width())
        h_lbl = max(10, target_lbl.master.winfo_height())
        if max_size is None:
            max_size = (w_lbl, h_lbl)

        try:
            # 3. PROCESS LOGO PREVIEW WITH ACTIVE GEOMETRY AND EFFECTS PIPELINE
            if HAS_PIL and ref_key == "logo" and hasattr(self, "btn_vars") and "logo_width" in self.btn_vars:
                try:
                    cfg_w = int(float(self.btn_vars["logo_width"].get()))
                    cfg_h = int(float(self.btn_vars["logo_height"].get()))
                    keep_ratio = self.btn_vars["logo_keep_aspect_ratio"].get()
                except (ValueError, KeyError):
                    cfg_w, cfg_h, keep_ratio = 200, 100, False

                preview_cozy_factor = 0.75
                cfg_w = int(max(10, cfg_w) * preview_cozy_factor)
                cfg_h = int(max(10, cfg_h) * preview_cozy_factor)

                if keep_ratio:
                    with Image.open(full_path) as img_ref:
                        orig_w, orig_h = img_ref.size
                    real_aspect_ratio = orig_w / orig_h
                    target_w = int(cfg_h * real_aspect_ratio)
                    target_h = cfg_h
                else:
                    target_w = cfg_w
                    target_h = cfg_h

                bg_mode = getattr(self, "logo_bg_mode", "dark")
                bg_color_hex = "#e0e0e0" if bg_mode == "light" else "#2b2b2b"
                self.logo_preview_lbl.config(bg=bg_color_hex)
                self.logo_box.config(bg=bg_color_hex)

                img = Image.open(full_path).convert("RGBA")
                img = img.resize((target_w, target_h), Image.Resampling.LANCZOS)
                try:
                    base_logo_angle = float(self.btn_vars["logo_angle"].get() or 0.0)
                except (ValueError, KeyError, AttributeError):
                    base_logo_angle = 0.0
                if base_logo_angle != 0.0:
                    img = img.rotate(-base_logo_angle, resample=Image.Resampling.BICUBIC, expand=True)
                
                # 4. EXTRACT ALL ACTIVE SHADER & EFFECT PARAMETERS FROM UI WIDGETS
                try:
                    def get_int(key, default=0):
                        var_obj = self.btn_vars.get(key)
                        if var_obj is None:
                            return default
                        val = var_obj.get()
                        return int(float(val)) if val and str(val).strip() != "" else default

                    def get_float(key, default=0.0):
                        var_obj = self.btn_vars.get(key)
                        if var_obj is None:
                            return default
                        val = var_obj.get()
                        return float(val) if val and str(val).strip() != "" else default

                    # Glow & Contour Line parameters
                    g_mode = get_int("hover_glow", 0)
                    g_size = get_int("glow_size", 15)
                    g_opacity = get_int("glow_opacity", 200)
                    g_color = parse_rgb(self.btn_vars["glow_color_rgb"].get() if self.btn_vars.get("glow_color_rgb") else "", (255, 255, 255))
                    g_color_2 = parse_rgb(self.btn_vars["glow_color_2_rgb"].get() if self.btn_vars.get("glow_color_2_rgb") else "", g_color)
                    
                    l_mode = get_int("hover_line", 0)
                    l_size = get_int("line_size", 3)
                    l_distance = get_int("line_distance", 0)
                    l_color = parse_rgb(self.btn_vars["line_color_rgb"].get() if self.btn_vars.get("line_color_rgb") else "", (255, 255, 255))
                    l_color_raw = self.btn_vars["line_color_rgb"].get() if self.btn_vars.get("line_color_rgb") else "255,255,255"
                    l_pure = get_int("line_pure_shape", 0)
                    l_onstart = get_int("line_onstart", 0)

                    # Static Noise, Vibe, Slice & Chromatic Aberration parameters
                    s_mode = get_int("hover_static", 0)
                    s_color = parse_rgb(self.btn_vars["static_color_rgb"].get() if self.btn_vars.get("static_color_rgb") else "", (255, 255, 255))
                    vibe_mode = get_int("hover_vibe", 0)
                    vibe_intensity = get_int("vibe_intensity", 0)
                    vibe_speed = get_float("vibe_speed", 30.0)
                    
                    sl_mode = get_int("hover_slice", 0)
                    sl_intensity = get_int("slice_intensity", 12)
                    sl_count = get_int("slice_count", 8)
                    sl_speed = get_float("slice_speed", 80.0)
                    sl_angle = get_float("slice_angle", 0.0)

                    ch_mode = get_int("hover_chromatic", 0)
                    ch_intensity = get_int("chromatic_intensity", 6)
                    ch_palette = get_int("chromatic_palette", 0)
                    ch_angle = get_float("chromatic_angle", 0.0)
                    ch_speed = get_float("chromatic_speed", 80.0)

                    # Brightness, Saturation, Inversion & Hue atoms parameters
                    b_mode = get_int("hover_brightness", 0)
                    b_factor = get_float("brightness_factor", 0.00)
                    b_threshold = get_int("brightness_threshold", 0)
                    b_opacity = float(self.btn_vars["brightness_opacity"].get() if self.btn_vars.get("brightness_opacity") else 1.00)
                    b_angle = get_float("brightness_angle", 0.0)
                    b_speed = get_float("brightness_speed", 1.00)
                    b_frequency = get_float("brightness_frequency", 1.00)

                    sat_mode = get_int("hover_saturation", 0)
                    sat_factor = get_float("saturation_factor", 0.00)
                    sat_threshold = get_int("saturation_threshold", 0)
                    sat_opacity = float(self.btn_vars["saturation_opacity"].get() if self.btn_vars.get("saturation_opacity") else 1.00)
                    sat_angle = get_float("saturation_angle", 0.0)
                    sat_speed = get_float("saturation_speed", 1.00)
                    sat_frequency = get_float("saturation_frequency", 1.00)

                    inv_mode = get_int("hover_inverse", 0)
                    inv_factor = get_float("inverse_factor", 0.00)
                    inv_threshold = get_int("inverse_threshold", 0)
                    inv_opacity = float(self.btn_vars["inverse_opacity"].get() if self.btn_vars.get("inverse_opacity") else 1.00)
                    inv_angle = get_float("inverse_angle", 0.0)
                    inv_speed = get_float("inverse_speed", 1.00)
                    inv_frequency = float(self.btn_vars["inverse_frequency"].get() if self.btn_vars.get("inverse_frequency") else 1.00)

                    h_mode = get_int("hover_hue", 0)
                    h_angle_shift = get_float("hue_angle_shift", 0.0)
                    h_threshold = get_int("hue_threshold", 0)
                    h_opacity = float(self.btn_vars["hue_opacity"].get() if self.btn_vars.get("hue_opacity") else 1.00)
                    h_angle = get_float("hue_angle", 0.0)
                    h_speed = get_float("hue_speed", 1.00)
                    h_frequency = get_float("hue_frequency", 1.00)
                    
                except Exception:
                    # Fallback safe defaults on transient UI parsing errors
                    g_mode, l_mode, s_mode, sl_mode, ch_mode, vibe_mode, b_mode, sat_mode, inv_mode, h_mode = 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
                    g_size, g_opacity, g_color, g_color_2 = 15, 200, (255, 255, 255), (255, 255, 255)
                    l_size, l_distance, l_color, l_color_raw, l_onstart, l_pure = 3, 0, (255, 255, 255), "255,255,255", 0, 0
                    sl_intensity, sl_count, sl_speed, sl_angle = 12, 8, 80.0, 0.0
                    ch_intensity, ch_palette, ch_angle, ch_speed = 6, 0, 0.0, 80.0
                    vibe_intensity, vibe_speed = 0, 30.0
                    b_factor, b_threshold, b_opacity, b_angle, b_speed, b_frequency = 0.00, 0, 1.00, 0.0, 1.00, 1.00
                    sat_factor, sat_threshold, sat_opacity, sat_angle, sat_speed, sat_frequency = 0.00, 0, 1.00, 0.0, 1.00, 1.00
                    inv_factor, inv_threshold, inv_opacity, inv_angle, inv_speed, inv_frequency = 0.00, 0, 1.00, 0.0, 1.00, 1.00
                    h_angle_shift, h_threshold, h_opacity, h_angle, h_speed, h_frequency = 0.0, 0, 1.00, 0.0, 1.00, 1.00

                # Calculate safe canvas padding for outer effects and chromatic fringes
                glow_pad = g_size if g_mode > 0 else 0
                line_pad = l_size + l_distance if l_mode > 0 else 0
                chrom_pad = abs(ch_intensity) if ch_mode > 0 else 0
                max_padding = (glow_pad + line_pad + chrom_pad) * 2

                # Package options dictionaries
                g_opts = {"mode": g_mode, "color": g_color, "color_2": g_color_2, "size": g_size, "opacity": g_opacity}
                l_opts = {"mode": l_mode, "pure_shape": l_pure, "onstart": l_onstart, "color": l_color, "color_rgb": l_color_raw, "size": l_size, "distance": l_distance}
                st_opts = {"mode": s_mode}
                sl_opts = {"mode": sl_mode, "intensity": sl_intensity, "count": sl_count, "speed": sl_speed, "angle": sl_angle}
                ch_opts = {"mode": ch_mode, "intensity": ch_intensity, "palette": ch_palette, "angle": ch_angle, "speed": ch_speed}
                v_opts = {"mode": vibe_mode, "intensity": vibe_intensity, "speed": vibe_speed}
                b_opts = {"mode": b_mode, "factor": b_factor, "threshold": b_threshold, "opacity": b_opacity, "angle": b_angle, "speed": b_speed, "frequency": b_frequency}
                sat_opts = {"mode": sat_mode, "factor": sat_factor, "threshold": sat_threshold, "opacity": sat_opacity, "angle": sat_angle, "speed": sat_speed, "frequency": sat_frequency}
                inv_opts = {"mode": inv_mode, "factor": inv_factor, "threshold": inv_threshold, "opacity": inv_opacity, "angle": inv_angle, "speed": inv_speed, "frequency": inv_frequency}
                h_opts = {"mode": h_mode, "angle_shift": h_angle_shift, "threshold": h_threshold, "opacity": h_opacity, "angle": h_angle, "speed": h_speed, "frequency": h_frequency}

                # 5. DISPATCH RENDERING BASED ON PLAYBACK STATE (ANIMATED VS REST)
                if getattr(self, "is_animating", False):
                    padded_img = Image.new("RGBA", (target_w + (max_padding * 2), target_h + (max_padding * 2)), (0, 0, 0, 0))
                    padded_img.paste(img, (max_padding, max_padding), img)

                    img = apply_combined_effects(
                        img_pil=padded_img, brightness_opts=b_opts, glow_opts=g_opts,
                        static_opts=st_opts, slice_opts=sl_opts, max_padding=max_padding,
                        line_opts=l_opts, frame_idx=self.anim_idx, vibe_opts=v_opts, total_frames=60,
                        saturation_opts=sat_opts, inversion_opts=inv_opts, hue_opts=h_opts,
                        chromatic_opts=ch_opts
                    )
                else:
                    img = Image.open(full_path).convert("RGBA")
                    img = img.resize((target_w, target_h), Image.Resampling.LANCZOS)
                    if base_logo_angle != 0.0:
                        img = img.rotate(-base_logo_angle, resample=Image.Resampling.BICUBIC, expand=True)

                    # Draw resting outer contour when Display on Start is active
                    try:
                        l_mode = int(float(self.btn_vars["hover_line"].get() or 0))
                        l_onstart = int(float(self.btn_vars["line_onstart"].get() or 0))
                        if l_mode > 0 and l_onstart == 1:
                            l_opts = {
                                "mode": l_mode,
                                "pure_shape": int(float(self.btn_vars["line_pure_shape"].get() or 0)),
                                "onstart": 1,
                                "color": parse_rgb(self.btn_vars["line_color_rgb"].get(), (255, 255, 255)),
                                "size": int(float(self.btn_vars["line_size"].get() or 3)),
                                "distance": int(float(self.btn_vars["line_distance"].get() or 0)),
                            }
                            img = render_contour_line(img, l_opts, 0, img.width, img.height, 0)
                    except Exception:
                        pass

                # 6. OPTIONAL ALPHA BOUNDARY ZONE OVERLAY
                if getattr(self, "show_alpha_zone", None) and self.show_alpha_zone.get():
                    try:
                        if img.mode != "RGBA":
                            img = img.convert("RGBA")
                        shade_rgb = (238, 238, 238, 255) if bg_mode == "light" else (34, 34, 34, 255)
                        contrast_asset = Image.new("RGBA", img.size, shade_rgb)
                        img = Image.alpha_composite(contrast_asset, img)
                    except Exception as alpha_err:
                        print(f"⚠️ [Diagnostic Shield Pass] Skipped alpha composition trace: {str(alpha_err)}")

                img.thumbnail(max_size, Image.Resampling.LANCZOS)
                photo = ImageTk.PhotoImage(img)
            else:
                if HAS_PIL:
                    img = Image.open(full_path)
                    img.thumbnail(max_size, Image.Resampling.LANCZOS)
                    photo = ImageTk.PhotoImage(img)
                else:
                    photo = tk.PhotoImage(file=full_path)

            # 7. UPDATE TKINTER WIDGET AND ENABLE PLAYBACK CONTROLS
            target_lbl.config(image=photo, text="")
            self.set_ref(ref_key, photo)
            if ref_key == "logo" and hasattr(self, "btn_play_effects") and self.btn_play_effects.winfo_exists():
                self.btn_play_effects.config(state="normal")
        except Exception as e:
            target_lbl.config(image="", text="Invalid Image Format")
            self.set_ref(ref_key, None)
            if ref_key == "logo" and hasattr(self, "btn_play_effects") and self.btn_play_effects.winfo_exists():
                self.btn_play_effects.config(state="disabled")

    def set_ref(self, ref_key, photo):
        if ref_key == "logo":
            self.logo_preview_ref = photo
        elif ref_key == "bg_hover":
            self.bg_hover_preview_ref = photo
        elif ref_key == "global_bg":
            self.global_bg_preview_ref = photo

    def browse_file(self, target_var):
        path = filedialog.askopenfilename(initialdir=BASE_DIR)
        if path:
            try:
                rel_path = os.path.relpath(path, BASE_DIR)
                target_var.set(rel_path)
            except ValueError:
                target_var.set(path)


    def new_config(self):
        """Flushes the active workspace by calling the universal sterile master reset function."""
        # Stop Prerendering for CPU saving
        self.stop_all_prerenders()

        res = messagebox.askyesnocancel(
            "New Configuration",
            "Do you want to save the current configuration before initializing a new blank template?"
        )
        if res is None:
            return
        elif res is True:
            self.save_config_as()

        # Call our universal single-source-of-truth reset mechanism
        self.reset_to_sterile_state()


    def update_effects_widgets_state(self):
        """Toggles the interactive state of all button parameter fields based on listbox occupancy."""
        # 0. Evaluate if there is at least one active button profile entry in the tracking listbox
        has_buttons = self.sections_listbox.size() > 0
        target_state = "normal" if has_buttons else "disabled"

        # 1. Direct targeted state configuration applied onto the persistent section tag entry node instance
        if hasattr(self, "entry_section_tag") and self.entry_section_tag.winfo_exists():
            self.entry_section_tag.config(state=target_state)

        # 2. Iterate through all dynamically registered row widgets to enforce the state barrier
        if hasattr(self, "btn_row_widgets"):
            for key, widget_list in self.btn_row_widgets.items():
                for widget in widget_list:
                    try:
                        if isinstance(widget, (ttk.Entry, ttk.Button, ttk.Checkbutton, ttk.Combobox, tk.Button, tk.Scale)):
                            widget.config(state=target_state)
                        elif isinstance(widget, tk.Frame) or isinstance(widget, ttk.Frame):
                            for child in widget.winfo_children():
                                if isinstance(child, (ttk.Entry, ttk.Button, ttk.Checkbutton, ttk.Combobox, tk.Button, tk.Scale)):
                                    child.config(state=target_state)
                    except Exception:
                        pass

    def reset_to_sterile_state(self):
        """Universal sterile state master reset layout using single source registry constraints."""
        self._internal_loading = True

        # Re-initialize master configuration array as a clean empty native dictionary tree
        self.raw_json_data = {"SETTINGS": {}}

        # Populate SETTINGS block strictly utilizing registration default baselines
        for key, meta in self.MASTER_REGISTRY.items():
            if meta["scope"] == "SETTINGS":
                self._set_nested_json_value(self.raw_json_data["SETTINGS"], meta["path"], meta["default"])

        # Flush interface visual tracking fields from registry defaults parameters
        for key, var in self.settings_vars.items():
            meta = self.MASTER_REGISTRY.get(key)
            if meta:
                val = self._get_nested_json_value(self.raw_json_data["SETTINGS"], meta["path"], meta["default"])
                if isinstance(var, tk.BooleanVar):
                    var.set(True if str(val).strip() == "1" else False)
                else:
                    var.set(str(val).strip())

        # Clear active collections and listbox items registries containers
        if hasattr(self, "sections_listbox") and self.sections_listbox.winfo_exists():
            self.sections_listbox.selection_clear(0, tk.END)
            self.sections_listbox.delete(0, tk.END)

        self.current_selected_section = None
        self._preview_selected_kind = None
        self.section_tag_var.set("")

        if hasattr(self, "_mini_logo_photos_cache"):
            self._mini_logo_photos_cache.clear()

        # Flush Individual Button Fields to safe default thresholds variables boundaries
        if hasattr(self, "btn_vars"):
            for key, var in self.btn_vars.items():
                meta = self.MASTER_REGISTRY.get(key)
                if meta:
                    if isinstance(var, tk.BooleanVar):
                        var.set(True if meta["default"] == "1" else False)
                    else:
                        var.set(meta["default"])

        self.refresh_section_list()
        self.refresh_all_previews()

        self.reengage_live_parameter_traces()
        self._internal_loading = False
        self.update_effects_widgets_state()
        self.update_statusbar_metrics(custom_msg="💤 Idle")

    def browse_load_config(self):
        # UPGRADE: Extended structural dialog window filters to accept JSON format alongside legacy INI sheets
        file_path = filedialog.askopenfilename(
            initialdir=BASE_DIR, filetypes=[("Configuration files", "*.json *.cfg *.ini"), ("All files", "*.*")]
        )
        if file_path:
            self.load_config_file(file_path)

    def load_config_file(self, file_path):
        """Parses an existing nested JSON structure layout cleanly without flat conversions."""
        self.cfg_path = file_path
        self._internal_loading = True

        def draw_fixed_progress(pct_val, status_text="Loading..."):
            gauge_str = f"{'█' * (pct_val // 10)}{' ' * (10 - (pct_val // 10))}"
            current_combined = f"[{gauge_str}][{str(pct_val).rjust(3)}%] {status_text}"
            self.status_msg_lbl.config(text=f"{current_combined}{'.' * max(0, 35 - len(current_combined))}")
            self.root.update()

        try:
            self.status_file_lbl.config(foreground="")
            self.status_msg_lbl.config(foreground="")
            
            draw_fixed_progress(10, "Reading JSON data...")
            with open(file_path, "r", encoding="utf-8") as f:
                self.raw_json_data = json.load(f)

            if "SETTINGS" not in self.raw_json_data:
                self.raw_json_data["SETTINGS"] = {}

            # Sync Global Settings variables from loaded disk file structure paths
            draw_fixed_progress(30, "Parsing settings...")
            for key, var in self.settings_vars.items():
                meta = self.MASTER_REGISTRY.get(key)
                if meta and meta["scope"] == "SETTINGS":
                    val = self._get_nested_json_value(self.raw_json_data["SETTINGS"], meta["path"], meta["default"])
                    if isinstance(var, tk.BooleanVar):
                        var.set(True if str(val).strip() == "1" else False)
                    else:
                        var.set(str(val).strip())

            draw_fixed_progress(50, "Populating listbox...")
            self.sections_listbox.delete(0, tk.END)
            sections_list = [s for s in self.raw_json_data.keys() if s != "SETTINGS"]
            
            for sec_name in sections_list:
                self.sections_listbox.insert(tk.END, sec_name)

            # Pre-cache texture snippets ahead of schedule onto the RAM registries
            draw_fixed_progress(70, "Caching thumbnails...")
            canvas_w = max(10, self.preview_canvas.winfo_width())
            canvas_h = max(10, self.preview_canvas.winfo_height())
            virt_w = float(self.settings_vars["virtual_width"].get() or 1920.0)
            virt_h = float(self.settings_vars["virtual_height"].get() or 1080.0)
            preview_scale = min(canvas_w / virt_w, canvas_h / virt_h)

            if not hasattr(self, "_mini_logo_photos_cache"):
                self._mini_logo_photos_cache = {}

            for sec_name in sections_list:
                try:
                    sec_dict = self.raw_json_data[sec_name]
                    if not (self._get_nested_json_value(sec_dict, ["hide_button"], "0") == "1"):
                        logo_path_rel = self._get_nested_json_value(sec_dict, ["logo_path"], "").strip()
                        full_logo_path = resolve_path(logo_path_rel)
                        if full_logo_path and os.path.exists(full_logo_path) and not os.path.isdir(full_logo_path):
                            orig_h = float(int(self._get_nested_json_value(sec_dict, ["layout", "height"], "100")))
                            keep_ratio = (self._get_nested_json_value(sec_dict, ["layout", "keep_aspect_ratio"], "0") == "1")
                            if keep_ratio:
                                with Image.open(full_logo_path) as img_ref:
                                    src_w, src_h = img_ref.size
                                mini_w = max(5, int((orig_h * (src_w / src_h)) * preview_scale))
                            else:
                                mini_w = max(5, int(float(self._get_nested_json_value(sec_dict, ["layout", "width"], "200")) * preview_scale))
                            mini_h = max(5, int(orig_h * preview_scale))
                            
                            img_logo = Image.open(full_logo_path).convert("RGBA")
                            img_logo = img_logo.resize((mini_w, mini_h), Image.Resampling.LANCZOS)
                            orig_angle = float(self._get_nested_json_value(sec_dict, ["layout", "angle"], "0.0"))
                            if orig_angle != 0.0:
                                img_logo = img_logo.rotate(-orig_angle, resample=Image.Resampling.BICUBIC, expand=True)
                            self._mini_logo_photos_cache[sec_name] = ImageTk.PhotoImage(img_logo)
                except Exception:
                    pass

            draw_fixed_progress(80, "Selecting index zero...")
            if self.sections_listbox.size() > 0:
                self.sections_listbox.select_set(0)
                self.sections_listbox.activate(0)
                self.on_section_select(None)

            self.reengage_live_parameter_traces()
            draw_fixed_progress(90, "Drawing layout view...")
            self.refresh_all_previews()

        except Exception as e:
            self.reset_to_sterile_state()
            self._internal_loading = True
            self.status_file_lbl.config(text=f"📁 Active File: {file_path} (❌ Invalid JSON signature format)", foreground="#ff3333")
            self.status_msg_lbl.config(text="[ERROR] JSON Decode Aborted.", foreground="#ff3333")
            self.refresh_launcher_preview()
            self._internal_loading = False
            return

        draw_fixed_progress(100, "Ready")
        self._internal_loading = False
        self.update_effects_widgets_state()
        self.update_statusbar_metrics(custom_msg="💤 Ready")

    def refresh_section_list(self):
        """Refreshes structural left index profiles listbox using master keys collection lists elements."""
        self.sections_listbox.delete(0, tk.END)
        if hasattr(self, "raw_json_data") and isinstance(self.raw_json_data, dict):
            for sec in self.raw_json_data.keys():
                if sec != "SETTINGS":
                    self.sections_listbox.insert(tk.END, sec)
        has_items = self.sections_listbox.size() > 0
        self.btn_delete_sec.config(state="normal" if has_items else "disabled")

    def on_section_select(self, event):
        """Loads individual target parameters directly from JSON structure sub-nodes array paths."""
        self.preview_cache_signature = ""
        self.preview_pregenerated_pool = []
        self.preview_keep_alive_cache = {}

        selection = self.sections_listbox.curselection()
        if not selection:
            return

        new_sec_name = self.sections_listbox.get(selection[0])
        if self.current_selected_section and self.current_selected_section in self.raw_json_data:
            self.save_current_section_fields(self.current_selected_section)

        self.stop_effects_preview()
        self.current_selected_section = new_sec_name

        if new_sec_name in self.raw_json_data:
            self._internal_loading = True
            sec_dict = self.raw_json_data[new_sec_name]
            self.section_tag_var.set(new_sec_name)

            for key, var in self.btn_vars.items():
                meta = self.MASTER_REGISTRY.get(key)
                if meta and meta["scope"] == "BUTTON":
                    val = self._get_nested_json_value(sec_dict, meta["path"], meta["default"])
                    if val is None or str(val).strip() == "":
                        val = meta["default"]
                    var.set(str(val).strip())

            self._internal_loading = False

            # Paint color backgrounds swatches nodes from inputs values
            for col_key in ("glow_color_rgb", "glow_color_2_rgb", "line_color_rgb", "static_color_rgb"):
                if col_key in self.btn_vars and col_key in self.btn_row_frames:
                    try:
                        def find_and_update_button(node):
                            if isinstance(node, tk.Button):
                                self.update_swatch(self.btn_vars[col_key].get(), node)
                            for child in node.winfo_children():
                                find_and_update_button(child)
                        find_and_update_button(self.btn_row_frames[col_key])
                    except Exception:
                        pass

            if hasattr(self, "btn_play_effects") and self.btn_play_effects.winfo_exists():
                self.btn_play_effects.config(state="normal" if self.btn_vars["logo_path"].get().strip() else "disabled")

            self.refresh_all_previews()
            self.trigger_silent_prerender()

    def save_current_section_fields(self, section_name=None):
        """Serializes current button interface inputs into the raw JSON master dictionary structure nodes."""
        if getattr(self, "_internal_loading", False):
            return

        target_sec = section_name or self.current_selected_section
        if not target_sec:
            selection = self.sections_listbox.curselection()
            if selection:
                target_sec = self.sections_listbox.get(selection)

        if not target_sec:
            return

        if target_sec not in self.raw_json_data:
            self.raw_json_data[target_sec] = {}

        # Save individual button variables directly into deep nested layouts paths
        for key, var in self.btn_vars.items():
            meta = self.MASTER_REGISTRY.get(key)
            if meta and meta["scope"] == "BUTTON":
                val = var.get()
                str_val = "1" if isinstance(var, tk.BooleanVar) and val else ("0" if isinstance(var, tk.BooleanVar) else str(val).strip())
                self._set_nested_json_value(self.raw_json_data[target_sec], meta["path"], str_val)

    def add_custom_section(self):
        """Appends a unique clean button layout element into the master JSON dictionary template tracking arrays."""
        self.save_current_section_fields()
        count = 1
        while f"BUTTON_{count}" in self.raw_json_data:
            count += 1

        new_sec = f"BUTTON_{count}"
        self.raw_json_data[new_sec] = {}
        
        # Populate newly instantiated template object utilizing registration base defaults configurations
        for key, meta in self.MASTER_REGISTRY.items():
            if meta["scope"] == "BUTTON":
                self._set_nested_json_value(self.raw_json_data[new_sec], meta["path"], meta["default"])
                
        # Force default baseline proportions limits
        self._set_nested_json_value(self.raw_json_data[new_sec], ["name"], f"New Button {count}")
        self._set_nested_json_value(self.raw_json_data[new_sec], ["layout", "width"], "200")
        self._set_nested_json_value(self.raw_json_data[new_sec], ["layout", "height"], "100")
        self._set_nested_json_value(self.raw_json_data[new_sec], ["layout", "keep_aspect_ratio"], "1")
        self._set_nested_json_value(self.raw_json_data[new_sec], ["layout", "auto_resize"], "1")
        self._set_nested_json_value(self.raw_json_data[new_sec], ["mosaic", "in_mosaic"], "1")

        self.refresh_section_list()
        idx = self.sections_listbox.get(0, tk.END).index(new_sec)
        self.sections_listbox.select_clear(0, tk.END)
        self.sections_listbox.select_set(idx)
        self.update_effects_widgets_state()
        self.reengage_live_parameter_traces()
        self.on_section_select(None)

    def delete_selected_section(self):
        """Wipes the active section profile matrix entry straight from the master JSON dict parameters array block."""
        selection = self.sections_listbox.curselection()
        if not selection:
            return

        sec_name = self.sections_listbox.get(selection)
        if messagebox.askyesno("Confirm Deletion", f"Are you sure you want to permanently delete section profile [{sec_name}]?"):
            if sec_name in self.raw_json_data:
                del self.raw_json_data[sec_name]
            if self.current_selected_section == sec_name:
                self.current_selected_section = None
                self._preview_selected_kind = None

            self.refresh_section_list()
            if self.sections_listbox.size() > 0:
                self.sections_listbox.select_set(0)
                self.on_section_select(None)
            else:
                for k, var in self.btn_vars.items():
                    if isinstance(var, tk.BooleanVar):
                        var.set(False)
                    else:
                        var.set("")
                self.refresh_all_previews()
                self.update_effects_widgets_state()

    def move_section_order(self, direction):
        """Moves the currently selected button section UP (-1) or DOWN (+1) in the JSON dictionary."""
        selection = self.sections_listbox.curselection()
        if not selection:
            return

        idx = selection[0]
        target_idx = idx + direction
        total_items = self.sections_listbox.size()

        # Abort if already at the top or bottom boundary
        if target_idx < 0 or target_idx >= total_items:
            return

        # Save current form values before reordering keys
        self.save_current_section_fields()

        # Extract ordered button keys (excluding SETTINGS)
        btn_keys = [k for k in self.raw_json_data.keys() if k != "SETTINGS"]
        if idx >= len(btn_keys) or target_idx >= len(btn_keys):
            return

        # Swap items in the ordered list
        btn_keys[idx], btn_keys[target_idx] = btn_keys[target_idx], btn_keys[idx]

        # Rebuild raw_json_data preserving SETTINGS first, followed by the new button order
        new_json_data = {}
        if "SETTINGS" in self.raw_json_data:
            new_json_data["SETTINGS"] = self.raw_json_data["SETTINGS"]
        for k in btn_keys:
            new_json_data[k] = self.raw_json_data[k]

        self.raw_json_data = new_json_data

        # Refresh listbox and maintain selection on the moved item
        self.refresh_section_list()
        self.sections_listbox.select_set(target_idx)
        self.sections_listbox.activate(target_idx)
        self.refresh_launcher_preview()

    # ==========================================
    # Parameter Validation & Clamping Logic
    # ==========================================
    def clamp_int(self, val_str, min_val, max_val, default):
        if not val_str:
            return str(default)
        try:
            val = int(val_str)
            return str(max(min_val, min(val, max_val)))
        except ValueError:
            return str(default)

    def clamp_float(self, val_str, min_val, max_val, default):
        if not val_str:
            return str(default)
        try:
            val = float(val_str)
            return str(max(min_val, min(val, max_val)))
        except ValueError:
            return str(default)

    def validate_and_clamp_config(self):
        """Validates all workspace configuration blocks against safety thresholds before serializing."""
        if "SETTINGS" in self.raw_json_data:
            s = self.raw_json_data["SETTINGS"]
            s["window_width"] = self.clamp_int(self._get_nested_json_value(s, ["window_width"], "1280"), 640, 3840, 1280)
            s["window_height"] = self.clamp_int(self._get_nested_json_value(s, ["window_height"], "720"), 480, 2160, 720)
            s["virtual_width"] = self.clamp_int(self._get_nested_json_value(s, ["virtual_width"], "1920"), 640, 3840, 1920)
            s["virtual_height"] = self.clamp_int(self._get_nested_json_value(s, ["virtual_height"], "1080"), 480, 2160, 1080)

            # Global Background Mosaic Clamping
            if "bg_global" in s and "mosaic" in s["bg_global"]:
                m = s["bg_global"]["mosaic"]
                m["mode"] = self.clamp_int(m.get("mode", "0"), 0, 4, 0)
                m["angle"] = self.clamp_float(m.get("angle", "0.0"), -360.0, 360.0, 0.0)
                m["polygon"] = self.clamp_int(m.get("polygon", "0"), 0, 15, 0)
                m["center_ratio"] = self.clamp_int(m.get("center_ratio", "25"), 0, 50, 25)
                m["border_size"] = self.clamp_int(m.get("border_size", "0"), 0, 20, 0)
                m["origin_x"] = self.clamp_int(m.get("origin_x", "960"), 0, 3840, 960)
                m["origin_y"] = self.clamp_int(m.get("origin_y", "540"), 0, 2160, 540)
                m["feather"] = self.clamp_int(m.get("feather", "0"), 0, 250, 0)

        for sec in self.raw_json_data.keys():
            if sec != "SETTINGS":
                c = self.raw_json_data[sec]

                # Layout Geometry Clamping
                if "layout" in c:
                    lay = c["layout"]
                    lay["x"] = self.clamp_int(lay.get("x", "0"), 0, 4000, 0)
                    lay["y"] = self.clamp_int(lay.get("y", "0"), 0, 4000, 0)
                    lay["width"] = self.clamp_int(lay.get("width", "200"), 1, 2000, 200)
                    lay["height"] = self.clamp_int(lay.get("height", "100"), 1, 2000, 100)
                    lay["angle"] = self.clamp_float(lay.get("angle", "0.0"), -360.0, 360.0, 0.0)

                # Per-Button Mosaic Framing Clamping
                if "mosaic" in c:
                    bm = c["mosaic"]
                    bm["in_mosaic"] = self.clamp_int(bm.get("in_mosaic", "1"), 0, 1, 1)
                    bm["offset_x"] = self.clamp_int(bm.get("offset_x", "0"), -1000, 1000, 0)
                    bm["offset_y"] = self.clamp_int(bm.get("offset_y", "0"), -1000, 1000, 0)
                    bm["zoom"] = self.clamp_float(bm.get("zoom", "1.00"), 0.10, 3.00, 1.00)
                    bm["rotation"] = self.clamp_float(bm.get("rotation", "0.0"), -360.0, 360.0, 0.0)
                    bm["weight"] = self.clamp_float(bm.get("weight", "1.00"), 0.10, 5.00, 1.00)
                
                # Pulse Options Clamping
                if "effects" in c and "pulse" in c["effects"]:
                    p = c["effects"]["pulse"]
                    p["mode"] = self.clamp_int(p.get("mode", "0"), 0, 4, 0)
                    p["factor"] = self.clamp_float(p.get("factor", "1.00"), 0.01, 3.00, 1.00)
                    p["speed"] = self.clamp_float(p.get("speed", "1.0"), 0.1, 10.0, 1.0)
                    p["frequency"] = self.clamp_float(p.get("frequency", "1.0"), 0.1, 10.0, 1.0)

                # Rotation Options Clamping
                if "effects" in c and "rotation" in c["effects"]:
                    r = c["effects"]["rotation"]
                    r["mode"] = self.clamp_int(r.get("mode", "0"), 0, 2, 0)
                    r["angle"] = self.clamp_float(r.get("angle", "0.0"), -360.0, 360.0, 0.0)
                    r["speed"] = self.clamp_float(r.get("speed", "1.0"), 0.1, 10.0, 1.0)
                    r["frequency"] = self.clamp_float(r.get("frequency", "1.0"), 0.0, 10.0, 1.0)

                # Glow Options Clamping
                if "effects" in c and "glow" in c["effects"]:
                    g = c["effects"]["glow"]
                    g["mode"] = self.clamp_int(g.get("mode", "0"), 0, 2, 0)
                    g["size"] = self.clamp_int(g.get("size", "15"), 0, 50, 15)
                    g["opacity"] = self.clamp_int(g.get("opacity", "200"), 0, 255, 200)
                    g["speed"] = self.clamp_float(g.get("speed", "1.0"), 0.1, 10.0, 1.0)
                    g["frequency"] = self.clamp_float(g.get("frequency", "0.0"), -2.0, 2.0, 0.0)

                # TV Static Clamping
                if "effects" in c and "static" in c["effects"]:
                    st = c["effects"]["static"]
                    st["mode"] = self.clamp_int(st.get("mode", "0"), 0, 2, 0)
                    st["density"] = self.clamp_float(st.get("density", "0.5"), 0.0, 1.0, 0.5)
                    st["opacity"] = self.clamp_int(st.get("opacity", "180"), 0, 255, 180)
                    st["speed"] = self.clamp_int(st.get("speed", "50"), 10, 1000, 50)

                # Slice Distortion Clamping
                if "effects" in c and "slice" in c["effects"]:
                    sl = c["effects"]["slice"]
                    sl["mode"] = self.clamp_int(sl.get("mode", "0"), 0, 4, 0)
                    sl["intensity"] = self.clamp_int(sl.get("intensity", "12"), -50, 50, 12)
                    sl["count"] = self.clamp_int(sl.get("count", "8"), -30, 30, 8)
                    sl["speed"] = self.clamp_float(sl.get("speed", "80.0"), 10, 1000, 80.0)
                    sl["angle"] = self.clamp_float(sl.get("angle", "0.0"), -360.0, 360.0, 0.0)

                # Chromatic Aberration Clamping
                if "effects" in c and "chromatic" in c["effects"]:
                    ch = c["effects"]["chromatic"]
                    ch["mode"] = self.clamp_int(ch.get("mode", "0"), 0, 4, 0)
                    ch["intensity"] = self.clamp_int(ch.get("intensity", "6"), -50, 50, 6)
                    ch["palette"] = self.clamp_int(ch.get("palette", "0"), 0, 3, 0)
                    ch["angle"] = self.clamp_float(ch.get("angle", "0.0"), -360.0, 360.0, 0.0)
                    ch["speed"] = self.clamp_float(ch.get("speed", "80.0"), 10, 1000, 80.0)

                # Vibration Options Clamping
                if "effects" in c and "vibe" in c["effects"]:
                    v = c["effects"]["vibe"]
                    v["mode"] = self.clamp_int(v.get("mode", "0"), 0, 2, 0)
                    v["intensity"] = self.clamp_int(v.get("intensity", "0"), 0, 20, 0)
                    v["speed"] = self.clamp_int(v.get("speed", "30"), 10, 1000, 30)

                # Outer Frame Line Clamping
                if "effects" in c and "line" in c["effects"]:
                    l = c["effects"]["line"]
                    l["mode"] = self.clamp_int(l.get("mode", "0"), 0, 4, 0)
                    l["pure_shape"] = self.clamp_int(l.get("pure_shape", "0"), 0, 1, 0)
                    l["onstart"] = self.clamp_int(l.get("onstart", "0"), 0, 1, 0)
                    l["size"] = self.clamp_int(l.get("size", "3"), 1, 20, 3)
                    l["distance"] = self.clamp_int(l.get("distance", "0"), 0, 40, 0)

                # Colorization Atoms Clamping
                if "effects" in c:
                    e = c["effects"]
                    if "brightness" in e:
                        b = e["brightness"]
                        b["mode"] = self.clamp_int(b.get("mode", "0"), 0, 4, 0)
                        b["factor"] = self.clamp_float(b.get("factor", "0.00"), -1.00, 1.00, 0.00)
                        b["threshold"] = self.clamp_int(b.get("threshold", "0"), 0, 255, 0)
                        b["opacity"] = self.clamp_float(b.get("opacity", "1.00"), 0.00, 1.00, 1.00)
                        b["angle"] = self.clamp_float(b.get("angle", "0.0"), -360.0, 360.0, 0.0)
                        b["speed"] = self.clamp_float(b.get("speed", "1.00"), 0.10, 10.00, 1.00)
                        b["frequency"] = self.clamp_float(b.get("frequency", "1.00"), -10.00, 10.00, 1.00)

                    if "saturation" in e:
                        sa = e["saturation"]
                        sa["mode"] = self.clamp_int(sa.get("mode", "0"), 0, 4, 0)
                        sa["factor"] = self.clamp_float(sa.get("factor", "0.00"), -1.00, 1.00, 0.00)
                        sa["threshold"] = self.clamp_int(sa.get("threshold", "0"), 0, 255, 0)
                        sa["opacity"] = self.clamp_float(sa.get("opacity", "1.00"), 0.00, 1.00, 1.00)
                        sa["angle"] = self.clamp_float(sa.get("angle", "0.0"), -360.0, 360.0, 0.0)
                        sa["speed"] = self.clamp_float(sa.get("speed", "1.00"), 0.10, 10.00, 1.00)
                        sa["frequency"] = self.clamp_float(sa.get("frequency", "1.00"), -10.00, 10.00, 1.00)

                    if "hue" in e:
                        h = e["hue"]
                        h["mode"] = self.clamp_int(h.get("mode", "0"), 0, 4, 0)
                        h["angle_shift"] = self.clamp_float(h.get("angle_shift", "0.0"), -360.0, 360.0, 0.0)
                        h["threshold"] = self.clamp_int(h.get("threshold", "0"), 0, 255, 0)
                        h["opacity"] = self.clamp_float(h.get("opacity", "1.00"), 0.00, 1.00, 1.00)
                        h["angle"] = self.clamp_float(h.get("angle", "0.0"), -360.0, 360.0, 0.0)
                        h["speed"] = self.clamp_float(h.get("speed", "1.00"), 0.10, 10.00, 1.00)
                        h["frequency"] = self.clamp_float(h.get("frequency", "1.00"), -10.00, 10.00, 1.00)

                    if "inverse" in e:
                        inv = e["inverse"]
                        inv["mode"] = self.clamp_int(inv.get("mode", "0"), 0, 4, 0)
                        inv["factor"] = self.clamp_float(inv.get("factor", "0.00"), -1.00, 1.00, 0.00)
                        inv["threshold"] = self.clamp_int(inv.get("threshold", "0"), 0, 255, 0)
                        inv["opacity"] = self.clamp_float(inv.get("opacity", "1.00"), 0.00, 1.00, 1.00)
                        inv["angle"] = self.clamp_float(inv.get("angle", "0.0"), -360.0, 360.0, 0.0)
                        inv["speed"] = self.clamp_float(inv.get("speed", "1.00"), 0.10, 10.00, 1.00)
                        inv["frequency"] = self.clamp_float(inv.get("frequency", "1.00"), -10.00, 10.00, 1.00)
                
    def prepare_config_data(self):
        """Flushes variables into master JSON dictionaries arrays and triggers dynamic boundaries clamps validations."""
        self.save_current_section_fields()

        if "SETTINGS" not in self.raw_json_data:
            self.raw_json_data["SETTINGS"] = {}

        # Serialize global configuration settings entries
        for key, var in self.settings_vars.items():
            meta = self.MASTER_REGISTRY.get(key)
            if meta and meta["scope"] == "SETTINGS":
                val = var.get()
                str_val = "1" if isinstance(var, tk.BooleanVar) and val else ("0" if isinstance(var, tk.BooleanVar) else str(val).strip())
                self._set_nested_json_value(self.raw_json_data["SETTINGS"], meta["path"], str_val)

        # DRY CLAMPING CONSTRAINTS ENGINE - Automated dictionary validation loops pass
        for sec_name, sec_dict in self.raw_json_data.items():
            scope_filter = "SETTINGS" if sec_name == "SETTINGS" else "BUTTON"
            for key, meta in self.MASTER_REGISTRY.items():
                if meta["scope"] == scope_filter and "min" in meta and "max" in meta:
                    raw_val = self._get_nested_json_value(sec_dict, meta["path"], meta["default"])
                    if raw_val is None or str(raw_val).strip() == "":
                        raw_val = meta["default"]
                    try:
                        if meta.get("is_float", False):
                            clamped = str(max(meta["min"], min(float(raw_val), meta["max"])))
                        else:
                            clamped = str(max(meta["min"], min(int(float(raw_val)), meta["max"])))
                        self._set_nested_json_value(sec_dict, meta["path"], clamped)
                    except (ValueError, TypeError):
                        self._set_nested_json_value(sec_dict, meta["path"], meta["default"])

    def save_config(self):
        """Writes fully-structured indented JSON string blocks natively onto disk targets."""
        self.stop_all_prerenders()
        self.prepare_config_data()

        try:
            with open(self.cfg_path, "w", encoding="utf-8") as f:
                json.dump(self.raw_json_data, f, indent=4, ensure_ascii=False)
            messagebox.showinfo("Success", f"Configuration serialized successfully inside target entry directory:\n{self.cfg_path}")
            self.refresh_launcher_preview()
        except Exception as e:
            messagebox.showerror("Serialization Failure", f"Failed to save JSON parameters arrays configuration:\n{str(e)}")

        self.trigger_silent_prerender()
        self.update_statusbar_metrics(custom_msg="💾 File saved.")

    def save_config_as(self):
        """Triggers system dialog selector to clone config parameters inside a brand new file registry."""
        # Stops prerendering to save CPU
        self.stop_all_prerenders()

        # Populate and validate the flat self.config dictionary from the live GUI widgets entries matrix
        self.prepare_config_data()

        # Extended structural dialog window extensions to support structured JSON signature templates
        file_path = filedialog.asksaveasfilename(
            initialdir=BASE_DIR,
            initialfile=os.path.basename(self.cfg_path),
            defaultextension=".json",
            filetypes=[("JSON files", "*.json"), ("CFG files", "*.cfg"), ("INI files", "*.ini"), ("All files", "*.*")]
        )

        if file_path:
            self.cfg_path = file_path
            self.save_config()

        # Refresh telemetry data metrics and print confirmation success stamp onto the status bar
        self.trigger_silent_prerender()
        self.update_statusbar_metrics(custom_msg="File saved")

    # ==========================================
    # Launcher Layout Miniature Canvas Preview Engine
    # ==========================================
    def refresh_launcher_preview(self):
        """Renders a complete miniature blueprint layout replica drawing elements directly from JSON paths."""
        if getattr(self, "_is_fast_dragging", False):
            return
        if not hasattr(self, "preview_canvas") or not self.preview_canvas.winfo_exists():
            return

        self.preview_canvas.delete("all")
        if self.current_selected_section:
            if getattr(self, "_is_fast_dragging", False):
                self.save_current_section_fields(self.current_selected_section)

        # 1. Compute canvas adaptive sizing metrics and scale factor
        canvas_w = max(10, self.preview_canvas.winfo_width())
        canvas_h = max(10, self.preview_canvas.winfo_height())
        try:
            virt_w = float(self.settings_vars["virtual_width"].get() or 1920.0)
            virt_h = float(self.settings_vars["virtual_height"].get() or 1080.0)
        except (ValueError, KeyError):
            virt_w, virt_h = 1920.0, 1080.0

        preview_scale = min(canvas_w / virt_w, canvas_h / virt_h)
        final_w, final_h = int(virt_w * preview_scale), int(virt_h * preview_scale)
        off_x, off_y = (canvas_w - final_w) // 2, (canvas_h - final_h) // 2

        self._preview_metrics = {"off_x": off_x, "off_y": off_y, "final_w": final_w, "final_h": final_h, "scale": preview_scale}
        self._preview_logo_rects = []

        # 2. Delegate distinct layout layers generations rendering tasks
        self._render_preview_background(off_x, off_y, final_w, final_h)
        self._render_preview_buttons(off_x, off_y, preview_scale)
        self._render_preview_overlays(off_x, off_y, final_w, final_h, preview_scale)

    def _render_preview_background(self, off_x, off_y, final_w, final_h):
        """Internal sub-renderer: Renders either the active Background Mosaic or the classic default wallpaper."""
        bg_rgb_str = self.settings_vars["bg_color_rgb"].get()
        r, g, b = parse_rgb(bg_rgb_str, (0, 0, 0))
        hex_bg = f"#{r:02x}{g:02x}{b:02x}"
        self.preview_canvas.config(bg=hex_bg)
        self.preview_canvas.create_rectangle(off_x, off_y, off_x + final_w, off_y + final_h, fill=hex_bg, outline="#333333", width=1)

        # Reset interactive hit-map tracking state
        self._mosaic_hit_map = None
        self._mosaic_active_sections = []

        if not hasattr(self, "_mosaic_src_cache"):
            self._mosaic_src_cache = {}

        # 1. CHECK IF BACKGROUND MOSAIC MODE IS ACTIVE
        try:
            m_mode = int(float(self.settings_vars.get("bg_mosaic_mode").get() or 0))
        except Exception:
            m_mode = 0

        if m_mode > 0 and hasattr(self, "raw_json_data") and isinstance(self.raw_json_data, dict):
            try:
                virt_w = float(self.settings_vars["virtual_width"].get() or 1920.0)
                virt_h = float(self.settings_vars["virtual_height"].get() or 1080.0)
                coord_scale = final_w / max(1.0, virt_w)

                # Safe extraction preserving 0.0 values without falling back to default center
                ox_str = self.settings_vars["bg_mosaic_origin_x"].get().strip()
                oy_str = self.settings_vars["bg_mosaic_origin_y"].get().strip()
                raw_ox = float(ox_str) if ox_str != "" else (virt_w / 2.0)
                raw_oy = float(oy_str) if oy_str != "" else (virt_h / 2.0)

                mosaic_items = []
                for sec_name, sec_data in self.raw_json_data.items():
                    if sec_name == "SETTINGS":
                        continue
                    is_hidden = (self._get_nested_json_value(sec_data, ["hide_button"], "0") == "1")
                    in_mos = (self._get_nested_json_value(sec_data, ["mosaic", "in_mosaic"], "1") == "1")
                    if not is_hidden and in_mos:
                        bg_rel = self._get_nested_json_value(sec_data, ["bg_hover"], "").strip()
                        mosaic_items.append({
                            "section": sec_name,
                            "full_path": resolve_path(bg_rel),
                            "offset_x": int(float(self._get_nested_json_value(sec_data, ["mosaic", "offset_x"], "0"))),
                            "offset_y": int(float(self._get_nested_json_value(sec_data, ["mosaic", "offset_y"], "0"))),
                            "zoom": float(self._get_nested_json_value(sec_data, ["mosaic", "zoom"], "1.00")),
                            "rotation": float(self._get_nested_json_value(sec_data, ["mosaic", "rotation"], "0.0")),
                            "weight": max(0.10, float(self._get_nested_json_value(sec_data, ["mosaic", "weight"], "1.00"))),
                        })

                def safe_float(var_key, default_v):
                    try:
                        val_s = str(self.settings_vars[var_key].get()).strip()
                        return float(val_s) if val_s not in ("", "-", ".", "-.") else default_v
                    except Exception:
                        return default_v

                mosaic_opts = {
                    "mode": m_mode,
                    "angle": safe_float("bg_mosaic_angle", 0.0),
                    "polygon": int(safe_float("bg_mosaic_polygon", 0.0)),
                    "center_ratio": int(safe_float("bg_mosaic_center_ratio", 25.0)),
                    "border_size": int(safe_float("bg_mosaic_border_size", 0.0)),
                    "border_color": parse_rgb(self.settings_vars["bg_mosaic_border_color"].get(), (255, 255, 255)),
                    "origin_x": raw_ox * coord_scale,
                    "origin_y": raw_oy * coord_scale,
                    "feather": int(safe_float("bg_mosaic_feather", 0.0)),
                }

                default_bg_img = None
                bg_rel_global = self.settings_vars["bg_image"].get().strip()
                if bg_rel_global:
                    full_def_bg = resolve_path(bg_rel_global)
                    if full_def_bg and os.path.exists(full_def_bg) and not os.path.isdir(full_def_bg):
                        try:
                            default_bg_img = Image.open(full_def_bg).convert("RGB")
                        except Exception:
                            default_bg_img = None

                mosaic_rgb, hit_map = generate_background_mosaic(
                    canvas_w=final_w,
                    canvas_h=final_h,
                    mosaic_items=mosaic_items,
                    mosaic_opts=mosaic_opts,
                    fallback_rgb=(r, g, b),
                    coord_scale=coord_scale,
                    src_cache=self._mosaic_src_cache,
                    fast_preview=getattr(self, "_is_fast_dragging", False),
                    default_bg_pil=default_bg_img
                )

                self._mosaic_hit_map = hit_map
                self._mosaic_edge_cache = {}
                self._mosaic_active_sections = [item["section"] for item in mosaic_items]

                self.global_bg_mini_photo = ImageTk.PhotoImage(mosaic_rgb)
                self.preview_canvas.create_image(off_x, off_y, image=self.global_bg_mini_photo, anchor="nw")

                # Highlight selected mosaic slice with a crisp cyan edge outline
                sel_sec = self.current_selected_section
                if getattr(self, "_preview_selected_kind", "logo") == "mosaic_slice" and sel_sec in self._mosaic_active_sections:
                    target_idx = self._mosaic_active_sections.index(sel_sec) + 1
                    slice_bin = hit_map.point(lambda p: 255 if p == target_idx else 0)
                    # Extract slice perimeter edges and thicken to 2px
                    edges = ImageChops.subtract(slice_bin, slice_bin.filter(ImageFilter.MinFilter(5)))
                    cyan_overlay = Image.new("RGBA", (final_w, final_h), (0, 229, 255, 255))
                    cyan_overlay.putalpha(edges)
                    self._mosaic_highlight_photo = ImageTk.PhotoImage(cyan_overlay)
                    self.preview_canvas.create_image(off_x, off_y, image=self._mosaic_highlight_photo, anchor="nw", tags="selection_box")
                return
            except Exception as e:
                print(f"⚠️ [Mosaic Render] Fallback to standard background: {e}")

        # 2. STANDARD SINGLE WALLPAPER RENDERING (WHEN MOSAIC IS DISABLED)
        bg_path_rel = self.settings_vars["bg_image"].get().strip()
        if bg_path_rel:
            full_bg_path = resolve_path(bg_path_rel)
            if full_bg_path and os.path.exists(full_bg_path) and not os.path.isdir(full_bg_path):
                try:
                    img_bg = Image.open(full_bg_path).convert("RGB")
                    if self.settings_vars["bg_keep_aspect_ratio"].get():
                        src_bg_w, src_bg_h = img_bg.size
                        bg_aspect = src_bg_w / src_bg_h
                        if (final_w / final_h) > bg_aspect:
                            bg_render_w, bg_render_h = int(final_h * bg_aspect), final_h
                        else:
                            bg_render_w, bg_render_h = final_w, int(final_w / bg_aspect)
                        bg_off_x = off_x + (final_w - bg_render_w) // 2
                        bg_off_y = off_y + (final_h - bg_render_h) // 2
                    else:
                        bg_render_w, bg_render_h, bg_off_x, bg_off_y = final_w, final_h, off_x, off_y

                    img_bg = img_bg.resize((bg_render_w, bg_render_h), Image.Resampling.LANCZOS)
                    self.global_bg_mini_photo = ImageTk.PhotoImage(img_bg)
                    self.preview_canvas.create_image(bg_off_x, bg_off_y, image=self.global_bg_mini_photo, anchor="nw")
                except Exception:
                    pass

    def _render_preview_buttons(self, off_x, off_y, preview_scale):
        """Internal sub-renderer: Iterates and paints active logo icons footprints onto the virtual matrix layout."""
        if not hasattr(self, "raw_json_data") or not isinstance(self.raw_json_data, dict):
            return

        for section, sec_data in self.raw_json_data.items():
            if section == "SETTINGS" or self._get_nested_json_value(sec_data, ["hide_button"], "0") == "1":
                continue

            try:
                orig_x = float(int(self._get_nested_json_value(sec_data, ["layout", "x"], "0")))
                orig_y = float(int(self._get_nested_json_value(sec_data, ["layout", "y"], "0")))
                orig_w = float(int(self._get_nested_json_value(sec_data, ["layout", "width"], "200")))
                orig_h = float(int(self._get_nested_json_value(sec_data, ["layout", "height"], "100")))
                orig_angle = float(self._get_nested_json_value(sec_data, ["layout", "angle"], "0.0"))
            except (ValueError, TypeError):
                continue

            mini_x, mini_y = off_x + int(orig_x * preview_scale), off_y + int(orig_y * preview_scale)
            logo_path_rel = self._get_nested_json_value(sec_data, ["logo_path"], "").strip()
            full_logo_path = resolve_path(logo_path_rel)
            calc_orig_w = orig_w
            canvas_item_id = None

            if full_logo_path and os.path.exists(full_logo_path) and not os.path.isdir(full_logo_path):
                try:
                    if (self._get_nested_json_value(sec_data, ["layout", "keep_aspect_ratio"], "0") == "1"):
                        with Image.open(full_logo_path) as img_ref:
                            source_w, source_h = img_ref.size
                        calc_orig_w = orig_h * (source_w / source_h)

                    mini_w = max(5, int(calc_orig_w * preview_scale))
                    mini_h = max(5, int(orig_h * preview_scale))

                    if hasattr(self, "_mini_logo_photos_cache") and section in self._mini_logo_photos_cache:
                        photo_logo = self._mini_logo_photos_cache[section]
                    else:
                        img_logo = Image.open(full_logo_path).convert("RGBA")
                        img_logo = img_logo.resize((mini_w, mini_h), Image.Resampling.LANCZOS)
                        if orig_angle != 0.0:
                            img_logo = img_logo.rotate(-orig_angle, resample=Image.Resampling.BICUBIC, expand=True)
                        if (self._get_nested_json_value(sec_data, ["effects", "line", "onstart"], "0") == "1"):
                            s_lmode = int(float(self._get_nested_json_value(sec_data, ["effects", "line", "mode"], "0")))
                            if s_lmode > 0:
                                s_lopts = {
                                    "mode": s_lmode,
                                    "pure_shape": int(float(self._get_nested_json_value(sec_data, ["effects", "line", "pure_shape"], "0"))),
                                    "color": parse_rgb(self._get_nested_json_value(sec_data, ["effects", "line", "color_rgb"], "255,255,255"), (255, 255, 255)),
                                    "size": max(1, int(round(float(self._get_nested_json_value(sec_data, ["effects", "line", "size"], "3")) * preview_scale))),
                                    "distance": int(round(float(self._get_nested_json_value(sec_data, ["effects", "line", "distance"], "0")) * preview_scale))
                                }
                                img_logo = render_contour_line(img_logo, s_lopts, 0, img_logo.width, img_logo.height, 0)
                        photo_logo = ImageTk.PhotoImage(img_logo)
                        if not hasattr(self, "_mini_logo_photos_cache"):
                            self._mini_logo_photos_cache = {}
                        self._mini_logo_photos_cache[section] = photo_logo

                    canvas_item_id = self.preview_canvas.create_image(mini_x, mini_y, image=photo_logo, anchor="nw")
                except Exception:
                    self._draw_fallback_box(mini_x, mini_y, max(5, int(orig_w * preview_scale)), max(5, int(orig_h * preview_scale)), section)
            else:
                self._draw_fallback_box(mini_x, mini_y, max(5, int(orig_w * preview_scale)), max(5, int(orig_h * preview_scale)), section)

            #rect_w = max(5, int(calc_orig_w * preview_scale))
            #rect_h = max(5, int(orig_h * preview_scale))
            rect_w, rect_h = photo_logo.width(), photo_logo.height()
            self._preview_logo_rects.append((section, mini_x, mini_y, mini_x + rect_w, mini_y + rect_h, canvas_item_id))

            # Highlight currently selected button with a crisp dashed cyan selection frame
            if section == self.current_selected_section and getattr(self, "_preview_selected_kind", "logo") == "logo":
                self.preview_canvas.create_rectangle(
                    mini_x - 2, mini_y - 2, mini_x + rect_w + 2, mini_y + rect_h + 2,
                    outline="#00e5ff", width=2, dash=(4, 2), tags="selection_box"
                )

    def _draw_fallback_box(self, x, y, w, h, label):
        """Utility micro-helper drawing missing textured placeholders boxes layouts."""
        self.preview_canvas.create_rectangle(x, y, x + w, y + h, fill="", outline="#ff3333", width=1)
        self.preview_canvas.create_text(x + (w // 2), y + (h // 2), text=label, fill="#ff3333", font=("Arial", max(6, int(w * 0.05))), anchor="center")

    def _render_preview_overlays(self, off_x, off_y, final_w, final_h, preview_scale):
        """Internal sub-renderer: Overlays virtual launcher diagnostics error labels and progressbars structures."""
        # 1. Paint Progressbar Overlay Layer
        if self.settings_vars["show_loading"].get():
            bar_w, bar_h = int(final_w * 0.6), max(4, int(18 * preview_scale))
            bx0, by0 = off_x + (final_w - bar_w) // 2, off_y + (final_h - bar_h) // 2
            
            pos_anchor = self.settings_vars["loading_position"].get().strip().lower()
            if pos_anchor == "top":
                by0 = off_y + int(final_h * 0.15)
            elif pos_anchor == "bottom":
                by0 = off_y + final_h - int(final_h * 0.15) - bar_h

            br, bg, bb = parse_rgb(self.settings_vars["loading_border_rgb"].get(), (100, 100, 100))
            fr, fg, fb = parse_rgb(self.settings_vars["loading_bar_rgb"].get(), (0, 220, 255))
            hex_border, hex_fill = f"#{br:02x}{bg:02x}{bb:02x}", f"#{fr:02x}{fg:02x}{fb:02x}"

            self.preview_canvas.create_rectangle(bx0, by0, bx0 + bar_w, by0 + bar_h, fill="", outline=hex_border, width=max(1, int(2 * preview_scale)))
            fill_width = int(bar_w * 0.75)
            
            if int(float(self.settings_vars["loading_style"].get() or 0)) == 1:
                block_size, block_gap = max(2, int(8 * preview_scale)), max(1, int(3 * preview_scale))
                current_bx = bx0 + 3
                while current_bx + block_size < bx0 + fill_width - 2:
                    self.preview_canvas.create_rectangle(current_bx, by0 + 3, current_bx + block_size, by0 + bar_h - 3, fill=hex_fill, outline="")
                    current_bx += block_size + block_gap
            else:
                self.preview_canvas.create_rectangle(bx0 + 2, by0 + 2, bx0 + fill_width - 2, by0 + bar_h - 2, fill=hex_fill, outline="")

            if self.settings_vars["loading_show_text"].get():
                tr, tg, tb = parse_rgb(self.settings_vars["loading_text_rgb"].get(), (255, 255, 255))
                hex_txt = f"#{tr:02x}{tg:02x}{tb:02x}"
                font_config = (self.settings_vars["loading_font_name"].get(), max(6, int(int(self.settings_vars["loading_font_size"].get()) * preview_scale)), "normal")
                pct_mode = self.settings_vars["loading_percent_mode"].get().strip().lower()
                bar_center_x = bx0 + (bar_w // 2)
                
                if pct_mode == "left":
                    self.preview_canvas.create_text(bar_center_x, by0 - int(6 * preview_scale), text="Loading assets...", fill=hex_txt, font=font_config, anchor="s")
                    self.preview_canvas.create_text(bx0 - int(10 * preview_scale), by0 + (bar_h // 2), text="75%", fill=hex_txt, font=font_config, anchor="e")
                elif pct_mode == "right":
                    self.preview_canvas.create_text(bar_center_x, by0 - int(6 * preview_scale), text="Loading assets...", fill=hex_txt, font=font_config, anchor="s")
                    self.preview_canvas.create_text(bx0 + bar_w + int(10 * preview_scale), by0 + (bar_h // 2), text="75%", fill=hex_txt, font=font_config, anchor="w")
                else:
                    self.preview_canvas.create_text(bar_center_x, by0 - int(6 * preview_scale), text="Loading assets... 75%", fill=hex_txt, font=font_config, anchor="s")

        # 2. Paint Simulation Error Overlay Layer
        if self.settings_vars["show_errors"].get():
            er, eg, eb = parse_rgb(self.settings_vars["error_color_rgb"].get(), (255, 51, 51))
            hex_err = f"#{er:02x}{eg:02x}{eb:02x}"
            err_f_sz = max(6, int(int(self.settings_vars["error_size"].get() or 14) * preview_scale))
            self.preview_canvas.create_text(off_x + (final_w // 2), off_y + final_h - int(final_h * 0.05), text="[ERROR] Simulation: Action binary missing at destination target.", fill=hex_err, font=("Arial", err_f_sz, "bold"), anchor="center")

    def _hit_test_preview_target(self, canvas_x, canvas_y):
        """Identifies whether the user clicked on a Logo button or inside a Mosaic background slice."""
        for entry in reversed(getattr(self, "_preview_logo_rects", [])):
            sec_name, x0, y0, x1, y1, item_id = entry
            if x0 <= canvas_x <= x1 and y0 <= canvas_y <= y1:
                return "logo", sec_name, item_id

        hit_map = getattr(self, "_mosaic_hit_map", None)
        sections = getattr(self, "_mosaic_active_sections", [])
        m = getattr(self, "_preview_metrics", {})
        if hit_map is not None and sections:
            rel_x = int(canvas_x - m.get("off_x", 0))
            rel_y = int(canvas_y - m.get("off_y", 0))
            if 0 <= rel_x < hit_map.width and 0 <= rel_y < hit_map.height:
                slice_idx = hit_map.getpixel((rel_x, rel_y))
                if 1 <= slice_idx <= len(sections):
                    return "mosaic_slice", sections[slice_idx - 1], None

        return None, None, None

    def _select_section_silently(self, sec_name):
        """Loads target section data into btn_vars instantaneously without triggering heavy PIL rebuilds."""
        if not sec_name or sec_name not in self.raw_json_data:
            return

        # 1. Save outgoing section fields BEFORE changing current_selected_section
        if self.current_selected_section and self.current_selected_section in self.raw_json_data and self.current_selected_section != sec_name:
            self.save_current_section_fields(self.current_selected_section)

        # 2. Update active pointer and listbox highlight
        self.current_selected_section = sec_name
        all_items = self.sections_listbox.get(0, tk.END)
        if sec_name in all_items:
            idx = all_items.index(sec_name)
            self.sections_listbox.selection_clear(0, tk.END)
            self.sections_listbox.select_set(idx)
            self.sections_listbox.activate(idx)

        # 3. Populate btn_vars with the newly selected section's values silently
        self._internal_loading = True
        try:
            sec_dict = self.raw_json_data[sec_name]
            self.section_tag_var.set(sec_name)
            for key, var in self.btn_vars.items():
                meta = self.MASTER_REGISTRY.get(key)
                if meta and meta["scope"] == "BUTTON":
                    val = self._get_nested_json_value(sec_dict, meta["path"], meta["default"])
                    if val is None or str(val).strip() == "":
                        val = meta["default"]
                    var.set(str(val).strip())
        finally:
            self._internal_loading = False

    def _show_mosaic_ghost(self, sec_name):
        """Creates or updates the semi-transparent full background ghost for live zoom & pan."""
        if not sec_name or sec_name not in self.raw_json_data:
            return

        sec_dict = self.raw_json_data[sec_name]
        m = self._preview_metrics
        bg_rel = self._get_nested_json_value(sec_dict, ["bg_hover"], "").strip()
        full_bg = resolve_path(bg_rel)
        if not full_bg or not os.path.exists(full_bg):
            return

        cache_key = (full_bg, m["final_w"], m["final_h"])
        src_img = getattr(self, "_mosaic_src_cache", {}).get(cache_key)
        if src_img is None:
            raw = Image.open(full_bg).convert("RGBA")
            cov = max(m["final_w"] / max(1, raw.width), m["final_h"] / max(1, raw.height))
            src_img = raw.resize((max(1, int(raw.width * cov)), max(1, int(raw.height * cov))), Image.Resampling.BILINEAR)
            if hasattr(self, "_mosaic_src_cache"):
                self._mosaic_src_cache[cache_key] = src_img

        self._ghost_base_src = src_img
        zoom = max(0.10, float(self._get_nested_json_value(sec_dict, ["mosaic", "zoom"], 1.0)))
        off_x = float(self._get_nested_json_value(sec_dict, ["mosaic", "offset_x"], 0))
        off_y = float(self._get_nested_json_value(sec_dict, ["mosaic", "offset_y"], 0))
        rot = float(self._get_nested_json_value(sec_dict, ["mosaic", "rotation"], 0.0))

        self._update_mosaic_ghost_visual(zoom, off_x, off_y, rot)

    def _update_mosaic_ghost_visual(self, zoom, off_x, off_y, rot=0.0):
        """Updates the ghost image scale, rotation, and position on the canvas at 60+ FPS."""
        src_img = getattr(self, "_ghost_base_src", None)
        if src_img is None:
            return

        m = self._preview_metrics
        tw = max(1, int(src_img.width * zoom))
        th = max(1, int(src_img.height * zoom))
        fast_img = src_img.resize((tw, th), Image.Resampling.NEAREST)
        if rot != 0.0:
            fast_img = fast_img.rotate(-rot, resample=Image.Resampling.BILINEAR, expand=True)

        # Extract alpha AFTER rotation so dimensions always match
        r_c, g_c, b_c, a_c = fast_img.split()
        fast_img.putalpha(a_c.point(lambda p: int(p * 0.68)))
        self._drag_mosaic_photo = ImageTk.PhotoImage(fast_img)

        # Use post-rotation dimensions (rw, rh) so ghost position matches render_framed_source 1:1
        rw, rh = fast_img.size
        px = m["off_x"] + ((m["final_w"] - rw) // 2) + int(round(off_x * m["scale"]))
        py = m["off_y"] + ((m["final_h"] - rh) // 2) + int(round(off_y * m["scale"]))

        existing = self.preview_canvas.find_withtag("drag_ghost")
        if existing:
            self.preview_canvas.itemconfig(existing[0], image=self._drag_mosaic_photo)
            self.preview_canvas.coords(existing[0], px, py)
        else:
            self.preview_canvas.create_image(px, py, image=self._drag_mosaic_photo, anchor="nw", tags="drag_ghost")

        self.preview_canvas.tag_raise("selection_box")

    def _hide_mosaic_ghost(self):
        """Removes the ghost overlay and commits final high-quality mosaic rendering."""
        self.preview_canvas.delete("drag_ghost")
        self._ghost_base_src = None
        self._is_fast_dragging = False
        self.refresh_launcher_preview()
        self.update_statusbar_metrics(custom_msg="Ready")

    def _on_preview_mouse_down(self, event, is_alt=False):
        """Left-Click = Select & Move (spawns ghost on hold) | ALT+Left = Move Mosaic Anchor."""
        self.preview_canvas.focus_set()
        self._left_btn_held = True

        if getattr(self, "_global_preview_debounce_job", None) is not None:
            self.root.after_cancel(self._global_preview_debounce_job)
            self._global_preview_debounce_job = None

        if getattr(self, "_ghost_hold_job", None) is not None:
            self.root.after_cancel(self._ghost_hold_job)
            self._ghost_hold_job = None

        self._is_fast_dragging = True

        # ALT + Left-Click moves the global Mosaic Anchor Origin with lightweight wireframe lines
        if is_alt:
            ox = float(self.settings_vars["bg_mosaic_origin_x"].get() or 960)
            oy = float(self.settings_vars["bg_mosaic_origin_y"].get() or 540)
            self._preview_drag_state = {"active": True, "did_move": False, "action": "anchor", "section": None, "item_id": None, "start_x": event.x, "start_y": event.y, "orig_val1": ox, "orig_val2": oy}
            return

        target_type, sec_name, item_id = self._hit_test_preview_target(event.x, event.y)
        self.preview_canvas.delete("selection_box")

        if not sec_name:
            self._preview_selected_kind = None
            self._preview_drag_state["active"] = False
            self._is_fast_dragging = False
            return

        self._preview_selected_kind = target_type
        self._select_section_silently(sec_name)

        # Instantaneous 0ms cyan highlight frame
        m = self._preview_metrics
        if target_type == "logo":
            for s_name, x0, y0, x1, y1, _ in getattr(self, "_preview_logo_rects", []):
                if s_name == sec_name:
                    self.preview_canvas.create_rectangle(
                        x0 - 2, y0 - 2, x1 + 2, y1 + 2,
                        outline="#00e5ff", width=2, dash=(4, 2), tags="selection_box"
                    )
                    break
        elif target_type == "mosaic_slice" and getattr(self, "_mosaic_hit_map", None) is not None:
            if sec_name in self._mosaic_active_sections:
                if not hasattr(self, "_mosaic_edge_cache"):
                    self._mosaic_edge_cache = {}
                cache_key = (id(self._mosaic_hit_map), sec_name)
                if cache_key in self._mosaic_edge_cache:
                    self._mosaic_highlight_photo = self._mosaic_edge_cache[cache_key]
                else:
                    target_idx = self._mosaic_active_sections.index(sec_name) + 1
                    slice_bin = self._mosaic_hit_map.point(lambda p: 255 if p == target_idx else 0)
                    edges = slice_bin.filter(ImageFilter.FIND_EDGES).filter(ImageFilter.MaxFilter(3))
                    cyan_overlay = Image.new("RGBA", (m["final_w"], m["final_h"]), (0, 229, 255, 255))
                    cyan_overlay.putalpha(edges)
                    self._mosaic_highlight_photo = ImageTk.PhotoImage(cyan_overlay)
                    self._mosaic_edge_cache[cache_key] = self._mosaic_highlight_photo
                self.preview_canvas.create_image(m["off_x"], m["off_y"], image=self._mosaic_highlight_photo, anchor="nw", tags="selection_box")

        sec_dict = self.raw_json_data.get(sec_name, {})
        if target_type == "logo":
            v1 = float(self._get_nested_json_value(sec_dict, ["layout", "x"], 0))
            v2 = float(self._get_nested_json_value(sec_dict, ["layout", "y"], 0))
            self._preview_drag_state = {"active": True, "did_move": False, "action": "logo_move", "section": sec_name, "item_id": item_id, "start_x": event.x, "start_y": event.y, "orig_val1": v1, "orig_val2": v2}
        elif target_type == "mosaic_slice":
            self._ghost_hold_job = self.root.after(150, lambda s=sec_name: self._trigger_delayed_mosaic_ghost(s))
            v1 = float(self._get_nested_json_value(sec_dict, ["mosaic", "offset_x"], 0))
            v2 = float(self._get_nested_json_value(sec_dict, ["mosaic", "offset_y"], 0))
            self._preview_drag_state = {"active": True, "did_move": False, "action": "mosaic_move", "section": sec_name, "item_id": None, "start_x": event.x, "start_y": event.y, "orig_val1": v1, "orig_val2": v2}

    def _trigger_delayed_mosaic_ghost(self, sec_name):
        """Spawns the mosaic ghost overlay once the 150ms hold threshold is reached."""
        self._ghost_hold_job = None
        if getattr(self, "_left_btn_held", False) and sec_name == self.current_selected_section:
            if not self.preview_canvas.find_withtag("drag_ghost"):
                self._show_mosaic_ghost(sec_name)

    def _on_preview_mouse_drag(self, event):
        """Handles Left-Click drag for Logo move, Mosaic ghost pan, or Anchor wireframe move."""
        st = getattr(self, "_preview_drag_state", None)
        if not st or not st.get("active"):
            return

        if abs(event.x - st["start_x"]) > 1 or abs(event.y - st["start_y"]) > 1:
            st["did_move"] = True

        m = self._preview_metrics
        scale = max(0.01, m.get("scale", 1.0))
        off_x, off_y = m.get("off_x", 0), m.get("off_y", 0)
        dx_virt = (event.x - st["start_x"]) / scale
        dy_virt = (event.y - st["start_y"]) / scale
        action = st["action"]
        sec = st["section"]

        self._internal_loading = True
        try:
            if action == "anchor":
                vw = int(float(self.settings_vars["virtual_width"].get() or 1920))
                vh = int(float(self.settings_vars["virtual_height"].get() or 1080))
                nx = int(clamp(round(st["orig_val1"] + dx_virt), 0, vw))
                ny = int(clamp(round(st["orig_val2"] + dy_virt), 0, vh))
                self.settings_vars["bg_mosaic_origin_x"].set(str(nx))
                self.settings_vars["bg_mosaic_origin_y"].set(str(ny))

                # Lightweight 60+ FPS wireframe reticle & rays preview during anchor drag
                cx_scr = off_x + int(nx * scale)
                cy_scr = off_y + int(ny * scale)
                self.preview_canvas.delete("anchor_wireframe")
                self.preview_canvas.create_oval(cx_scr - 8, cy_scr - 8, cx_scr + 8, cy_scr + 8, outline="#ffea00", width=2, tags="anchor_wireframe")
                ang = float(self.settings_vars["bg_mosaic_angle"].get() or 0.0)
                for r_off in (0, 90, 180, 270):
                    rad = math.radians(ang + r_off)
                    self.preview_canvas.create_line(cx_scr, cy_scr, cx_scr + 800 * math.cos(rad), cy_scr + 800 * math.sin(rad), fill="#ffea00", width=1, dash=(3, 3), tags="anchor_wireframe")

            elif action == "logo_move" and sec in self.raw_json_data:
                nx = int(clamp(round(st["orig_val1"] + dx_virt), 0, 4000))
                ny = int(clamp(round(st["orig_val2"] + dy_virt), 0, 4000))
                self._set_nested_json_value(self.raw_json_data[sec], ["layout", "x"], str(nx))
                self._set_nested_json_value(self.raw_json_data[sec], ["layout", "y"], str(ny))
                if sec == self.current_selected_section:
                    self.btn_vars["logo_x"].set(str(nx))
                    self.btn_vars["logo_y"].set(str(ny))

                scr_x = off_x + int(nx * scale)
                scr_y = off_y + int(ny * scale)
                if st.get("item_id"):
                    self.preview_canvas.coords(st["item_id"], scr_x, scr_y)
                bbox = self.preview_canvas.bbox(st["item_id"]) if st.get("item_id") else None
                if bbox:
                    self.preview_canvas.delete("selection_box")
                    self.preview_canvas.create_rectangle(bbox[0] - 2, bbox[1] - 2, bbox[2] + 2, bbox[3] + 2, outline="#00e5ff", width=2, dash=(4, 2), tags="selection_box")

            elif action == "mosaic_move" and sec in self.raw_json_data:
                if not self.preview_canvas.find_withtag("drag_ghost"):
                    self._show_mosaic_ghost(sec)
                sec_dict = self.raw_json_data[sec]
                nx = int(clamp(round(st["orig_val1"] + dx_virt), -1000, 1000))
                ny = int(clamp(round(st["orig_val2"] + dy_virt), -1000, 1000))
                self._set_nested_json_value(sec_dict, ["mosaic", "offset_x"], str(nx))
                self._set_nested_json_value(sec_dict, ["mosaic", "offset_y"], str(ny))
                if sec == self.current_selected_section:
                    self.btn_vars["mosaic_offset_x"].set(str(nx))
                    self.btn_vars["mosaic_offset_y"].set(str(ny))

                cur_zoom = max(0.10, float(self._get_nested_json_value(sec_dict, ["mosaic", "zoom"], 1.0)))
                cur_rot = float(self._get_nested_json_value(sec_dict, ["mosaic", "rotation"], 0.0))
                self._update_mosaic_ghost_visual(cur_zoom, nx, ny, cur_rot)
        finally:
            self._internal_loading = False

    def _on_preview_mouse_wheel(self, event, mod="none"):
        """Left-Click + Wheel = Resize/Zoom | CTRL + Wheel = Rotate | ALT + Wheel = Hub/Split Angle."""
        step_dir = 1 if event.delta > 0 else -1
        is_ctrl = (mod == "ctrl") or bool(event.state & 0x0004)
        alt_held = (mod == "alt")
        left_held = getattr(self, "_left_btn_held", False) or bool(event.state & 0x0100)
        sec = self.current_selected_section
        kind = getattr(self, "_preview_selected_kind", None)

        self._internal_loading = True
        try:
            # 1. ALT + Wheel adjusts Mosaic Center Hub Size (Left) or Split Angle (CTRL)
            if alt_held:
                if is_ctrl:
                    cur_a = float(self.settings_vars["bg_mosaic_angle"].get() or 0.0)
                    na = round(clamp(cur_a + (step_dir * 1.0), -360.0, 360.0), 1)
                    self.settings_vars["bg_mosaic_angle"].set(str(na))
                else:
                    cur_hub = int(float(self.settings_vars["bg_mosaic_center_ratio"].get() or 25))
                    nhub = int(clamp(cur_hub + (step_dir * 2), 0, 50))
                    self.settings_vars["bg_mosaic_center_ratio"].set(str(nhub))
                self._internal_loading = False
                self.refresh_launcher_preview()
                return

            if not sec or sec not in self.raw_json_data:
                return
            sec_dict = self.raw_json_data[sec]

            # 2. Mosaic Slice selected: Left+Wheel = Zoom Ghost | CTRL+Wheel = Rotate Ghost
            if kind == "mosaic_slice":
                if not self.preview_canvas.find_withtag("drag_ghost"):
                    self._show_mosaic_ghost(sec)
                cur_z = max(0.10, float(self._get_nested_json_value(sec_dict, ["mosaic", "zoom"], 1.0)))
                cur_rot = float(self._get_nested_json_value(sec_dict, ["mosaic", "rotation"], 0.0))
                cur_ox = float(self._get_nested_json_value(sec_dict, ["mosaic", "offset_x"], 0))
                cur_oy = float(self._get_nested_json_value(sec_dict, ["mosaic", "offset_y"], 0))

                if is_ctrl:
                    cur_rot = round(clamp(cur_rot + (step_dir * 1.0), -360.0, 360.0), 1)
                    self._set_nested_json_value(sec_dict, ["mosaic", "rotation"], str(cur_rot))
                    self.btn_vars["mosaic_rotation"].set(str(cur_rot))
                elif left_held:
                    cur_z = round(clamp(cur_z + (step_dir * 0.05), 0.10, 3.00), 2)
                    self._set_nested_json_value(sec_dict, ["mosaic", "zoom"], f"{cur_z:.2f}")
                    self.btn_vars["mosaic_zoom"].set(f"{cur_z:.2f}")

                self._update_mosaic_ghost_visual(cur_z, cur_ox, cur_oy, cur_rot)
                # Auto-commit if CTRL+Wheel was used without holding Left-Click
                if is_ctrl and not left_held:
                    if getattr(self, "_wheel_commit_job", None):
                        self.root.after_cancel(self._wheel_commit_job)
                    self._wheel_commit_job = self.root.after(450, self._hide_mosaic_ghost)

            # 3. Logo selected: Left+Wheel = Resize Logo | CTRL+Wheel = Rotate Initial Angle
            elif kind == "logo":
                if is_ctrl:
                    cur_ang = float(self._get_nested_json_value(sec_dict, ["layout", "angle"], 0.0))
                    n_ang = round(clamp(cur_ang + (step_dir * 1.0), -360.0, 360.0), 1)
                    self._set_nested_json_value(sec_dict, ["layout", "angle"], str(n_ang))
                    self.btn_vars["logo_angle"].set(str(n_ang))
                elif left_held:
                    cur_h = int(float(self._get_nested_json_value(sec_dict, ["layout", "height"], 100)))
                    cur_w = int(float(self._get_nested_json_value(sec_dict, ["layout", "width"], 200)))
                    nh = int(clamp(cur_h + (step_dir * 6), 1, 2000))
                    nw = int(clamp(cur_w + (step_dir * 6), 1, 2000))
                    self._set_nested_json_value(sec_dict, ["layout", "width"], str(nw))
                    self._set_nested_json_value(sec_dict, ["layout", "height"], str(nh))
                    self.btn_vars["logo_width"].set(str(nw))
                    self.btn_vars["logo_height"].set(str(nh))

                if hasattr(self, "_mini_logo_photos_cache") and sec in self._mini_logo_photos_cache:
                    del self._mini_logo_photos_cache[sec]
                self._internal_loading = False
                self._is_fast_dragging = False
                self.refresh_launcher_preview()
        finally:
            self._internal_loading = False

    def _on_preview_mouse_up(self, event):
        """Commits final high-quality PIL render upon releasing Left mouse button."""
        self._left_btn_held = False
        if getattr(self, "_ghost_hold_job", None) is not None:
            self.root.after_cancel(self._ghost_hold_job)
            self._ghost_hold_job = None

        self.preview_canvas.delete("anchor_wireframe")
        st = getattr(self, "_preview_drag_state", None)
        did_move = st.get("did_move", False) if st else False
        if st:
            st["active"] = False
        self._is_fast_dragging = False

        if self.preview_canvas.find_withtag("drag_ghost"):
            self._hide_mosaic_ghost()
            return

        if not did_move:
            return

        self.refresh_launcher_preview()
        self.update_statusbar_metrics(custom_msg="💤 Idle")

    def _on_preview_arrow_key(self, event, dx, dy, mod="move"):
        """Fine-tunes position (Arrows), size/zoom (Shift+Arrows), or anchor (Alt+Arrows) by 1px per press."""
        try:
            if self.notebook.index(self.notebook.select()) != 0:
                return
        except Exception:
            return

        if isinstance(self.root.focus_get(), (ttk.Entry, tk.Entry)):
            return

        sec = self.current_selected_section
        kind = getattr(self, "_preview_selected_kind", "logo")
        m = self._preview_metrics
        scale = max(0.01, m.get("scale", 1.0))
        off_x, off_y = m.get("off_x", 0), m.get("off_y", 0)

        self._internal_loading = True
        try:
            if mod == "alt":
                vw = int(float(self.settings_vars["virtual_width"].get() or 1920))
                vh = int(float(self.settings_vars["virtual_height"].get() or 1080))
                nx = int(clamp(int(float(self.settings_vars["bg_mosaic_origin_x"].get() or 960)) + dx, 0, vw))
                ny = int(clamp(int(float(self.settings_vars["bg_mosaic_origin_y"].get() or 540)) + dy, 0, vh))
                self.settings_vars["bg_mosaic_origin_x"].set(str(nx))
                self.settings_vars["bg_mosaic_origin_y"].set(str(ny))
                self._internal_loading = False
                self.refresh_launcher_preview()
                return

            if not sec or sec not in self.raw_json_data:
                return

            sec_dict = self.raw_json_data[sec]
            if kind == "mosaic_slice":
                if mod == "move":
                    nx = int(clamp(int(float(self._get_nested_json_value(sec_dict, ["mosaic", "offset_x"], 0))) + dx, -1000, 1000))
                    ny = int(clamp(int(float(self._get_nested_json_value(sec_dict, ["mosaic", "offset_y"], 0))) + dy, -1000, 1000))
                    self._set_nested_json_value(sec_dict, ["mosaic", "offset_x"], str(nx))
                    self._set_nested_json_value(sec_dict, ["mosaic", "offset_y"], str(ny))
                    self.btn_vars["mosaic_offset_x"].set(str(nx))
                    self.btn_vars["mosaic_offset_y"].set(str(ny))
                    self.update_statusbar_metrics(custom_msg=f"🖼️ [{sec}] Mosaic Crop: X={nx}, Y={ny}")
                elif mod == "resize" and dy != 0:
                    cur_z = float(self._get_nested_json_value(sec_dict, ["mosaic", "zoom"], 1.0))
                    nz = round(clamp(cur_z + (-dy * 0.01), 0.10, 3.00), 2)
                    self._set_nested_json_value(sec_dict, ["mosaic", "zoom"], f"{nz:.2f}")
                    self.btn_vars["mosaic_zoom"].set(f"{nz:.2f}")
                    self.update_statusbar_metrics(custom_msg=f"🔍 [{sec}] Mosaic Zoom: {nz:.2f}x")
                self._internal_loading = False
                self.refresh_launcher_preview()
            else:
                if mod == "move":
                    nx = int(clamp(int(float(self._get_nested_json_value(sec_dict, ["layout", "x"], 0))) + dx, 0, 4000))
                    ny = int(clamp(int(float(self._get_nested_json_value(sec_dict, ["layout", "y"], 0))) + dy, 0, 4000))
                    self._set_nested_json_value(sec_dict, ["layout", "x"], str(nx))
                    self._set_nested_json_value(sec_dict, ["layout", "y"], str(ny))
                    self.btn_vars["logo_x"].set(str(nx))
                    self.btn_vars["logo_y"].set(str(ny))

                    # Move canvas item directly at 60 FPS without heavy mosaic recomputation
                    for s_name, x0, y0, x1, y1, item_id in getattr(self, "_preview_logo_rects", []):
                        if s_name == sec and item_id:
                            scr_x = off_x + int(nx * scale)
                            scr_y = off_y + int(ny * scale)
                            self.preview_canvas.coords(item_id, scr_x, scr_y)
                            bbox = self.preview_canvas.bbox(item_id)
                            if bbox:
                                self.preview_canvas.delete("selection_box")
                                self.preview_canvas.create_rectangle(bbox[0] - 2, bbox[1] - 2, bbox[2] + 2, bbox[3] + 2, outline="#00e5ff", width=2, dash=(4, 2), tags="selection_box")
                            break
                elif mod == "resize":
                    keep_ratio = (self._get_nested_json_value(sec_dict, ["layout", "keep_aspect_ratio"], "0") == "1")
                    cur_w = int(float(self._get_nested_json_value(sec_dict, ["layout", "width"], 200)))
                    cur_h = int(float(self._get_nested_json_value(sec_dict, ["layout", "height"], 100)))

                    if keep_ratio:
                        if dy == 0:
                            return
                        nh = int(clamp(cur_h - dy, 1, 2000))
                        nw = cur_w
                        logo_path_rel = self._get_nested_json_value(sec_dict, ["logo_path"], "").strip()
                        full_logo_path = resolve_path(logo_path_rel)
                        if full_logo_path and os.path.exists(full_logo_path):
                            try:
                                with Image.open(full_logo_path) as img_ref:
                                    src_w, src_h = img_ref.size
                                nw = max(1, int(round(nh * (src_w / max(1, src_h)))))
                            except Exception:
                                pass
                    else:
                        nw = int(clamp(cur_w + dx, 1, 2000))
                        nh = int(clamp(cur_h - dy, 1, 2000))

                    self._set_nested_json_value(sec_dict, ["layout", "width"], str(nw))
                    self._set_nested_json_value(sec_dict, ["layout", "height"], str(nh))
                    self.btn_vars["logo_width"].set(str(nw))
                    self.btn_vars["logo_height"].set(str(nh))
                    if hasattr(self, "_mini_logo_photos_cache") and sec in self._mini_logo_photos_cache:
                        del self._mini_logo_photos_cache[sec]
                    self._internal_loading = False
                    self.refresh_launcher_preview()
        finally:
            self._internal_loading = False

    # ==========================================
    # Live Visual Effects Interactive Preview Studio Engine
    # ==========================================
    def toggle_effects_preview(self):
        """Toggles the live visual effects preview thread animation loop on the selected logo."""
        if self.is_animating:
            self.stop_effects_preview()
        else:
            self.start_effects_preview()

    def generate_dynamic_cache_signature(self, full_logo_path, target_w, target_h):
        """
        ===========================================================================
        DRY AUTOMATED CACHE SIGNATURE ENGINE (UNIVERSAL ANTI-FORGET SHIELD)
        ===========================================================================
        Dynamically enumerates and serializes 100% of interface tracking variables 
        found inside self.btn_vars to create a foolproof, collision-free identity token.
        Guarantees that adding any future sliders will natively invalidate the RAM cache.
        """
        if not hasattr(self, "btn_vars") or not self.btn_vars:
            return "volatile_no_vars_fallback"

        try:
            # 1. Initialize the signature baseline string with pristine filesystem anchors
            signature_segments = [f"{full_logo_path}_{target_w}_{target_h}"]

            # 2. Automatically loop through ALL active widgets variables sorted alphabetically
            for key in sorted(self.btn_vars.keys()):
                var_obj = self.btn_vars[key]
                if var_obj is not None:
                    # Append key-value payload securely to prevent string format blindspots
                    signature_segments.append(f"{key}:{var_obj.get()}")

            # Join all elements with a unique structural delimiter node
            return "|".join(signature_segments)
            
        except Exception:
            return "volatile_generation_crash_fallback"

    def trigger_silent_prerender(self):
        """Asynchronously triggers the background pre-rendering process ONLY if the Logo Buttons tab is actively selected."""
        # --- TAB SAFETY BARRIER ---
        try:
            current_master_tab = self.notebook.index(self.notebook.select())
            if current_master_tab != 1:
                return
        except Exception:
            return

        if getattr(self, "_internal_loading", False):
            return

        # 1. ANTI-BURST DETECTOR: Instantly drop any existing pending debounce countdown job
        if hasattr(self, "debounce_rendering_job") and self.debounce_rendering_job:
            self.root.after_cancel(self.debounce_rendering_job)
            self.debounce_rendering_job = None

        # 2. ENGAGE DEBOUNCE DELAY: Set a strict 400ms buffer window before launching computations
        def execute_silent_cached_render():
            if hasattr(self, "bg_render_job") and self.bg_render_job:
                self.root.after_cancel(self.bg_render_job)
                self.bg_render_job = None

            if hasattr(self, "btn_vars") and "logo_path" in self.btn_vars:
                full_logo_path = resolve_path(self.btn_vars["logo_path"].get())
                if full_logo_path and os.path.exists(full_logo_path) and not os.path.isdir(full_logo_path):
                    
                    try:
                        raw_w, raw_h = self.btn_vars["logo_width"].get(), self.btn_vars["logo_height"].get()
                        cfg_w = int(float(raw_w)) if raw_w and raw_w.strip() else None
                        cfg_h = int(float(raw_h)) if raw_h and raw_h.strip() else None
                    except (ValueError, KeyError):
                        cfg_w, cfg_h = None, None

                    try:
                        keep_aspect = bool(self.btn_vars["logo_keep_aspect_ratio"].get())
                        auto_resize = bool(self.btn_vars["auto_resize"].get())
                    except KeyError:
                        keep_aspect, auto_resize = False, True

                    if not auto_resize:
                        base_w, base_h = (cfg_w if cfg_w is not None else 200), (cfg_h if cfg_h is not None else 100)
                    else:
                        try:
                            with Image.open(full_logo_path) as img_ref:
                                orig_w, orig_h = img_ref.size
                            if keep_aspect:
                                target_h_calc = cfg_h if cfg_h is not None else orig_h
                                base_w = int(target_h_calc * (orig_w / orig_h))
                                base_h = target_h_calc
                            else:
                                base_w, base_h = (cfg_w if cfg_w is not None else orig_w), (cfg_h if cfg_h is not None else orig_h)
                        except Exception:
                            base_w, base_h = (cfg_w if cfg_w is not None else 200), (cfg_h if cfg_h is not None else 100)

                    #target_w = max(1, int(base_w * getattr(self, "scale_uniform", 1.0) if keep_aspect else base_w * getattr(self, "scale_x", 1.0)))
                    #target_h = max(1, int(base_h * getattr(self, "scale_uniform", 1.0) if keep_aspect else base_h * getattr(self, "scale_y", 1.0)))

                    preview_cozy_factor = 0.75
                    target_w = max(1, int(base_w * preview_cozy_factor))
                    target_h = max(1, int(base_h * preview_cozy_factor))

                    # UPGRADE: Delegated onto our unified dynamic signature generator.
                    # Automatically shields the cache system from any future parameters omissions.
                    cache_signature = self.generate_dynamic_cache_signature(full_logo_path, target_w, target_h)

                    # Direct self lookup initialization checkpoint to prevent scope shadowing tracking drops
                    previous_signature = self.preview_cache_signature if hasattr(self, "preview_cache_signature") else ""
                    #has_valid_pool = len(getattr(self, "preview_pregenerated_pool", [])) >= 60
                    has_valid_pool = len(getattr(self, "preview_pregenerated_pool", [])) > 0

                    if cache_signature != previous_signature or not has_valid_pool:
                        self.preview_cache_signature = cache_signature
                        self.preview_pregenerated_pool = []
                        self.preview_keep_alive_cache = {}
                        self.pregenerate_preview_effects(target_w, target_h)
                    else:
                        self.update_statusbar_metrics(custom_msg="🎬 Preview ready.")

            self.debounce_rendering_job = None

        self.debounce_rendering_job = self.root.after(400, execute_silent_cached_render)
        self.update_statusbar_metrics(custom_msg="⏳ Rendering...")

    def start_effects_preview(self):
        """Activates the loop playback ticker instantly, forcing immediate calculations if the silent cache isn't built yet."""
        if hasattr(self, "btn_vars") and "logo_path" in self.btn_vars:
            
            # If the user clicked Play before the 400ms debounce timer expired, bypass it and force execution
            if hasattr(self, "debounce_rendering_job") and self.debounce_rendering_job:
                self.root.after_cancel(self.debounce_rendering_job)
                self.debounce_rendering_job = None
                
                # Settle the cache signature immediately by running a direct, non-delayed calculation pass
                saved_loading_state = self._internal_loading
                self._internal_loading = True
                
                # Temporarily reuse our trigger logic body without the after delay mapping wrapper
                # (This ensures target_w, target_h and the full signature are correctly instantiated)
                self.is_animating = True
                self._internal_loading = saved_loading_state
                
            # Direct execution switch triggers
            self.is_animating = True
            if hasattr(self, "btn_play_effects") and self.btn_play_effects.winfo_exists():
                self.btn_play_effects.config(text="Stop Effects")

            # ==========================================
            # MODE 1 ONLY: DRAW RAW PIXELS FOR STATIC SHIFT
            # ==========================================
            try:
                vibe_mode = int(float(self.btn_vars["hover_vibe"].get()))
                vibe_intensity = int(float(self.btn_vars["vibe_intensity"].get()))
            except (ValueError, KeyError):
                vibe_mode, vibe_intensity = 0, 0

            # Mode 1 pulls brute pixels instantly at Play click to be clearly visible as a shift
            if vibe_mode == 1 and vibe_intensity > 0:
                self.vibe_static_dx = random.randint(-vibe_intensity, vibe_intensity)
                self.vibe_static_dy = random.randint(-vibe_intensity, vibe_intensity)
            else:
                self.vibe_static_dx = 0
                self.vibe_static_dy = 0

            # Fallback pass: if the pool was completely bypassed or failed, re-run the signature generation hook
            if not getattr(self, "preview_pregenerated_pool", []):
                # Trigger a forced calculation without delays to generate the frames on the spot
                self.is_animating = True

            self.anim_idx = 0
            self.update_live_effects_loop()

    def stop_effects_preview(self):
        """Halts the visual screen animation loop clock ticker allowing smooth decay braking transitions for physics nodes."""
        try:
            rot_mode = int(float(self.btn_vars["hover_rotation"].get()))
            rot_freq = float(self.btn_vars["hover_rotation_frequency"].get() if "hover_rotation_frequency" in self.btn_vars else self.btn_vars["rotation_frequency"].get())
        except (ValueError, KeyError, AttributeError):
            rot_mode, rot_freq = 0, 1.0

        is_spin_active = (rot_mode == 2 and rot_freq == 0.0)

        if is_spin_active:
            # --- PHYSICS DECAY ENGAGEMENT GATE ---
            self.is_animating = False
            if hasattr(self, "btn_play_effects") and self.btn_play_effects.winfo_exists():
                self.btn_play_effects.config(text="Play Effects")
            return

        # ==========================================
        # STANDARD HARMONIC TRUNCATION LOGIC LOOP (MODE OSCILLATION / PULSE)
        # ==========================================
        self.is_animating = False
        if hasattr(self, "anim_job") and self.anim_job:
            self.root.after_cancel(self.anim_job)
            self.anim_job = None

        if hasattr(self, "btn_play_effects") and self.btn_play_effects.winfo_exists():
            self.btn_play_effects.config(text="Play Effects")

        if hasattr(self, "logo_preview_lbl") and self.logo_preview_lbl.winfo_exists():
            self.logo_preview_lbl.place(relx=0.5, rely=0.5, anchor="center", x=0, y=0)
        
        self.refresh_all_previews()
        #if len(getattr(self, "preview_pregenerated_pool", [])) >= 60:
        if len(getattr(self, "preview_pregenerated_pool", [])) > 0:
            self.update_statusbar_metrics(custom_msg="💤 Idle")

    def stop_all_prerenders(self):
        """DRY CENTRALIZED INTERRUPT: Instantly terminates the background worker thread, clears screen clocks, and flushes RAM caches."""
        # 1. Force state variable to inactive
        self.is_animating = False
        
        # 2. Hard kill the background calculation worker thread if it's currently computing frames
        if hasattr(self, "bg_render_job") and self.bg_render_job:
            self.root.after_cancel(self.bg_render_job)
            self.bg_render_job = None

        # 3. Hard kill the main screen interface animation loop clock ticker
        if hasattr(self, "anim_job") and self.anim_job:
            self.root.after_cancel(self.anim_job)
            self.anim_job = None

        # 4. Flush the hardware keep-alive locks and pre-generated frames arrays entirely out of RAM
        self.preview_pregenerated_pool = []
        self.preview_keep_alive_cache = {}
        self.preview_cache_signature = ""

        # 5. Restore original text on the interface controller node if it exists
        if hasattr(self, "btn_play_effects") and self.btn_play_effects.winfo_exists():
            self.btn_play_effects.config(text="Play Effects")

        # --- VISUAL FEEDBACK FIX: RESTORE STATUS BAR IDLE OVERLAYS ---
        # Since the cache loop memory blocks have been fully cleared, we restore the 
        # restful idle text on the third status bar telemetry indicator slot.
        self.update_statusbar_metrics(custom_msg="💤 Idle")

    def _calculate_master_timeline_envelope(self):
        """
        ===========================================================================
        MASTER CLOCK TIMELINE GENERATOR
        ===========================================================================
        Scans all operational animation engines to compute the perfect whole 
        integer frame duration envelope required at 60 FPS. Automatically doubles 
        the timeline memory buffer if any active atom triggers the Overflow mode.
        """
        active_speeds = []
        has_overflow_active = False

        # 1. SCAN AND EXTRACT SPEED CAPACITIES FROM ACTIVE DYNAMIC MODES
        try:
            # A. Core Kinetic Moteurs
            if int(float(self.btn_vars["hover_pulse"].get() or 0)) >= 2:
                active_speeds.append(float(self.btn_vars["pulse_speed"].get() or 1.0))
                
            if int(float(self.btn_vars["hover_rotation"].get() or 0)) == 2 and float(self.btn_vars["rotation_frequency"].get() or 1.0) > 0.0:
                active_speeds.append(float(self.btn_vars["rotation_speed"].get() or 1.0))
                
            if int(float(self.btn_vars["hover_glow"].get() or 0)) == 2:
                active_speeds.append(float(self.btn_vars["glow_speed"].get() or 1.0))

            # B. The 4 Colorization Atoms Moteurs
            color_atoms_prefixes = ["brightness", "saturation", "hue", "inverse"]
            for prefix in color_atoms_prefixes:
                mode = int(float(self.btn_vars[f"hover_{prefix}"].get() or 0))
                if mode >= 2:
                    active_speeds.append(float(self.btn_vars[f"{prefix}_speed"].get() or 1.0))
                if mode == 4:
                    # Capture the Overflow intent to double the timeline later
                    has_overflow_active = True

        except (ValueError, KeyError, AttributeError):
            pass

        # 2. DETERMINE THE SLOWEST VELOCITY MULTIPLIER (THE MASTER PULSAR)
        slowest_speed = min(active_speeds) if active_speeds else 1.0

        # 3. COMPUTE THE 60 FPS BASELINE ENVELOPE
        if slowest_speed > 0.0:
            raw_frames = 60.0 / slowest_speed
            total_needed_frames = int(math.ceil(raw_frames))
            total_needed_frames = max(60, total_needed_frames)
        else:
            total_needed_frames = 60

        # 4. THE OVERFLOW ASYMMETRIC SHIELD
        # If an aquarium flood is triggered, we double the entire timeline runway 
        # to guarantee the aller-retour progressive phases complete without being cut.
        if has_overflow_active:
            total_needed_frames *= 2

        return total_needed_frames

    def pregenerate_preview_effects(self, width, height):
        """Gathers active GUI sliders states and initializes the master clock"""
        try:
            # 1. EXTRACT ACTIVATION MODES FROM ALL ENGINES
            p_mode = int(float(self.btn_vars["hover_pulse"].get()))
            rot_mode = int(float(self.btn_vars["hover_rotation"].get()))
            g_mode = int(float(self.btn_vars["hover_glow"].get()))
            s_mode = int(float(self.btn_vars["hover_static"].get()))
            sl_mode = int(float(self.btn_vars["hover_slice"].get()))
            ch_mode = int(float(self.btn_vars["hover_chromatic"].get()))
            vibe_mode = int(float(self.btn_vars["hover_vibe"].get()))
            l_mode = int(float(self.btn_vars["hover_line"].get()))
            
            # Extract the 4 unbundled chromatic atom modes
            b_mode = int(float(self.btn_vars["hover_brightness"].get()))
            sat_mode = int(float(self.btn_vars["hover_saturation"].get()))
            h_mode = int(float(self.btn_vars["hover_hue"].get()))
            inv_mode = int(float(self.btn_vars["hover_inverse"].get()))

            # 2. EXTRACT GEOMETRIC & KINETIC PARAMETERS
            p_factor = float(self.btn_vars["pulse_factor"].get())
            p_speed = float(self.btn_vars["pulse_speed"].get())
            p_freq = float(self.btn_vars["pulse_frequency"].get())
            
            rot_angle = float(self.btn_vars["rotation_angle"].get())
            rot_speed = float(self.btn_vars["rotation_speed"].get())
            rot_freq = float(self.btn_vars["rotation_frequency"].get())
            
            g_size = int(float(self.btn_vars["glow_size"].get()))
            g_opacity = int(float(self.btn_vars["glow_opacity"].get()))
            g_speed = float(self.btn_vars["glow_speed"].get())
            g_freq = float(self.btn_vars["glow_frequency"].get())
            
            s_density = float(self.btn_vars["static_density"].get())
            s_opacity = int(float(self.btn_vars["static_opacity"].get()))
            s_speed = float(self.btn_vars["static_speed"].get())
            
            sl_intensity = int(float(self.btn_vars["slice_intensity"].get()))
            sl_count = int(float(self.btn_vars["slice_count"].get()))
            sl_speed = float(self.btn_vars["slice_speed"].get())
            sl_angle = float(self.btn_vars["slice_angle"].get())

            # Extract Chromatic Aberration parameters
            ch_intensity = int(float(self.btn_vars["chromatic_intensity"].get()))
            ch_palette = int(float(self.btn_vars["chromatic_palette"].get()))
            ch_angle = float(self.btn_vars["chromatic_angle"].get())
            ch_speed = float(self.btn_vars["chromatic_speed"].get())

            vibe_intensity = int(float(self.btn_vars["vibe_intensity"].get()))
            vibe_speed = float(self.btn_vars["vibe_speed"].get())
            
            l_pure = int(float(self.btn_vars["line_pure_shape"].get()))
            l_onstart = int(float(self.btn_vars["line_onstart"].get()))
            l_size = int(float(self.btn_vars["line_size"].get()))
            l_color = parse_rgb(self.btn_vars["line_color_rgb"].get(), (255, 255, 255))
            l_color_raw = self.btn_vars["line_color_rgb"].get()
            l_distance = int(float(self.btn_vars["line_distance"].get()))

            # 3. EXTRACT THE 4 COLORIZATION ATOMS ATTRIBUTES
            b_factor = float(self.btn_vars["brightness_factor"].get())
            b_threshold = int(float(self.btn_vars["brightness_threshold"].get()))
            b_opacity = float(self.btn_vars["brightness_opacity"].get())
            b_angle = float(self.btn_vars["brightness_angle"].get())
            b_speed = float(self.btn_vars["brightness_speed"].get())
            b_frequency = float(self.btn_vars["brightness_frequency"].get())

            sat_factor = float(self.btn_vars["saturation_factor"].get())
            sat_threshold = int(float(self.btn_vars["saturation_threshold"].get()))
            sat_opacity = float(self.btn_vars["saturation_opacity"].get())
            sat_angle = float(self.btn_vars["saturation_angle"].get())
            sat_speed = float(self.btn_vars["saturation_speed"].get())
            sat_frequency = float(self.btn_vars["saturation_frequency"].get())

            h_angle_shift = float(self.btn_vars["hue_angle_shift"].get())
            h_threshold = int(float(self.btn_vars["hue_threshold"].get()))
            h_opacity = float(self.btn_vars["hue_opacity"].get())
            h_angle = float(self.btn_vars["hue_angle"].get())
            h_speed = float(self.btn_vars["hue_speed"].get())
            h_frequency = float(self.btn_vars["hue_frequency"].get())

            inv_factor = float(self.btn_vars["inverse_factor"].get())
            inv_threshold = int(float(self.btn_vars["inverse_threshold"].get()))
            inv_opacity = float(self.btn_vars["inverse_opacity"].get())
            inv_angle = float(self.btn_vars["inverse_angle"].get())
            inv_speed = float(self.btn_vars["inverse_speed"].get())
            inv_frequency = float(self.btn_vars["inverse_frequency"].get())
            
        except (ValueError, KeyError, AttributeError):
            return

        # Verify logo file existence before initiating background rendering
        full_logo_path = resolve_path(self.btn_vars["logo_path"].get())
        if not full_logo_path or not os.path.exists(full_logo_path) or os.path.isdir(full_logo_path):
            self.stop_all_prerenders()
            return

        # Barrier guard verification including Chromatic Aberration activity
        total_activity = (p_mode + rot_mode + g_mode + s_mode + sl_mode + ch_mode + l_mode + vibe_mode + 
                          b_mode + sat_mode + h_mode + inv_mode)
        if total_activity == 0:
            self.stop_all_prerenders()
            return

        # Compute master timeline frame envelope
        total_needed_frames = self._calculate_master_timeline_envelope()

        # Package parsed variables into options payload dictionary
        opts = {
            "pulse": {"mode": p_mode, "factor": p_factor, "speed": p_speed, "frequency": p_freq},
            "rotation": {"mode": rot_mode, "angle": rot_angle, "speed": rot_speed, "frequency": rot_freq},
            "glow": {
                "mode": g_mode, 
                "color": self.btn_vars["glow_color_rgb"].get(), 
                "color_2": self.btn_vars["glow_color_2_rgb"].get(), 
                "size": g_size, 
                "opacity": g_opacity, 
                "speed": g_speed, 
                "frequency": g_freq
            },
            "static": {"mode": s_mode, "color": self.btn_vars["static_color_rgb"].get(), "density": s_density, "opacity": s_opacity, "speed": s_speed},
            "slice": {"mode": sl_mode, "intensity": sl_intensity, "count": sl_count, "speed": sl_speed, "angle": sl_angle},
            "chromatic": {"mode": ch_mode, "intensity": ch_intensity, "palette": ch_palette, "angle": ch_angle, "speed": ch_speed},
            "line": {"mode": l_mode, "pure_shape": l_pure, "onstart": l_onstart, "color": l_color, "color_rgb": l_color_raw, "size": l_size, "distance": l_distance},
            "vibe": {"mode": vibe_mode, "intensity": vibe_intensity, "speed": vibe_speed},
            "brightness": {"mode": b_mode, "factor": b_factor, "threshold": b_threshold, "opacity": b_opacity, "angle": b_angle, "speed": b_speed, "frequency": b_frequency},
            "saturation": {"mode": sat_mode, "factor": sat_factor, "threshold": sat_threshold, "opacity": sat_opacity, "angle": sat_angle, "speed": sat_speed, "frequency": sat_frequency},
            "hue": {"mode": h_mode, "angle_shift": h_angle_shift, "threshold": h_threshold, "opacity": h_opacity, "angle": h_angle, "speed": h_speed, "frequency": h_frequency},
            "inverse": {"mode": inv_mode, "factor": inv_factor, "threshold": inv_threshold, "opacity": inv_opacity, "angle": inv_angle, "speed": inv_speed, "frequency": inv_frequency},
            "spin_local_state": {"current_angle": 0.0, "current_speed": 0.0}
        }

        if hasattr(self, "bg_render_job") and self.bg_render_job:
            self.root.after_cancel(self.bg_render_job)
            self.bg_render_job = None

        self._bg_render_scratchpad = []
        self._render_preview_frame_step(0, total_needed_frames, width, height, opts)

    def _render_preview_frame_step(self, i, total_frames, width, height, opts):
        """Highly optimized sliced worker method computing exactly ONE frame before yielding to Tkinter thread."""
        # [GUARD]: Abort background frame calculation if a file loading operation is underway
        if getattr(self, "_internal_loading", False):
            return

        # Verify source logo asset existence on disk
        full_logo_path = resolve_path(self.btn_vars["logo_path"].get())
        if not full_logo_path or not os.path.exists(full_logo_path):
            return

        try:
            # 1. EXTRACT PACKED EFFECT OPTIONS DICTIONARIES FROM PAYLOAD
            p = opts["pulse"]
            rot = opts["rotation"]
            g = opts["glow"]
            s = opts["static"]
            sl = opts["slice"]
            ch = opts["chromatic"]
            l = opts["line"]
            vibe_opts = opts["vibe"]
            b_opts = opts["brightness"]
            sat_opts = opts["saturation"]
            inv_opts = opts["inverse"]
            h_opts = opts["hue"]

            # 2. COMPUTE SYMMETRICAL PULSE SCALE MULTIPLIER FOR CURRENT FRAME
            current_scale = calculate_pulse_scale(p, frame_idx=i, total_frames=total_frames)

            # 3. INTERACTIVE PHYSICS GATE - ROTATION STATE RESOLUTION
            rot_mode = int(float(rot.get("mode", 0)))
            rot_freq = float(rot.get("frequency", 1.0))
            rot_angle = float(rot.get("angle", 0.0))
            rot_speed = float(rot.get("speed", 1.0))

            if rot_mode == 2 and rot_freq == 0.0:
                # Physics-driven SPIN inertia simulation loop
                local_state = opts["spin_local_state"]
                abs_angle = max(1.0, abs(rot_angle))
                direction = 1.0 if rot_angle >= 0.0 else -1.0
                max_angular_velocity = rot_speed * 6.0
                acceleration_factor = max_angular_velocity / (abs_angle * 0.15)
                
                if i == 0:
                    # Initialize resting inertia state at frame 0
                    local_state["current_speed"] = 0.0
                    local_state["current_angle"] = 0.0
                else:
                    # Increment angular speed up to ceiling velocity
                    current_v = local_state["current_speed"] + acceleration_factor
                    if current_v > max_angular_velocity:
                        current_v = max_angular_velocity
                    local_state["current_speed"] = current_v
                    local_state["current_angle"] = (local_state["current_angle"] + (current_v * direction)) % 360.0

                current_angle = calculate_rotation_angle(rot, frame_idx=i, total_frames=total_frames, current_spin_state=local_state)
            else:
                # Standard harmonic oscillation wave calculation
                current_angle = calculate_rotation_angle(rot, frame_idx=i, total_frames=total_frames)

            # 4. LOAD AND RENDER MATRIX-ROUTED PIL FRAME
            raw_logo_img = Image.open(full_logo_path).convert("RGBA")
            base_logo_angle = float(self.btn_vars["logo_angle"].get() or 0.0)
            targets_map = self._get_matrix_targets_map()

            frame_pil = render_matrix_routed_frame(
                raw_logo_rgba=raw_logo_img, target_w=width, target_h=height,
                base_logo_angle=base_logo_angle, pulse_opts=p, rot_opts=rot, vibe_opts=vibe_opts,
                brightness_opts=b_opts, glow_opts=g, static_opts=s, slice_opts=sl,
                line_opts=l, targets_map=targets_map, frame_idx=i, total_frames=total_frames,
                saturation_opts=sat_opts, inversion_opts=inv_opts, hue_opts=h_opts,
                chromatic_opts=ch, override_rot_angle=current_angle
            )

            if frame_pil:
                # Convert rendered PIL frame into Tkinter PhotoImage and lock in RAM cache
                tk_frame = ImageTk.PhotoImage(frame_pil)
                
                if not hasattr(self, "preview_keep_alive_cache"):
                    self.preview_keep_alive_cache = {}
                self.preview_keep_alive_cache[i] = tk_frame
                self.preview_pregenerated_pool.append(tk_frame)

            # 6. ASYNC CASCADE LOOP CONTROL - Yield execution thread to keep UI responsive
            if i + 1 < total_frames:
                self.bg_render_job = self.root.after(15, lambda: self._render_preview_frame_step(i + 1, total_frames, width, height, opts))
            else:
                self.bg_render_job = None
                self.update_statusbar_metrics(custom_msg="🎬 Preview ready.")

        except Exception as e:
            # Emit full stack trace to console upon critical pipeline exception
            import traceback
            print("❌ [Prerender Worker] CRITICAL EXCEPTION ENCOUNTERED inside rendering pipeline:")
            traceback.print_exc()

    def update_live_effects_loop(self):
        """
        Master loop ticker: Dispatches real-time rendering layers fluidly at 60 FPS.
        Acts as an ultra-light distribution gate between static caches and physics layers.
        """
        try:
            rot_mode = int(float(self.btn_vars["hover_rotation"].get() or 0))
            rot_freq = float(self.btn_vars["rotation_frequency"].get() or 1.0)
        except (ValueError, KeyError, AttributeError):
            rot_mode, rot_freq = 0, 1.0

        is_spin_active = (rot_mode == 2 and rot_freq == 0.0)
        
        # --- 1. CONTINUOUS EXECUTION AUTHORIZATION GATES ---
        if not self.is_animating and not is_spin_active:
            return
            
        if not self.is_animating and is_spin_active and self.spin_physics_state["current_speed"] <= 0.0:
            # SPIN physics fully cooled down to a resting halt -> Restore clean rest image and terminate loop
            self.refresh_all_previews()
            return

        # --- 2. LAYER 1: ROTATION AND IMAGERY CORE ENGINE ---
        pool = getattr(self, "preview_pregenerated_pool", [])
        
        if is_spin_active:
            # Delegate dynamic real-time vinyl tracking straight to its isolated physics module
            self._process_live_spin_layer()
        elif pool:
            # Traditional Flipbook Roll: Slipped directly from optimized RAM pre-render caches
            current_tk = pool[self.anim_idx % len(pool)]
            if hasattr(self, "logo_preview_lbl") and self.logo_preview_lbl.winfo_exists():
                self.logo_preview_lbl.config(image=current_tk)
            self.live_photo_ref = current_tk 
            self.anim_idx += 1

        # --- 3. LAYER 2: SPATIAL CAMERA POSITIONING ENGINE (VIBE) ---
        # Delegate chaotic coordinate translations straight to its isolated layout module
        self._process_live_vibe_layer()
        
        # --- 4. CLOCK TICKER SYNCHRONIZATION ---
        # Fixed lock near 16ms to secure a fluid 60 FPS visual experience (WYSIWYG compliant)
        self.anim_job = self.root.after(16, self.update_live_effects_loop)

    def on_live_parameter_changed(self, *args):
        """Syncs active button edits to RAM and triggers silent pre-rendering."""
        if getattr(self, "_internal_loading", False):
            return
        if self.current_selected_section:
            self.save_current_section_fields(self.current_selected_section)
        self.trigger_silent_prerender()

    def reengage_live_parameter_traces(self):
        """Centralized matrix that safely re-arms animation hooks."""
        # FULLY ALIGNED AGAINST MULTI-ATOM COLORIZATION NOMENCLATURE---
        target_live_keys = [
            "logo_path", "logo_angle",
            "hover_pulse", "pulse_factor", "pulse_speed", "pulse_frequency",
            "hover_rotation", "rotation_angle", "rotation_speed", "rotation_frequency",
            "hover_slice", "slice_intensity", "slice_count", "slice_speed", "slice_angle",
            "hover_chromatic", "chromatic_intensity", "chromatic_palette", "chromatic_angle", "chromatic_speed",
            "hover_vibe", "vibe_intensity", "vibe_speed",
            "hover_line", "line_pure_shape", "line_onstart", "line_size", "line_distance", "line_color_rgb",
            "target_pulse", "target_rotation", "target_vibe", "target_glow", "target_brightness",
            "target_saturation", "target_hue", "target_inverse", "target_static", "target_slice", "target_chromatic",
            "hover_glow", "glow_size", "glow_opacity", "glow_speed", "glow_frequency", "glow_color_rgb", "glow_color_2_rgb",
            "hover_static", "static_color_rgb", "static_density", "static_opacity", "static_speed",
            "hover_brightness", "brightness_factor", "brightness_threshold", "brightness_opacity", "brightness_angle", "brightness_speed", "brightness_frequency",
            "hover_saturation", "saturation_factor", "saturation_threshold", "saturation_opacity", "saturation_angle", "saturation_speed", "saturation_frequency",
            "hover_hue", "hue_angle_shift", "hue_threshold", "hue_opacity", "hue_angle", "hue_speed", "hue_frequency",
            "hover_inverse", "inverse_factor", "inverse_threshold", "inverse_opacity", "inverse_angle", "inverse_speed", "inverse_frequency"
        ]

        if hasattr(self, "btn_vars"):
            for key in target_live_keys:
                if key in self.btn_vars:
                    try:
                        # Clean up any duplicate legacy traces to avoid memory stack overheads
                        for info in self.btn_vars[key].trace_info():
                            if "on_live_parameter_changed" in str(info):
                                self.btn_vars[key].trace_remove(*info[:2])
                    except Exception:
                        pass
                    # Bind the live parameters callback to the write variable trace trigger hook
                    self.btn_vars[key].trace_add("write", self.on_live_parameter_changed)

    def export_logo_animated_gif(self):
        """Renders the full timeline cycle of the active logo with all effects into an animated GIF."""
        if not HAS_PIL:
            messagebox.showerror("Missing Dependency", "Pillow (PIL) is required to export animated GIFs.")
            return

        full_logo_path = resolve_path(self.btn_vars["logo_path"].get())
        if not full_logo_path or not os.path.exists(full_logo_path) or os.path.isdir(full_logo_path):
            messagebox.showwarning("No Logo", "Please select a valid Logo Image before exporting a GIF.")
            return

        # 1. Ask background handling FIRST with Yes / No / Cancel
        keep_transparent = messagebox.askyesnocancel(
            "GIF Background Mode",
            "Do you want a TRANSPARENT background?\n\n"
            "• YES: Transparent background (1-bit GIF alpha; sharp edges, cuts soft Glow).\n"
            "• NO: Solid preview background color (preserves smooth Gaussian Glow).\n"
            "• CANCEL: Abort export."
        )
        if keep_transparent is None:
            return

        # 2. Ask destination file path AFTER confirming background choice
        default_name = f"{self.current_selected_section or 'logo_effect'}.gif".lower()
        out_path = filedialog.asksaveasfilename(
            initialdir=BASE_DIR,
            initialfile=default_name,
            defaultextension=".gif",
            filetypes=[("Animated GIF", "*.gif")]
        )
        if not out_path:
            return

        # Pause live animation during export
        was_animating = self.is_animating
        if was_animating:
            self.stop_effects_preview()

        try:
            # Resolve target scaled dimensions
            cfg_w = int(float(self.btn_vars["logo_width"].get() or 200))
            cfg_h = int(float(self.btn_vars["logo_height"].get() or 100))
            keep_ratio = bool(self.btn_vars["logo_keep_aspect_ratio"].get())

            if keep_ratio:
                with Image.open(full_logo_path) as img_ref:
                    orig_w, orig_h = img_ref.size
                target_w = int(cfg_h * (orig_w / orig_h))
                target_h = cfg_h
            else:
                target_w, target_h = cfg_w, cfg_h

            # Extract all active effect dictionaries
            def get_i(k, d=0): return int(float(self.btn_vars[k].get() or d))
            def get_f(k, d=0.0): return float(self.btn_vars[k].get() or d)

            p_opts = {"mode": get_i("hover_pulse"), "factor": get_f("pulse_factor", 1.0), "speed": get_f("pulse_speed", 1.0), "frequency": get_f("pulse_frequency", 1.0)}
            rot_opts = {"mode": get_i("hover_rotation"), "angle": get_f("rotation_angle"), "speed": get_f("rotation_speed", 1.0), "frequency": get_f("rotation_frequency", 1.0)}
            g_opts = {"mode": get_i("hover_glow"), "color": self.btn_vars["glow_color_rgb"].get(), "color_2": self.btn_vars["glow_color_2_rgb"].get(), "size": get_i("glow_size", 15), "opacity": get_i("glow_opacity", 200), "speed": get_f("glow_speed", 1.0), "frequency": get_f("glow_frequency", 0.0)}
            s_opts = {"mode": get_i("hover_static"), "color": self.btn_vars["static_color_rgb"].get(), "density": get_f("static_density", 0.5), "opacity": get_i("static_opacity", 180), "speed": get_f("static_speed", 50.0)}
            sl_opts = {"mode": get_i("hover_slice"), "intensity": get_i("slice_intensity", 12), "count": get_i("slice_count", 8), "speed": get_f("slice_speed", 80.0), "angle": get_f("slice_angle")}
            ch_opts = {"mode": get_i("hover_chromatic"), "intensity": get_i("chromatic_intensity", 6), "palette": get_i("chromatic_palette", 0), "angle": get_f("chromatic_angle"), "speed": get_f("chromatic_speed", 80.0)}
            l_opts = {"mode": get_i("hover_line"), "pure_shape": get_i("line_pure_shape"), "onstart": get_i("line_onstart"), "color": parse_rgb(self.btn_vars["line_color_rgb"].get(), (255, 255, 255)), "color_rgb": self.btn_vars["line_color_rgb"].get(), "size": get_i("line_size", 3), "distance": get_i("line_distance", 0)}
            v_opts = {"mode": get_i("hover_vibe"), "intensity": get_i("vibe_intensity"), "speed": get_f("vibe_speed", 30.0)}
            b_opts = {"mode": get_i("hover_brightness"), "factor": get_f("brightness_factor"), "threshold": get_i("brightness_threshold"), "opacity": get_f("brightness_opacity", 1.0), "angle": get_f("brightness_angle"), "speed": get_f("brightness_speed", 1.0), "frequency": get_f("brightness_frequency", 1.0)}
            sat_opts = {"mode": get_i("hover_saturation"), "factor": get_f("saturation_factor"), "threshold": get_i("saturation_threshold"), "opacity": get_f("saturation_opacity", 1.0), "angle": get_f("saturation_angle"), "speed": get_f("saturation_speed", 1.0), "frequency": get_f("saturation_frequency", 1.0)}
            inv_opts = {"mode": get_i("hover_inverse"), "factor": get_f("inverse_factor"), "threshold": get_i("inverse_threshold"), "opacity": get_f("inverse_opacity", 1.0), "angle": get_f("inverse_angle"), "speed": get_f("inverse_speed", 1.0), "frequency": get_f("inverse_frequency", 1.0)}
            h_opts = {"mode": get_i("hover_hue"), "angle_shift": get_f("hue_angle_shift"), "threshold": get_i("hue_threshold"), "opacity": get_f("hue_opacity", 1.0), "angle": get_f("hue_angle"), "speed": get_f("hue_speed", 1.0), "frequency": get_f("hue_frequency", 1.0)}

            raw_logo_img = Image.open(full_logo_path).convert("RGBA")
            base_logo_angle = get_f("logo_angle", 0.0)
            targets_map = self._get_matrix_targets_map()

            total_frames = self._calculate_master_timeline_envelope()
            frame_duration_ms = 20

            raw_rgba_frames = []
            for i in range(total_frames):
                self.update_statusbar_metrics(custom_msg=f"🎞️ Rendering GIF frame {i + 1}/{total_frames}...")
                self.root.update_idletasks()

                frame_pil = render_matrix_routed_frame(
                    raw_logo_rgba=raw_logo_img, target_w=target_w, target_h=target_h,
                    base_logo_angle=base_logo_angle, pulse_opts=p_opts, rot_opts=rot_opts, vibe_opts=v_opts,
                    brightness_opts=b_opts, glow_opts=g_opts, static_opts=s_opts, slice_opts=sl_opts,
                    line_opts=l_opts, targets_map=targets_map, frame_idx=i, total_frames=total_frames,
                    saturation_opts=sat_opts, inversion_opts=inv_opts, hue_opts=h_opts, chromatic_opts=ch_opts
                )
                if frame_pil:
                    raw_rgba_frames.append(frame_pil)

            if not raw_rgba_frames:
                return

            # Center every frame onto a uniform master canvas so Pulse & Rotation pivot strictly around center
            max_fw = max(fr.width for fr in raw_rgba_frames)
            max_fh = max(fr.height for fr in raw_rgba_frames)
            centered_frames = []
            for fr in raw_rgba_frames:
                if fr.width == max_fw and fr.height == max_fh:
                    centered_frames.append(fr)
                else:
                    master_c = Image.new("RGBA", (max_fw, max_fh), (0, 0, 0, 0))
                    master_c.paste(fr, ((max_fw - fr.width) // 2, (max_fh - fr.height) // 2), fr)
                    centered_frames.append(master_c)
            raw_rgba_frames = centered_frames

            # Tight-crop all frames using the union bounding box across the whole animation
            union_bbox = None
            for fr in raw_rgba_frames:
                b = fr.split()[3].getbbox()
                if b:
                    if union_bbox is None:
                        union_bbox = b
                    else:
                        union_bbox = (
                            min(union_bbox[0], b[0]), min(union_bbox[1], b[1]),
                            max(union_bbox[2], b[2]), max(union_bbox[3], b[3])
                        )

            gif_frames = []
            bg_rgb = (224, 224, 224) if getattr(self, "logo_bg_mode", "dark") == "light" else (43, 43, 43)

            for fr in raw_rgba_frames:
                cropped = fr.crop(union_bbox) if union_bbox else fr
                if keep_transparent:
                    # Anchor 4 corner pixels with background color so web browsers/GitHub never top-left trim frames
                    cw, ch = cropped.size
                    if cw > 2 and ch > 2:
                        for cx_p, cy_p in ((0, 0), (cw - 1, 0), (0, ch - 1), (cw - 1, ch - 1)):
                            cropped.putpixel((cx_p, cy_p), bg_rgb + (255,))
                    alpha = cropped.split()[3]
                    rgb_quant = cropped.convert("RGB").quantize(colors=255, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.FLOYDSTEINBERG)
                    mask_trans = alpha.point(lambda p: 255 if p < 48 else 0)
                    rgb_quant.paste(255, mask=mask_trans)
                    gif_frames.append(rgb_quant)
                else:
                    # Composite onto solid preview background and quantize per-frame with dithering
                    bg_layer = Image.new("RGBA", cropped.size, bg_rgb + (255,))
                    comp_rgb = Image.alpha_composite(bg_layer, cropped).convert("RGB")
                    comp_quant = comp_rgb.quantize(colors=256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.FLOYDSTEINBERG)
                    gif_frames.append(comp_quant)

            save_kwargs = {
                "save_all": True,
                "append_images": gif_frames[1:],
                "duration": frame_duration_ms,
                "loop": 0,
                "optimize": False
            }
            if keep_transparent:
                save_kwargs["transparency"] = 255
                save_kwargs["disposal"] = 2

            gif_frames[0].save(out_path, **save_kwargs)
            self.update_statusbar_metrics(custom_msg="💾 GIF exported.")
            messagebox.showinfo("Export Complete", f"Animated GIF saved successfully:\n{out_path}")

        except Exception as e:
            messagebox.showerror("Export Error", f"Failed to generate animated GIF:\n{str(e)}")
        finally:
            if was_animating:
                self.start_effects_preview()

    def update_config_section_tag(self):
        """Renames the active collection section profile key directly inside the master JSON dictionary schema."""
        if getattr(self, "_internal_loading", False):
            return

        selection = self.sections_listbox.curselection()
        if not selection or not self.current_selected_section:
            return

        old_tag = self.current_selected_section
        new_tag = self.section_tag_var.get().strip().upper()

        if not new_tag or new_tag == old_tag:
            self.section_tag_var.set(old_tag)
            return

        if new_tag == "SETTINGS":
            messagebox.showerror("Reserved Key", "[SETTINGS] is globally reserved for systemic parameters nodes properties.")
            self.section_tag_var.set(old_tag)
            return

        if new_tag in self.raw_json_data:
            messagebox.showerror("Collision Alert", f"A section tag named [{new_tag}] already exists inside this workspace file layout template.")
            self.section_tag_var.set(old_tag)
            return

        self.save_current_section_fields(old_tag)
        current_data = dict(self.raw_json_data[old_tag])
        
        del self.raw_json_data[old_tag]
        self.raw_json_data[new_tag] = current_data
        self.current_selected_section = new_tag

        idx = selection[0]
        self.sections_listbox.delete(idx)
        self.sections_listbox.insert(idx, new_tag)
        self.sections_listbox.select_set(idx)
        self.refresh_launcher_preview()

    def update_listbox_row_name(self):
        """Synchronizes the button nametag into the master JSON data rows."""
        if getattr(self, "_internal_loading", False):
            return

        selection = self.sections_listbox.curselection()
        if not selection or not self.current_selected_section:
            return
        
        new_name = self.btn_vars["name"].get().strip()
        if new_name:
            if self.current_selected_section in self.raw_json_data:
                self._set_nested_json_value(self.raw_json_data[self.current_selected_section], ["name"], new_name)
            idx = selection[0]
            self.sections_listbox.delete(idx)
            self.sections_listbox.insert(idx, self.current_selected_section)
            self.sections_listbox.select_set(idx)


# ==========================================
# Main Execution Entry Point
# ==========================================
if __name__ == "__main__":
    root = tk.Tk()
    
    # PREVENT WHITE FLASH: Configure base theme properties before mapping windows nodes hierarchies
    root.configure(bg="#2d2d2d")
    
    app = ConfiguratorApp(root)
            
    root.mainloop()