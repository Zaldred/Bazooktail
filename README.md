# Bazooktail

A open-source, lightweight, customizable, 60-FPS Python/Tkinter executable launcher featuring dynamic background layouts and real-time shader-like logo animations.

## 🚀 Bazooktail : Create your Launcher with your own Ingredients !

Bazooktail is the fusion of `Bazooka` (because it's a launcher) and `Cocktail` (because you can mix ingredients).

![Launcher Preview](assets/Preview_Mosaic1.jpg)

## 🍹 The Proof of Concept

The idea came from a discussion I had with one of my friends on Discord about playing windows games in WINE via Batocera. He told me he couldn't run the expansion of one of his games from within the main game. As we all know, some games, especially older ones, have separate executables to run from the game installation folder.\
Mods and other custom modifications did exist to solve this minor problem but the seed was planted in my mind.\
So I decided to create a very simple fullscreen launcher as Proof of Concept and handed it over to my friend. He loved it and wanted more !
This is, in a nutshell, how Bazooktail was born.


## ✨ Key Features

### 🎮 Bazooktail : The Actual Launcher
- **Dynamic Background Mosaics:** Split your screen across active games using layouts such as a **Pie** or a **Donut**, **Parallel Bands** or **Matrix Grid** with customizable polygon containers, area priorities, automatic edge detection, and per-slice configuration.
- **60-FPS Visual Effects Engine:** All effects applied to your logos are based on a 60-FPS cycle to allow synchronized animation loops.
- **Featured Effects:**
  - **Geometry & Motion:** 3 effects affecting the movement of your logos.
    - *Pulse/Scale* : *Throbbing*, *Breathing* and *Heartbeating*.
    - *Oscillation* : Partial *Rotation* with optional full *Spin* physics.
    - *Vibration* : The classic *Jitter* effect.
      <table>
        <tr>
          <th align="center">Pulse / Scale</th>
          <th align="center">Oscillation</th>
          <th align="center">Vibration</th>
        </tr>
        <tr>
          <td align="center" valign="middle" width="33%">
            <img src="assets/Preview_Pulse1.gif" alt="Pulse Effect" />
          </td>
          <td align="center" valign="middle" width="33%">
            <img src="assets/Preview_Rotation1.gif" alt="Rotation Effect" />
          </td>
          <td align="center" valign="middle" width="33%">
            <img src="assets/Preview_Vibration1.gif" alt="Vibration Effect" />
          </td>
        </tr>
      </table>
  - **Colorization & Light:** 5 effects affecting the coloring of your logos.
    - *Brightness/Darkness*, *Saturation/Greyscale*, *Inversion/Solarize* and *Hue* change the actual colors of your logos.
      <table>
        <tr>
          <th align="center">Darkness</th>
          <th align="center">Neon</th>
          <th align="center">Inversion</th>
          <th align="center">Hue</th>
        </tr>
        <tr>
          <td align="center" valign="middle" width="25%">
            <img src="assets/Preview_Luminosity1.gif" alt="Luminosity Effect" />
          </td>
          <td align="center" valign="middle" width="25%">
            <img src="assets/Preview_Neon1.gif" alt="Saturation Effect" />
          </td>
          <td align="center" valign="middle" width="25%">
            <img src="assets/Preview_Inversion1.gif" alt="Inversion Effect" />
          </td>
          <td align="center" valign="middle" width="25%">
            <img src="assets/Preview_Hue1.gif" alt="Hue Effect" />
          </td>
        </tr>
      </table>
    - *Glow* : Adds a glowing light around your logos.
      <table>
        <tr>
          <th align="center">Glow (Double)</th>
        </tr>
        <tr>
          <td align="center" valign="middle" width="30%">
            <img src="assets/Preview_Glow1.gif" alt="Glow Effect" />
          </td>
        </tr>
      </table>
  - **Interference & Corruption:** 3 effects affecting the integrity of your logos.
    - *TV Static Noise* : The classic signal loss on your TV from the old days.
    - *Slice Distortion* : Slices of the logo being shifted, usually combined with the chromatic aberration for digital interferences.
    - *Chromatic Aberration* : available with Red/Cyan, Green/Magenta, Blue/Yellow or RGB Tri-Split coloring.
      <table>
        <tr>
          <th align="center">TV Noise</th>
          <th align="center">Glitch : Slicing & Chromatic Aberration combined</th>
        </tr>
        <tr>
          <td align="center" valign="middle" width="50%">
            <img src="assets/Preview_TVNoise1.gif" alt="TV Noise Effect" />
          </td>
          <td align="center" valign="middle" width="50%">
            <img src="assets/Preview_Glitch1.gif" alt="Glitch Effect" />
          </td>
        </tr>
      </table>
  - **Extra Effects:** Other special effects which can be added to your logos.
    - *Outer Lining* : Geometric outer frames including Rectangle, Ellipse, Diamond and even the actual silhouette.
      <table>
        <tr>
          <th align="center">Rectangle</th>
          <th align="center">Silhouette</th>
        </tr>
        <tr>
          <td align="center" valign="middle" width="50%">
            <img src="assets/Preview_Rectangle1.gif" alt="Rectangle" />
          </td>
          <td align="center" valign="middle" width="50%">
            <img src="assets/Preview_Silhouette1.gif" alt="Silhouette" />
          </td>
        </tr>
      </table>
    - *Target Routing Matrix:* Some sort of "Mixer" to apply active effects independently to your *Logo* or the *Contour* or both *Merged* into one.
- **Full Controller, Keyboard and/or Mouse Navigation:** Navigate with arrow keys, launch with `Enter`, exit with `Esc`, and hot-reload changes on the fly with `F5`.

### 🛠️ Bazooktailor : The Studio Configurator
- **Live Positioning Canvas:** Drag, resize, rotate, and frame logos and mosaic slices directly on the preview canvas with mouse & keyboard shortcuts.
- **Real-Time 60-FPS Effects Previews:** Preview animations on dark/light backgrounds.
- **GIF Export:** The logos animations can be exported into a GIF file.
- **JSON config format:** Each config is saved in the JSON format and can be used as a parameter, allowing multiple files to be saved and used.

---

## 📦 Installation & Quick Start

1. **How to use it:**
  Simply download the latest release and extract it somewhere meaningful; usually inside your game directory.\
  Make sure the "assets" folder is present as this is where your images are being used from.

## 💻 Compatibility & Requirements

**Bazooktail** is specifically designed to be lightweight and compatible with **Windows 10/11** (and **Wine** equivalent prefixes).\
If you need a Windows 7 compatible version, let me know.

* **Running from Source:**
  * **Python:** `3.14`.
  * **Dependencies:** `Pillow>=9.5.0,<11.0.0` (Tkinter is included with standard Python).

> **Wine** For optimal performance under Wine, set the Wine prefix Windows version to **Windows 10** via `winecfg`.
  * If you're planning on using `Bazooktailor` in Wine, you might want to install the **corefonts** prefix for best experience.
  * Keeping `Close on Launch` disabled is recommended if you're running Bazooktail inside a Wine prefix or bottle via Batocera.

---

## 🎮 Controls & Shortcuts

| Input | Launcher | Configurator |
| :--- | :--- | :--- |
| **Arrow Keys** | Navigate between buttons | Move selected Logo / Mosaic Slice (`1 px`) |
| **Enter** | Launch assigned app / action | — |
| **F5** | Hot-reload with assigned json file | — |
| **Left-Click** | Launch button | Select Logo / Mosaic Slice (+ `ALT` = Select Anchor) |
| **Left-Click + Drag** | — | Move Logo / Pan Mosaic Slice (+ `ALT` = Move Anchor) |
| **Left-Click + Wheel** | — | Resize Logo / Zoom Mosaic Slice (+ `ALT` = Hub Size) |
| **CTRL + Wheel** | — | Rotate selected Logo / Mosaic Slice (+ `ALT` = Split Angle) |
| **Esc** | Quit Launcher | — |

---

## 😎 Thanks & Credits

Bazooktail & Bazooktailor created by **Zaldred**

A big *Thank you bro* to my friend **Tempel Ov Death** for planting the seed and for acknowledging the Proof of Concept.\
I'd like to thank the **Batocera Team** for their work and **Snapouille** for his Batocera Theme.

---

## 📜 License & Terms of Use

This project is **free and open-source** for personal, educational, and non-commercial community use under the **Creative Commons Attribution-NonCommercial-ShareAlike 4.0 International (CC BY-NC-SA 4.0)** license.

* ✅ **Free Use & Modification:** You are free to download, use, modify, and redistribute the source code or compiled executables **for free**, provided you **credit the original author** and keep any derivative works under the same license.
* ❌ **Commercial Use & Resale:** Selling this software, bundling it into paid products, or using it for commercial purposes is **strictly prohibited without prior written consent** from the author. If you wish to use or distribute this software commercially, please contact the author to request explicit permission.
