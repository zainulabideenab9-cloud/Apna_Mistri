import 'dart:async';
import 'dart:io';

import '../config/app_config.dart';
import 'message_codec.dart';

/// Minimal request transport consumed by [ApiClient].
abstract interface class RequestTransport {
  Future<Map<String, Object?>> send(
    Map<String, Object?> request, {
    Duration? timeout,
  });

  Stream<Map<String, Object?>> get events;

  Future<void> close();
}

/// TCP client for the backend's newline-delimited JSON protocol.
///
/// Requests are correlated by `request_id`. Server event envelopes are
/// delivered on [events] and never complete a pending request.
class TcpClient implements RequestTransport {
  TcpClient(this.config);

  final AppConfig config;
  final Map<String, Completer<Map<String, Object?>>> _pending = {};
  final StreamController<Map<String, Object?>> _events =
      StreamController<Map<String, Object?>>.broadcast();

  Socket? _socket;
  StreamSubscription<List<int>>? _socketSubscription;
  Future<void>? _connecting;
  final NdjsonDecoder _decoder = NdjsonDecoder();
  bool _closed = false;
  int _nextRequestId = 0;
  Future<void> _sendChain = Future<void>.value();

  @override
  Stream<Map<String, Object?>> get events => _events.stream;

  Future<void> _ensureConnected() async {
    if (_closed) {
      throw StateError('TCP client is closed.');
    }
    if (_socket != null) {
      return;
    }

    final existing = _connecting;
    if (existing != null) {
      await existing;
      return;
    }

    final connection = Socket.connect(
      config.host,
      config.port,
      timeout: config.connectTimeout,
    );
    _connecting = connection.then((socket) {
      if (_closed) {
        socket.destroy();
        throw StateError('TCP client was closed while connecting.');
      }
      _socket = socket;
      _decoder.reset();
      _socketSubscription = socket.listen(
        _onBytes,
        onError: _onSocketError,
        onDone: _onSocketDone,
        cancelOnError: true,
      );
    });

    try {
      await _connecting;
    } finally {
      _connecting = null;
    }
  }

  @override
  Future<Map<String, Object?>> send(
    Map<String, Object?> request, {
    Duration? timeout,
  }) {
    final result = _sendChain.then((_) => _sendNow(request, timeout: timeout));
    _sendChain = result.then<void>((_) {}, onError: (_) {});
    return result;
  }

  Future<Map<String, Object?>> _sendNow(
    Map<String, Object?> request, {
    Duration? timeout,
  }) async {
    await _ensureConnected();
    final socket = _socket;
    if (socket == null) {
      throw StateError('TCP connection is unavailable.');
    }

    final requestId =
        request['request_id']?.toString() ?? 'am-${++_nextRequestId}';
    final message = <String, Object?>{
      ...request,
      'request_id': requestId,
    };
    final completer = Completer<Map<String, Object?>>();
    _pending[requestId] = completer;

    try {
      socket.add(MessageCodec.encode(message));
      await socket.flush();
    } catch (error, stackTrace) {
      _pending.remove(requestId);
      if (!completer.isCompleted) {
        completer.completeError(error, stackTrace);
      }
      _dropSocket(error, stackTrace);
      rethrow;
    }

    return completer.future.timeout(
      timeout ?? config.requestTimeout,
      onTimeout: () {
        _pending.remove(requestId);
        throw TimeoutException('Request $requestId timed out.');
      },
    );
  }

  void _onBytes(List<int> bytes) {
    try {
      for (final message in _decoder.add(bytes)) {
        final event = MessageCodec.decodeEvent(message);
        if (event != null) {
          if (!_events.isClosed) {
            _events.add(event);
          }
          continue;
        }

        final requestId = message['request_id']?.toString();
        if (requestId == null) {
          continue;
        }
        final completer = _pending.remove(requestId);
        if (completer != null && !completer.isCompleted) {
          completer.complete(message);
        }
      }
    } catch (error, stackTrace) {
      _dropSocket(error, stackTrace);
    }
  }

  void _onSocketError(Object error, StackTrace stackTrace) {
    _dropSocket(error, stackTrace);
  }

  void _onSocketDone() {
    _dropSocket(const SocketException('Backend connection closed.'));
  }

  void _dropSocket(Object error, [StackTrace? stackTrace]) {
    final socket = _socket;
    _socket = null;
    _decoder.reset();
    socket?.destroy();

    for (final completer in _pending.values) {
      if (!completer.isCompleted) {
        completer.completeError(error, stackTrace);
      }
    }
    _pending.clear();
  }

  @override
  Future<void> close() async {
    _closed = true;
    await _socketSubscription?.cancel();
    _socketSubscription = null;
    _dropSocket(const SocketException('TCP client closed.'));
    if (!_events.isClosed) {
      await _events.close();
    }
  }
}
