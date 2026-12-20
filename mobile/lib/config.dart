/// Address of the Django API. Set it when building:
///   flutter run --dart-define=API_URL=https://api.your-center.com
/// The Android emulator reaches the computer's localhost at 10.0.2.2.
const String apiBaseUrl = String.fromEnvironment(
  'API_URL',
  defaultValue: 'http://10.0.2.2:8000',
);
