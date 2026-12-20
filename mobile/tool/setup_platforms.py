"""Add the permissions the app needs to the generated Android/iOS projects.

Run once after `flutter create` (see README):
    flutter create --platforms=android,ios --org com.hessa --project-name hessa .
    python3 tool/setup_platforms.py
"""
from pathlib import Path

root = Path(__file__).resolve().parent.parent


def patch(path, marker, insert_after, text):
    p = root / path
    if not p.exists():
        print(f"skip {path} (not generated)")
        return
    s = p.read_text()
    if marker in s:
        return
    s = s.replace(insert_after, insert_after + text, 1)
    p.write_text(s)
    print(f"patched {path}")


# Android: internet access in release builds (debug builds already have it).
patch(
    "android/app/src/main/AndroidManifest.xml",
    "android.permission.INTERNET",
    '<manifest xmlns:android="http://schemas.android.com/apk/res/android">',
    '\n    <uses-permission android:name="android.permission.INTERNET"/>',
)

# Android debug builds only: allow plain HTTP to a local development server.
patch(
    "android/app/src/debug/AndroidManifest.xml",
    "usesCleartextTraffic",
    '<manifest xmlns:android="http://schemas.android.com/apk/res/android">',
    '\n    <application android:usesCleartextTraffic="true"/>',
)

# iOS: explain why the app uses the camera and photos (homework photos).
patch(
    "ios/Runner/Info.plist",
    "NSCameraUsageDescription",
    "<dict>",
    "\n\t<key>NSCameraUsageDescription</key>\n\t<string>Take a photo of your homework to submit it.</string>"
    "\n\t<key>NSPhotoLibraryUsageDescription</key>\n\t<string>Choose a photo of your homework to submit it.</string>",
)

# `flutter create` adds a counter-app sample test; it does not apply to this app.
sample = root / "test" / "widget_test.dart"
if sample.exists() and "MyApp" in sample.read_text():
    sample.unlink()
    print("removed sample test/widget_test.dart")
