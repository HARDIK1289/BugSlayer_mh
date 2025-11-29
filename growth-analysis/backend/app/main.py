from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.app.config.settings import settings
import uvicorn
import os
from backend.app.database.mongodb import connect_to_mongo, close_mongo_connection
from backend.app.api.routes import analysis # <-- NEW IMPORT

def create_app() -> FastAPI:
    """Initializes the FastAPI application and defines lifecycle events."""
    app = FastAPI(
        title=settings.APP_NAME,
        version="1.0.0",
        debug=settings.DEBUG,
    )

    # --- CORS Configuration ---
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"], 
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # --- Lifecycle Hooks (Startup/Shutdown) ---
    app.add_event_handler("startup", connect_to_mongo)
    app.add_event_handler("shutdown", close_mongo_connection)

    # --- Router Inclusion (NEW) ---
    app.include_router(analysis.router, prefix="/api/v1", tags=["Analysis"])
    # app.include_router(results.router, prefix="/api/v1", tags=["Results"]) # To be added later

    # Placeholder root endpoint
    @app.get("/")
    def read_root():
        return {"message": f"{settings.APP_NAME} operational. Check /docs for API schema."}

    return app

app = create_app()

if __name__ == "__main__":
    port = int(os.getenv("PORT", 8000)) 
    uvicorn.run("backend.app.main:app", host="0.0.0.0", port=port, reload=settings.DEBUG, log_level="info")