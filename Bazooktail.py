# ==========================================
# Imports and Standard Library Dependencies
# ==========================================
import argparse
import json
import math
import os
import random
import shlex
import subprocess
import sys
import time
import tkinter as tk
from tkinter import messagebox
from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageOps, ImageTk

# Application metadata synchronized with Configurator
APP_NAME = "Bazooktail"
VERSION = "v1.0.1"


# ==========================================
# Path, JSON & Color Utility Functions
# ==========================================
def get_base_path():
    """Returns the executable or script base directory path."""
    # Check if running as a compiled executable
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


BASE_DIR = get_base_path()


def resolve_path(relative_path):
    """Resolves a relative workspace path into an absolute OS path."""
    # Abort if input path string is empty
    if not relative_path:
        return None
    clean_path = relative_path.strip().replace("/", os.sep).replace("\\", os.sep)
    return os.path.join(BASE_DIR, clean_path)


def clamp(val, min_val, max_val):
    """Clamps a numeric value safely within [min_val, max_val]."""
    return max(min_val, min(val, max_val))


def parse_rgb(rgb_str, default=(255, 51, 51)):
    """Parses a comma-separated RGB string into a 3-integer tuple."""
    # Fallback to default tuple if string is empty
    if not rgb_str or not str(rgb_str).strip():
        return default
    try:
        parts = [p.strip() for p in str(rgb_str).split(",") if p.strip()]
        # Validate exact 3-channel RGB structure
        if len(parts) != 3:
            return default
        return tuple(clamp(int(p), 0, 255) for p in parts)
    except Exception:
        return default


def get_json_val(source_dict, path_list, default_value):
    """Traverses a nested dictionary safely using a list of keys."""
    current = source_dict
    # Step through each node in the target path
    for node in path_list:
        if isinstance(current, dict) and node in current:
            current = current[node]
        else:
            return default_value
    return current if (current is not None and str(current).strip() != "") else default_value

# ==========================================
# Geometric Outer Contour Line Generators
# ==========================================
def draw_outer_rectangle_pil(img_pil, color, line_size, line_distance=0, pure_shape=False):
    """Draws a proportional rectangle or forced square strictly outside logo bounds."""
    # Bypass processing if stroke size is zero or image is missing
    if line_size <= 0 or img_pil is None:
        return img_pil
    if img_pil.mode != "RGBA":
        img_pil = img_pil.convert("RGBA")

    w, h = img_pil.size
    dist = max(0, line_distance)
    base_w = max(w, h) if pure_shape else w
    base_h = max(w, h) if pure_shape else h

    total_offset = line_size + dist
    padded_w = base_w + (total_offset * 2)
    padded_h = base_h + (total_offset * 2)

    canvas_img = Image.new("RGBA", (padded_w, padded_h), (0, 0, 0, 0))
    canvas_img.paste(img_pil, ((padded_w - w) // 2, (padded_h - h) // 2), img_pil)

    draw = ImageDraw.Draw(canvas_img)
    color_rgba = color + (255,) if len(color) == 3 else color
    draw.rectangle([0, 0, padded_w - 1, padded_h - 1], outline=color_rgba, width=line_size)
    return canvas_img


def draw_outer_ellipse_pil(img_pil, color, line_size, line_distance=0, pure_shape=False):
    """Draws an anti-aliased proportional ellipse or forced circle enclosing the logo."""
    # Bypass processing if stroke size is zero or image is missing
    if line_size <= 0 or img_pil is None:
        return img_pil
    if img_pil.mode != "RGBA":
        img_pil = img_pil.convert("RGBA")

    w, h = img_pil.size
    dist = max(0, line_distance)
    if pure_shape:
        diag = int(math.ceil(math.sqrt(w**2 + h**2)))
        ell_inner_w = diag + (dist * 2)
        ell_inner_h = diag + (dist * 2)
    else:
        sqrt2 = math.sqrt(2.0)
        ell_inner_w = int(math.ceil(w * sqrt2)) + (dist * 2)
        ell_inner_h = int(math.ceil(h * sqrt2)) + (dist * 2)

    padded_w = ell_inner_w + (line_size * 2)
    padded_h = ell_inner_h + (line_size * 2)

    # Render at 2x supersampling resolution for smooth edges
    scale = 2
    hi_w, hi_h = padded_w * scale, padded_h * scale
    hi_overlay = Image.new("RGBA", (hi_w, hi_h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(hi_overlay)
    color_rgba = color + (255,) if len(color) == 3 else color
    draw.ellipse([0, 0, hi_w - 1, hi_h - 1], outline=color_rgba, width=line_size * scale)
    smooth_ellipse = hi_overlay.resize((padded_w, padded_h), Image.Resampling.LANCZOS)

    canvas_img = Image.new("RGBA", (padded_w, padded_h), (0, 0, 0, 0))
    canvas_img.paste(img_pil, ((padded_w - w) // 2, (padded_h - h) // 2), img_pil)
    return Image.alpha_composite(canvas_img, smooth_ellipse)


def draw_outer_silhouette_pil(img_pil, color, line_size, line_distance=0, pure_shape=False):
    """Draws a morphological silhouette outline hugging exterior (or interior+exterior) alpha edges."""
    # Bypass processing if stroke size is zero or image is missing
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

    # Fill interior holes unless pure_shape requests full interior+exterior contour
    if not pure_shape:
        solid_mask = base_alpha.point(lambda p: 255 if p > 128 else 0)
        flood_canvas = solid_mask.copy()
        ImageDraw.floodfill(flood_canvas, (0, 0), 128)
        filled_holes = flood_canvas.point(lambda p: 0 if p == 128 else 255)
        working_alpha = ImageChops.lighter(base_alpha, filled_holes)
    else:
        working_alpha = base_alpha

    def dilate_alpha(alpha_mask, radius_px):
        """Expands a binary alpha mask outward by radius_px pixels."""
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
    """Draws an anti-aliased proportional or regular 45° diamond enclosing the logo."""
    # Bypass processing if stroke size is zero or image is missing
    if line_size <= 0 or img_pil is None:
        return img_pil
    if img_pil.mode != "RGBA":
        img_pil = img_pil.convert("RGBA")

    w, h = img_pil.size
    dist = max(0, line_distance)
    if pure_shape:
        span = (w + h) + (dist * 2)
        inner_w, inner_h = span, span
    else:
        inner_w = (w * 2) + (dist * 2)
        inner_h = (h * 2) + (dist * 2)

    padded_w = inner_w + (line_size * 2)
    padded_h = inner_h + (line_size * 2)

    scale = 2
    hi_w, hi_h = padded_w * scale, padded_h * scale
    hi_overlay = Image.new("RGBA", (hi_w, hi_h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(hi_overlay)
    color_rgba = color + (255,) if len(color) == 3 else color

    cx, cy = hi_w // 2, hi_h // 2
    pad_px = (line_size * scale) // 2
    pts = [(cx, pad_px), (hi_w - 1 - pad_px, cy), (cx, hi_h - 1 - pad_px), (pad_px, cy)]
    draw.polygon(pts, outline=color_rgba, width=line_size * scale)
    smooth_diamond = hi_overlay.resize((padded_w, padded_h), Image.Resampling.LANCZOS)

    canvas_img = Image.new("RGBA", (padded_w, padded_h), (0, 0, 0, 0))
    canvas_img.paste(img_pil, ((padded_w - w) // 2, (padded_h - h) // 2), img_pil)
    return Image.alpha_composite(canvas_img, smooth_diamond)

def render_contour_line(img_pil, line_opts, frame_idx=0):
    """Extracts tight opaque logo bounds and renders the selected outer contour shape."""
    # Abort if source image or options are missing
    if img_pil is None or not isinstance(line_opts, dict):
        return img_pil

    l_mode = int(float(line_opts.get("mode", 0)))
    l_size = int(float(line_opts.get("size", 3)))
    if l_mode <= 0 or l_size <= 0:
        return img_pil

    l_distance = int(float(line_opts.get("distance", 0)))
    l_color = line_opts.get("color", (255, 255, 255))
    l_pure = bool(int(float(line_opts.get("pure_shape", 0))))

    padded_w, padded_h = img_pil.size
    tight_bbox = img_pil.split()[3].getbbox()
    if tight_bbox is None:
        return img_pil

    bx0, by0, bx1, by1 = tight_bbox
    cropped_logo = img_pil.crop(tight_bbox)

    # Dispatch shape builder according to active line mode
    if l_mode == 1:
        bordered = draw_outer_rectangle_pil(cropped_logo, l_color, l_size, l_distance, pure_shape=l_pure)
    elif l_mode == 2:
        bordered = draw_outer_ellipse_pil(cropped_logo, l_color, l_size, l_distance, pure_shape=l_pure)
    elif l_mode == 3:
        bordered = draw_outer_silhouette_pil(cropped_logo, l_color, l_size, l_distance, pure_shape=l_pure)
    elif l_mode == 4:
        bordered = draw_outer_diamond_pil(cropped_logo, l_color, l_size, l_distance, pure_shape=l_pure)
    else:
        return img_pil

    bw, bh = bordered.size
    paste_x = ((bx0 + bx1) // 2) - (bw // 2)
    paste_y = ((by0 + by1) // 2) - (bh // 2)
    final_w = max(padded_w, bw + 20)
    final_h = max(padded_h, bh + 20)

    res = Image.new("RGBA", (final_w, final_h), (0, 0, 0, 0))
    off_x = (final_w - padded_w) // 2
    off_y = (final_h - padded_h) // 2

    res.paste(bordered, (paste_x + off_x, paste_y + off_y), bordered)
    return res

# ==========================================
# DRY Unified Colorization & Scan Mask Engine
# ==========================================
def _build_color_scan_mask(img_pil, alpha_chan, threshold, angle, frequency, wave_factor, mode, original_angle, is_return_trip):
    """Generates the shared spatial/temporal scan gradient mask for all 4 colorization atoms."""
    w_canvas, h_canvas = img_pil.size
    is_global_flash = abs(angle) == 360.0
    is_negative_freq = frequency < 0.00
    abs_freq = abs(frequency)

    # Handle 360° stroboscopic global flash mode
    if is_global_flash:
        gradient_mask = Image.new("L", (w_canvas, h_canvas), int(wave_factor * 255))
    else:
        diagonal_span = int(math.sqrt(w_canvas**2 + h_canvas**2))
        total_span = diagonal_span * 2
        raw_mask = Image.new("L", (total_span, total_span), 0)
        draw_mask = ImageDraw.Draw(raw_mask)

        norm_abs_global = abs(angle) % 360.0
        is_vertical_scan = (90.0 <= norm_abs_global < 180.0) or (270.0 <= norm_abs_global < 360.0)
        real_dim = h_canvas if is_vertical_scan else w_canvas

        # Case 0: Aquarium liquid wave progressive filling
        if frequency == 0.00:
            left_edge = diagonal_span - (real_dim // 2)
            wave_front_width = int(wave_factor * real_dim)
            draw_mask.rectangle([int(left_edge), 0, int(left_edge + wave_front_width), total_span], fill=255)
        else:
            frequency_steps = int(max(1, math.floor(abs_freq)))
            total_portions = frequency_steps + 1
            portion_width = max(10, int(real_dim / total_portions))
            convoy_total_length = total_portions * portion_width
            pre_offset_shift = -int(portion_width / 2) if total_portions % 2 == 0 else 0
            center_origin_x = diagonal_span - (convoy_total_length // 2)

            last_active_step = 1
            for step in range(total_portions):
                if step % 2 == 1:
                    last_active_step = step

            # Mode 1: Static centered footprint
            if mode == 1:
                for step in range(total_portions):
                    if step % 2 == 1:
                        x0 = center_origin_x + pre_offset_shift + (step * portion_width)
                        draw_mask.rectangle([int(x0), 0, int(x0 + portion_width), total_span], fill=255)

            # Mode 2 (-freq): Seamless wrapping train loop
            elif mode == 2 and is_negative_freq:
                pattern_period = portion_width * 2
                master_translation = int(wave_factor * pattern_period)
                for step in range(total_portions):
                    if step % 2 == 1:
                        x0_p0 = center_origin_x + pre_offset_shift + (step * portion_width) + master_translation
                        for phase_shift in (-pattern_period, 0, pattern_period):
                            draw_mask.rectangle([int(x0_p0 + phase_shift), 0, int(x0_p0 + phase_shift + portion_width), total_span], fill=255)

            # Mode 2 (+freq): Full evacuation train convoy
            elif mode == 2 and not is_negative_freq:
                total_runway = int((real_dim + convoy_total_length) * 2.5)
                master_translation = int((wave_factor - 0.5) * total_runway)
                for step in range(total_portions):
                    if step % 2 == 1:
                        x0 = center_origin_x + pre_offset_shift + (step * portion_width) + master_translation
                        draw_mask.rectangle([int(x0), 0, int(x0 + portion_width), total_span], fill=255)

            # Mode 3 (-freq): Confined duo split rebound
            elif mode == 3 and is_negative_freq:
                if angle < 0.0:
                    abs_raw = abs(angle)
                    angle = abs_raw - 180.0 if abs_raw > 180.0 else abs_raw
                    half_dim = real_dim // 2
                    local_portion_w = max(4, int(half_dim / total_portions))
                    local_convoy_len = total_portions * local_portion_w
                    local_pre_offset = -int(local_portion_w / 2) if total_portions % 2 == 0 else 0
                    half_runway = half_dim + (local_portion_w * last_active_step)
                    master_translation_duo = int((wave_factor - 0.5) * half_runway)
                    half_center_origin = (diagonal_span - (half_dim // 2) - (local_convoy_len // 2)) if is_vertical_scan else (diagonal_span + (half_dim // 2) - (local_convoy_len // 2))
                    for step in range(total_portions):
                        if step % 2 == 1:
                            x0 = half_center_origin + local_pre_offset + (step * local_portion_w) + master_translation_duo
                            draw_mask.rectangle([int(x0), 0, int(x0 + local_portion_w), total_span], fill=255)
                else:
                    validated_runway = real_dim + (portion_width * (last_active_step - 2))
                    master_translation_duo = int((wave_factor - 0.5) * validated_runway)
                    for step in range(total_portions):
                        if step % 2 == 1:
                            x0 = center_origin_x + pre_offset_shift + (step * portion_width) + master_translation_duo
                            draw_mask.rectangle([int(x0), 0, int(x0 + portion_width), total_span], fill=255)

            # Mode 3 (+freq): Bidirectional Aller-Retour matrix scan
            elif mode == 3 and not is_negative_freq:
                norm_aller = angle % 360.0
                if norm_aller < 0:
                    norm_aller += 360.0
                local_is_vertical = (90.0 <= norm_aller < 180.0) or (270.0 <= norm_aller < 360.0)
                local_real_dim = h_canvas if local_is_vertical else w_canvas
                local_total_runway = int((local_real_dim + convoy_total_length) * 1.5)
                local_master_translation = int((wave_factor - 0.5) * local_total_runway)

                if angle < 0.0:
                    abs_raw = abs(angle)
                    base_val = abs_raw - 180.0 if abs_raw > 180.0 else abs_raw
                    angle = base_val if not is_return_trip else (180.0 - base_val)

                if original_angle < 0.0 and is_return_trip and local_is_vertical:
                    local_master_translation = -local_master_translation

                for step in range(total_portions):
                    if step % 2 == 1:
                        x0 = center_origin_x + pre_offset_shift + (step * portion_width) + local_master_translation
                        draw_mask.rectangle([int(x0), 0, int(x0 + portion_width), total_span], fill=255)

            # Mode 4: Overflow fallback sweep
            else:
                total_runway = real_dim + convoy_total_length
                master_translation = int((wave_factor - 0.5) * total_runway)
                for step in range(total_portions):
                    if step % 2 == 1:
                        x0 = center_origin_x + pre_offset_shift + (step * portion_width) + master_translation
                        if is_vertical_scan:
                            draw_mask.rectangle([0, int(x0), total_span, int(x0 + portion_width)], fill=255)
                        else:
                            draw_mask.rectangle([int(x0), 0, int(x0 + portion_width), total_span], fill=255)

        if angle != 0.0:
            raw_mask = raw_mask.rotate(-angle, resample=Image.Resampling.BICUBIC, expand=False)

        gradient_mask = raw_mask.crop((
            diagonal_span - (w_canvas // 2),
            diagonal_span - (h_canvas // 2),
            diagonal_span + (w_canvas // 2) + (w_canvas % 2),
            diagonal_span + (h_canvas // 2) + (h_canvas % 2)
        ))

    # Apply kaleidoscope mirror symmetry when Mode 3 has negative frequency & negative angle
    if mode == 3 and is_negative_freq and original_angle < 0.0:
        draw_split = ImageDraw.Draw(gradient_mask)
        norm_check = abs(original_angle) % 360.0
        hook_is_vertical = (90.0 <= norm_check < 180.0) or (270.0 <= norm_check < 360.0)
        if not hook_is_vertical:
            draw_split.rectangle([0, 0, max(0, (w_canvas // 2) - 1), h_canvas], fill=0)
            mirrored_mask = ImageOps.mirror(gradient_mask)
        else:
            draw_split.rectangle([0, 0, w_canvas, max(0, (h_canvas // 2) - 1)], fill=0)
            mirrored_mask = ImageOps.flip(gradient_mask)
        gradient_mask = ImageChops.lighter(gradient_mask, mirrored_mask).point(lambda p: 255 if p >= 128 else 0)

    # Apply luminance threshold filter if active
    if threshold > 0:
        thresh_mask = img_pil.convert("L").point(lambda p: 255 if p >= threshold else 0)
        gradient_mask = ImageChops.multiply(gradient_mask, ImageChops.multiply(thresh_mask, alpha_chan))

    return gradient_mask

def render_color_atom_layer(img_pil, opts, atom_type, frame_idx=0, total_frames=60):
    """Unified 60-FPS timeline & pixel shader driver for Brightness, Saturation, Hue, and Inversion."""
    # Abort if source image or options are invalid
    if img_pil is None or not isinstance(opts, dict):
        return img_pil

    mode = int(float(opts.get("mode", 0)))
    opacity = float(opts.get("opacity", 1.00))
    # Bypass processing if effect is disabled or fully transparent
    if mode <= 0 or opacity <= 0.00:
        return img_pil

    if img_pil.mode != "RGBA":
        img_pil = img_pil.convert("RGBA")

    primary_val = float(opts.get("angle_shift" if atom_type == "hue" else "factor", 0.0))
    threshold = int(float(opts.get("threshold", 0)))
    angle = float(opts.get("angle", 0.0))
    speed = float(opts.get("speed", 1.00))
    frequency = float(opts.get("frequency", 1.00))

    frames_ref = float(max(1, total_frames))
    progress_ratio = frame_idx / frames_ref
    active_val = primary_val
    is_global_flash = abs(angle) == 360.0
    is_return_trip = False

    # Compute normalized wave_factor across Modes 1..4
    if mode == 1:
        wave_factor = 1.00
    elif mode in (2, 3, 4):
        if is_global_flash:
            if frequency == 0.00:
                if mode == 3:
                    # Scan 0.00 (Filling): Smooth linear 0% -> 100% -> 0%
                    cy = (progress_ratio * max(1.0, round(speed))) % 1.00
                    wave_factor = (cy * 2.0) if cy < 0.5 else (2.0 - cy * 2.0)
                else:
                    # Train 0.00 (Filling): Linear 0% -> 100% ramp then instant reset to 0%
                    linear_p = (frame_idx / max(1.0, float(total_frames - 1))) if total_frames > 1 else 0.0
                    wave_factor = min(1.00, linear_p * max(0.1, speed))
            elif frequency > 0.00:
                pulses = max(1.00, round(frequency * max(1.00, speed)))
                phase = (progress_ratio * pulses) % 1.00
                if mode == 3:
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
                pulses = max(1.00, round(abs(frequency) * max(1.00, speed)))
                if mode == 3:
                    # Scan (-) (Seamless): Confined smooth wave between 35% and 100% (never reaches 0%)
                    osc = (1.0 - math.cos(progress_ratio * pulses * 2.0 * math.pi)) / 2.0
                    wave_factor = 0.35 + (0.65 * osc)
                else:
                    # Train (-) (Seamless): Continuous 0% -> 100% ramp + instant snap reset (no pause)
                    wave_factor = (progress_ratio * pulses) % 1.00

            if angle == -360.0:
                wave_factor = 1.00 - wave_factor
        elif mode == 3:
            quantized_cycles = max(1.0, float(round(max(0.1, speed))))
            scan_progress = (progress_ratio * quantized_cycles) % 1.00
            if scan_progress < 0.5:
                wave_factor = scan_progress * 2.0
            else:
                wave_factor = 2.0 - (scan_progress * 2.0)
                is_return_trip = True
        elif mode == 2 and frequency < 0.00:
            wave_factor = ((frame_idx / 60.0) * max(0.1, speed)) % 1.00
        elif mode == 2 and frequency == 0.00:
            linear_progress = (frame_idx / 59.0) if total_frames > 1 else 0.0
            wave_factor = min(1.00, linear_progress * max(0.1, speed))
        else:
            wave_factor = (progress_ratio * max(0.1, speed)) % 1.00

        # Handle Mode 4 Overflow double-phase timeline
        if mode == 4:
            if progress_ratio < 0.5:
                wave_factor = progress_ratio * 2.0
                active_val = primary_val
            else:
                wave_factor = (1.0 + math.cos((progress_ratio - 0.5) * 2.0 * math.pi)) / 2.0
                active_val = -primary_val
                frequency = 0.00
            if angle == -360.0:
                wave_factor = 1.00 - wave_factor
                active_val = -active_val
    else:
        wave_factor = 0.00

    # Build transformed pixel layer for the specific color atom
    r, g, b, a = img_pil.split()
    rgb_img = Image.merge("RGB", (r, g, b))

    if atom_type == "brightness":
        if active_val <= 0.00:
            r2, g2, b2 = ImageEnhance.Brightness(rgb_img).enhance(max(0.00, 1.00 + active_val)).split()
            transformed = Image.merge("RGBA", (r2, g2, b2, a))
        else:
            white_canvas = Image.new("RGBA", img_pil.size, (255, 255, 255, 255))
            white_canvas.putalpha(a)
            transformed = Image.blend(img_pil, white_canvas, min(1.00, active_val))
    elif atom_type == "saturation":
        sat_mult = max(0.00, 1.00 + active_val) if active_val <= 0.00 else (1.00 + active_val * 2.50)
        r2, g2, b2 = ImageEnhance.Color(rgb_img).enhance(sat_mult).split()
        transformed = Image.merge("RGBA", (r2, g2, b2, a))
    elif atom_type == "hue":
        if active_val == 0.0:
            transformed = img_pil.copy()
        else:
            h_c, s_c, v_c = rgb_img.convert("HSV").split()
            shift_byte = int(round((abs(active_val) % 360.0) / 360.0 * 255.0)) % 256
            h_new = h_c.point(lambda p: (p + shift_byte) % 256)
            s_new = s_c.point(lambda s: max(s, 180)) if active_val > 0.0 else s_c
            r2, g2, b2 = Image.merge("HSV", (h_new, s_new, v_c)).convert("RGB").split()
            transformed = Image.merge("RGBA", (r2, g2, b2, a))
    elif atom_type == "inverse":
        if active_val == 0.00:
            transformed = img_pil.copy()
        elif active_val > 0.00:
            r2, g2, b2 = ImageChops.invert(rgb_img).split()
            transformed = Image.blend(img_pil, Image.merge("RGBA", (r2, g2, b2, a)), min(1.00, active_val))
        else:
            r2, g2, b2 = ImageOps.solarize(rgb_img, threshold=128).split()
            transformed = Image.blend(img_pil, Image.merge("RGBA", (r2, g2, b2, a)), min(1.00, abs(active_val)))
    else:
        return img_pil

    grad_mask = _build_color_scan_mask(img_pil, a, threshold, angle, frequency, wave_factor, mode, angle, is_return_trip)
    wipe_comp = Image.composite(transformed, img_pil, grad_mask)
    return Image.blend(img_pil, wipe_comp, opacity) if opacity < 1.00 else wipe_comp

# ==========================================
# Spatial, Optical & Kinetic Effects Engines
# ==========================================
def render_slice_layer(img_pil, slice_opts, frame_idx=0):
    """Slices the layer into 1D or 2D displaced segments along the target angle across opaque logo bounds."""
    # Abort if source image or options are invalid
    if img_pil is None or not isinstance(slice_opts, dict):
        return img_pil

    s_mode = int(float(slice_opts.get("mode", 0)))
    intensity = int(float(slice_opts.get("intensity", 12)))
    slice_count = int(float(slice_opts.get("count", 8)))
    # Bypass processing if disabled or neutral
    if s_mode <= 0 or intensity == 0 or slice_count == 0:
        return img_pil

    if img_pil.mode != "RGBA":
        img_pil = img_pil.convert("RGBA")

    s_speed_ms = max(10.0, float(slice_opts.get("speed", 80.0)))
    angle = float(slice_opts.get("angle", 0.0))
    elapsed_ms = frame_idx * (1000.0 / 60.0)
    exact_step = elapsed_ms / s_speed_ms
    tick_step = int(exact_step)
    lerp_t = exact_step - tick_step

    is_smooth = (intensity < 0)
    abs_intensity = abs(intensity)

    # Lock seed for static modes (1, 3) or advance clock for animated modes (2, 4)
    if s_mode in (1, 3):
        rng = random.Random(42)
        rng_next = None
        lerp_t = 0.0
    else:
        rng = random.Random(1000 + tick_step)
        rng_next = random.Random(1000 + tick_step + 1) if is_smooth else None

    # Rotate temporarily by -angle to align cuts horizontally/vertically
    img_rotated = img_pil.rotate(-angle, resample=Image.Resampling.BICUBIC, expand=True) if angle != 0.0 else img_pil.copy()
    w_local, h_local = img_rotated.size
    abs_cuts = abs(slice_count)
    total_pieces = abs_cuts + 1
    result_local = Image.new("RGBA", (w_local, h_local), (0, 0, 0, 0))

    # Detect tight opaque logo bounds so slices cut directly across the visible logo (ignoring transparent padding)
    opaque_bbox = img_rotated.split()[3].getbbox()
    if opaque_bbox is None:
        return img_pil
    bx0, by0, bx1, by1 = opaque_bbox
    active_w = max(1, bx1 - bx0)
    active_h = max(1, by1 - by0)

    primary_chance = (0.75 if slice_count > 0 else 0.25) if s_mode in (3, 4) else 1.00
    is_primary_axis = rng.random() < primary_chance

    def get_slice_offset():
        """Returns stepped or cosine-interpolated displacement for a single slice."""
        val_curr = rng.randint(-abs_intensity, abs_intensity)
        if is_smooth and rng_next is not None:
            val_next = rng_next.randint(-abs_intensity, abs_intensity)
            smooth_t = (1.0 - math.cos(lerp_t * math.pi)) / 2.0
            return int(round(val_curr + (val_next - val_curr) * smooth_t))
        return val_curr

    # Slice along horizontal or vertical axis across the opaque logo bounds
    if is_primary_axis:
        slice_h = max(1, active_h // total_pieces)
        for idx in range(total_pieces):
            y0 = by0 + (idx * slice_h)
            y1 = by1 if idx == total_pieces - 1 else min(by1, y0 + slice_h)
            if y1 > y0:
                part = img_rotated.crop((0, y0, w_local, y1))
                result_local.paste(part, (get_slice_offset(), y0), part)
    else:
        slice_w = max(1, active_w // total_pieces)
        for idx in range(total_pieces):
            x0 = bx0 + (idx * slice_w)
            x1 = bx1 if idx == total_pieces - 1 else min(bx1, x0 + slice_w)
            if x1 > x0:
                part = img_rotated.crop((x0, 0, x1, h_local))
                result_local.paste(part, (x0, get_slice_offset()), part)

    # Restore original rotation angle and center-crop back to source size
    if angle != 0.0:
        result_final = result_local.rotate(angle, resample=Image.Resampling.BICUBIC, expand=True)
        w_orig, h_orig = img_pil.size
        w_new, h_new = result_final.size
        return result_final.crop(((w_new - w_orig) // 2, (h_new - h_orig) // 2, (w_new + w_orig) // 2, (h_new + h_orig) // 2))

    return result_local

def render_chromatic_layer(img_pil, chromatic_opts, frame_idx=0):
    """Separates and shifts RGB channels along the target angle vector."""
    # Abort if source image or options are invalid
    if img_pil is None or not isinstance(chromatic_opts, dict):
        return img_pil

    c_mode = int(float(chromatic_opts.get("mode", 0)))
    intensity = int(float(chromatic_opts.get("intensity", 6)))
    # Bypass processing if disabled or zero intensity
    if c_mode <= 0 or intensity == 0:
        return img_pil

    if img_pil.mode != "RGBA":
        img_pil = img_pil.convert("RGBA")

    w_orig, h_orig = img_pil.size
    palette = int(float(chromatic_opts.get("palette", 0)))
    angle = float(chromatic_opts.get("angle", 0.0))
    c_speed_ms = max(10.0, float(chromatic_opts.get("speed", 80.0)))

    elapsed_ms = frame_idx * (1000.0 / 60.0)
    exact_step = elapsed_ms / c_speed_ms
    tick_step = int(exact_step)
    lerp_t = exact_step - tick_step

    is_smooth = (intensity < 0)
    abs_intensity = abs(intensity)
    is_animated = c_mode in (2, 4)
    is_2d = c_mode in (3, 4)

    # Synchronize clock seeds with render_slice_layer
    if not is_animated:
        rng = random.Random(42)
        rng_next = None
        lerp_t = 0.0
    else:
        rng = random.Random(1000 + tick_step)
        rng_next = random.Random(1000 + tick_step + 1) if is_smooth else None

    def get_shift_mag():
        """Returns static or animated channel displacement magnitude."""
        if not is_animated:
            return float(abs_intensity)
        val_curr = float(rng.randint(-abs_intensity, abs_intensity))
        if is_smooth and rng_next is not None:
            val_next = float(rng_next.randint(-abs_intensity, abs_intensity))
            smooth_t = (1.0 - math.cos(lerp_t * math.pi)) / 2.0
            return val_curr + (val_next - val_curr) * smooth_t
        return val_curr

    rad = math.radians(angle)
    cos_a, sin_a = math.cos(rad), math.sin(rad)
    mag_primary = get_shift_mag()
    dx = mag_primary * cos_a
    dy = mag_primary * sin_a

    # Add perpendicular dispersion for 2D modes
    if is_2d:
        mag_perp = get_shift_mag() * 0.65
        dx += mag_perp * (-sin_a)
        dy += mag_perp * cos_a

    shift_x, shift_y = int(round(dx)), int(round(dy))
    if shift_x == 0 and shift_y == 0:
        return img_pil

    # Assign channel shift directions based on selected color pair palette
    if palette == 1:
        mult_r, mult_g, mult_b = -1, 1, -1
    elif palette == 2:
        mult_r, mult_g, mult_b = -1, -1, 1
    elif palette == 3:
        mult_r, mult_g, mult_b = -1, 0, 1
    else:
        mult_r, mult_g, mult_b = 1, -1, -1

    r_src, g_src, b_src, a_src = img_pil.split()
    zero_chan = Image.new("L", (w_orig, h_orig), 0)

    def build_channel_layer(chan_l, ox, oy, ch_idx):
        """Builds an isolated shifted RGBA channel layer."""
        layer = Image.new("RGBA", (w_orig, h_orig), (0, 0, 0, 0))
        if ch_idx == 0:
            mono = Image.merge("RGBA", (chan_l, zero_chan, zero_chan, a_src))
        elif ch_idx == 1:
            mono = Image.merge("RGBA", (zero_chan, chan_l, zero_chan, a_src))
        else:
            mono = Image.merge("RGBA", (zero_chan, zero_chan, chan_l, a_src))
        layer.paste(mono, (ox, oy), a_src)
        return layer

    layer_r = build_channel_layer(r_src, shift_x * mult_r, shift_y * mult_r, 0)
    layer_g = build_channel_layer(g_src, shift_x * mult_g, shift_y * mult_g, 1)
    layer_b = build_channel_layer(b_src, shift_x * mult_b, shift_y * mult_b, 2)

    rgb_combined = ImageChops.lighter(ImageChops.lighter(layer_r, layer_g), layer_b)
    final_alpha = ImageChops.lighter(ImageChops.lighter(layer_r.split()[3], layer_g.split()[3]), layer_b.split()[3])
    r_out, g_out, b_out, _ = rgb_combined.split()
    return Image.merge("RGBA", (r_out, g_out, b_out, final_alpha))

def render_glow_layer(img_pil, glow_opts, frame_idx=0):
    """Renders a static or 60-FPS dual-color Gaussian aura bloom around opaque pixels."""
    # Abort if source image or options are invalid
    if img_pil is None or not isinstance(glow_opts, dict):
        return img_pil

    g_mode = int(float(glow_opts.get("mode", 0)))
    base_size = int(float(glow_opts.get("size", 15)))
    base_opacity = int(float(glow_opts.get("opacity", 200)))
    # Bypass processing if disabled or zero size/opacity
    if g_mode <= 0 or base_size <= 0 or base_opacity <= 0:
        return img_pil

    r1, g1, b1 = parse_rgb(str(glow_opts.get("color", "255,255,255")), (255, 255, 255))

    # Compute animated bicolor wave interpolation in Mode 2
    if g_mode == 2:
        t = frame_idx / 60.0
        speed_hz = float(glow_opts.get("speed", 1.0))
        freq_val = float(glow_opts.get("frequency", 0.0))
        cycle = (t * speed_hz * (2 * math.pi)) % (2 * math.pi)
        sin_raw = math.sin(cycle)
        abs_freq = abs(freq_val)

        if freq_val == 0.0:
            c1_int = max(0.0, sin_raw)
            c2_int = max(0.0, -sin_raw)
            cur_opacity = int(base_opacity * max(c1_int, c2_int))
        elif freq_val < 0.0:
            if abs_freq <= 1.0:
                shape_pow = 1.0 + (abs_freq * 1.5)
                c1_int = max(0.0, math.pow(max(0.0, sin_raw), shape_pow) if sin_raw > 0 else math.pow((sin_raw + 1.0), 1.0 / shape_pow) - 1.0)
                c2_int = max(0.0, math.pow(max(0.0, -sin_raw), shape_pow) if sin_raw < 0 else math.pow((-sin_raw + 1.0), 1.0 / shape_pow) - 1.0)
            else:
                shape_pow = 1.0 + ((abs_freq - 1.0) * 4.0)
                c1_int = math.pow((sin_raw + 1.0) / 2.0, 1.0 / shape_pow)
                c2_int = math.pow((-sin_raw + 1.0) / 2.0, 1.0 / shape_pow)
            cur_opacity = base_opacity
        else:
            shape_pow = (1.0 + freq_val * 3.0) if freq_val <= 1.0 else (1.0 + (freq_val - 1.0) * 4.0)
            exp_val = (1.0 / shape_pow) if freq_val <= 1.0 else shape_pow
            c1_int = math.pow(max(0.0, sin_raw), exp_val)
            c2_int = math.pow(max(0.0, -sin_raw), exp_val)
            cur_opacity = int(base_opacity * max(c1_int, c2_int))

        r2, g2, b2 = parse_rgb(str(glow_opts.get("color_2", f"{r1},{g1},{b1}")), (r1, g1, b1))
        total_int = c1_int + c2_int
        if total_int > 0.0:
            cur_r = int(clamp((r1 * c1_int + r2 * c2_int) / total_int, 0, 255))
            cur_g = int(clamp((g1 * c1_int + g2 * c2_int) / total_int, 0, 255))
            cur_b = int(clamp((b1 * c1_int + b2 * c2_int) / total_int, 0, 255))
            cur_color = (cur_r, cur_g, cur_b)
        else:
            cur_color = (r1, g1, b1)
    else:
        cur_color = (r1, g1, b1)
        cur_opacity = base_opacity

    if cur_opacity <= 0:
        return img_pil

    glow_mask = img_pil.split()[3].filter(ImageFilter.GaussianBlur(base_size))
    glow_image = Image.new("RGBA", img_pil.size, cur_color + (255,))
    if cur_opacity < 255:
        glow_mask = glow_mask.point(lambda p: int(p * (cur_opacity / 255.0)))
    glow_image.putalpha(glow_mask)
    return Image.alpha_composite(glow_image, img_pil)


def render_tv_static_layer(img_pil, static_opts, frame_idx=0):
    """Overlays colored TV static snow grains onto opaque logo pixels without graying colors."""
    # Abort if source image or options are invalid
    if img_pil is None or not isinstance(static_opts, dict):
        return img_pil

    s_mode = int(float(static_opts.get("mode", 0)))
    if s_mode <= 0:
        return img_pil

    if img_pil.mode != "RGBA":
        img_pil = img_pil.convert("RGBA")

    density = float(static_opts.get("density", 0.5))
    opacity = int(float(static_opts.get("opacity", 180)))
    s_speed_ms = max(10.0, float(static_opts.get("speed", 50.0)))
    tick_step = int((frame_idx * (1000.0 / 60.0)) / s_speed_ms)
    rng = random.Random(99 if s_mode == 1 else (5000 + tick_step))
    r_col, g_col, b_col = parse_rgb(str(static_opts.get("color", "255,255,255")), (255, 255, 255))

    width, height = img_pil.size
    grain_bytes = bytes([rng.randint(0, opacity) if rng.random() < density else 0 for _ in range(width * height)])
    grain_mask = Image.frombytes("L", (width, height), grain_bytes)
    final_alpha = ImageChops.multiply(img_pil.split()[3], grain_mask)

    static_overlay = Image.new("RGBA", (width, height), (r_col, g_col, b_col, 255))
    static_overlay.putalpha(final_alpha)
    return Image.alpha_composite(img_pil, static_overlay)


def apply_spatial_vibe_layer(img_pil, vibe_opts, frame_idx=0):
    """Displaces target layer pixels randomly according to vibe intensity and speed."""
    # Abort if source image or options are invalid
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

def calculate_pulse_scale(pulse_opts, frame_idx=0, total_frames=60):
    """Computes the 60-FPS scale multiplier across Pulse Modes 1..4."""
    # Return neutral scale if disabled
    if not isinstance(pulse_opts, dict) or int(float(pulse_opts.get("mode", 0))) <= 0:
        return 1.0

    p_mode = int(float(pulse_opts.get("mode", 0)))
    p_factor = float(pulse_opts.get("factor", 1.00))
    frames_ref = float(max(1, total_frames))
    amplitude = p_factor - 1.00

    if p_mode == 1:
        return p_factor
    if p_mode == 4:
        period = 2.0 * math.pi
        cycle_time = (frame_idx / frames_ref) * period
        if cycle_time < (period * 0.8):
            pulse_wave = math.sin((cycle_time / 0.8) * 2.0) * math.exp(-3.0 * (cycle_time / (period * 0.8)))
            return 1.0 + (amplitude * pulse_wave)
        return 1.0

    cycle = (frame_idx / frames_ref) * (2.0 * math.pi)
    if p_mode == 2:
        return 1.0 + (amplitude * ((1.0 - math.cos(cycle)) / 2.0))
    if p_mode == 3:
        return 1.0 + (amplitude * math.sin(cycle))
    return 1.0


def calculate_rotation_angle(rotation_opts, frame_idx=0, total_frames=60, current_spin_state=None):
    """Computes quantized harmonic oscillation or physics-driven SPIN angle."""
    # Return zero angle if disabled
    if not isinstance(rotation_opts, dict) or int(float(rotation_opts.get("mode", 0))) <= 0:
        return 0.0

    rot_mode = int(float(rotation_opts.get("mode", 0)))
    rot_angle = float(rotation_opts.get("angle", 0.0))
    rot_speed = float(rotation_opts.get("speed", 1.00))
    rot_freq = float(rotation_opts.get("frequency", 1.0))

    if rot_mode == 1:
        return rot_angle
    if rot_mode == 2:
        if rot_freq > 0.0:
            frames_ref = float(max(1, total_frames))
            progress_ratio = frame_idx / frames_ref
            quantized_cycles = max(1.0, round(rot_freq * rot_speed))
            return rot_angle * math.sin(progress_ratio * quantized_cycles * (2.0 * math.pi))
        return current_spin_state.get("current_angle", 0.0) if current_spin_state else 0.0
    return 0.0


def render_matrix_routed_frame(
    raw_logo_rgba, target_w, target_h, base_logo_angle,
    pulse_opts, rot_opts, vibe_opts,
    brightness_opts, glow_opts, static_opts, slice_opts,
    line_opts, targets_map, frame_idx=0, total_frames=60,
    saturation_opts=None, inversion_opts=None, hue_opts=None, chromatic_opts=None,
    override_rot_angle=None
):
    """Routes every shader and kinetic effect onto Logo, Contour, or Merged layers."""
    # Abort if source logo texture is missing
    if raw_logo_rgba is None:
        return None

    # 1. Build resting base logo with initial static tilt angle
    rest_logo = raw_logo_rgba.resize((max(1, target_w), max(1, target_h)), Image.Resampling.LANCZOS)
    if base_logo_angle != 0.0:
        rest_logo = rest_logo.rotate(-base_logo_angle, resample=Image.Resampling.BICUBIC, expand=True)

    l_mode = int(float(line_opts.get("mode", 0))) if isinstance(line_opts, dict) else 0

    def is_fx_on(opts_dict):
        """Returns True if an effect dictionary has an active mode > 0."""
        return isinstance(opts_dict, dict) and int(float(opts_dict.get("mode", 0))) > 0

    def apply_all_shaders_to_layer(layer_in):
        """Applies the complete color and spatial shader stack onto a single RGBA layer."""
        out = render_color_atom_layer(layer_in, inversion_opts, "inverse", frame_idx, total_frames)
        out = render_color_atom_layer(out, hue_opts, "hue", frame_idx, total_frames)
        out = render_color_atom_layer(out, saturation_opts, "saturation", frame_idx, total_frames)
        out = render_color_atom_layer(out, brightness_opts, "brightness", frame_idx, total_frames)
        out = render_chromatic_layer(out, chromatic_opts, frame_idx)
        out = render_slice_layer(out, slice_opts, frame_idx)
        out = render_glow_layer(out, glow_opts, frame_idx)
        out = render_tv_static_layer(out, static_opts, frame_idx)
        out = apply_spatial_vibe_layer(out, vibe_opts, frame_idx)
        return out

    # Fast path when Contour Line is disabled: everything applies directly to Logo on a constant-size canvas
    if l_mode <= 0:
        sc = calculate_pulse_scale(pulse_opts, frame_idx, total_frames)
        ang = override_rot_angle if override_rot_angle is not None else calculate_rotation_angle(rot_opts, frame_idx, total_frames)
        kin_logo = rest_logo.resize((max(1, int(round(rest_logo.width * sc))), max(1, int(round(rest_logo.height * sc)))), Image.Resampling.LANCZOS)
        if ang != 0.0:
            kin_logo = kin_logo.rotate(-ang, resample=Image.Resampling.BICUBIC, expand=True)

        g_pad = (int(float(glow_opts.get("size", 0))) * 2) if is_fx_on(glow_opts) else 0
        c_pad = abs(int(float(chromatic_opts.get("intensity", 0)))) if is_fx_on(chromatic_opts) else 0
        s_pad = abs(int(float(slice_opts.get("intensity", 0)))) if is_fx_on(slice_opts) else 0
        pad = g_pad + c_pad + s_pad

        if pad > 0:
            padded = Image.new("RGBA", (kin_logo.width + pad * 2, kin_logo.height + pad * 2), (0, 0, 0, 0))
            padded.paste(kin_logo, (pad, pad), kin_logo)
            return apply_all_shaders_to_layer(padded)
        return apply_all_shaders_to_layer(kin_logo)

    # 2. Extract pure hollow contour outline layer
    blank_sil = Image.new("RGBA", rest_logo.size, (0, 0, 0, 0))
    blank_sil.putalpha(rest_logo.split()[3])
    rest_line = render_contour_line(blank_sil, line_opts, frame_idx)

    host_w = max(rest_logo.width, rest_line.width)
    host_h = max(rest_logo.height, rest_line.height)

    layer_logo = Image.new("RGBA", (host_w, host_h), (0, 0, 0, 0))
    layer_logo.paste(rest_logo, ((host_w - rest_logo.width) // 2, (host_h - rest_logo.height) // 2), rest_logo)

    layer_line = Image.new("RGBA", (host_w, host_h), (0, 0, 0, 0))
    layer_line.paste(rest_line, ((host_w - rest_line.width) // 2, (host_h - rest_line.height) // 2), rest_line)
    layer_line.putalpha(ImageChops.subtract(layer_line.split()[3], layer_logo.split()[3]))

    def get_t(key):
        """Fetches integer routing target code (0..4) for a given effect key."""
        return int(float(targets_map.get(key, 1)))

    def kinetic_step(img_layer, use_pulse, use_rot):
        """Applies pulse scale and rotation angle to a single RGBA layer."""
        sc = calculate_pulse_scale(pulse_opts, frame_idx, total_frames) if use_pulse else 1.0
        ang = (override_rot_angle if override_rot_angle is not None else calculate_rotation_angle(rot_opts, frame_idx, total_frames)) if use_rot else 0.0
        out = img_layer
        if sc != 1.0:
            out = out.resize((max(1, int(round(out.width * sc))), max(1, int(round(out.height * sc)))), Image.Resampling.LANCZOS)
        if ang != 0.0:
            out = out.rotate(-ang, resample=Image.Resampling.BICUBIC, expand=True)
        return out

    # Step A: Independent Kinetic Transforms (Pulse & Rotation)
    t_pulse = get_t("pulse") if is_fx_on(pulse_opts) else 0
    t_rot = get_t("rotation") if is_fx_on(rot_opts) else 0

    if t_pulse == 4 or t_rot == 4:
        merged_base = Image.alpha_composite(layer_line, layer_logo)
        layer_logo = kinetic_step(merged_base, use_pulse=(t_pulse == 4), use_rot=(t_rot == 4))
        layer_line = Image.new("RGBA", layer_logo.size, (0, 0, 0, 0))
    else:
        layer_logo = kinetic_step(layer_logo, use_pulse=bool(t_pulse & 1), use_rot=bool(t_rot & 1))
        layer_line = kinetic_step(layer_line, use_pulse=bool(t_pulse & 2), use_rot=bool(t_rot & 2))

    # Build constant even host canvas across all frames to eliminate ±1px jitter
    max_p_scale = max(1.0, float(pulse_opts.get("factor", 1.0)) if is_fx_on(pulse_opts) else 1.0)
    max_diag = int(math.ceil(math.hypot(host_w, host_h) * max_p_scale))
    pad = 140
    canvas_w = max_diag + pad * 2
    canvas_h = max_diag + pad * 2
    if canvas_w % 2 != 0:
        canvas_w += 1
    if canvas_h % 2 != 0:
        canvas_h += 1

    c_logo = Image.new("RGBA", (canvas_w, canvas_h), (0, 0, 0, 0))
    c_logo.paste(layer_logo, ((canvas_w - layer_logo.width) // 2, (canvas_h - layer_logo.height) // 2), layer_logo)

    c_line = Image.new("RGBA", (canvas_w, canvas_h), (0, 0, 0, 0))
    c_line.paste(layer_line, ((canvas_w - layer_line.width) // 2, (canvas_h - layer_line.height) // 2), layer_line)

    def route_filter(t_code, fn_apply):
        """Dispatches a shader function onto Logo, Contour, or Merged layers."""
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

    # Step B & C: Route Active Shaders Only
    if is_fx_on(inversion_opts):
        route_filter(get_t("inverse"), lambda im: render_color_atom_layer(im, inversion_opts, "inverse", frame_idx, total_frames))
    if is_fx_on(hue_opts):
        route_filter(get_t("hue"), lambda im: render_color_atom_layer(im, hue_opts, "hue", frame_idx, total_frames))
    if is_fx_on(saturation_opts):
        route_filter(get_t("saturation"), lambda im: render_color_atom_layer(im, saturation_opts, "saturation", frame_idx, total_frames))
    if is_fx_on(brightness_opts):
        route_filter(get_t("brightness"), lambda im: render_color_atom_layer(im, brightness_opts, "brightness", frame_idx, total_frames))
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

    return Image.alpha_composite(c_line, c_logo)

# ==========================================
# Background Mosaic Compositor Engine
# ==========================================
def generate_background_mosaic(canvas_w, canvas_h, mosaic_items, mosaic_opts, fallback_rgb=(0, 0, 0), coord_scale=1.0, default_bg_pil=None):
    """Composites active button backgrounds into Pie, Donut, Bands, or Grid mosaic layouts."""
    # Use default wallpaper as base canvas when available, else solid fallback color
    if default_bg_pil is not None:
        base_canvas = default_bg_pil.convert("RGBA").resize((canvas_w, canvas_h), Image.Resampling.LANCZOS)
    else:
        base_canvas = Image.new("RGBA", (canvas_w, canvas_h), fallback_rgb + (255,))

    count = len(mosaic_items)
    # Return base canvas immediately if no active mosaic items exist
    if count == 0:
        return base_canvas.convert("RGB")

    m_mode = int(float(mosaic_opts.get("mode", 0)))
    raw_angle = float(mosaic_opts.get("angle", 0.0))
    is_symmetric = (raw_angle < 0.0)
    m_angle = abs(raw_angle) % 360.0
    m_poly = max(0, min(15, int(float(mosaic_opts.get("polygon", 0)))))
    m_center_ratio = max(0, min(50, int(float(mosaic_opts.get("center_ratio", 25)))))
    m_border_size = max(0, int(round(float(mosaic_opts.get("border_size", 0)) * coord_scale)))
    m_border_color = mosaic_opts.get("border_color", (255, 255, 255)) + (255,)
    m_feather = int(round(float(mosaic_opts.get("feather", 0)) * coord_scale))

    default_cx, default_cy = canvas_w / 2.0, canvas_h / 2.0
    cx = float(mosaic_opts.get("origin_x", default_cx))
    cy = float(mosaic_opts.get("origin_y", default_cy))
    diag = math.sqrt(canvas_w**2 + canvas_h**2) * 1.5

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

    def build_shape_polygon(px, py, radius_px, rot_deg, sides):
        """Builds polygon vertices for shapes 0..15 around anchor point (px, py)."""
        rad_rot = math.radians(rot_deg)
        pts = []
        if sides == 0:
            # Smooth circle approximated with 72 segments
            for s in range(72):
                a = rad_rot + (2.0 * math.pi * s / 72.0)
                pts.append((px + radius_px * math.cos(a), py + radius_px * math.sin(a)))
        elif sides == 1:
            # Centered half-circle (D-shape)
            shift_cx = px - (radius_px * 0.42 * math.cos(rad_rot))
            shift_cy = py - (radius_px * 0.42 * math.sin(rad_rot))
            for s in range(37):
                a = rad_rot - (math.pi / 2.0) + (math.pi * s / 36.0)
                pts.append((shift_cx + radius_px * math.cos(a), shift_cy + radius_px * math.sin(a)))
        elif sides == 2:
            # Two-tipped lens / eye shape
            for s in range(48):
                t = (2.0 * math.pi * s) / 48.0
                r_local = radius_px * (0.62 + 0.48 * abs(math.cos(t)))
                a = rad_rot + t
                pts.append((px + r_local * math.cos(a), py + r_local * math.sin(a)))
        else:
            # Regular N-sided polygon (3..15)
            offset_ang = math.pi / sides if sides % 2 == 0 else 0.0
            for k in range(sides):
                a = rad_rot + offset_ang + (2.0 * math.pi * k / sides)
                pts.append((px + radius_px * math.cos(a), py + radius_px * math.sin(a)))
        return pts

    def render_framed_source(item):
        """Loads and frames a single button background with zoom, rotation, and crop offset."""
        layer = Image.new("RGBA", (canvas_w, canvas_h), fallback_rgb + (255,))
        img_path = item.get("full_path")
        if img_path and os.path.exists(img_path) and not os.path.isdir(img_path):
            try:
                src = Image.open(img_path).convert("RGBA")
                zoom = max(0.10, float(item.get("zoom", 1.0)))
                rot = float(item.get("rotation", 0.0))
                cover_scale = max(canvas_w / max(1, src.width), canvas_h / max(1, src.height))
                target_w = max(1, int(round(src.width * cover_scale * zoom)))
                target_h = max(1, int(round(src.height * cover_scale * zoom)))
                resized = src.resize((target_w, target_h), Image.Resampling.LANCZOS)

                if rot != 0.0:
                    resized = resized.rotate(-rot, resample=Image.Resampling.BICUBIC, expand=True)

                rw, rh = resized.size
                off_x = int(round(float(item.get("offset_x", 0)) * coord_scale))
                off_y = int(round(float(item.get("offset_y", 0)) * coord_scale))
                layer.paste(resized, (((canvas_w - rw) // 2) + off_x, ((canvas_h - rh) // 2) + off_y), resized)
            except Exception:
                pass
        return layer

    # =========================================================================
    # MODE 1 & MODE 2: PIE (CIRCULAR/POLYGONAL) AND DONUT (RING + POLYGON HUB)
    # =========================================================================
    if m_mode in (1, 2):
        has_hub = (m_mode == 2 and count >= 2 and m_center_ratio > 0)
        outer_count = (count - 1) if has_hub else count
        hub_r_check = (min(canvas_w, canvas_h) * (m_center_ratio / 100.0)) if has_hub else 0.0

        # Auto-detect visible screen arc when anchor (cx, cy) sits near an edge or corner
        if has_hub:
            poly_probe = build_shape_polygon(cx, cy, hub_r_check + 4.0, m_angle, m_poly)
            dense_pts = []
            n_p = len(poly_probe)
            for idx_p in range(n_p):
                xA, yA = poly_probe[idx_p]
                xB, yB = poly_probe[(idx_p + 1) % n_p]
                steps_edge = max(1, int(math.hypot(xB - xA, yB - yA) / 3.0))
                for st_e in range(steps_edge):
                    t_e = st_e / steps_edge
                    dense_pts.append((xA + (xB - xA) * t_e, yA + (yB - yA) * t_e))

            visible_bins = [False] * 360
            for px, py in dense_pts:
                if 0.0 <= px < canvas_w and 0.0 <= py < canvas_h:
                    ang_deg = int(round(math.degrees(math.atan2(py - cy, px - cx)))) % 360
                    for off_d in range(-3, 4):
                        visible_bins[(ang_deg + off_d) % 360] = True

            if all(visible_bins) or not any(visible_bins):
                auto_start, auto_spread = m_angle, 360.0
            else:
                best_start_idx, best_len = 0, 0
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

        # Build bilateral mirror ordering when Split Angle is negative
        ordered_indices = list(range(outer_count))
        if is_symmetric and outer_count >= 3:
            left_side, right_side = [], []
            if outer_count % 2 == 0:
                opposite_item = [1]
                for pos, idx_val in enumerate(range(2, outer_count)):
                    (right_side.append(idx_val) if pos % 2 == 0 else left_side.insert(0, idx_val))
                ordered_indices = left_side + [0] + right_side + opposite_item
            else:
                for pos, idx_val in enumerate(range(1, outer_count)):
                    (right_side.append(idx_val) if pos % 2 == 0 else left_side.insert(0, idx_val))
                ordered_indices = left_side + [0] + right_side

        # Optional outer polygonal container frame for Pie mode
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
            else:
                base_canvas = src_layer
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
            blend_slices.append((hub_layer.convert("RGB"), hub_mask))
            if m_border_size > 0:
                divider_polygons.append(hub_pts)

    # =========================================================================
    # MODE 3: PARALLEL BANDS (WITH OPTIONAL POLYGONAL CONTAINER FRAME)
    # =========================================================================
    elif m_mode == 3:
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
            #base_canvas = Image.composite(src_layer, base_canvas, apply_mask_feather(outer_frame_mask)) if outer_frame_mask is not None else src_layer
            blend_slices.append((src_layer.convert("RGB"), outer_frame_mask)) if outer_frame_mask is not None else src_layer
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
            #base_canvas = Image.composite(src_layer, base_canvas, apply_mask_feather(outer_frame_mask)) if outer_frame_mask is not None else src_layer
            blend_slices.append((src_layer.convert("RGB"), outer_frame_mask)) if outer_frame_mask is not None else src_layer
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
                """Projects local rotated grid coordinates back to screen space."""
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
    # COMPOSITE CRISP DIVIDER BORDERS ON TOP OF THE BLENDED MOSAIC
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

    return base_canvas.convert("RGB")

# ===============================
# Main Launcher Application Class
# ===============================
class LauncherApp:
    """Renders the full-screen or windowed launcher synchronized with Bazooktail v1.0.1"""

    def __init__(self, root, cfg_filename="Launcher.json"):
        """Initializes the main window, loads JSON configuration, and builds the scene."""
        self.root = root
        self.root.withdraw()

        # Resolve configuration file path
        if cfg_filename == "Launcher.cfg" and not os.path.exists(os.path.join(BASE_DIR, "Launcher.cfg")):
            if os.path.exists(os.path.join(BASE_DIR, "Launcher.json")):
                cfg_filename = "Launcher.json"

        self.active_cfg_filename = cfg_filename
        self.cfg_path = os.path.join(BASE_DIR, cfg_filename)

        # Load and validate JSON configuration structure
        self.raw_json_data = self._read_json_file(self.cfg_path, abort_on_fail=True)
        self.root.protocol("WM_DELETE_WINDOW", self.quit_app)
        self.root.bind("<Escape>", lambda e: self.quit_app())

        # Initialize runtime caches and state containers
        self.images_cache = {}
        self.rest_images_cache = {}
        self.bg_pil_cache = {}
        self.bg_tk_cache = {}
        self.bg_fade_cache = {}
        self.anim_jobs = {}
        self.pregenerated_frames = {}
        self.spin_states = {}
        self.nav_items = []
        self.selected_nav_index = -1
        self.fade_job = None
        self.current_bg_pil = None
        self.current_bg_path = None
        self.active_tk_image = None
        self.bg_item = None
        self.loading_items = []
        self.loading_bar_id = None

        # Configure window dimensions and scaling metrics
        self._configure_window_and_scales()

        self.canvas = tk.Canvas(
            self.root,
            width=self.screen_width,
            height=self.screen_height,
            bg=self.bg_color,
            highlightthickness=0,
        )
        self.canvas.pack(fill="both", expand=True)

        self.canvas.bind("<Motion>", self._on_canvas_mouse_move)
        self.canvas.bind("<Leave>", lambda e: self.deselect_all())
        self.canvas.bind("<Button-1>", self._on_canvas_mouse_click)

        # Build complete scene (loading screen, pre-rendered effects, background/mosaic, and buttons)
        self._build_scene(is_reload=False)

        # Bind global keyboard navigation and F5 hot-reload
        self.root.bind("<Left>", lambda e: self.navigate_keyboard(-1))
        self.root.bind("<Up>", lambda e: self.navigate_keyboard(-1))
        self.root.bind("<Right>", lambda e: self.navigate_keyboard(1))
        self.root.bind("<Down>", lambda e: self.navigate_keyboard(1))
        self.root.bind("<Return>", lambda e: self.trigger_selected_action())
        self.root.bind("<KP_Enter>", lambda e: self.trigger_selected_action())
        self.root.bind("<F5>", lambda e: self.trigger_hot_reload())

        self.root.deiconify()

    def _read_json_file(self, file_path, abort_on_fail=False):
        """Reads and parses a JSON configuration file from disk."""
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            if "SETTINGS" not in data:
                data["SETTINGS"] = {}
            return data
        except Exception:
            if abort_on_fail:
                messagebox.showerror(
                    "Configuration Error",
                    f"[CRITICAL ERROR] Failed to load configuration.\n\nTarget file: {os.path.basename(file_path)}\n"
                    "Please run the Configurator to repair your profile."
                )
                sys.exit(1)
            return None

    def _configure_window_and_scales(self):
        """Parses global SETTINGS and sets window geometry, cursor, fonts, and virtual scales."""
        s = self.raw_json_data.get("SETTINGS", {})
        self.debug_mode = (str(get_json_val(s, ["debug_mode"], "0")) == "1")
        if self.debug_mode:
            with open(os.path.join(BASE_DIR, "launcher_debug.log"), "w", encoding="utf-8") as log_f:
                log_f.write(f"=== {APP_NAME} {VERSION} Debug Session ({time.strftime('%Y-%m-%d %H:%M:%S')}) ===\n\n")

        title_name = str(get_json_val(s, ["launcher_name"], APP_NAME)).strip() or APP_NAME
        title_ver = str(get_json_val(s, ["launcher_version"], VERSION)).strip()
        self.root.title(f"{title_name} {title_ver}".strip())

        self.show_errors = (str(get_json_val(s, ["error_display", "show_errors"], "1")) == "1")
        err_r, err_g, err_b = parse_rgb(get_json_val(s, ["error_display", "color_rgb"], "255,51,51"), (255, 51, 51))
        self.error_color = f"#{err_r:02x}{err_g:02x}{err_b:02x}"
        self.error_size = clamp(int(float(get_json_val(s, ["error_display", "font_size"], "14"))), 8, 48)
        self.error_font = ("Arial", self.error_size, "bold")

        fullscreen = (str(get_json_val(s, ["fullscreen"], "1")) == "1")
        win_w = int(float(get_json_val(s, ["window_width"], "1280")))
        win_h = int(float(get_json_val(s, ["window_height"], "720")))
        design_w = int(float(get_json_val(s, ["virtual_width"], "1920"))) or 1920
        design_h = int(float(get_json_val(s, ["virtual_height"], "1080"))) or 1080

        self.bg_fade_duration = clamp(int(float(get_json_val(s, ["bg_global", "fade_duration_ms"], "200"))), 0, 2000)
        self.bg_fade_steps = clamp(int(float(get_json_val(s, ["bg_global", "fade_steps"], "10"))), 1, 50)
        self.bg_transition = (str(get_json_val(s, ["bg_global", "enable_transition"], "1")) == "1")
        self.bg_keep_aspect_ratio = (str(get_json_val(s, ["bg_global", "keep_aspect_ratio"], "0")) == "1")

        r, g, b = parse_rgb(get_json_val(s, ["bg_global", "fallback_color_rgb"], "0,0,0"), (0, 0, 0))
        self.bg_color_rgb_tuple = (r, g, b)
        self.bg_color = f"#{r:02x}{g:02x}{b:02x}"
        self.default_bg_path = resolve_path(str(get_json_val(s, ["bg_global", "default_image"], "")))

        self.root.configure(bg=self.bg_color)
        screen_w = self.root.winfo_screenwidth()
        screen_h = self.root.winfo_screenheight()

        if fullscreen:
            self.root.attributes("-fullscreen", True)
            self.screen_width = screen_w if screen_w > 1 else 1920
            self.screen_height = screen_h if screen_h > 1 else 1080
            self.root.geometry(f"{self.screen_width}x{self.screen_height}+0+0")
        else:
            self.screen_width = win_w
            self.screen_height = win_h
            cx = max(0, (screen_w - win_w) // 2)
            cy = max(0, (screen_h - win_h) // 2)
            self.root.geometry(f"{win_w}x{win_h}+{cx}+{cy}")
            self.root.resizable(False, False)

        self.scale_x = self.screen_width / float(design_w)
        self.scale_y = self.screen_height / float(design_h)
        self.scale_uniform = min(self.scale_x, self.scale_y) if self.bg_keep_aspect_ratio else self.scale_y
        self.bg_offset_x = 0
        self.bg_offset_y = 0

        self.close_on_launch = (str(get_json_val(s, ["close_on_launch"], "0")) == "1")
        self.root.config(cursor="none" if (str(get_json_val(s, ["hide_mouse"], "0")) == "1") else "")

        # Progress bar styling
        self.show_loading = (str(get_json_val(s, ["progressbar", "show_loading"], "0")) == "1")
        self.loading_style = clamp(int(float(get_json_val(s, ["progressbar", "style"], "0"))), 0, 1)
        self.loading_position = str(get_json_val(s, ["progressbar", "position"], "center")).strip().lower()
        self.loading_show_text = (str(get_json_val(s, ["progressbar", "show_text"], "1")) == "1")
        self.loading_percent_mode = str(get_json_val(s, ["progressbar", "percent_mode"], "text")).strip().lower()
        l_font_name = str(get_json_val(s, ["progressbar", "font_name"], "Arial")).strip()
        l_font_size = clamp(int(float(get_json_val(s, ["progressbar", "font_size"], "14"))), 8, 48)
        self.loading_font = (l_font_name, l_font_size, "bold")

        br, bg, bb = parse_rgb(get_json_val(s, ["progressbar", "bar_color_rgb"], "0,220,255"), (0, 220, 255))
        bdr, bdg, bdb = parse_rgb(get_json_val(s, ["progressbar", "border_color_rgb"], "100,100,100"), (100, 100, 100))
        txr, txg, txb = parse_rgb(get_json_val(s, ["progressbar", "text_color_rgb"], "255,255,255"), (255, 255, 255))
        self.loading_bar_color = f"#{br:02x}{bg:02x}{bb:02x}"
        self.loading_border_color = f"#{bdr:02x}{bdg:02x}{bdb:02x}"
        self.loading_text_color = f"#{txr:02x}{txg:02x}{txb:02x}"
        self.loading_width = 400
        self.loading_height = 24

    def _build_scene(self, is_reload=False):
        """Unified scene builder used identically at startup and during F5 hot-reload."""
        self.exe_error_item = self.canvas.create_text(
            self.screen_width // 2, self.screen_height - 40,
            text="", fill=self.error_color, font=self.error_font, anchor="center"
        )
        self.bg_error_item = self.canvas.create_text(
            self.screen_width // 2, 40,
            text="", fill=self.error_color, font=self.error_font, anchor="center"
        )

        # Check if Background Mosaic mode is enabled
        s = self.raw_json_data.get("SETTINGS", {})
        self.mosaic_mode = int(float(get_json_val(s, ["bg_global", "mosaic", "mode"], "0")))

        if self.show_loading:
            self.create_loading_screen()
            self.root.update()

        if self.mosaic_mode <= 0 and not is_reload:
            self.preload_backgrounds()

        visible_sections = [
            sec for sec, data in self.raw_json_data.items()
            if sec != "SETTINGS" and isinstance(data, dict) and str(get_json_val(data, ["hide_button"], "0")) != "1"
        ]
        total_steps = len(visible_sections) if visible_sections else 1

        # Pass 1: Pre-generate 60-FPS hover frames and resting images for every visible button
        for idx, section in enumerate(visible_sections):
            if self.show_loading:
                self.update_loading_progress(idx, total_steps, f"Loading {section}")
            self.pregenerate_button_assets(section, self.raw_json_data[section])

        if self.show_loading:
            self.update_loading_progress(total_steps, total_steps, "Revealing Interface")
            for item_id in self.loading_items:
                self.canvas.delete(item_id)
            self.loading_items.clear()

        # Render initial background (Mosaic or standard wallpaper)
        if self.mosaic_mode > 0:
            self._render_active_mosaic_background(visible_sections)
        else:
            self.set_background(self.default_bg_path, force_instant=True)

        # Pass 2: Place interactive buttons onto the canvas
        for section in visible_sections:
            sec_data = self.raw_json_data[section]
            raw_exe = str(get_json_val(sec_data, ["exe_path"], "")).strip()
            exe_args = str(get_json_val(sec_data, ["exe_args"], ""))
            exe_path = resolve_path(raw_exe)

            if raw_exe.lower() in ("quit", "exit", "bye", "leave"):
                click_cb = lambda e=None: self.quit_app()
            elif not raw_exe:
                click_cb = lambda e=None: None
            else:
                click_cb = lambda e=None, exe=exe_path, raw=raw_exe, args=exe_args: self.launch_game(exe, raw, args)

            self.build_button_interface(section, sec_data, click_cb)

    def _render_active_mosaic_background(self, visible_sections):
        """Composites the global Background Mosaic onto the launcher canvas."""
        s = self.raw_json_data.get("SETTINGS", {})
        mosaic_items = []
        for sec_name in visible_sections:
            sec_data = self.raw_json_data[sec_name]
            if str(get_json_val(sec_data, ["mosaic", "in_mosaic"], "1")) == "1":
                mosaic_items.append({
                    "section": sec_name,
                    "full_path": resolve_path(str(get_json_val(sec_data, ["bg_hover"], "")).strip()),
                    "offset_x": int(float(get_json_val(sec_data, ["mosaic", "offset_x"], "0"))),
                    "offset_y": int(float(get_json_val(sec_data, ["mosaic", "offset_y"], "0"))),
                    "zoom": float(get_json_val(sec_data, ["mosaic", "zoom"], "1.00")),
                    "rotation": float(get_json_val(sec_data, ["mosaic", "rotation"], "0.0")),
                    "weight": max(0.10, float(get_json_val(sec_data, ["mosaic", "weight"], "1.00"))),
                })

        mosaic_opts = {
            "mode": self.mosaic_mode,
            "angle": float(get_json_val(s, ["bg_global", "mosaic", "angle"], "0.0")),
            "polygon": int(float(get_json_val(s, ["bg_global", "mosaic", "polygon"], "0"))),
            "center_ratio": int(float(get_json_val(s, ["bg_global", "mosaic", "center_ratio"], "25"))),
            "border_size": int(float(get_json_val(s, ["bg_global", "mosaic", "border_size"], "0"))),
            "border_color": parse_rgb(get_json_val(s, ["bg_global", "mosaic", "border_color_rgb"], "255,255,255"), (255, 255, 255)),
            "origin_x": float(get_json_val(s, ["bg_global", "mosaic", "origin_x"], "960")) * self.scale_x,
            "origin_y": float(get_json_val(s, ["bg_global", "mosaic", "origin_y"], "540")) * self.scale_y,
            "feather": int(float(get_json_val(s, ["bg_global", "mosaic", "feather"], "0"))),
        }

        default_bg_img = None
        if self.default_bg_path and os.path.exists(self.default_bg_path) and not os.path.isdir(self.default_bg_path):
            try:
                default_bg_img = Image.open(self.default_bg_path).convert("RGB")
            except Exception:
                default_bg_img = None

        mosaic_rgb = generate_background_mosaic(
            canvas_w=self.screen_width,
            canvas_h=self.screen_height,
            mosaic_items=mosaic_items,
            mosaic_opts=mosaic_opts,
            fallback_rgb=self.bg_color_rgb_tuple,
            coord_scale=self.scale_x,
            default_bg_pil=default_bg_img
        )
        self.active_tk_image = ImageTk.PhotoImage(mosaic_rgb)
        if self.bg_item:
            self.canvas.itemconfig(self.bg_item, image=self.active_tk_image)
        else:
            self.bg_item = self.canvas.create_image(0, 0, image=self.active_tk_image, anchor="nw")
        self.canvas.tag_lower(self.bg_item)

    def _extract_button_effects_payload(self, sec_data):
        """Extracts all effect dictionaries and routing targets from a button JSON node."""
        def parse_color_atom(atom_name):
            """Extracts standardized options for a color atom (brightness, saturation, hue, inverse)."""
            base = ["effects", atom_name]
            key_val = "angle_shift" if atom_name == "hue" else "factor"
            return {
                "mode": int(float(get_json_val(sec_data, base + ["mode"], "0"))),
                key_val: float(get_json_val(sec_data, base + [key_val], "0.0")),
                "threshold": int(float(get_json_val(sec_data, base + ["threshold"], "0"))),
                "opacity": float(get_json_val(sec_data, base + ["opacity"], "1.00")),
                "angle": float(get_json_val(sec_data, base + ["angle"], "0.0")),
                "speed": float(get_json_val(sec_data, base + ["speed"], "1.00")),
                "frequency": float(get_json_val(sec_data, base + ["frequency"], "1.00")),
            }

        fx_keys = ["pulse", "rotation", "vibe", "glow", "brightness", "saturation", "hue", "inverse", "static", "slice", "chromatic"]
        targets_map = {k: int(float(get_json_val(sec_data, ["effects", "line", "targets", k], "1"))) for k in fx_keys}

        g_col1 = str(get_json_val(sec_data, ["effects", "glow", "color_rgb"], "255,255,255"))
        g_col2 = str(get_json_val(sec_data, ["effects", "glow", "color_2_rgb"], g_col1))
        l_col = str(get_json_val(sec_data, ["effects", "line", "color_rgb"], "255,255,255"))

        return {
            "pulse": {
                "mode": int(float(get_json_val(sec_data, ["effects", "pulse", "mode"], "0"))),
                "factor": float(get_json_val(sec_data, ["effects", "pulse", "factor"], "1.00")),
                "speed": float(get_json_val(sec_data, ["effects", "pulse", "speed"], "1.00")),
                "frequency": float(get_json_val(sec_data, ["effects", "pulse", "frequency"], "1.00")),
            },
            "rotation": {
                "mode": int(float(get_json_val(sec_data, ["effects", "rotation", "mode"], "0"))),
                "angle": float(get_json_val(sec_data, ["effects", "rotation", "angle"], "0.0")),
                "speed": float(get_json_val(sec_data, ["effects", "rotation", "speed"], "1.00")),
                "frequency": float(get_json_val(sec_data, ["effects", "rotation", "frequency"], "1.00")),
            },
            "vibe": {
                "mode": int(float(get_json_val(sec_data, ["effects", "vibe", "mode"], "0"))),
                "intensity": int(float(get_json_val(sec_data, ["effects", "vibe", "intensity"], "0"))),
                "speed": float(get_json_val(sec_data, ["effects", "vibe", "speed"], "30")),
            },
            "line": {
                "mode": int(float(get_json_val(sec_data, ["effects", "line", "mode"], "0"))),
                "pure_shape": int(float(get_json_val(sec_data, ["effects", "line", "pure_shape"], "0"))),
                "onstart": int(float(get_json_val(sec_data, ["effects", "line", "onstart"], "0"))),
                "color": parse_rgb(l_col, (255, 255, 255)),
                "color_rgb": l_col,
                "size": int(float(get_json_val(sec_data, ["effects", "line", "size"], "3"))),
                "distance": int(float(get_json_val(sec_data, ["effects", "line", "distance"], "0"))),
            },
            "glow": {
                "mode": int(float(get_json_val(sec_data, ["effects", "glow", "mode"], "0"))),
                "color": g_col1,
                "color_2": g_col2,
                "size": int(float(get_json_val(sec_data, ["effects", "glow", "size"], "15"))),
                "opacity": int(float(get_json_val(sec_data, ["effects", "glow", "opacity"], "200"))),
                "speed": float(get_json_val(sec_data, ["effects", "glow", "speed"], "1.00")),
                "frequency": float(get_json_val(sec_data, ["effects", "glow", "frequency"], "0.0")),
            },
            "static": {
                "mode": int(float(get_json_val(sec_data, ["effects", "static", "mode"], "0"))),
                "color": str(get_json_val(sec_data, ["effects", "static", "color_rgb"], "255,255,255")),
                "density": float(get_json_val(sec_data, ["effects", "static", "density"], "0.50")),
                "opacity": int(float(get_json_val(sec_data, ["effects", "static", "opacity"], "180"))),
                "speed": float(get_json_val(sec_data, ["effects", "static", "speed"], "50")),
            },
            "slice": {
                "mode": int(float(get_json_val(sec_data, ["effects", "slice", "mode"], "0"))),
                "intensity": int(float(get_json_val(sec_data, ["effects", "slice", "intensity"], "12"))),
                "count": int(float(get_json_val(sec_data, ["effects", "slice", "count"], "8"))),
                "speed": float(get_json_val(sec_data, ["effects", "slice", "speed"], "80")),
                "angle": float(get_json_val(sec_data, ["effects", "slice", "angle"], "0.0")),
            },
            "chromatic": {
                "mode": int(float(get_json_val(sec_data, ["effects", "chromatic", "mode"], "0"))),
                "intensity": int(float(get_json_val(sec_data, ["effects", "chromatic", "intensity"], "6"))),
                "palette": int(float(get_json_val(sec_data, ["effects", "chromatic", "palette"], "0"))),
                "angle": float(get_json_val(sec_data, ["effects", "chromatic", "angle"], "0.0")),
                "speed": float(get_json_val(sec_data, ["effects", "chromatic", "speed"], "80")),
            },
            "brightness": parse_color_atom("brightness"),
            "saturation": parse_color_atom("saturation"),
            "hue": parse_color_atom("hue"),
            "inverse": parse_color_atom("inverse"),
            "targets": targets_map,
        }

    def _calculate_button_timeline_envelope(self, fx):
        """Computes the exact 60-FPS master frame envelope matching Configurator timing."""
        active_speeds = []
        has_overflow = False

        if fx["pulse"]["mode"] >= 2:
            active_speeds.append(fx["pulse"]["speed"])
        if fx["rotation"]["mode"] == 2 and fx["rotation"]["frequency"] > 0.0:
            active_speeds.append(fx["rotation"]["speed"])
        if fx["glow"]["mode"] == 2:
            active_speeds.append(fx["glow"]["speed"])

        for atom in ("brightness", "saturation", "hue", "inverse"):
            m = fx[atom]["mode"]
            if m >= 2:
                active_speeds.append(fx[atom]["speed"])
            if m == 4:
                has_overflow = True

        slowest = min(active_speeds) if active_speeds else 1.0
        total_frames = max(60, int(math.ceil(60.0 / slowest))) if slowest > 0.0 else 60
        if has_overflow:
            total_frames *= 2
        return total_frames

    def pregenerate_button_assets(self, key, sec_data):
        """Generates the resting image (with Initial Angle & Display-on-Start line) and 60-FPS hover frames."""
        logo_path = resolve_path(str(get_json_val(sec_data, ["logo_path"], "")))
        if not logo_path or not os.path.exists(logo_path) or os.path.isdir(logo_path):
            return

        cfg_w = int(float(get_json_val(sec_data, ["layout", "width"], "200")))
        cfg_h = int(float(get_json_val(sec_data, ["layout", "height"], "100")))
        keep_ratio = (str(get_json_val(sec_data, ["layout", "keep_aspect_ratio"], "1")) == "1")
        auto_resize = (str(get_json_val(sec_data, ["layout", "auto_resize"], "1")) == "1")
        base_angle = float(get_json_val(sec_data, ["layout", "angle"], "0.0"))

        w, h = self.get_calculated_dimensions(logo_path, cfg_w, cfg_h, keep_ratio, auto_resize)
        fx = self._extract_button_effects_payload(sec_data)
        raw_logo = Image.open(logo_path).convert("RGBA")

        # 1. Build resting image (Initial Angle + optional Display-on-Start Contour Line)
        rest_pil = raw_logo.resize((max(1, w), max(1, h)), Image.Resampling.LANCZOS)
        if base_angle != 0.0:
            rest_pil = rest_pil.rotate(-base_angle, resample=Image.Resampling.BICUBIC, expand=True)

        l_opts = fx["line"]
        scale_ref = self.scale_uniform if keep_ratio else self.scale_y
        scaled_l_opts = dict(l_opts)
        if auto_resize and l_opts["mode"] > 0:
            scaled_l_opts["size"] = max(1, int(round(l_opts["size"] * scale_ref)))
            scaled_l_opts["distance"] = int(round(l_opts["distance"] * scale_ref))

        if l_opts["mode"] > 0 and l_opts["onstart"] == 1:
            rest_pil = render_contour_line(rest_pil, scaled_l_opts, 0)

        self.images_cache[f"{key}_normal"] = ImageTk.PhotoImage(rest_pil)
        self.rest_images_cache[key] = (raw_logo, w, h, base_angle, fx, scaled_l_opts)

        # 2. Check if any hover effect is active; if none, skip multi-frame pre-rendering
        any_active = (
            fx["pulse"]["mode"] > 0 or fx["rotation"]["mode"] > 0 or fx["vibe"]["mode"] > 0 or
            fx["line"]["mode"] > 0 or fx["glow"]["mode"] > 0 or fx["static"]["mode"] > 0 or
            fx["slice"]["mode"] > 0 or fx["chromatic"]["mode"] > 0 or
            fx["brightness"]["mode"] > 0 or fx["saturation"]["mode"] > 0 or
            fx["hue"]["mode"] > 0 or fx["inverse"]["mode"] > 0
        )
        if not any_active:
            return

        # Skip static pool generation if SPIN physics mode is active (rendered dynamically in real time)
        is_spin = (fx["rotation"]["mode"] == 2 and fx["rotation"]["frequency"] == 0.0)
        if is_spin:
            self.spin_states[key] = {"current_angle": 0.0, "current_speed": 0.0, "is_hovered": False}
            return

        total_frames = self._calculate_button_timeline_envelope(fx)
        pool = []
        for i in range(total_frames):
            frame_pil = render_matrix_routed_frame(
                raw_logo_rgba=raw_logo, target_w=w, target_h=h, base_logo_angle=base_angle,
                pulse_opts=fx["pulse"], rot_opts=fx["rotation"], vibe_opts=fx["vibe"],
                brightness_opts=fx["brightness"], glow_opts=fx["glow"], static_opts=fx["static"],
                slice_opts=fx["slice"], line_opts=scaled_l_opts, targets_map=fx["targets"],
                frame_idx=i, total_frames=total_frames, saturation_opts=fx["saturation"],
                inversion_opts=fx["inverse"], hue_opts=fx["hue"], chromatic_opts=fx["chromatic"]
                )
            if frame_pil:
                pool.append(ImageTk.PhotoImage(frame_pil))
        self.pregenerated_frames[key] = pool

    def build_button_interface(self, section, sec_data, click_callback):
        """Places a button on the canvas centered on its layout footprint and registers its exact hitbox."""
        raw_logo = str(get_json_val(sec_data, ["logo_path"], ""))
        logo_path = resolve_path(raw_logo)
        bg_hover_path = resolve_path(str(get_json_val(sec_data, ["bg_hover"], "")))

        auto_resize = (str(get_json_val(sec_data, ["layout", "auto_resize"], "1")) == "1")
        keep_ratio = (str(get_json_val(sec_data, ["layout", "keep_aspect_ratio"], "1")) == "1")

        orig_x = int(float(get_json_val(sec_data, ["layout", "x"], "0")))
        orig_y = int(float(get_json_val(sec_data, ["layout", "y"], "0")))
        cfg_w = int(float(get_json_val(sec_data, ["layout", "width"], "200")))
        cfg_h = int(float(get_json_val(sec_data, ["layout", "height"], "100")))

        if auto_resize:
            if self.bg_keep_aspect_ratio:
                x = int(orig_x * self.scale_uniform) + self.bg_offset_x
                y = int(orig_y * self.scale_uniform) + self.bg_offset_y
            else:
                x = int(orig_x * self.scale_x) + self.bg_offset_x
                y = int(orig_y * self.scale_y) + self.bg_offset_y
        else:
            x = orig_x + self.bg_offset_x
            y = orig_y + self.bg_offset_y

        w, h = self.get_calculated_dimensions(logo_path, cfg_w, cfg_h, keep_ratio, auto_resize)
        group_tag = f"tag_{section}"
        img_normal = self.images_cache.get(f"{section}_normal")

        if img_normal:
            # Anchor at exact center of the button footprint so rotated/padded frames never drift
            cx = x + (w // 2)
            cy = y + (h // 2)
            btn_item = self.canvas.create_image(cx, cy, image=img_normal, anchor="center", tags=group_tag)
            self.setup_button_hover(btn_item, section, x, y, w, h, bg_hover_path, click_callback)
        else:
            rect_item, _ = self.create_missing_logo_placeholder(x, y, w, h, raw_logo, group_tag)

            def on_placeholder_enter(e=None):
                if self.mosaic_mode <= 0 and bg_hover_path:
                    self.set_background(bg_hover_path)

            def on_placeholder_leave(e=None):
                if self.mosaic_mode <= 0 and (bg_hover_path or self.bg_transition):
                    self.set_background(self.default_bg_path)

            self.nav_items.append({
                "item": rect_item,
                "hitbox": (x, y, x + w, y + h),
                "enter": on_placeholder_enter,
                "leave": on_placeholder_leave,
                "click": click_callback
            })

    #def setup_button_hover(self, btn_item, key, cx, cy, bg_hover_path, group_tag, click_callback):
    def setup_button_hover(self, btn_item, key, x, y, w, h, bg_hover_path, click_callback):
        """Registers 60-FPS hover animation playback, SPIN inertia physics, and exact hitbox bounds."""
        frame_idx = 0
        raw_logo, _, _, base_angle, fx, scaled_l_opts = self.rest_images_cache[key]
        is_spin = (fx["rotation"]["mode"] == 2 and fx["rotation"]["frequency"] == 0.0)
        l_mode = fx["line"]["mode"]
        cx = x + (w // 2)
        cy = y + (h // 2)

        def update_effect_loop():
            """Advances one 16ms (60 FPS) animation tick."""
            nonlocal frame_idx

            # Handle real-time SPIN physics acceleration and deceleration
            if is_spin and key in self.spin_states:
                st = self.spin_states[key]
                rot_angle = fx["rotation"]["angle"]
                rot_speed = fx["rotation"]["speed"]
                abs_ang = max(1.0, abs(rot_angle))
                direction = 1.0 if rot_angle >= 0.0 else -1.0
                max_vel = rot_speed * 6.0
                accel = max_vel / (abs_ang * 0.15)
                decel = max_vel / (abs_ang * 0.35)

                if st["is_hovered"]:
                    st["current_speed"] = min(max_vel, st["current_speed"] + accel)
                else:
                    st["current_speed"] = max(0.0, st["current_speed"] - decel)

                if st["current_speed"] <= 0.0 and not st["is_hovered"]:
                    st["current_angle"] = 0.0
                    if f"{key}_normal" in self.images_cache:
                        self.canvas.itemconfig(btn_item, image=self.images_cache[f"{key}_normal"])
                        self.canvas.coords(btn_item, cx, cy)
                    return

                st["current_angle"] = (st["current_angle"] + st["current_speed"] * direction) % 360.0
                frame_pil = render_matrix_routed_frame(
                    raw_logo_rgba=raw_logo, target_w=w, target_h=h, base_logo_angle=base_angle,
                    pulse_opts=fx["pulse"], rot_opts=fx["rotation"], vibe_opts=fx["vibe"],
                    brightness_opts=fx["brightness"], glow_opts=fx["glow"], static_opts=fx["static"],
                    slice_opts=fx["slice"], line_opts=scaled_l_opts, targets_map=fx["targets"],
                    frame_idx=frame_idx, total_frames=60, saturation_opts=fx["saturation"],
                    inversion_opts=fx["inverse"], hue_opts=fx["hue"], chromatic_opts=fx["chromatic"],
                    override_rot_angle=st["current_angle"]
                )
                if frame_pil:
                    tk_spin = ImageTk.PhotoImage(frame_pil)
                    self.images_cache[f"{key}_spin_live"] = tk_spin
                    self.canvas.itemconfig(btn_item, image=tk_spin)
            else:
                pool = self.pregenerated_frames.get(key, [])
                if pool:
                    self.canvas.itemconfig(btn_item, image=pool[frame_idx % len(pool)])

            # Apply widget-level Vibe jitter ONLY when Contour Line is disabled (l_mode == 0)
            vibe_dx, vibe_dy = 0, 0
            v_mode = fx["vibe"]["mode"]
            v_int = fx["vibe"]["intensity"]
            if l_mode <= 0 and v_int > 0:
                if v_mode == 1:
                    vibe_dx = getattr(self, f"_vibe_dx_{key}", 0)
                    vibe_dy = getattr(self, f"_vibe_dy_{key}", 0)
                elif v_mode == 2:
                    v_speed_ms = max(10.0, fx["vibe"]["speed"])
                    tick_step = int((frame_idx * (1000.0 / 60.0)) / v_speed_ms)
                    rng = random.Random(9000 + tick_step)
                    vibe_dx = rng.randint(-v_int, v_int)
                    vibe_dy = rng.randint(-v_int, v_int)

            self.canvas.coords(btn_item, cx + vibe_dx, cy + vibe_dy)
            frame_idx += 1
            self.anim_jobs[key] = self.root.after(16, update_effect_loop)

        def stop_effect_loop():
            """Cancels any active animation timer for this button."""
            if key in self.anim_jobs:
                self.root.after_cancel(self.anim_jobs[key])
                del self.anim_jobs[key]

        def on_enter(e=None):
            """Starts hover background transition and 60-FPS effect loop."""
            nonlocal frame_idx
            self.canvas.tag_raise(btn_item)
            if self.mosaic_mode <= 0 and bg_hover_path:
                self.set_background(bg_hover_path)

            if is_spin and key in self.spin_states:
                self.spin_states[key]["is_hovered"] = True

            if fx["vibe"]["mode"] == 1 and fx["vibe"]["intensity"] > 0:
                v_int = fx["vibe"]["intensity"]
                setattr(self, f"_vibe_dx_{key}", random.randint(-v_int, v_int))
                setattr(self, f"_vibe_dy_{key}", random.randint(-v_int, v_int))
            else:
                setattr(self, f"_vibe_dx_{key}", 0)
                setattr(self, f"_vibe_dy_{key}", 0)

            if is_spin or key in self.pregenerated_frames:
                stop_effect_loop()
                frame_idx = 0
                update_effect_loop()

        def on_leave(e=None):
            """Restores resting state or initiates SPIN inertial braking."""
            if self.mosaic_mode <= 0 and (bg_hover_path or self.bg_transition):
                self.set_background(self.default_bg_path)

            if is_spin and key in self.spin_states:
                self.spin_states[key]["is_hovered"] = False
                return

            stop_effect_loop()
            if f"{key}_normal" in self.images_cache:
                self.canvas.itemconfig(btn_item, image=self.images_cache[f"{key}_normal"])
                self.canvas.coords(btn_item, cx, cy)

        self.nav_items.append({
            "item": btn_item,
            "hitbox": (x, y, x + w, y + h),
            "enter": on_enter,
            "leave": on_leave,
            "click": click_callback
        })

    def _on_canvas_mouse_move(self, event):
        """Routes hover enter/leave cleanly using each button's exact resting hitbox."""
        hovered_idx = -1
        for idx, nav_data in enumerate(self.nav_items):
            hx0, hy0, hx1, hy1 = nav_data["hitbox"]
            if hx0 <= event.x <= hx1 and hy0 <= event.y <= hy1:
                hovered_idx = idx
                break

        if hovered_idx != self.selected_nav_index:
            self.deselect_all()
            if hovered_idx != -1:
                self.selected_nav_index = hovered_idx
                self.nav_items[hovered_idx]["enter"]()

    def _on_canvas_mouse_click(self, event):
        """Triggers click action only if cursor is inside a button's exact resting hitbox."""
        for nav_data in self.nav_items:
            hx0, hy0, hx1, hy1 = nav_data["hitbox"]
            if hx0 <= event.x <= hx1 and hy0 <= event.y <= hy1:
                nav_data["click"]()
                break

    def trigger_hot_reload(self):
        """Reloads Launcher.json from disk on F5 and rebuilds the scene seamlessly."""
        if str(get_json_val(self.raw_json_data.get("SETTINGS", {}), ["enable_refresh"], "1")) != "1":
            return

        new_data = self._read_json_file(self.cfg_path, abort_on_fail=False)
        if new_data is None:
            return

        for job in list(self.anim_jobs.values()):
            self.root.after_cancel(job)
        self.anim_jobs.clear()

        self.canvas.delete("all")
        self.images_cache.clear()
        self.rest_images_cache.clear()
        self.pregenerated_frames.clear()
        self.spin_states.clear()
        self.nav_items.clear()
        self.selected_nav_index = -1
        self.bg_item = None
        self.raw_json_data = new_data
        self._configure_window_and_scales()
        self.canvas.config(width=self.screen_width, height=self.screen_height, bg=self.bg_color)
        self._build_scene(is_reload=True)

    # ==========================================
    # Loading Screen, Background, Navigation & Launch Helpers
    # ==========================================
    def create_loading_screen(self):
        """Draws the progress bar vector elements onto the canvas."""
        if not self.show_loading:
            return
        y_center = 60 if self.loading_position == "top" else (self.screen_height - 60 if self.loading_position == "bottom" else self.screen_height // 2)
        x_center = self.screen_width // 2
        x1, y1 = x_center - (self.loading_width // 2), y_center - (self.loading_height // 2)
        x2, y2 = x_center + (self.loading_width // 2), y_center + (self.loading_height // 2)

        self.loading_items.append(self.canvas.create_rectangle(x1, y1, x2, y2, outline=self.loading_border_color, width=2))
        self.loading_bar_id = self.canvas.create_rectangle(x1 + 2, y1 + 2, x1 + 2, y2 - 2, fill=self.loading_bar_color, outline="")
        self.loading_items.append(self.loading_bar_id)

        init_txt = "Initializing... 0%" if (self.loading_percent_mode == "text" and self.loading_show_text) else ("Initializing..." if self.loading_show_text else "0%")
        self.loading_text_id = self.canvas.create_text(x_center, y_center, text=init_txt, fill=self.loading_text_color, font=self.loading_font, anchor="center")
        self.loading_items.append(self.loading_text_id)

        self.loading_side_pct_id = None
        if self.loading_percent_mode in ("left", "right"):
            pct_x = x1 - 40 if self.loading_percent_mode == "left" else x2 + 40
            self.loading_side_pct_id = self.canvas.create_text(pct_x, y_center, text="0%", fill=self.loading_text_color, font=self.loading_font, anchor="center")
            self.loading_items.append(self.loading_side_pct_id)
        self.root.update_idletasks()

    def update_loading_progress(self, current_step, total_steps, label_msg):
        """Updates the progress bar fill width and text percentage."""
        if not self.show_loading or not self.loading_bar_id:
            return
        ratio = clamp(current_step / float(total_steps), 0.0, 1.0)
        pct_str = f"{int(ratio * 100)}%"
        y_center = 60 if self.loading_position == "top" else (self.screen_height - 60 if self.loading_position == "bottom" else self.screen_height // 2)
        x1 = (self.screen_width // 2) - (self.loading_width // 2)
        max_fill_w = self.loading_width - 4

        if self.loading_style == 1:
            segments = 20
            fill_w = int(int(ratio * segments) * (max_fill_w / float(segments)))
        else:
            fill_w = int(ratio * max_fill_w)

        y1, y2 = y_center - (self.loading_height // 2), y_center + (self.loading_height // 2)
        self.canvas.coords(self.loading_bar_id, x1 + 2, y1 + 2, x1 + 2 + fill_w, y2 - 2)

        full_text = f"{label_msg}... {pct_str}" if (self.loading_show_text and self.loading_percent_mode == "text") else (f"{label_msg}..." if self.loading_show_text else (pct_str if self.loading_percent_mode == "text" else ""))
        self.canvas.itemconfig(self.loading_text_id, text=full_text)
        if self.loading_side_pct_id:
            self.canvas.itemconfig(self.loading_side_pct_id, text=pct_str)
        self.root.update_idletasks()

    def preload_backgrounds(self):
        """Pre-caches global and hover wallpapers along with cross-fade transition frames."""
        bg_paths = set()
        if self.default_bg_path:
            bg_paths.add(self.default_bg_path)
        for sec, data in self.raw_json_data.items():
            if sec != "SETTINGS" and isinstance(data, dict):
                hover_p = resolve_path(str(get_json_val(data, ["bg_hover"], "")))
                if hover_p:
                    bg_paths.add(hover_p)

        for path in bg_paths:
            if os.path.exists(path):
                img_pil = self.load_image_pil(path, self.screen_width, self.screen_height, keep_aspect=self.bg_keep_aspect_ratio)
                if img_pil:
                    self.bg_pil_cache[path] = img_pil
                    self.bg_tk_cache[path] = ImageTk.PhotoImage(img_pil)

        if self.bg_fade_duration > 0 and self.bg_fade_steps > 1:
            for p1 in bg_paths:
                for p2 in bg_paths:
                    if p1 != p2 and p1 in self.bg_pil_cache and p2 in self.bg_pil_cache:
                        frames = [
                            ImageTk.PhotoImage(Image.blend(self.bg_pil_cache[p1], self.bg_pil_cache[p2], step / float(self.bg_fade_steps)))
                            for step in range(1, self.bg_fade_steps + 1)
                        ]
                        self.bg_fade_cache[(p1, p2)] = frames

    def load_image_pil(self, path, target_w, target_h, keep_aspect=False):
        """Loads and scales a wallpaper image with optional aspect ratio preservation."""
        if not path or not os.path.exists(path):
            return None
        img = Image.open(path).convert("RGB")
        if not keep_aspect:
            self.bg_offset_x = 0
            self.bg_offset_y = 0
            return img.resize((target_w, target_h), Image.Resampling.LANCZOS)

        orig_w, orig_h = img.size
        ratio = min(target_w / orig_w, target_h / orig_h)
        new_w, new_h = max(1, int(orig_w * ratio)), max(1, int(orig_h * ratio))
        resized = img.resize((new_w, new_h), Image.Resampling.LANCZOS)
        final_bg = Image.new("RGB", (target_w, target_h), self.bg_color_rgb_tuple)
        self.bg_offset_x = (target_w - new_w) // 2
        self.bg_offset_y = (target_h - new_h) // 2
        final_bg.paste(resized, (self.bg_offset_x, self.bg_offset_y))
        return final_bg

    def set_background(self, img_path, force_instant=False):
        """Transitions smoothly or instantaneously to the target wallpaper."""
        self.canvas.itemconfig(self.bg_error_item, text="")
        if not img_path or not os.path.exists(img_path):
            if img_path and self.show_errors:
                self.canvas.itemconfig(self.bg_error_item, text=f"Error: Background not found -> {img_path}")
            if self.fade_job:
                self.root.after_cancel(self.fade_job)
                self.fade_job = None
            if self.bg_item:
                self.canvas.delete(self.bg_item)
                self.bg_item = None
            self.current_bg_path = None
            self.current_bg_pil = None
            return

        if self.current_bg_path == img_path and not force_instant and self.bg_item:
            return

        if self.fade_job:
            self.root.after_cancel(self.fade_job)
            self.fade_job = None

        old_path, start_pil = self.current_bg_path, self.current_bg_pil
        self.current_bg_path = img_path
        new_bg_pil = self.bg_pil_cache.get(img_path)
        if not new_bg_pil:
            new_bg_pil = self.load_image_pil(img_path, self.screen_width, self.screen_height, keep_aspect=self.bg_keep_aspect_ratio)
            if new_bg_pil:
                self.bg_pil_cache[img_path] = new_bg_pil
                self.bg_tk_cache[img_path] = ImageTk.PhotoImage(new_bg_pil)

        if not new_bg_pil:
            return

        if force_instant or self.bg_fade_duration <= 0 or not start_pil:
            self.current_bg_pil = new_bg_pil
            tk_img = self.bg_tk_cache[img_path]
            self.active_tk_image = tk_img
            if self.bg_item:
                self.canvas.itemconfig(self.bg_item, image=tk_img)
            else:
                self.bg_item = self.canvas.create_image(0, 0, image=tk_img, anchor="nw")
            self.canvas.tag_lower(self.bg_item)
            return

        fade_frames = self.bg_fade_cache.get((old_path, img_path))
        step_delay = max(10, self.bg_fade_duration // max(1, self.bg_fade_steps))

        if fade_frames:
            def play_cached(idx):
                if idx < len(fade_frames):
                    self.active_tk_image = fade_frames[idx]
                    self.canvas.itemconfig(self.bg_item, image=fade_frames[idx])
                    self.fade_job = self.root.after(step_delay, lambda: play_cached(idx + 1))
                else:
                    self.active_tk_image = self.bg_tk_cache[img_path]
                    self.canvas.itemconfig(self.bg_item, image=self.active_tk_image)
                    self.current_bg_pil = new_bg_pil
                    self.fade_job = None
            play_cached(0)
        else:
            def play_dynamic(step):
                blended = Image.blend(start_pil, new_bg_pil, step / float(self.bg_fade_steps))
                self.active_tk_image = ImageTk.PhotoImage(blended)
                self.canvas.itemconfig(self.bg_item, image=self.active_tk_image)
                if step < self.bg_fade_steps:
                    self.fade_job = self.root.after(step_delay, lambda: play_dynamic(step + 1))
                else:
                    self.active_tk_image = self.bg_tk_cache[img_path]
                    self.canvas.itemconfig(self.bg_item, image=self.active_tk_image)
                    self.current_bg_pil = new_bg_pil
                    self.fade_job = None
            play_dynamic(1)

    def get_calculated_dimensions(self, path, cfg_w, cfg_h, keep_ratio, auto_resize):
        """Computes final scaled pixel dimensions for a button logo."""
        if not auto_resize:
            return cfg_w, cfg_h
        if path and os.path.exists(path):
            with Image.open(path) as img:
                orig_w, orig_h = img.size
            if keep_ratio:
                base_w, base_h = int(cfg_h * (orig_w / orig_h)), cfg_h
            else:
                base_w, base_h = cfg_w, cfg_h
        else:
            base_w, base_h = cfg_w, cfg_h

        if keep_ratio:
            return max(1, int(base_w * self.scale_uniform)), max(1, int(base_h * self.scale_uniform))

        return max(1, int(base_w * self.scale_x)), max(1, int(base_h * self.scale_y))

    def create_missing_logo_placeholder(self, x, y, w, h, raw_logo_path, group_tag):
        """Creates an invisible hit area and optional error text when a logo asset is missing."""
        rect_item = self.canvas.create_rectangle(x, y, x + w, y + h, fill="", outline="", width=0, tags=group_tag)
        text_item = None
        if self.show_errors:
            text_item = self.canvas.create_text(
                x + (w // 2), y + (h // 2),
                text=f"[Missing Logo]\n{raw_logo_path or 'Not specified'}",
                fill=self.error_color, font=self.error_font, justify="center", anchor="center", tags=group_tag
            )
        return rect_item, text_item

    def deselect_all(self):
        """Triggers leave state on all buttons and resets keyboard focus index."""
        for nav_data in self.nav_items:
            nav_data["leave"]()
        self.selected_nav_index = -1

    def navigate_keyboard(self, direction):
        """Cycles selection focus across interactive buttons via arrow keys."""
        if not self.nav_items:
            return
        cur = self.selected_nav_index
        self.deselect_all()
        self.selected_nav_index = (0 if direction > 0 else len(self.nav_items) - 1) if cur == -1 else ((cur + direction) % len(self.nav_items))
        self.nav_items[self.selected_nav_index]["enter"]()

    def trigger_selected_action(self):
        """Executes the click callback of the currently keyboard-selected button."""
        if 0 <= self.selected_nav_index < len(self.nav_items):
            self.nav_items[self.selected_nav_index]["click"]()

    def launch_game(self, exe_path, raw_exe_path, exe_args=""):
        """Launches the target executable process and restores or closes the launcher."""
        self.canvas.itemconfig(self.exe_error_item, text="")
        if not exe_path or not os.path.exists(exe_path):
            if self.show_errors:
                self.canvas.itemconfig(self.exe_error_item, text=f"Error: Executable not found -> {raw_exe_path or 'Not specified'}")
            return

        try:
            working_dir = os.path.dirname(exe_path)
            self.root.withdraw()
            cmd = [exe_path] + (shlex.split(exe_args, posix=(os.name != "nt")) if exe_args.strip() else [])
            subprocess.run(cmd, cwd=working_dir)

            if self.close_on_launch:
                self.quit_app()
            else:
                if self.mosaic_mode <= 0:
                    self.set_background(self.default_bg_path, force_instant=True)
                self.root.deiconify()
        except Exception as e:
            self.root.deiconify()
            if self.show_errors:
                self.canvas.itemconfig(self.exe_error_item, text=f"Error during launch: {str(e)}")

    def quit_app(self):
        """Cleanly hides the window and terminates the process."""
        try:
            self.root.withdraw()
        except Exception:
            pass
        os._exit(0)


# ==========================================
# Main Execution Entry Point
# ==========================================
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Bazooktail Customizable Game Launcher")
    parser.add_argument("-f", "--config", default="Launcher.json", help="Path to the configuration file (.json)")
    args = parser.parse_args()

    root = tk.Tk()
    app = LauncherApp(root, cfg_filename=args.config)
    root.mainloop()