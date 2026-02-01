import 'dart:async';
import 'package:flutter/material.dart';
import 'package:flutter_blue_plus/flutter_blue_plus.dart';
import '../models/health_models.dart';
import '../services/api_service.dart';
import '../services/ble_service.dart';

enum HealthState {
  disconnected,
  scanning,
  connecting,
  streaming,
  analyzing,
  success,
  error
}

class HealthProvider with ChangeNotifier {
  HealthState _state = HealthState.disconnected;
  HealthState get state => _state;

  String? _selectedProfile;
  String? get selectedProfile => _selectedProfile;

  HealthData? _currentData;
  HealthData? get currentData => _currentData;

  AnalysisResult? _analysisResult;
  AnalysisResult? get analysisResult => _analysisResult;

  String? _errorMessage;
  String? get errorMessage => _errorMessage;

  final BleService _bleService = BleService();
  final ApiService _apiService = ApiService();
  StreamSubscription? _characteristicSubscription;

  void setProfile(String profile) {
    _selectedProfile = profile;
    notifyListeners();
  }

  Future<void> connectAndStream(BluetoothDevice device) async {
    try {
      _state = HealthState.connecting;
      notifyListeners();

      // Listen to connection state changes
      device.connectionState.listen((state) {
        if (state == BluetoothConnectionState.disconnected) {
          _errorMessage = 'Device disconnected unexpectedly';
          _state = HealthState.error;
          notifyListeners();
        }
      });

      await _bleService.connect(device);
      
      // Check if still connected before proceeding
      final currentState = await device.connectionState.first;
      if (currentState != BluetoothConnectionState.connected) {
        throw Exception('Device not connected');
      }
      
      List<BluetoothService> services = await device.discoverServices();
      for (var service in services) {
        for (var char in service.characteristics) {
          if (char.properties.notify || char.properties.indicate) {
            await char.setNotifyValue(true);
            _state = HealthState.streaming;
            notifyListeners();

            _characteristicSubscription = char.lastValueStream.listen((value) {
              final rawString = String.fromCharCodes(value);
              if (rawString.contains('BPM=')) {
                _processVitals(rawString);
              }
            });
            break;
          }
        }
      }
    } catch (e) {
      _errorMessage = 'Connection error: ${e.toString()}';
      _state = HealthState.error;
      notifyListeners();
    }
  }

  Future<void> _processVitals(String raw) async {
    _currentData = HealthData.fromRawString(raw);
    notifyListeners();

    if (_selectedProfile != null) {
      await _runGanAnalysis();
    }
  }

  Future<void> _runGanAnalysis() async {
    if (_currentData == null || _selectedProfile == null) return;

    try {
      // Don't set state to analyzing every time to avoid flickering UI, 
      // but track it if it's the first time or a significant update.
      _analysisResult = await _apiService.verifyLive(_currentData!, _selectedProfile!);
      _state = HealthState.success;
      notifyListeners();
    } catch (e) {
      _errorMessage = "Backend analysis failed: $e";
      _state = HealthState.error;
      notifyListeners();
    }
  }

  void disconnect() {
    _characteristicSubscription?.cancel();
    _bleService.disconnect();
    _state = HealthState.disconnected;
    _currentData = null;
    _analysisResult = null;
    notifyListeners();
  }
}
