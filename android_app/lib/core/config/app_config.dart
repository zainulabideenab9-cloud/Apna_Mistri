/// Runtime configuration for the Apna Mistri TCP backend.
class AppConfig {
  const AppConfig({
    this.host = defaultHost,
    this.port = defaultPort,
    this.requestTimeout = const Duration(seconds: 15),
    this.connectTimeout = const Duration(seconds: 10),
  });

  /// Oracle production host for the Apna Mistri backend.
  static const String defaultHost = '132.226.191.137';
  static const int defaultPort = 5050;

  final String host;
  final int port;
  final Duration requestTimeout;
  final Duration connectTimeout;
}
