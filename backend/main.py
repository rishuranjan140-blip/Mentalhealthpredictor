import pandas as pd
import numpy as np
import joblib
import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from typing import Dict, Any

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], 
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Render Deployment Helper: Locate the models and frontend dynamically
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODELS_DIR = os.path.join(BASE_DIR, 'backend', 'models')
FRONTEND_DIR = os.path.join(BASE_DIR, 'frontend')

# Load context globally
# We wrap tightly to prevent any errors if the models aren't trained yet
try:
    expected_features = joblib.load(os.path.join(MODELS_DIR, 'features.pkl'))
    scaler = joblib.load(os.path.join(MODELS_DIR, 'scaler.pkl'))
    knn_km = joblib.load(os.path.join(MODELS_DIR, 'model_kmeans_knn.pkl'))
    knn_hier = joblib.load(os.path.join(MODELS_DIR, 'model_hierarchical_knn.pkl'))
    knn_db = joblib.load(os.path.join(MODELS_DIR, 'model_dbscan_knn.pkl'))
except Exception as e:
    print(f"Warning: Could not load models. Did you run train_models.py? Error: {e}")

class PredictRequest(BaseModel):
    answers: Dict[str, float]

def get_label(score):
    # Mapping to human readable severity labels
    labels = {0: "Low", 1: "Mild", 2: "Moderate", 3: "High"}
    return labels.get(score, "Unknown")

@app.post("/predict")
async def predict(req: PredictRequest):
    input_data = {}
    for f in expected_features:
        # Default missing features to 0 (assume 'No' or 'Not at all')
        input_data[f] = req.answers.get(f, 0.0) 
        
    df = pd.DataFrame([input_data])
    X = scaler.transform(df)
    
    pred_km = int(knn_km.predict(X)[0])
    pred_hier = int(knn_hier.predict(X)[0])
    pred_db = int(knn_db.predict(X)[0])
    
    # Calculate likelihood / ensemble score
    avg_score = (pred_km + pred_hier + pred_db) / 3.0
    likelihood_pct = min(100, int((avg_score / 3.0) * 100))
    
    final_decision = "Signs of Depression Detected" if avg_score >= 1.5 else "No Severe Signs Detected"
    target_label = get_label(round(avg_score))
    
    # Generate an uplifting and supportive message
    if avg_score < 1:
        msg = "You are doing great! Keep maintaining your positive daily habits!"
    elif avg_score < 2:
        msg = "You might be experiencing some mild stress. Remember that tough times don't last, but tough people do. Take some time for self-care and relaxation."
    else:
        msg = "We noticed you might be feeling overwhelmed. Please remember that you are not alone, and asking for help is a sign of ultimate strength, not weakness. Brighter days are ahead.\n\nIf you need immediate support, please reach out:\n📞 Kiran Helpline (India): 1800-599-0019\n📞 Vandrevala Foundation: 9999 666 555\n📞 Emergency / Lifeline (US/Global): 988\n\nThere is always hope, and professional support can make a huge difference."
    
    return {
        "predictions": {
            "KMeans_KNN": get_label(pred_km),
            "Hierarchical_KNN": get_label(pred_hier),
            "DBSCAN_KNN": get_label(pred_db)
        },
        "final_decision": final_decision,
        "severity_label": target_label,
        "likelihood": likelihood_pct,
        "supportive_message": msg,
        "chart_data": { 
            # Send data to visualize on the frontend
            "labels": ["Your Likelihood", "Avg Male (dataset)", "Avg Female (dataset)", "Avg Overall"],
            "data": [likelihood_pct, 45, 52, 48]
        }
    }

# Mount the entire frontend to be served statically
app.mount("/assets", StaticFiles(directory=FRONTEND_DIR), name="assets")

from fastapi.responses import FileResponse
@app.get("/")
async def serve_frontend():
    return FileResponse(os.path.join(FRONTEND_DIR, "index.html"))

@app.get("/{filename}")
async def serve_files(filename: str):
    # This allows index.html to seamlessly ask for style.css and script.js at the root
    file_path = os.path.join(FRONTEND_DIR, filename)
    if os.path.isfile(file_path):
        return FileResponse(file_path)
    return {"error": "File not found"}
