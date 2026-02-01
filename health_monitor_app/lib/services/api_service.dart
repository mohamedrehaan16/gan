import 'dart:convert';
import 'package:http/http.dart' as http;
import '../models/health_models.dart';

class ApiService {
  static const String baseUrl = 'http://192.168.1.36:8000'; // Computer's local IP for real device

  Future<AnalysisResult> verifyLive(HealthData data, String profile) async {
    try {
      final response = await http.post(
        Uri.parse('$baseUrl/verify_live'),
        headers: {'Content-Type': 'application/json'},
        body: jsonEncode(data.toJson(profile)),
      ).timeout(const Duration(seconds: 5));

      if (response.statusCode == 200) {
        return AnalysisResult.fromJson(jsonDecode(response.body));
      } else {
        throw Exception('Server returned ${response.statusCode}: ${response.body}');
      }
    } catch (e) {
      throw Exception('Failed to connect to GAN backend: $e');
    }
  }
}
