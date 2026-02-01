from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import pandas as pd
import numpy as np
import os

app = FastAPI(title="Health Monitoring GAN Backend")

# Load GAN-generated reference data
DATA_PATH = os.path.join(os.path.dirname(__file__), "synthetic_health_vitals_v2.csv")
if not os.path.exists(DATA_PATH):
    raise FileNotFoundError(f"GAN Reference data not found at {DATA_PATH}. Run generate_data.py first.")

df_gan = pd.read_csv(DATA_PATH)

# Mapping simplified profile names to GAN demographic keys (NIH-calibrated)
PROFILE_MAP = {
    "adult": "General Adult",
    "child": "School-age (6-12 yr)",  # Default child profile
    "pregnant": "Pregnant Women",
    "newborn": "Newborn (0-1 mo)",  # Updated for NIH dataset
    "infant": "Infant (1-12 mo)",    # Updated for NIH dataset  
    "toddler": "Toddler (1-3 yr)",
    "preschool": "Preschool (3-5 yr)",  # Updated for NIH dataset
    "adolescent": "Adolescent (13-18 yr)"  # Updated for NIH dataset
}

# NIH Clinical Reference Ranges (full ranges, not percentiles)
CLINICAL_RANGES = {
    "Newborn (0-1 mo)": {"bpm": [120, 160], "spo2": [95, 100], "temp": [36.0, 37.5]},
    "Infant (1-12 mo)": {"bpm": [80, 140], "spo2": [95, 100], "temp": [36.0, 37.5]},
    "Toddler (1-3 yr)": {"bpm": [80, 130], "spo2": [95, 100], "temp": [36.0, 37.5]},
    "Preschool (3-5 yr)": {"bpm": [80, 110], "spo2": [95, 100], "temp": [36.0, 37.5]},
    "School-age (6-12 yr)": {"bpm": [70, 100], "spo2": [95, 100], "temp": [36.0, 37.5]},
    "Adolescent (13-18 yr)": {"bpm": [60, 100], "spo2": [95, 100], "temp": [36.0, 37.5]},
    "Pregnant Women": {"bpm": [70, 115], "spo2": [95, 100], "temp": [36.0, 37.5]},
    "General Adult": {"bpm": [60, 100], "spo2": [95, 100], "temp": [36.0, 37.5]}
}

class HealthDataUpdate(BaseModel):
    profile: str
    bpm: float
    spo2: float
    temp: float

@app.get("/")
async def root():
    return {"message": "Health Vital GAN Analysis API is running"}

@app.post("/verify_live")
async def verify_live(data: HealthDataUpdate):
    profile_key = PROFILE_MAP.get(data.profile.lower())
    if not profile_key:
        raise HTTPException(status_code=400, detail=f"Invalid profile: {data.profile}. Choose from {list(PROFILE_MAP.keys())}")
    
    # Filter GAN data for this profile (used for statistical analysis)
    ref_data = df_gan[df_gan['demographic'] == profile_key]
    
    # Use full clinical reference ranges instead of percentile-based ranges
    clinical_ref = CLINICAL_RANGES[profile_key]
    ranges = {
        'bpm': clinical_ref['bpm'],
        'spo2': clinical_ref['spo2'],
        'temp': clinical_ref['temp']
    }
    
    total_score = 0
    
    for col in ['bpm', 'spo2', 'temp']:
        vals = ref_data[col].values
        live_val = getattr(data, col)
        
        # Simple distance-based scoring (for confidence)
        # Normalized distance from mean
        mean = np.mean(vals)
        std = np.std(vals) if np.std(vals) > 0 else 1.0
        z_score = abs(live_val - mean) / std
        total_score += z_score

    # Determine Status based on clinical ranges
    # status: verified | attention | anomaly
    
    status = "verified"
    reasons = []
    
    msgs = {
        "verified": "Live data matches GAN-learned physiological patterns.",
        "attention": "Slight deviation from reference patterns detected.",
        "anomaly": "Significant physiological anomaly detected relative to GAN reference."
    }

    # Check against clinical reference ranges
    for col in ['bpm', 'spo2', 'temp']:
        val = getattr(data, col)
        min_val, max_val = clinical_ref[col]
        
        # Define margins for attention zone (5% outside normal range)
        margin = (max_val - min_val) * 0.05
        
        if val < (min_val - margin) or val > (max_val + margin):
            status = "anomaly"
            reasons.append(f"{col.upper()} is outside safe clinical bounds.")
        elif (val < min_val or val > max_val) and status != "anomaly":
            status = "attention"
            reasons.append(f"{col.upper()} is at the edge of normal range.")

    # Confidence calculation: 1.0 - (avg_z_score / max_allowed_z)
    avg_z = total_score / 3
    confidence = max(0.1, min(0.99, 1.0 - (avg_z / 3.0)))

    return {
        "status": status,
        "confidence": round(float(confidence), 2),
        "gan_reference_range": ranges,
        "explanation": " | ".join(reasons) if reasons else msgs[status]
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
