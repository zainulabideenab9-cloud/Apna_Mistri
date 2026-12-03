import 'dart:convert';

import 'package:apna_mistri/core/network/message_codec.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  group('MessageCodec', () {
    test('encodes and decodes a message round-trip with real newline', () {
      final message = <String, Object?>{
        'request_id': 'req-1',
        'action': 'system.ping',
        'payload': {'hello': 'Lahore'},
      };

      final encoded = MessageCodec.encode(message);
      expect(encoded.last, 10);
      expect(utf8.decode(encoded), endsWith('\n'));

      final decoded = MessageCodec.decodeLine(
        utf8.decode(encoded).substring(0, encoded.length - 1),
      );
      expect(decoded, message);
    });

    test('buffers partial chunks until a real newline is received', () {
      final decoder = NdjsonDecoder();
      final frame = utf8.encode('{"request_id":"partial-1","success":true}\n');

      expect(decoder.add(frame.sublist(0, 9)), isEmpty);
      final completed = decoder.add(frame.sublist(9));
      expect(completed, hasLength(1));
      expect(completed.single['request_id'], 'partial-1');
      expect(completed.single['success'], isTrue);
    });

    test('parses event envelope with string event name and data', () {
      final envelope = <String, Object?>{
        'type': 'event',
        'event': 'availability.changed',
        'data': {'worker_user_id': 42, 'availability': 'Busy'},
      };

      final event = MessageCodec.decodeEvent(envelope);
      expect(event, same(envelope));
      expect(MessageCodec.eventName(event!), 'availability.changed');
      expect(MessageCodec.eventData(event), {
        'worker_user_id': 42,
        'availability': 'Busy',
      });
    });

    test('returns null for a normal response', () {
      expect(
        MessageCodec.decodeEvent({
          'request_id': 'req-2',
          'success': true,
          'data': {},
          'error': null,
        }),
        isNull,
      );
    });
  });
}
