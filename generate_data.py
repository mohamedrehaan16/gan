import torch
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from model import ConditionalGenerator
import pickle
import os

def load_scaler(path):
    with open(path, 'rb') as f:
        return pickle.load(f)

# NIH/National Library of Medicine Clinical Reference Ranges
# Heart Rate: Table 1.3b "Normal Heart Rate by Age" - https://www.ncbi.nlm.nih.gov/books/NBK493193/
# SpO2: Normal oxygen saturation is 95-100% for all ages (clinical standard)
# Temperature: Age-appropriate core body temperature ranges

DEMOGRAPHIC_PROFILES = {
    "Newborn (0-1 mo)": {
        "id": 0, 
        "bpm": (120, 160),      # NIH: 120-160 BPM
        "spo2": (95, 100),      # Normal oxygen saturation
        "temp": (36.5, 37.5)    # Slightly elevated in neonates
    },
    "Infant (1-12 mo)": {
        "id": 1, 
        "bpm": (80, 140),       # NIH: 80-140 BPM
        "spo2": (95, 100), 
        "temp": (36.5, 37.5)
    },
    "Toddler (1-3 yr)": {
        "id": 2, 
        "bpm": (80, 130),       # NIH: 80-130 BPM
        "spo2": (95, 100), 
        "temp": (36.5, 37.2)
    },
    "Preschool (3-5 yr)": {
        "id": 3, 
        "bpm": (80, 110),       # NIH: 80-110 BPM
        "spo2": (95, 100), 
        "temp": (36.5, 37.2)
    },
    "School-age (6-12 yr)": {
        "id": 4, 
        "bpm": (70, 100),       # NIH: 70-100 BPM
        "spo2": (95, 100), 
        "temp": (36.1, 37.2)
    },
    "Adolescent (13-18 yr)": {
        "id": 5, 
        "bpm": (60, 100),       # NIH: 60-100 BPM (adults and adolescents)
        "spo2": (95, 100), 
        "temp": (36.1, 37.2)
    },
    "Pregnant Women": {
        "id": 6, 
        "bpm": (70, 115),       # Physiological increase during pregnancy
        "spo2": (95, 100), 
        "temp": (36.5, 37.5)    # Slightly elevated metabolic rate
    },
    "General Adult": {
        "id": 7, 
        "bpm": (60, 100),       # NIH: 60-100 BPM
        "spo2": (95, 100), 
        "temp": (36.1, 37.2)
    }
}

class HealthDataGenerator:
    def __init__(self, model_path, scaler_path, latent_dim=16, num_classes=8):
        self.latent_dim = latent_dim
        self.generator = ConditionalGenerator(latent_dim, num_classes, output_dim=3)
        self.generator.load_state_dict(torch.load(model_path, map_location=torch.device('cpu')))
        self.generator.eval()
        self.scaler = load_scaler(scaler_path)
        
    def calibrate(self, data, profile_key):
        """Applies demographic-specific hard limits."""
        limits = DEMOGRAPHIC_PROFILES[profile_key]
        calibrated = data.copy()
        
        # Clamp to physiological ranges
        calibrated[:, 0] = np.clip(calibrated[:, 0], limits["bpm"][0], limits["bpm"][1])
        calibrated[:, 1] = np.clip(calibrated[:, 1], limits["spo2"][0], limits["spo2"][1])
        calibrated[:, 2] = np.clip(calibrated[:, 2], limits["temp"][0], limits["temp"][1])
        
        return calibrated

    def generate_all(self, batch_size=250):
        all_data = []
        
        for name, profile in DEMOGRAPHIC_PROFILES.items():
            print(f"Generating data for: {name}")
            z = torch.randn(batch_size, self.latent_dim)
            labels = torch.full((batch_size,), profile["id"], dtype=torch.long)
            
            with torch.no_grad():
                synthetic_norm = self.generator(z, labels).numpy()
            
            # Inverse transform
            synthetic_raw = self.scaler.inverse_transform(synthetic_norm)
            
            # Calibrate
            calibrated = self.calibrate(synthetic_raw, name)
            
            df = pd.DataFrame(calibrated, columns=['bpm', 'spo2', 'temp'])
            df['demographic'] = name
            all_data.append(df)
            
        return pd.concat(all_data, ignore_index=True)

def validate_demographics(df):
    plt.figure(figsize=(15, 10))
    
    # 1. Heart Rate Comparison
    plt.subplot(3, 1, 1)
    sns.boxplot(data=df, x='demographic', y='bpm', hue='demographic', palette='viridis', legend=False)
    plt.title("Synthetic BPM Distributions by Demographic")
    plt.xticks(rotation=15)
    
    # 2. SpO2 Comparison
    plt.subplot(3, 1, 2)
    sns.boxplot(data=df, x='demographic', y='spo2', hue='demographic', palette='magma', legend=False)
    plt.title("Synthetic SpO2 Distributions by Demographic")
    plt.xticks(rotation=15)
    
    # 3. Temperature Comparison
    plt.subplot(3, 1, 3)
    sns.boxplot(data=df, x='demographic', y='temp', hue='demographic', palette='rocket', legend=False)
    plt.title("Synthetic Body Temp Distributions by Demographic")
    plt.xticks(rotation=15)
    
    plt.tight_layout()
    plt.savefig("d:/vidamuyarchi/demographic_validation.png")
    print("Multi-demographic validation plot saved.")

if __name__ == "__main__":
    gen = HealthDataGenerator("d:/vidamuyarchi/generator.pth", "d:/vidamuyarchi/scaler.pkl")
    final_df = gen.generate_all(300) # 300 per group = 2400 samples
    
    # Export
    final_df.to_csv("d:/vidamuyarchi/synthetic_health_vitals_v2.csv", index=False)
    print(f"Exported {len(final_df)} samples to synthetic_health_vitals_v2.csv")
    
    # Validate
    validate_demographics(final_df)
    
    # Show mean stats per group
    print("\n--- Mean Vitals per Group ---")
    print(final_df.groupby('demographic')[['bpm', 'spo2', 'temp']].mean())
