import pandas as pd
import numpy as np
from scipy.signal import find_peaks, butter, filtfilt
from sklearn.preprocessing import MinMaxScaler
import pickle
import os

# Create a dummy joblib for environments where it might be missing or use pickle
import pickle

def save_scaler(scaler, path):
    with open(path, 'wb') as f:
        pickle.dump(scaler, f)

def load_scaler(path):
    with open(path, 'rb') as f:
        return pickle.load(f)

class HealthDataPipeline:
    def __init__(self, raw_data_path):
        self.raw_data_path = raw_data_path
        self.scaler = MinMaxScaler()
        self.sampling_rate = 12.5  # Approx based on 80ms interval (1000/80 = 12.5Hz)
        
    def lowpass_filter(self, data, cutoff=3, fs=12.5, order=2):
        nyq = 0.5 * fs
        normal_cutoff = cutoff / nyq
        b, a = butter(order, normal_cutoff, btype='low', analog=False)
        y = filtfilt(b, a, data)
        return y

    def extract_vitals(self, df):
        """Extracts BPM and SpO2 from raw ECG, IR, and RED signals."""
        print("Cleaning and extracting vitals...")
        
        # 1. Clean data (Remove extreme noise/init spikes)
        # Typically the first few seconds might be garbage
        df = df.iloc[100:].reset_index(drop=True) 
        
        # 2. Extract Temp (Cleaned)
        temps = self.lowpass_filter(df['temp'].values)
        
        # 3. Extract BPM from ECG
        ecg = df['ecg'].values
        fs = self.sampling_rate
        # Simple peak detection
        peaks, _ = find_peaks(ecg, distance=fs*0.5, height=np.mean(ecg) + np.std(ecg))
        # BPM = (peaks / time) * 60
        # If sampling is ~80ms, fs = 12.5Hz
        # Calculating instantaneous BPM
        if len(peaks) > 1:
            intervals = np.diff(peaks) / 12.5 # in seconds
            avg_bpm = 60 / np.mean(intervals)
        else:
            avg_bpm = 70.0 # Default fallback
            
        # 4. Extract SpO2 from IR and RED
        # Ratio of ratios simplified: R = (AC_red/DC_red) / (AC_ir/DC_ir)
        # SpO2 = 110 - 25 * R (Standard linear approximation)
        ir = df['ir'].values
        red = df['red'].values
        
        # Sliding window vitals extraction
        window_size = 125 # ~10 seconds of data
        vitals_list = []
        
        for i in range(0, len(df) - window_size, 25): # Step by 2s
            window = df.iloc[i : i + window_size]
            
            # Temp
            w_temp = window['temp'].mean()
            
            # BPM
            w_ecg = window['ecg'].values
            w_peaks, _ = find_peaks(w_ecg, distance=int(self.sampling_rate * 0.5), height=w_ecg.mean())
            if len(w_peaks) > 1:
                w_intervals = np.diff(w_peaks) / self.sampling_rate
                w_bpm = 60 / np.mean(w_intervals)
            else:
                w_bpm = 70.0
                
            # SpO2
            w_ir = window['ir'].values
            w_red = window['red'].values
            
            dc_ir = np.mean(w_ir)
            ac_ir = np.std(w_ir)
            dc_red = np.mean(w_red)
            ac_red = np.std(w_red)
            
            if dc_ir > 0 and dc_red > 0:
                R = (ac_red / dc_red) / (ac_ir / dc_ir)
                w_spo2 = 110 - 25 * R
                # Clamp to realistic ranges for training but keep variance
                w_spo2 = np.clip(w_spo2, 85, 100)
            else:
                w_spo2 = 98.0
            
            vitals_list.append([w_bpm, w_spo2, w_temp])
            
        vitals_df = pd.DataFrame(vitals_list, columns=['bpm', 'spo2', 'temp'])
        return vitals_df

    def process(self, output_path, scaler_path):
        df = pd.read_csv(self.raw_data_path)
        vitals_df = self.extract_vitals(df)
        
        # Store for GAN (Normalizing)
        normalized_data = self.scaler.fit_transform(vitals_df)
        save_scaler(self.scaler, scaler_path)
        
        # Save as CSV for reference
        vitals_df.to_csv(output_path, index=False)
        print(f"Processed data saved to {output_path}")
        return normalized_data

if __name__ == "__main__":
    pipeline = HealthDataPipeline("d:/vidamuyarchi/raw_sensor_data.csv")
    normalized = pipeline.process("d:/vidamuyarchi/vitals_processed.csv", "d:/vidamuyarchi/scaler.pkl")
    print("Preprocessed samples:\n", normalized[:5])
