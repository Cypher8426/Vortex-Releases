# Vortex: notes for any Claude session

My study app (Windows + Android). Talk casually, short and direct. Do the work, don't stall.

## Code
- source/desktop.html = Windows UI, source/android.html = phone UI. Edit both when a change applies to both.
- source/build.py builds the next version from the latest published .exe/.apk (read it first).
  Android needs apktool zipalign apksigner aapt (apt-get). Windows minify needs: npm i terser clean-css
- Original Go/Java source is missing: backend changes mean patching the binary/smali.
- Unfinished Android work: source/ANDROID-NEXT.md (delete it once done).

## Releasing
- Publish every version to this repo (desktop/ or android/ + versions.json). I update inside the app;
  don't send me exe files. Same version number on both. Never replace old version folders.
- UI should look good without me asking.
- Say clearly what was tested and what wasn't.

## Secrets
- This repo is PUBLIC. Never commit the signing key, its password, my memo or any token.
- Signing key: vortex.keystore (I attach it), alias vortex. Never make a new key.
  Certificate SHA-256: 65afe290fc47e4934e375bd7c265b0472b8149e5cc3576a92772eac8f6781c1c
- Version numbers must stay 5 characters (build.py requires it): after 7.3.9 comes 7.4.0, not 7.3.10.
