# Single APK

Apna Mistri ships as a single Android APK built from one Flutter entry point:
`android_app/lib/main.dart`.

## Entry point and role selection

`main()` initializes Flutter bindings and runs `ApnaMistriApp`. The app first
shows the role selection screen with the Apna Mistri name, the
"Trusted home services" tagline, and a "Continue as" choice between
Customer and Worker.

- Customer opens the existing `CustomerApp` customer experience.
- Worker opens the existing `WorkerApp` worker experience.

The selected role replaces the role selection screen at the app root, so the
customer and worker `MaterialApp` widgets are never nested inside another
`MaterialApp`.

## Backend

The existing backend configuration is preserved. The app continues to use
backend host `132.226.191.137` on port `5050`.

## Build

Build the release APK from the `android_app` directory:

```bash
flutter build apk --release -t lib/main.dart
```

The generated APK is written to:

```text
android_app/build/app/outputs/flutter-apk/app-release.apk
```

## GitHub Actions

The `Build Apna Mistri APK` workflow builds the same single entry point and
uploads the release APK as the GitHub Actions artifact `apna-mistri-apk`.
