# Apna Mistri — Android Release Configuration

## Prerequisites

Install and configure:

- Flutter **3.38.5**
- JDK **17**
- Android SDK Platform **35**
- Android SDK Build-Tools **35**

The Flutter Android scaffold already exists. Its namespace and application ID
are `pk.apnamistri.apna_mistri`, and its activity is
`android/app/src/main/kotlin/pk/apnamistri/apna_mistri/MainActivity.kt`.
The release configuration in this chunk preserves the standard Flutter
manifest structure and embedding metadata.

## Customer and worker release APKs

Run commands from the `android_app/` directory:

```bash
flutter pub get
flutter analyze
flutter test

flutter build apk --release -t lib/main_customer.dart
flutter build apk --release -t lib/main_worker.dart
```

The APK files are written under:

```text
build/app/outputs/flutter-apk/
```

The customer and worker applications are separate entry points. Build each
entry point explicitly so that the intended app shell is packaged.

## Install on an Android device

For a connected device with USB debugging enabled:

```bash
adb devices
adb install -r build/app/outputs/flutter-apk/app-release.apk
```

Flutter may produce the default `app-release.apk` filename for each build.
Copy or rename the first output before building the second if you need to keep
both APKs side by side; otherwise the second build can replace the first file.

Alternatively, copy the APK to the device and open it to install. Permit
installation from that source if Android asks.

## Connect to the Python backend

Start the Apna Mistri Python TCP server on the development computer and ensure
the phone and computer can reach each other over the same network. The app
connects to the configurable host and port in `AppConfig`; the stated defaults
are `127.0.0.1:5050`.

- **Android emulator:** use host `10.0.2.2` to reach the development computer's
  localhost.
- **Physical Android phone:** configure the server host as the computer's
  reachable **LAN IP address**, for example the address assigned to that PC
  by the local router. Do not use `127.0.0.1` on the phone: that points to the
  phone itself.
- Keep the backend listening on port `5050` unless the app's configured port
  is changed. Allow the port through the computer firewall on the trusted
  development network if required.

The manifest grants `INTERNET` permission. Cleartext traffic is enabled by
`usesCleartextTraffic` and `network_security_config.xml` because the demo
backend uses a raw TCP connection on a local/LAN network. This is a
development/demo setting, **not a production security posture**. Before
production, use an appropriately secured transport and tighten/remove the
cleartext allowance and network security configuration.

## Release signing

Until a release keystore is created and configured, Flutter release builds use
the project's current default/debug signing configuration. These APKs are
suitable for local testing, not for a production Play Store release.

1. Create and securely back up an upload/release keystore using the Android
   `keytool` utility.
2. Copy `android/key.properties.example` to `android/key.properties`.
3. Replace all placeholders with the actual keystore path, alias and passwords.
4. Configure the Android Gradle release signing block to load those properties
   and assign the release build type to that signing configuration.
5. Build and verify both release APKs, and keep the keystore and passwords in
   a secure backup.

Never commit `key.properties`, the keystore, or real signing secrets to source
control. The example file contains placeholders only. Restrict access to the
signing credentials and do not share them in chat, issue trackers or logs.

## Pre-release checklist

- [ ] `flutter analyze` completes with no errors.
- [ ] `flutter test` passes.
- [ ] Backend test suite passes (`python -m pytest` from `server/`).
- [ ] SRS acceptance tests pass (`python -m pytest -q tests/test_acceptance_criteria.py`
      from `server/`).
- [ ] Build the customer APK using `lib/main_customer.dart`.
- [ ] Build the worker APK using `lib/main_worker.dart`.
- [ ] Install and smoke-test both APKs on an emulator and a physical device.
- [ ] Confirm each device can reach the backend at the configured host and
      port, and verify login, booking and worker availability flows.
- [ ] Confirm release signing is configured with a private keystore before
      distributing a production build.
- [ ] Remove or restrict demo cleartext networking before production.

## Known limitations

- The price model remains untrained until sufficient real survey data is
  collected and validated. Synthetic development rows are not real market
  survey observations and must not be represented as such.
- Cleartext networking is enabled only to support the local/LAN demo server.
  It must be tightened for production.
- These files configure Android connectivity and document release steps; they
  do not create a production keystore or configure secret signing credentials.
