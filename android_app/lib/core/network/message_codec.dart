import 'dart:convert';

/// Encodes and decodes the JSON messages used by the backend NDJSON protocol.
class MessageCodec {
  const MessageCodec._();

  /// Encodes one JSON object and appends an actual newline byte.
  static List<int> encode(Map<String, Object?> message) {
    return utf8.encode('${jsonEncode(message)}\n');
  }

  /// Decodes one complete JSON line into a string-keyed map.
  static Map<String, Object?> decodeLine(String line) {
    final decoded = jsonDecode(line);
    if (decoded is! Map) {
      throw const FormatException('Protocol message must be a JSON object.');
    }
    return decoded.map<String, Object?>(
      (key, value) => MapEntry(key.toString(), value),
    );
  }

  /// Returns the complete server event envelope, or null for a response.
  ///
  /// The backend's `event` field is a string event name; event content is
  /// carried separately in the envelope's `data` field.
  static Map<String, Object?>? decodeEvent(Map<String, Object?> message) {
    if (message['type'] != 'event') {
      return null;
    }
    return message;
  }

  /// Reads the event name from a previously decoded event envelope.
  static String? eventName(Map<String, Object?> envelope) {
    final value = envelope['event'];
    return value is String ? value : null;
  }

  /// Reads the event payload from a previously decoded event envelope.
  static Map<String, Object?>? eventData(Map<String, Object?> envelope) {
    final value = envelope['data'];
    if (value is! Map) {
      return null;
    }
    return value.map<String, Object?>(
      (key, item) => MapEntry(key.toString(), item),
    );
  }
}

/// Buffers arbitrary TCP chunks and emits complete newline-delimited messages.
class NdjsonDecoder {
  final List<int> _buffer = <int>[];

  List<Map<String, Object?>> add(List<int> bytes) {
    _buffer.addAll(bytes);
    final messages = <Map<String, Object?>>[];

    while (true) {
      final newline = _buffer.indexOf(10);
      if (newline < 0) {
        break;
      }

      var frame = _buffer.sublist(0, newline);
      _buffer.removeRange(0, newline + 1);
      if (frame.isNotEmpty && frame.last == 13) {
        frame = frame.sublist(0, frame.length - 1);
      }
      if (frame.isNotEmpty) {
        messages.add(MessageCodec.decodeLine(utf8.decode(frame)));
      }
    }

    return messages;
  }

  /// Clears any incomplete frame, for example after a socket reconnect.
  void reset() {
    _buffer.clear();
  }
}
