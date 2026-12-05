import 'package:apna_mistri/core/network/api_client.dart';
import 'package:apna_mistri/core/network/tcp_client.dart';
import 'package:apna_mistri/core/session/session_store.dart';
import 'package:apna_mistri/main.dart';
import 'package:flutter_test/flutter_test.dart';

class FakeTransport implements RequestTransport {
  final List<Map<String, Object?>> requests = <Map<String, Object?>>[];

  @override
  Stream<Map<String, Object?>> get events =>
      Stream<Map<String, Object?>>.empty();

  @override
  Future<Map<String, Object?>> send(
    Map<String, Object?> request, {
    Duration? timeout,
  }) async {
    requests.add(request);
    return <String, Object?>{'ok': true, 'data': <String, Object?>{}};
  }

  @override
  Future<void> close() async {}
}

class MemorySessionStore implements SessionStore {
  String? _token;

  @override
  Future<String?> readToken() async => _token;

  @override
  Future<void> writeToken(String token) async {
    _token = token;
  }

  @override
  Future<void> clear() async {
    _token = null;
  }
}

void main() {
  testWidgets('Customer selection opens customer sign-in', (tester) async {
    await tester.pumpWidget(
      ApnaMistriApp(
        customerApiClient: ApiClient(FakeTransport()),
        customerSessionStore: MemorySessionStore(),
      ),
    );

    expect(find.text('Apna Mistri'), findsOneWidget);
    expect(find.text('Trusted home services'), findsOneWidget);
    expect(find.text('Continue as'), findsOneWidget);

    await tester.tap(find.text('Customer'));
    await tester.pumpAndSettle();

    expect(find.text('Welcome back'), findsOneWidget);
    expect(find.text('Sign in to find trusted home services.'), findsOneWidget);
  });

  testWidgets('Worker selection opens worker sign-in', (tester) async {
    await tester.pumpWidget(
      ApnaMistriApp(
        workerApiClient: ApiClient(FakeTransport()),
        workerSessionStore: MemorySessionStore(),
      ),
    );

    expect(find.text('Apna Mistri'), findsOneWidget);
    expect(find.text('Trusted home services'), findsOneWidget);
    expect(find.text('Continue as'), findsOneWidget);

    await tester.tap(find.text('Worker'));
    await tester.pumpAndSettle();

    expect(find.text('Worker Sign In'), findsOneWidget);
    expect(find.text('Apna Mistri Worker'), findsOneWidget);
  });
}
