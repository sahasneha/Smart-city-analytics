from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uvicorn

import inference

app = FastAPI(title="Smart Citizen Analytics API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class CitizenProfile(BaseModel):
    Age: int = 35
    Gender: str = "Male"
    Work_Hours: float = 8.0
    Shopping_Hours: float = 2.0
    Entertainment_Hours: float = 2.0
    Home_Energy_Consumption_kWh: float = 4.0
    Charging_Station_Usage: float = 0.0
    Steps_Walked: int = 8000
    Calories_Burned: float = 2000.0
    Sleep_Hours: float = 7.5
    Social_Media_Hours: float = 2.0
    Public_Events_Hours: float = 0.5
    Mode_of_Transport: str = "Public Transport"


@app.post("/api/predict")
def predict_profile(profile: CitizenProfile):
    try:
        data = profile.model_dump()
        result = inference.get_predictions(data)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/health")
def health():
    return {"status": "ok"}

if __name__ == "__main__":
    print("Starting API Server...")
    uvicorn.run(app, host="0.0.0.0", port=8000)
