from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app. api.routes import validation

app = FastAPI(
    title="DefexHunter - Diagram Validation Service",
    description="Static analysis and validation of UML diagrams with fuzzy logic risk assessment",
    version="1.0.0"
)

# CORS configuration (adjust for production)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Change to specific origins in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(validation.router)


@app.get("/")
async def root():
    return {
        "service": "DefexHunter Diagram Validation API",
        "version": "1.0.0",
        "status": "running"
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)