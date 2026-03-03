import os
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv
from fastapi.responses import FileResponse

# Import the LangGraph 'app' we built in the logic file
from agent_logic import app as langgraph_agent

load_dotenv()

app = FastAPI(title="ChemStream AI Backend")

# 1. SETUP CORS (Allows React to talk to FastAPI)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # In production, replace "*".pu with your specific URL
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 2. DEFINE THE REQUEST DATA STRUCTURE
class UserQuery(BaseModel):
    query: str

# 3. THE DISCOVERY ENDPOINT
@app.post("/discover")
async def run_discovery(request: UserQuery):
    try:
        # Invoke the LangGraph workflow 
        # This now returns the 'stretched' Docking scores + MW, LogP, HBA, HBD
        result = langgraph_agent.invoke({"query": request.query})
        
        # Ensure 'data' contains the new columns: MW, LogP, HBA, HBD
        return {
            "intent": result.get("intent"),
            "data": result.get("data", []), # This list of dicts now has your 6+ columns
            "chat_response": result.get("chat_response", ""), 
            "summary": result.get("report_text", "")
        }
    except Exception as e:
        print(f"Error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# 4. DOWNLOAD ENDPOINT
@app.get("/download")
async def get_report():
    file_path = "discovery_report.csv"
    if os.path.exists(file_path):
        return FileResponse(file_path, filename="discovery_report.csv", media_type="text/csv")
    raise HTTPException(status_code=404, detail="Report not found. Run a discovery first.")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)