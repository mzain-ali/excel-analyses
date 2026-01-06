from fastapi import FastAPI, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from logic import process_business_data
from view_builder import build_dashboard_view

from pydantic import BaseModel
import simple_analyst

app = FastAPI()

# Global State (In-Memory for MVP)
active_df = None

class ChatRequest(BaseModel):
    message: str

# Allow CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, replace with specific origin
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def read_root():
    return {"message": "Smart Excel Business Analyzer Backend is running"}

from typing import List

@app.post("/analyze")
async def analyze_file(files: List[UploadFile] = File(...)):
    global active_df
    print(f"Received {len(files)} files")
    
    dfs = []
    
    try:
        for file in files:
            contents = await file.read()
            # We need a way to just get the dataframe first. 
            # I will refactor logic.py to expose a clean function or handle this.
            # For now, let's assume process_business_data returns (metrics, df).
            # We will ignore metrics for individual files and re-calculate later.
            try:
                result = process_business_data(contents)
                if isinstance(result, tuple):
                    _, df = result
                    dfs.append(df)
            except Exception as e:
                print(f"Error processing text in {file.filename}: {e}")
                # continue?
        
        if not dfs:
             return {"error": "No valid data found in files", "data_exists": False}
             
        # Combine
        import pandas as pd
        active_df = pd.concat(dfs, ignore_index=True)
        print(f"Combined DataFrame Shape: {active_df.shape}")
        
        # We need to re-generate the initial dashboard view based on the combined data.
        # Ideally, logic.py should have a 'calculate_metrics(df)' function.
        # I'll add that to logic.py next. 
        # For now, let's call a new function I will create: `generate_dashboard_data(df)`
        from logic import generate_dashboard_data
        data = generate_dashboard_data(active_df)

        view = build_dashboard_view(data)
        return view

    except Exception as e:
        print(f"Error processing files: {e}")
        return {"error": str(e), "data_exists": False}

@app.post("/chat")
async def chat_analyst(request: ChatRequest):
    global active_df
    if active_df is None:
        return {
            "type": "text", 
            "props": {"content": "Please upload an Excel file first.", "className": "text-red-500 font-medium"}
        }
    
    # Delegate to simple analyst
    return simple_analyst.analyze_query(request.message, active_df)
