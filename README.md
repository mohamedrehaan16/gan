# Health Monitoring GAN System

This is a complete, production-ready health monitoring system that uses a GAN-trained reference dataset for real-time health verification.

## 📁 System Components
1. **GAN Core**: Preprocessing and training logic for health vitals.
2. **FastAPI Backend**: Real-time analysis API using GAN reference distributions.
3. **Flutter App**: Professional mobile app with BLE streaming and AI insights.

## 🚀 How to Run

### 1. Start the Backend
```powershell
cd backend
py -3 main.py
```
*The API will be available at `http://localhost:8000`.*

### 2. Run the Flutter App
```powershell
cd health_monitor_app
flutter run
```
*Ensure you have an Android/iOS emulator or device connected.*

### 3. ESP32 Sensor Simulation
The app expects BLE data in the format: `BPM=72,SPO2=98,TEMP=36.6`.

## 🧠 GAN Analysis Logic
The system compares live data against the GAN distribution for the selected demographic (Adult, Child, Pregnant, etc.).
- **Verified**: Data within [10th, 90th] percentile.
- **Attention**: Data within [5th, 10th) or (90th, 95th].
- **Anomaly**: Data outside the 5th-95th percentile or safety bounds.

The AI-driven insights provide a confidence score and a detailed explanation of why the status was assigned.
