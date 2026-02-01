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

# NIH Clinical Reference Ranges (for validation only - no calibration needed!)
DEMOGRAPHIC_PROFILES = {
    "Newborn (0-1 mo)": {"id": 0, "bpm": (120, 160), "spo2": (95, 100), "temp": (36.0, 37.5)},
    "Infant (1-12 mo)": {"id": 1, "bpm": (80, 140), "spo2": (95, 100), "temp": (36.0, 37.5)},
    "Toddler (1-3 yr)": {"id": 2, "bpm": (80, 130), "spo2": (95, 100), "temp": (36.0, 37.5)},
    "Preschool (3-5 yr)": {"id": 3, "bpm": (80, 110), "spo2": (95, 100), "temp": (36.0, 37.5)},
    "School-age (6-12 yr)": {"id": 4, "bpm": (70, 100), "spo2": (95, 100), "temp": (36.0, 37.5)},
    "Adolescent (13-18 yr)": {"id": 5, "bpm": (60, 100), "spo2": (95, 100), "temp": (36.0, 37.5)},
    "Pregnant Women": {"id": 6, "bpm": (70, 115), "spo2": (95, 100), "temp": (36.0, 37.5)},
    "General Adult": {"id": 7, "bpm": (60, 100), "spo2": (95, 100), "temp": (36.0, 37.5)}
}

class HealthDataGeneratorNIH:
    def __init__(self, model_path, scaler_path, latent_dim=16, num_classes=8):
        self.latent_dim = latent_dim
        self.generator = ConditionalGenerator(latent_dim, num_classes, output_dim=3)
        self.generator.load_state_dict(torch.load(model_path, map_location=torch.device('cpu')))
        self.generator.eval()
        self.scaler = load_scaler(scaler_path)
        
    def generate_all(self, batch_size=300):
        """Generate synthetic data using NIH-trained model. No calibration needed!"""
        all_data = []
        
        for name, profile in DEMOGRAPHIC_PROFILES.items():
            print(f"Generating data for: {name}")
            z = torch.randn(batch_size, self.latent_dim)
            labels = torch.full((batch_size,), profile["id"], dtype=torch.long)
            
            with torch.no_grad():
                synthetic_norm = self.generator(z, labels).numpy()
            
            # Inverse transform to get real values
            synthetic_raw = self.scaler.inverse_transform(synthetic_norm)
            
            df = pd.DataFrame(synthetic_raw, columns=['bpm', 'spo2', 'temp'])
            df['demographic'] = name
            all_data.append(df)
            
        return pd.concat(all_data, ignore_index=True)

def validate_demographics(df):
    """Create detailed validation plots."""
    plt.figure(figsize=(16, 12))
    
    # 1. Heart Rate Comparison
    plt.subplot(3, 2, 1)
    sns.boxplot(data=df, x='demographic', y='bpm', hue='demographic', palette='viridis', legend=False)
    plt.title("BPM Distributions by Demographic (NIH-Trained)", fontsize=14, fontweight='bold')
    plt.xticks(rotation=25, ha='right')
    plt.ylabel("Heart Rate (BPM)")
    
    # 2. SpO2 Comparison
    plt.subplot(3, 2, 3)
    sns.boxplot(data=df, x='demographic', y='spo2', hue='demographic', palette='magma', legend=False)
    plt.title("SpO2 Distributions by Demographic", fontsize=14, fontweight='bold')
    plt.xticks(rotation=25, ha='right')
    plt.ylabel("Oxygen Saturation (%)")
    
    # 3. Temperature Comparison
    plt.subplot(3, 2, 5)
    sns.boxplot(data=df, x='demographic', y='temp', hue='demographic', palette='rocket', legend=False)
    plt.title("Body Temperature Distributions by Demographic", fontsize=14, fontweight='bold')
    plt.xticks(rotation=25, ha='right')
    plt.ylabel("Temperature (°C)")
    
    # 4. BPM Violin Plot
    plt.subplot(3, 2, 2)
    sns.violinplot(data=df, x='demographic', y='bpm', hue='demographic', palette='viridis', legend=False)
    plt.title("BPM Distribution Density", fontsize=14, fontweight='bold')
    plt.xticks(rotation=25, ha='right')
    plt.ylabel("Heart Rate (BPM)")
    
    # 5. Sample counts
    plt.subplot(3, 2, 4)
    counts = df['demographic'].value_counts().sort_index()
    counts.plot(kind='bar', color='skyblue', edgecolor='black')
    plt.title("Samples per Demographic", fontsize=14, fontweight='bold')
    plt.xlabel("Demographic")
    plt.ylabel("Count")
    plt.xticks(rotation=25, ha='right')
    
    # 6. Statistical summary table
    plt.subplot(3, 2, 6)
    plt.axis('off')
    summary_stats = df.groupby('demographic')[['bpm', 'spo2', 'temp']].mean().round(1)
    table_text = summary_stats.to_string()
    plt.text(0.1, 0.5, table_text, fontsize=9, family='monospace', 
             verticalalignment='center')
    plt.title("Mean Vitals per Demographic", fontsize=14, fontweight='bold')
    
    plt.tight_layout()
    plt.savefig("d:/vidamuyarchi/demographic_validation_nih.png", dpi=150)
    print("NIH validation plot saved to demographic_validation_nih.png")

if __name__ == "__main__":
    gen = HealthDataGeneratorNIH("d:/vidamuyarchi/generator_nih.pth", "d:/vidamuyarchi/scaler_nih.pkl")
    final_df = gen.generate_all(300)  # 300 per group = 2400 samples
    
    # Export
    final_df.to_csv("d:/vidamuyarchi/synthetic_health_vitals_v3_nih.csv", index=False)
    print(f"\nExported {len(final_df)} samples to synthetic_health_vitals_v3_nih.csv")
    
    # Validate
    validate_demographics(final_df)
    
    # Show detailed stats
    print("\n--- Mean Vitals per Group ---")
    print(final_df.groupby('demographic')[['bpm', 'spo2', 'temp']].mean())
    
    print("\n--- Standard Deviation per Group ---")
    print(final_df.groupby('demographic')[['bpm', 'spo2', 'temp']].std())
    
    print("\n--- Min/Max Ranges per Group ---")
    for demo in final_df['demographic'].unique():
        demo_data = final_df[final_df['demographic'] == demo]
        print(f"\n{demo}:")
        print(f"  BPM: {demo_data['bpm'].min():.1f} - {demo_data['bpm'].max():.1f}")
        print(f"  SpO2: {demo_data['spo2'].min():.1f} - {demo_data['spo2'].max():.1f}")
        print(f"  Temp: {demo_data['temp'].min():.2f} - {demo_data['temp'].max():.2f}")
