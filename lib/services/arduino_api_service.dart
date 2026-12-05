import 'dart:convert';
import 'package:http/http.dart' as http;

class ArduinoApiService {
  static const String baseUrl = 'http://127.0.0.1:5000/api/sensors';

  Future<Map<String, dynamic>> fetchSensorData() async {
    final response = await http
        .get(Uri.parse(baseUrl))
        .timeout(const Duration(seconds: 10));

    if (response.statusCode == 200) {
      return jsonDecode(response.body) as Map<String, dynamic>;
    }

    throw Exception('Sensör verileri alınamadı.');
  }

  Future<List<Map<String, dynamic>>> fetchHistory() async {
    final response = await http
        .get(Uri.parse('http://127.0.0.1:5000/api/history'))
        .timeout(const Duration(seconds: 10));

    if (response.statusCode == 200) {
      final List<dynamic> data = jsonDecode(response.body);

      return data.cast<Map<String, dynamic>>();
    }

    throw Exception('Gecmis veriler alinamadi.');
  }
}
