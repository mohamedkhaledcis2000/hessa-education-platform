import 'dart:convert';
import 'dart:io';

import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:http/http.dart' as http;

import '../config.dart';

class ApiException implements Exception {
  ApiException(this.status, this.body);
  final int status;
  final dynamic body;

  String get code => body is Map && body['detail'] is String ? body['detail'] as String : '';

  @override
  String toString() {
    if (body is Map) {
      final values = (body as Map).values.map((v) => v is List ? v.join(' ') : v.toString());
      return values.join(' · ');
    }
    return 'HTTP $status';
  }
}

/// Talks to the Django API. Tokens are kept in the platform's secure storage
/// (Android Keystore / iOS Keychain), never in plain preferences.
class Api {
  Api({http.Client? client, FlutterSecureStorage? storage})
      : _client = client ?? http.Client(),
        _storage = storage ?? const FlutterSecureStorage();

  final http.Client _client;
  final FlutterSecureStorage _storage;
  String? _access;
  String? _refresh;
  void Function()? onSessionExpired;

  static const _kAccess = 'access';
  static const _kRefresh = 'refresh';

  Future<bool> loadSession() async {
    _access = await _storage.read(key: _kAccess);
    _refresh = await _storage.read(key: _kRefresh);
    return _refresh != null;
  }

  Future<void> saveTokens(String access, String refresh) async {
    _access = access;
    _refresh = refresh;
    await _storage.write(key: _kAccess, value: access);
    await _storage.write(key: _kRefresh, value: refresh);
  }

  Future<void> clear() async {
    final refresh = _refresh;
    final headers = _headers(json: true);
    _access = null;
    _refresh = null;
    await _storage.deleteAll();
    if (refresh != null) {
      // Blacklist the refresh token on the server; ignore network errors.
      try {
        await _client.post(_uri('auth/logout'), headers: headers, body: jsonEncode({'refresh': refresh}));
      } catch (_) {}
    }
  }

  Uri _uri(String path, [Map<String, dynamic>? query]) {
    final clean = path.replaceAll(RegExp(r'^/+|/+$'), '');
    final q = query?.map((k, v) => MapEntry(k, '$v'))?..removeWhere((k, v) => v.isEmpty || v == 'null');
    return Uri.parse('$apiBaseUrl/api/v1/$clean/').replace(queryParameters: (q == null || q.isEmpty) ? null : q);
  }

  Map<String, String> _headers({bool json = false}) => {
        'Accept': 'application/json',
        if (json) 'Content-Type': 'application/json',
        if (_access != null) 'Authorization': 'Bearer $_access',
      };

  Future<bool> _refreshAccess() async {
    if (_refresh == null) return false;
    final res = await _client.post(
      _uri('auth/refresh'),
      headers: {'Content-Type': 'application/json', 'Accept': 'application/json'},
      body: jsonEncode({'refresh': _refresh}),
    );
    if (res.statusCode != 200) return false;
    final data = jsonDecode(res.body) as Map<String, dynamic>;
    await saveTokens(data['access'] as String, (data['refresh'] ?? _refresh) as String);
    return true;
  }

  Future<dynamic> _send(Future<http.Response> Function() request) async {
    var res = await request();
    if (res.statusCode == 401 && await _refreshAccess()) {
      res = await request();
    }
    if (res.statusCode == 401) {
      onSessionExpired?.call();
    }
    final body = res.body.isEmpty ? null : jsonDecode(utf8.decode(res.bodyBytes));
    if (res.statusCode >= 400) throw ApiException(res.statusCode, body);
    return body;
  }

  Future<dynamic> get(String path, {Map<String, dynamic>? query}) =>
      _send(() => _client.get(_uri(path, query), headers: _headers()));

  Future<dynamic> post(String path, [Map<String, dynamic>? body]) =>
      _send(() => _client.post(_uri(path), headers: _headers(json: true), body: jsonEncode(body ?? {})));

  /// Multipart upload, e.g. a photo of homework.
  Future<dynamic> upload(String path, Map<String, String> fields, {File? file, String fileField = 'file'}) {
    return _send(() async {
      final req = http.MultipartRequest('POST', _uri(path))
        ..headers.addAll(_headers())
        ..fields.addAll(fields);
      if (file != null) req.files.add(await http.MultipartFile.fromPath(fileField, file.path));
      return http.Response.fromStream(await _client.send(req));
    });
  }

  /// Results list from a paginated or plain response.
  static List<Map<String, dynamic>> rows(dynamic data) {
    final list = data is Map ? (data['results'] ?? []) : (data ?? []);
    return (list as List).cast<Map<String, dynamic>>();
  }
}
