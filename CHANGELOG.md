# Change Log
## v1.0.0
### Official release on GitHub.
- FEATURES
	- Added a Target Mixer to choose what will get the effects.
	- Added an feature to position, resize and rotate the logos in the Global Preview.
	- Changed the config format to JSON instead of INI.
	- Added a background mosaic feature to display all backgrounds into portions.
	- Changed the animation rendering to use a static 60 FPS cycle for synchronized effect combinations.
	- Added a Export to GIF feature.
- EFFECTS 
	- Seperated the Glitch effect into two separate effects (Slicing and Chromatic Aberration).
	- Changed the Brightness effect to control both Darkness and Brightness.
	- Changed the Neon effect to control both Greyscale and Saturation.
	- Added the Inversion effect controling both Inversion and Solarization.
	- Added the Hue effect controling the full color spectrum.
	- Added a secondary color for the Glow effect.
	- Added a RGB color parameter for the TV Noise effect.
	- Changed the Outer Line effect to be a separate effect target.
	- Added the Rectangle, Circle, Diamond and Silhouette shapes for the Outer Line effect.
- OPTIONS
	- Added a Spin option in the Rotation effect if frequency = 0.
	- Added an option to rotate the button logos and the background images in mosaic mode.
	- Added an option to change the order of the buttons.
- UPDATE
	- Updated the Launcher accordingly.

## v0.1.4
- FEATURES
 	- Added a feature to add a customizable loading bar.
 	- Added a loading bar during config file loading.
	- Added a visual queue for when Preview prerendering is ready.
	- Added a feature to customize the error messages (missing images or executables).
	- Added a Refresh by F5 feature.
  	- Added a preview feature with a visual queue for when Preview prerendering is ready
	- Grouped effects of same type into separate tabs in the Configurator.
- EFFECTS
	- Added Neon (Color Saturation) effect.
	- Added Outer Line effect, which can have the logo's effects applied to.
	- Updated the Pulse effect into 5 modes (Disabled, Fixed, PulseUp, PulseDown, PulseBoth and Heartbeat).
- OPTIONS
	- Added an option to hide a button without removing the settings.
	- Added an option to customize the Launcher's window title and version.
	- Added an option to auto-scale the logo based on window/screen settings.
	- Added an option to customize the Button Section Tags
	- Added an option to use a virtual resolution the background and logos settings can be based on.
- BUG FIXES
	- Fixed a crash during the config file loading in the Configurator.
	- Fixed a crash during preview prerendering in the configurator.
	- Fixed a crash when Configurator is closed during preloading.
- UPDATE
	- Updated the Launcher accordingly.

## v0.1.3
- EFFECTS
	- Replaced the static Scale effect with an animated Pulse effect.
- BUG FIXES
	-  Fixed a bug where effects were ignored when re-hovering the same logo.
- UPDATE
	- Updated the Launcher accordingly.

## v0.1.2
### Birth of the Configurator
- FEATURES
	- Added keyboard and controller navigation in the Launcher.
	- Added a separate Configuration Interface.
- EFFECTS
	- Fixed hover effect persistence when using multiple navigation methods.
- BUG FIXES
	- Fixed a bug when rgb values are missing.
	- Fixed a bug when config parameters have leading spaces.

## v0.1.1
- FEATURES
	- Changed to pre-rendered animations for smoother transitions and effects.

## v0.1.0
### First steps into animated effects.
- EFFECTS
	- Added Animated Rotation, Glow, Glitch, TV Static and Vibration effects.

## v0.0.9
### First usable Proof of Concept alpha version.
- CONCEPT
   - Proof of Concept with fixed Scaling, Rotation and Brightness effects using the INI format.
