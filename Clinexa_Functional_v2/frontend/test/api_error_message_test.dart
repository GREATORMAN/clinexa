import 'package:clinexa/core/network/api.dart';
import 'package:dio/dio.dart';
import 'package:flutter_test/flutter_test.dart';

DioException unauthorized(String path, [String? detail]) {
  final request = RequestOptions(path: path);
  return DioException(
    requestOptions: request,
    response: Response<dynamic>(
      requestOptions: request,
      statusCode: 401,
      data: detail == null ? null : {'detail': detail},
    ),
  );
}

void main() {
  test('Rejected sign-in reports invalid credentials', () {
    expect(Api.errorMessage(unauthorized('/api/v1/auth/login', 'Invalid credentials')),
        'Invalid credentials');
  });

  test('Sign-in preserves the authenticator instruction', () {
    expect(Api.errorMessage(unauthorized('/api/v1/auth/login', 'Authenticator code required or invalid')),
        'Authenticator code required or invalid');
  });

  test('Sign-in without error detail has a useful fallback', () {
    expect(Api.errorMessage(unauthorized('/api/v1/auth/login')), 'Invalid email or password.');
  });

  test('An unauthorized protected request still reports an ended session', () {
    expect(Api.errorMessage(unauthorized('/api/v1/auth/me', 'Invalid token')),
        'Your session has ended. Sign in again to continue.');
  });
}
