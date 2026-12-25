Auto Addon Injector v5.0 - Minecraft Bedrock
============================================

QUICK START
-----------
Double-click START.vbs  <-- opens the app with NO console window.
(START_WATCHER.bat also works; START_CONSOLE.bat keeps the console
 open so you can read errors if the app fails to start.)

Drag .mcpack / .mcaddon / .zip files onto the Drop Zone in the GUI.

TIP: to make the app open with no console when you double-click the
.py file itself, rename it to auto_addon_injector.pyw

LOCKER V2
---------
Pack Builder keeps the original Obfuscator V1 and adds Locker V2.
Locker V2 is selected by default: VM ALL + encrypted strings +
javascript-obfuscator + JSON minification. Node.js and npm are required;
dependencies are installed on first use. TypeScript files are skipped.

PROFILES
--------
Save the current set of addons as a named profile.
Switch between profiles with one click.

MOVING TO ANOTHER COMPUTER
---------------------------
Recommended: run `python build_portable.py` and copy the generated
AutoAddonInjector.bat. It embeds both the Python app and locker_src.
For a folder-based copy, keep auto_addon_injector.py and locker_src/
together.
