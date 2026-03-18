from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from typing import List
import uvicorn
from app.routes import router

app = FastAPI(
    title="Face Search API",
    description="Search your similar images",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router, prefix="/api/v1")

@app.get("/")
def root():
    return {
        "message": "Face Search API চলছে!",
        "endpoints": {
            "1_input_images": "POST /api/v1/faces/input",
            "2_search_gallery": "POST /api/v1/faces/search"
        }
    }

if __name__ == "__main__":
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
