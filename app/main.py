from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.routes import validation, detection, simple_validation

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
app.include_router(detection.router)
app.include_router(simple_validation.router)  # NEW: Simple one-step validation


@app.get("/")
async def root():
    return {
        "service": "DefexHunter Diagram Validation API",
        "version": "1.0.0",
        "status": "running",
        "endpoints": {
            "simple_validation": "/api/diagram/validate-auto (⭐ USE THIS - One step, automatic)",
            "manual_validation": "/api/diagram/validate (Manual format/type specification)",
            "format_detection": "/api/diagram/detect-format",
            "type_detection": "/api/diagram/detect-type",
            "format_validation": "/api/diagram/validate-format",
            "supported_formats": "/api/diagram/supported",
            "auto_detect": "/api/diagram/auto-detect"
        },
        "quick_start": "POST your diagram content to /api/diagram/validate-auto"
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)