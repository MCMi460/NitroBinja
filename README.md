# NitroBinja

*"nitrobinja is pretty cool"* - An unwitting attestor ([@spotlightishere](https://github.com/spotlightishere))

## What is this?

NitroBinja is a robust [Binary Ninja](https://binary.ninja/) plugin and Python pseudo-library for Nintendo DS game ROMs.

## How do I install it?

Download this repository's source and place it in a folder named `NitroBinja` in whichever of the following directories applies to you:

Windows: `%APPDATA%\Binary Ninja\plugins\`  
macOS: `~/Library/Application Support/Binary Ninja/plugins/`  
Linux: `~/.binaryninja/plugins/`  

(You can also open this folder in Binary Ninja from the toolbar: **Plugins -> Open Plugin Folder...**)

## How do I use it?

Open the Command Palette and choose `NitroBinja - New NDS Workshop`. Then, select your ROM, and NitroBinja will expand and decompress it for you.

NitroBinja automatically opens up the ARM7 and ARM9 modules, but you can open any of the available overlays by entering the command palette and choosing `NitroBinja - Open module in Workshop`.

## To-Do

- Shared type library, symbols, etc.
- Convenient cross-overlay static analysis
- Integrated debugger support w/ DeSmuMe and melonDS
    - Automatically fix cross-overlay references during dynamic analysis

## Credits

- [Binary Ninja docs](https://docs.binary.ninja/dev/plugins.html)
- [no$gba](https://problemkaputt.de/gbatek-ds-cartridges-encryption-firmware.htm)
