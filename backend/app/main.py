"""
AI Assessment System - FastAPI Application Entry Point

This is the main application file that:
1. Initializes the FastAPI application
2. Configures middleware (CORS, error handling)
3. Registers all API routes
4. Sets up startup and shutdown events
5. Provides health check endpoints

Why FastAPI?
- Automatic API documentation (Swagger UI at /docs)
- Built-in data validation with Pydantic
- Async support for better performance
- Type hints for better IDE support
- Fast execution (comparable to NodeJS and Go)

How to run:
    Development: uvicorn app.main:app --reload --port 8000
    Production:  uvicorn app.main:app --host 0.0.0.0 --port 8000

Author: AI Assessment Team
Created: December 21, 2025
"""

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
import time

from app.config import get_settings
from app.database import (
    initialize_database,
    close_database_connection,
    check_database_health
)

# Import routes (will be uncommented as we create them)
# from app.routes import upload, processing, teacher, student


# ============================================================================
# Application Lifespan Management
# ============================================================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan manager
    
    Handles startup and shutdown events:
    - Startup: Initialize database connections, create indexes
    - Shutdown: Close connections, cleanup resources
    
    Why use lifespan?
    - Ensures resources are properly initialized before handling requests
    - Guarantees cleanup on shutdown (prevents resource leaks)
    - Modern FastAPI pattern (replaces @app.on_event)
    """
    # =========================================================================
    # STARTUP EVENTS
    # =========================================================================
    print("\n" + "="*70)
    print("🚀 AI Assessment System Starting...")
    print("="*70)
    
    settings = get_settings()
    
    # Initialize database connection and create indexes
    try:
        initialize_database()
        print("✓ Database initialized successfully")
    except Exception as e:
        print(f"✗ Database initialization failed: {e}")
        print("⚠️  Application may not function correctly")
    
    # Check database health
    if check_database_health():
        print("✓ Database health check passed")
    else:
        print("✗ Database health check failed")
    
    print(f"\n📊 Application Configuration:")
    print(f"   Environment: {settings.APP_ENV}")
    print(f"   Debug Mode: {settings.DEBUG}")
    print(f"   Port: {settings.API_PORT}")
    print(f"   Database: {settings.DATABASE_NAME}")
    print(f"   S3 Bucket: {settings.S3_BUCKET_NAME}")
    print(f"   GPT Model: {settings.GPT_MODEL}")
    
    print("\n✓ Application startup complete!")
    print(f"📝 API Documentation: http://localhost:{settings.API_PORT}/docs")
    print(f"🔍 Health Check: http://localhost:{settings.API_PORT}/health")
    print("="*70 + "\n")
    
    # Application runs here (yields control to FastAPI)
    yield
    
    # =========================================================================
    # SHUTDOWN EVENTS
    # =========================================================================
    print("\n" + "="*70)
    print("🛑 AI Assessment System Shutting Down...")
    print("="*70)
    
    # Close database connection
    close_database_connection()
    
    print("✓ Cleanup complete")
    print("="*70 + "\n")


# ============================================================================
# FastAPI Application Instance
# ============================================================================

app = FastAPI(
    title="AI Assessment System API",
    description="""
    AI-powered automated assessment system for handwritten answer sheets.
    
    ## Features
    * 📄 Upload question papers, answer keys, and student submissions
    * 🤖 AI-powered handwriting extraction using GPT-4 Vision
    * ✅ Automated answer evaluation with confidence scoring
    * 👨‍🏫 Teacher review and score override capabilities
    * 📊 Student performance analytics and insights
    * 📈 Class-wide performance analytics
    
    ## Workflow
    1. **Upload**: Teacher uploads question paper and answer key
    2. **Submit**: Upload combined student submission PDF
    3. **Process**: System extracts text and evaluates answers
    4. **Review**: Teacher reviews low-confidence evaluations
    5. **Results**: Students view their results and feedback
    6. **Analytics**: Generate insights and recommendations
    """,
    version="1.0.0",
    docs_url="/docs",           # Swagger UI documentation
    redoc_url="/redoc",         # ReDoc documentation (alternative UI)
    lifespan=lifespan,          # Lifespan manager for startup/shutdown
)


# ============================================================================
# Middleware Configuration
# ============================================================================

# CORS Middleware - Cross-Origin Resource Sharing
# Allows frontend applications from different domains to access this API
settings = get_settings()

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS.split(","),  # Which domains can access
    allow_credentials=True,                              # Allow cookies
    allow_methods=["*"],                                 # Allow all HTTP methods
    allow_headers=["*"],                                 # Allow all headers
)

# Why CORS?
# - Browser security prevents cross-domain requests by default
# - Our API might be accessed from a frontend on a different domain
# - CORS middleware adds headers to allow these requests


# Request Logging Middleware
@app.middleware("http")
async def log_requests(request: Request, call_next):
    """
    Log all incoming requests
    
    Logs:
    - Request method and path
    - Processing time
    - Response status code
    
    Why middleware?
    - Runs for every request automatically
    - Useful for debugging and monitoring
    - Can measure performance
    """
    start_time = time.time()
    
    # Process the request
    response = await call_next(request)
    
    # Calculate processing time
    process_time = time.time() - start_time
    
    # Log request details
    print(
        f"📥 {request.method} {request.url.path} "
        f"- Status: {response.status_code} "
        f"- Time: {process_time:.2f}s"
    )
    
    # Add processing time to response headers
    response.headers["X-Process-Time"] = str(process_time)
    
    return response


# ============================================================================
# Health Check Endpoints
# ============================================================================

@app.get(
    "/health",
    tags=["System"],
    summary="Health Check",
    description="Check if the API is running and database is connected"
)
async def health_check():
    """
    Health check endpoint
    
    Returns application status and database connectivity.
    Useful for:
    - Load balancers to check if service is healthy
    - Monitoring systems
    - Quick status verification
    
    Returns:
        dict: Health status information
    """
    db_healthy = check_database_health()
    
    return {
        "status": "healthy" if db_healthy else "degraded",
        "api": "running",
        "database": "connected" if db_healthy else "disconnected",
        "version": "1.0.0",
        "environment": settings.APP_ENV
    }


@app.get(
    "/",
    tags=["System"],
    summary="Root Endpoint",
    description="Welcome message and API information"
)
async def root():
    """
    Root endpoint - Welcome message
    
    Provides basic information about the API and links to documentation.
    """
    return {
        "message": "Welcome to AI Assessment System API",
        "version": "1.0.0",
        "documentation": "/docs",
        "health_check": "/health",
        "status": "operational"
    }


# ============================================================================
# Error Handlers
# ============================================================================

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """
    Global exception handler
    
    Catches any unhandled exceptions and returns a proper error response.
    Prevents the API from crashing and exposing sensitive information.
    
    Args:
        request: The request that caused the error
        exc: The exception that was raised
        
    Returns:
        JSONResponse: Error response in standard format
    """
    # Log the error (in production, send to logging service)
    print(f"❌ Unhandled exception: {str(exc)}")
    if settings.DEBUG:
        print(f"   Request: {request.method} {request.url}")
        import traceback
        print(f"   Traceback: {traceback.format_exc()}")
    
    # Return error response
    # In production, don't expose internal error details
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": "Internal Server Error",
            "message": str(exc) if settings.DEBUG else "An unexpected error occurred",
            "path": str(request.url),
            "method": request.method
        }
    )


# ============================================================================
# Route Registration
# ============================================================================
# Register all API route modules

# Import route modules
from app.routes import upload, processing, teacher, student, tests

# Register routes with prefixes
app.include_router(
    upload.router,
    prefix="/api/upload",
    tags=["Upload"]
)

app.include_router(
    tests.router
    # Note: tests.router already has prefix="/api/tests" defined
)

app.include_router(
    processing.router
    # Note: processing.router already has prefix="/api/processing" defined
)

app.include_router(
    teacher.router
    # Note: teacher.router already has prefix="/api/teacher" defined
)

app.include_router(
    student.router
    # Note: student.router already has prefix="/api/student" defined
)

# Why include_router?
# - Organizes routes by functionality
# - Adds common prefix to all routes in a module
# - Groups routes in API documentation
# - Makes code more maintainable

print("✓ API routes registered successfully")


# ============================================================================
# Development Entry Point
# ============================================================================

if __name__ == "__main__":
    """
    Direct execution for development
    
    Run this file directly: python app/main.py
    This will start the development server with hot reload.
    
    For production, use: uvicorn app.main:app --host 0.0.0.0 --port 8000
    """
    import uvicorn
    
    uvicorn.run(
        "app.main:app",
        host=settings.API_HOST,
        port=settings.API_PORT,
        reload=settings.DEBUG,  # Auto-reload on code changes in development
        log_level=settings.LOG_LEVEL.lower()
    )

