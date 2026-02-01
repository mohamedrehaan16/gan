class HealthData {
  final double bpm;
  final double spo2;
  final double temp;

  HealthData({required this.bpm, required this.spo2, required this.temp});

  factory HealthData.fromRawString(String raw) {
    // Expected format: BPM=72,SPO2=98,TEMP=36.6
    try {
      final parts = raw.split(',');
      double bpm = 0;
      double spo2 = 0;
      double temp = 0;

      for (var part in parts) {
        final kv = part.split('=');
        if (kv.length == 2) {
          final key = kv[0].trim().toUpperCase();
          final val = double.tryParse(kv[1].trim()) ?? 0;
          if (key == 'BPM') bpm = val;
          if (key == 'SPO2') spo2 = val;
          if (key == 'TEMP') temp = val;
        }
      }
      return HealthData(bpm: bpm, spo2: spo2, temp: temp);
    } catch (e) {
      return HealthData(bpm: 0, spo2: 0, temp: 0);
    }
  }

  Map<String, dynamic> toJson(String profile) {
    return {
      'profile': profile,
      'bpm': bpm,
      'spo2': spo2,
      'temp': temp,
    };
  }
}

class AnalysisResult {
  final String status;
  final double confidence;
  final Map<String, List<double>> ganReferenceRange;
  final String explanation;

  AnalysisResult({
    required this.status,
    required this.confidence,
    required this.ganReferenceRange,
    required this.explanation,
  });

  factory AnalysisResult.fromJson(Map<String, dynamic> json) {
    var ranges = <String, List<double>>{};
    if (json['gan_reference_range'] != null) {
      json['gan_reference_range'].forEach((key, value) {
        ranges[key] = List<double>.from(value.map((x) => x.toDouble()));
      });
    }
    return AnalysisResult(
      status: json['status'] ?? 'unknown',
      confidence: (json['confidence'] ?? 0.0).toDouble(),
      ganReferenceRange: ranges,
      explanation: json['explanation'] ?? '',
    );
  }
}
