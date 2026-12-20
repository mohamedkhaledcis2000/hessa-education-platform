# HESSA mobile app (Flutter)

One app for **students, parents and teachers**, in Arabic (RTL) and English,
following the HESSA designs.

| Role | Tabs |
| --- | --- |
| Student | Home · Tasks (submit text or a photo) · Schedule · Profile |
| Parent | Home (switch between children) · Tasks status · Attendance · Fees · Profile |
| Teacher | Today's sessions (one-tap attendance) · Tasks (post, grade with feedback) · Schedule · Profile |
| Owner / reception | Key numbers and today's sessions (full tools are on the web dashboard) |

Sign-in follows the designs: **choose language → mobile number → 6-digit code
on WhatsApp → choose account** (one number can be a parent and a teacher at the
same time). Email/username + password sign-in is also available.

## Run it

Requires Flutter 3.27 or newer.

```bash
cd mobile
# once: generate the Android/iOS project files and add the permissions
flutter create --platforms=android,ios --org com.hessa --project-name hessa .
python3 tool/setup_platforms.py

flutter pub get
flutter run --dart-define=API_URL=http://10.0.2.2:8000     # Android emulator → local backend
```

For a phone on the same Wi-Fi, use your computer's IP instead of `10.0.2.2`.
For release builds, always point `API_URL` at the **HTTPS** address of the API:

```bash
flutter build apk --release --dart-define=API_URL=https://api.your-center.com
```

While the backend runs with `DJANGO_DEBUG=true` and no WhatsApp keys, the
sign-in code is printed in the backend log, so you can test without WhatsApp.

## Security

- Tokens are stored with `flutter_secure_storage` (Android Keystore / iOS Keychain), never in plain preferences.
- Access tokens last 15 minutes and are refreshed automatically; sign-out blacklists the refresh token on the server.
- Plain HTTP is allowed only in Android **debug** builds (for local development).
- All data access rules are enforced by the API; the app only shows what the server returns for the signed-in role.

## Tests

```bash
flutter analyze
flutter test
```

These also run on GitHub Actions on every push, followed by an Android build.
