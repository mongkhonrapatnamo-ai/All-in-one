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

CALLING IT FROM ANOTHER TOOL (one-shot, no GUI)
-----------------------------------------------
  python auto_addon_injector.py --add MyAddon.mcaddon
      copy the file into addon/, inject it into World/,
      export Map/World.mcworld, then exit.
  python auto_addon_injector.py --once
      scan addon/ once and exit (no GUI, no polling loop).
  python auto_addon_injector.py --play [--close-mc]
      open Map/World.mcworld -> Minecraft imports the world.
  Combine them:  --add X.mcaddon --play --close-mc
      pack in, then jump straight into the game.

  Wardrobe Studio (Auto Clothes) uses this: its green
  "Save & Build Addon" button packs the wardrobe addon,
  injects it here, and launches the game.


PROFILES
--------
Save the current set of addons as a named profile.
Switch between profiles with one click.

MOVING TO ANOTHER COMPUTER
---------------------------
Copy ONLY auto_addon_injector.py to any folder.
Run it -- everything is created automatically.
