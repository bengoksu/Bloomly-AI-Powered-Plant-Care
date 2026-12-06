import 'dart:async';
import 'dart:convert';
import 'package:http/http.dart' as http;
import 'package:image_picker/image_picker.dart';
import '../models/plant_analysis.dart';

class PlantApiService {
  static const String baseUrl = 'http://127.0.0.1:5000/api/plants';

  Future<PlantAnalysis> analyzePlant(XFile image) async {
    final request = http.MultipartRequest(
      'POST',
      Uri.parse('$baseUrl/analyze'),
    );

    request.files.add(
      http.MultipartFile.fromBytes(
        'image',
        await image.readAsBytes(),
        filename: image.name,
      ),
    );

    final streamedResponse = await request.send().timeout(
      const Duration(seconds: 90),
    );

    final response = await http.Response.fromStream(
      streamedResponse,
    ).timeout(const Duration(seconds: 90));

    final data =
        jsonDecode(utf8.decode(response.bodyBytes)) as Map<String, dynamic>;

    if (response.statusCode == 200) {
      return PlantAnalysis.fromJson(data);
    }

    throw Exception(
      data['error']?['message'] ?? 'Bitki analizi gerçekleştirilemedi.',
    );
  }

  Future<Map<String, dynamic>> savePlant(
    PlantAnalysis plant, {
    String? nickname,
    required bool isConfirmed,
  }) async {
    if (!isConfirmed) {
      throw Exception('Bitki türü henüz doğrulanmadı.');
    }

    final body = plant.toSaveJson(nickname: nickname, isConfirmed: isConfirmed);

    final response = await http
        .post(
          Uri.parse(baseUrl),
          headers: {'Content-Type': 'application/json; charset=utf-8'},
          body: jsonEncode(body),
        )
        .timeout(const Duration(seconds: 10));

    final data =
        jsonDecode(utf8.decode(response.bodyBytes)) as Map<String, dynamic>;

    if (response.statusCode == 201) {
      return data;
    }

    throw Exception(data['error']?['message'] ?? 'Bitki kaydedilemedi.');
  }

  Future<List<Map<String, dynamic>>> getPlants() async {
    late http.Response response;

    try {
      response = await http
          .get(
            Uri.parse(baseUrl),
            headers: {'Accept': 'application/json'},
          )
          .timeout(const Duration(seconds: 10));
    } on TimeoutException {
      throw Exception('Bitkiler alınırken zaman aşımı oluştu.');
    } on http.ClientException {
      throw Exception('Bitki servisine bağlanılamadı.');
    }

    dynamic data;
    try {
      data = jsonDecode(utf8.decode(response.bodyBytes));
    } on FormatException {
      if (response.statusCode != 200) {
        throw Exception(
          'Bitkiler alınamadı (HTTP ${response.statusCode}).',
        );
      }
      throw Exception('Sunucudan geçersiz JSON yanıtı alındı.');
    }

    if (response.statusCode != 200) {
      String? message;
      if (data is Map<String, dynamic>) {
        final error = data['error'];
        if (error is Map<String, dynamic> && error['message'] is String) {
          message = error['message'] as String;
        }
      }

      throw Exception(
        message ?? 'Bitkiler alınamadı (HTTP ${response.statusCode}).',
      );
    }

    if (data is! List<dynamic>) {
      throw Exception('Sunucu geçerli bir bitki listesi döndürmedi.');
    }

    final plants = <Map<String, dynamic>>[];
    for (final item in data) {
      if (item is! Map<String, dynamic>) {
        throw Exception('Bitki listesindeki bir kayıt geçersiz.');
      }
      plants.add(item);
    }

    return plants;
  }

  Future<Map<String, dynamic>?> getPlant(int plantId) async {
    late http.Response response;

    try {
      response = await http
          .get(
            Uri.parse('$baseUrl/$plantId'),
            headers: {'Accept': 'application/json'},
          )
          .timeout(const Duration(seconds: 10));
    } on TimeoutException {
      throw Exception('Bitki bilgileri alınırken zaman aşımı oluştu.');
    } on http.ClientException {
      throw Exception('Bitki servisine bağlanılamadı.');
    }

    if (response.statusCode == 404) {
      return null;
    }

    dynamic data;
    try {
      data = jsonDecode(utf8.decode(response.bodyBytes));
    } on FormatException {
      if (response.statusCode != 200) {
        throw Exception(
          'Bitki bilgileri alınamadı (HTTP ${response.statusCode}).',
        );
      }
      throw Exception('Sunucudan geçersiz JSON yanıtı alındı.');
    }

    if (response.statusCode == 200) {
      if (data is Map<String, dynamic>) {
        return data;
      }
      throw Exception('Sunucu geçerli bir bitki kaydı döndürmedi.');
    }

    String? message;
    if (data is Map<String, dynamic>) {
      final error = data['error'];
      if (error is Map<String, dynamic> && error['message'] is String) {
        message = error['message'] as String;
      }
    }

    throw Exception(
      message ?? 'Bitki bilgileri alınamadı (HTTP ${response.statusCode}).',
    );
  }

  Future<Map<String, dynamic>> updatePlant(
    int plantId,
    String nickname,
  ) async {
    final trimmedNickname = nickname.trim();
    if (trimmedNickname.isEmpty) {
      throw Exception('Takma ad boş olamaz.');
    }
    if (trimmedNickname.length > 100) {
      throw Exception('Takma ad en fazla 100 karakter olabilir.');
    }

    late http.Response response;
    try {
      response = await http
          .patch(
            Uri.parse('$baseUrl/$plantId'),
            headers: {'Content-Type': 'application/json; charset=utf-8'},
            body: jsonEncode({'nickname': trimmedNickname}),
          )
          .timeout(const Duration(seconds: 10));
    } on TimeoutException {
      throw Exception('Bitki güncellenirken zaman aşımı oluştu.');
    } on http.ClientException {
      throw Exception('Bitki servisine bağlanılamadı.');
    }

    dynamic data;
    try {
      data = jsonDecode(utf8.decode(response.bodyBytes));
    } on FormatException {
      if (response.statusCode != 200) {
        throw Exception(
          'Bitki güncellenemedi (HTTP ${response.statusCode}).',
        );
      }
      throw Exception('Sunucudan geçersiz JSON yanıtı alındı.');
    }

    if (response.statusCode == 200) {
      if (data is Map<String, dynamic>) {
        return data;
      }
      throw Exception('Sunucu geçerli bir bitki kaydı döndürmedi.');
    }

    String? backendMessage;
    if (data is Map<String, dynamic>) {
      final error = data['error'];
      if (error is Map<String, dynamic> && error['message'] is String) {
        backendMessage = error['message'] as String;
      }
    }

    if (response.statusCode == 400) {
      throw Exception(backendMessage ?? 'Takma ad geçersiz.');
    }
    if (response.statusCode == 404) {
      throw Exception(backendMessage ?? 'Bitki bulunamadı.');
    }

    throw Exception(
      backendMessage ?? 'Bitki güncellenemedi (HTTP ${response.statusCode}).',
    );
  }

  Future<bool> deletePlant(int plantId) async {
    late http.Response response;

    try {
      response = await http
          .delete(
            Uri.parse('$baseUrl/$plantId'),
            headers: {'Accept': 'application/json'},
          )
          .timeout(const Duration(seconds: 10));
    } on TimeoutException {
      throw Exception('Bitki silinirken zaman aşımı oluştu.');
    } on http.ClientException {
      throw Exception('Bitki servisine bağlanılamadı.');
    }

    if (response.statusCode == 204) {
      return true;
    }
    if (response.statusCode == 404) {
      return false;
    }

    String? backendMessage;
    if (response.bodyBytes.isNotEmpty) {
      try {
        final data = jsonDecode(utf8.decode(response.bodyBytes));
        if (data is Map<String, dynamic>) {
          final error = data['error'];
          if (error is Map<String, dynamic> && error['message'] is String) {
            backendMessage = error['message'] as String;
          }
        }
      } on FormatException {
        // Geçersiz hata gövdesinde HTTP durum kodu ile güvenli mesaj üretilir.
      }
    }

    throw Exception(
      backendMessage ?? 'Bitki silinemedi (HTTP ${response.statusCode}).',
    );
  }
}
