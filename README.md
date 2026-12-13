# Wallpaper Bridge

Browse Wallpaper Engine projects from a Windows PC in a phone browser over a trusted local network. Scan the QR code, search by title, adjust the horizontal crop and save a portrait JPEG. Video projects also support a silent three-second H.264 MP4 export.

## Windows setup

1. Install Python 3.11 with Tk support and add FFmpeg and FFprobe to PATH.
2. Open PowerShell in this directory and run `python -m pip install -r requirements.txt`.
3. Double-click Start.cmd or run `python bridge.py` to see startup errors.
4. Connect your phone to the same network and scan the QR code. If Windows prompts for network access, allow it only on a trusted private network.
5. Close the window to stop sharing. Each launch generates a new link.

The bridge checks common Steam library locations. For custom paths, set the WALLPAPER_STEAMAPPS environment variable to the steamapps directory before starting. To share your own JPG, PNG, MOV or MP4 files, create an Imports folder beside bridge.py and add them before launch.

## iPhone limitations

Touch and hold an image in Safari to save it to Photos, then select it in Settings → Wallpaper. Scene and web projects use a still from the project preview, which can be low resolution. The bridge does not render interactive projects or synchronize the active wallpaper automatically.

MP4 exports require separate conversion to a compatible Live Photo for [Lock Screen playback on wake](https://support.apple.com/en-us/120734). Continuous Home Screen animation is unsupported. Physical iPhone testing is pending.

## Privacy and testing

The gallery uses unencrypted HTTP. Anyone on the network with the link can view the library while sharing is active. Use trusted networks only and do not forward the port. The repository excludes imported media and dependencies.

Run `python check.py` on Windows with at least one video and one preview-only project installed to test the local server, image crops and clip conversion.

Independent project. No Wallpaper Engine software or Workshop assets are included.
