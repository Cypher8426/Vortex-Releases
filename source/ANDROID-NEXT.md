# Android 7.3.4: what is left

Done: source/android.html has the 7.3.x screens (start screen, mode switcher, location sharing,
hold-and-drag contacts, KB/s, refresh). Tested only in a simulated phone browser.

Not done (build.py does not do these yet):
- AndroidManifest: add ACCESS_FINE_LOCATION and ACCESS_COARSE_LOCATION.
- smali: WebView geolocation on, onGeolocationPermissionsShowPrompt, runtime location request.
- smali: open whatsapp: and sms: links (and wa.me) with an intent.
- versionCode: raise it above the 7.2.2 one.
- Then: python3 source/build.py 7.3.4 --android-only --ks <key file> --pw <password>
  Needs apktool, zipalign, apksigner, aapt.
- Verify the signer certificate matches the published app before publishing.
