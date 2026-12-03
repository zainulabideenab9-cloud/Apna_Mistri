/// Runtime configuration for the Apna Mistri TCP backend.
class AppConfig {
  const AppConfig({
    this.host = defaultHost,
    this.port = defaultPort,
    this.requestTimeout = const Duration(seconds: 15),
    this.connectTimeout = const Duration(seconds: 10),
  });

  /// Android emulator loopback address for the development host machine.
  static const String defaultHost = '10.0.2.2';
  static const int defaultPort = 8765;

  final String host;
  final int port;
  final Duration requestTimeout;
  final Duration connectTimeout;
}
