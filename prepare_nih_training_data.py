import numpy as np
import pandas as pd
from sklearn.preprocessing import MinMaxScaler
import pickle

# NIH Clinical Reference Ranges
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

def generate_nih_training_data(samples_per_demographic=200):
    """
    Generate synthetic training data that follows NIH clinical reference ranges.
    Uses normal distributions centered within each demographic's ranges.
    """
    all_data = []
    all_labels = []
    
    for name, profile in DEMOGRAPHIC_PROFILES.items():
        print(f"Generating training samples for: {name}")
        
        # Generate realistic distributions within NIH ranges
        # Use normal distribution with mean at midpoint and std to cover range
        bpm_mean = (profile['bpm'][0] + profile['bpm'][1]) / 2
        bpm_std = (profile['bpm'][1] - profile['bpm'][0]) / 6  # 99.7% within 3 std
        
        spo2_mean = (profile['spo2'][0] + profile['spo2'][1]) / 2
        spo2_std = (profile['spo2'][1] - profile['spo2'][0]) / 6
        
        temp_mean = (profile['temp'][0] + profile['temp'][1]) / 2
        temp_std = (profile['temp'][1] - profile['temp'][0]) / 6
        
        # Generate samples
        bpm = np.random.normal(bpm_mean, bpm_std, samples_per_demographic)
        spo2 = np.random.normal(spo2_mean, spo2_std, samples_per_demographic)
        temp = np.random.normal(temp_mean, temp_std, samples_per_demographic)
        
        # Clip to ensure within ranges
        bpm = np.clip(bpm, profile['bpm'][0], profile['bpm'][1])
        spo2 = np.clip(spo2, profile['spo2'][0], profile['spo2'][1])
        temp = np.clip(temp, profile['temp'][0], profile['temp'][1])
        
        # Stack features
        samples = np.column_stack([bpm, spo2, temp])
        labels = np.full(samples_per_demographic, profile['id'])
        
        all_data.append(samples)
        all_labels.append(labels)
    
    # Combine all demographics
    data = np.vstack(all_data)
    labels = np.hstack(all_labels)
    
    # Normalize data for GAN training
    scaler = MinMaxScaler(feature_range=(0, 1))
    data_normalized = scaler.fit_transform(data)
    
    # Save scaler
    with open('d:/vidamuyarchi/scaler_nih.pkl', 'wb') as f:
        pickle.dump(scaler, f)
    print("Saved scaler to scaler_nih.pkl")
    
    # Create DataFrame with labels for supervised training
    df = pd.DataFrame(data_normalized, columns=['bpm', 'spo2', 'temp'])
    df['label'] = labels
    
    # Save training data
    df.to_csv('d:/vidamuyarchi/nih_training_data.csv', index=False)
    print(f"Generated {len(df)} training samples from NIH ranges")
    print(f"Saved to nih_training_data.csv")
    
    # Also save normalized vitals only (for compatibility with existing train.py)
    df[['bpm', 'spo2', 'temp']].to_csv('d:/vidamuyarchi/vitals_processed_nih.csv', index=False)
    
    return df

if __name__ == "__main__":
    df = generate_nih_training_data(samples_per_demographic=250)
    
    # Show statistics
    print("\n--- Training Data Statistics ---")
    print(df.groupby('label')[['bpm', 'spo2', 'temp']].describe())
