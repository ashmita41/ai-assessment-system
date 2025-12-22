"""
Common Models - Shared Pydantic Models Used Across All Endpoints

This module defines common data models used throughout the API:
- Standard API responses
- Error responses
- Pagination models
- Status messages
- Health check responses

These models ensure consistent API responses across all endpoints.

Why separate common models?
- Consistency: All endpoints use same response structure
- DRY principle: Define once, use everywhere
- API contract: Clients know what to expect
- Easy maintenance: Update in one place
"""

from pydantic import BaseModel, Field
from typing import Optional, Any, List, Generic, TypeVar
from datetime import datetime
from enum import Enum


# ============================================================================
# Generic Type for Pagination
# ============================================================================

T = TypeVar('T')  # Generic type for paginated data


# ============================================================================
# Status and Message Enums
# ============================================================================

class ResponseStatus(str, Enum):
    """
    Standard response status codes
    
    Used to indicate success/failure in API responses.
    """
    SUCCESS = "success"
    ERROR = "error"
    WARNING = "warning"
    PENDING = "pending"


# ============================================================================
# Standard API Response Models
# ============================================================================

class APIResponse(BaseModel):
    """
    Standard API response wrapper
    
    All API endpoints should return this structure for consistency.
    Generic wrapper that can contain any data type.
    
    Attributes:
        status: Response status (success/error/warning)
        message: Human-readable message
        data: Response payload (any type)
        timestamp: When response was generated
    """
    status: ResponseStatus = Field(
        ...,
        description="Response status"
    )
    message: str = Field(
        ...,
        description="Human-readable message"
    )
    data: Optional[Any] = Field(
        None,
        description="Response payload"
    )
    timestamp: datetime = Field(
        default_factory=datetime.utcnow,
        description="Response timestamp"
    )
    
    class Config:
        """Pydantic configuration"""
        json_schema_extra = {
            "example": {
                "status": "success",
                "message": "Operation completed successfully",
                "data": {"id": "123", "name": "Example"},
                "timestamp": "2025-12-21T10:30:00"
            }
        }


class SuccessResponse(APIResponse):
    """
    Success response (convenience class)
    
    Pre-filled with success status.
    """
    status: ResponseStatus = Field(
        default=ResponseStatus.SUCCESS,
        description="Response status"
    )


class ErrorResponse(BaseModel):
    """
    Error response structure
    
    Returned when an error occurs.
    Provides detailed error information for debugging.
    
    Attributes:
        status: Always "error"
        error: Error type/code
        message: Human-readable error message
        details: Additional error details (optional)
        path: API endpoint where error occurred
        timestamp: When error occurred
    """
    status: ResponseStatus = Field(
        default=ResponseStatus.ERROR,
        description="Response status"
    )
    error: str = Field(
        ...,
        description="Error type or code"
    )
    message: str = Field(
        ...,
        description="Human-readable error message"
    )
    details: Optional[dict] = Field(
        None,
        description="Additional error details"
    )
    path: str = Field(
        ...,
        description="API endpoint path"
    )
    timestamp: datetime = Field(
        default_factory=datetime.utcnow,
        description="Error timestamp"
    )
    
    class Config:
        """Pydantic configuration"""
        json_schema_extra = {
            "example": {
                "status": "error",
                "error": "ValidationError",
                "message": "Invalid input data",
                "details": {
                    "field": "roll_number",
                    "issue": "Roll number already exists"
                },
                "path": "/api/students",
                "timestamp": "2025-12-21T10:30:00"
            }
        }


# ============================================================================
# Pagination Models
# ============================================================================

class PaginationParams(BaseModel):
    """
    Pagination parameters for list endpoints
    
    Used in query parameters to paginate results.
    
    Attributes:
        page: Page number (1-indexed)
        limit: Items per page
        offset: Items to skip (calculated from page and limit)
    """
    page: int = Field(
        1,
        description="Page number (1-indexed)",
        ge=1
    )
    limit: int = Field(
        50,
        description="Items per page",
        ge=1,
        le=1000
    )
    
    @property
    def offset(self) -> int:
        """Calculate offset from page and limit"""
        return (self.page - 1) * self.limit
    
    class Config:
        """Pydantic configuration"""
        json_schema_extra = {
            "example": {
                "page": 1,
                "limit": 50
            }
        }


class PaginatedResponse(BaseModel, Generic[T]):
    """
    Paginated response wrapper
    
    Used for endpoints that return lists of items.
    Provides pagination metadata along with data.
    
    Attributes:
        items: List of items for current page
        total: Total number of items across all pages
        page: Current page number
        limit: Items per page
        total_pages: Total number of pages
        has_next: Whether there's a next page
        has_previous: Whether there's a previous page
    """
    items: List[T] = Field(
        default_factory=list,
        description="Items for current page"
    )
    total: int = Field(
        ...,
        description="Total number of items",
        ge=0
    )
    page: int = Field(
        ...,
        description="Current page number",
        ge=1
    )
    limit: int = Field(
        ...,
        description="Items per page",
        ge=1
    )
    total_pages: int = Field(
        ...,
        description="Total number of pages",
        ge=0
    )
    has_next: bool = Field(
        ...,
        description="Whether there's a next page"
    )
    has_previous: bool = Field(
        ...,
        description="Whether there's a previous page"
    )
    
    @classmethod
    def create(cls, items: List[T], total: int, page: int, limit: int):
        """
        Factory method to create paginated response
        
        Args:
            items: Items for current page
            total: Total number of items
            page: Current page number
            limit: Items per page
            
        Returns:
            PaginatedResponse: Paginated response with metadata
        """
        total_pages = (total + limit - 1) // limit  # Ceiling division
        
        return cls(
            items=items,
            total=total,
            page=page,
            limit=limit,
            total_pages=total_pages,
            has_next=page < total_pages,
            has_previous=page > 1
        )
    
    class Config:
        """Pydantic configuration"""
        json_schema_extra = {
            "example": {
                "items": [],
                "total": 100,
                "page": 1,
                "limit": 50,
                "total_pages": 2,
                "has_next": True,
                "has_previous": False
            }
        }


# ============================================================================
# Operation Status Models
# ============================================================================

class OperationStatus(BaseModel):
    """
    Status of a long-running operation
    
    Used for tracking background tasks.
    
    Attributes:
        operation_id: Unique operation identifier
        status: Current status
        progress: Progress percentage (0-100)
        message: Status message
        started_at: When operation started
        completed_at: When operation completed (if finished)
        error: Error message (if failed)
    """
    operation_id: str = Field(
        ...,
        description="Unique operation identifier"
    )
    status: str = Field(
        ...,
        description="Current status (pending/processing/completed/failed)"
    )
    progress: int = Field(
        0,
        description="Progress percentage",
        ge=0,
        le=100
    )
    message: str = Field(
        ...,
        description="Current status message"
    )
    started_at: datetime = Field(
        ...,
        description="When operation started"
    )
    completed_at: Optional[datetime] = Field(
        None,
        description="When operation completed"
    )
    error: Optional[str] = Field(
        None,
        description="Error message if failed"
    )
    
    class Config:
        """Pydantic configuration"""
        json_schema_extra = {
            "example": {
                "operation_id": "op_64a1b2c3d4e5f6",
                "status": "processing",
                "progress": 45,
                "message": "Processing page 3 of 5",
                "started_at": "2025-12-21T10:30:00",
                "completed_at": None,
                "error": None
            }
        }


# ============================================================================
# Health Check Models
# ============================================================================

class HealthCheckResponse(BaseModel):
    """
    Health check response
    
    Returned by /health endpoint.
    Indicates service and dependency health.
    
    Attributes:
        status: Overall health status
        api: API service status
        database: Database connection status
        storage: S3 storage status
        version: API version
        environment: Current environment
        timestamp: Check timestamp
    """
    status: str = Field(
        ...,
        description="Overall health status (healthy/degraded/unhealthy)"
    )
    api: str = Field(
        ...,
        description="API service status"
    )
    database: str = Field(
        ...,
        description="Database status"
    )
    storage: Optional[str] = Field(
        None,
        description="Storage service status"
    )
    version: str = Field(
        ...,
        description="API version"
    )
    environment: str = Field(
        ...,
        description="Environment (development/staging/production)"
    )
    timestamp: datetime = Field(
        default_factory=datetime.utcnow,
        description="Health check timestamp"
    )
    
    class Config:
        """Pydantic configuration"""
        json_schema_extra = {
            "example": {
                "status": "healthy",
                "api": "running",
                "database": "connected",
                "storage": "accessible",
                "version": "1.0.0",
                "environment": "development",
                "timestamp": "2025-12-21T10:30:00"
            }
        }


# ============================================================================
# File Upload Models
# ============================================================================

class FileUploadResponse(BaseModel):
    """
    Response after file upload
    
    Returned after successful file upload to S3.
    
    Attributes:
        file_id: Unique file identifier
        filename: Original filename
        s3_url: S3 URL of uploaded file
        file_size: File size in bytes
        content_type: MIME type
        uploaded_at: Upload timestamp
    """
    file_id: str = Field(
        ...,
        description="Unique file identifier"
    )
    filename: str = Field(
        ...,
        description="Original filename"
    )
    s3_url: str = Field(
        ...,
        description="S3 URL of uploaded file"
    )
    file_size: int = Field(
        ...,
        description="File size in bytes",
        ge=0
    )
    content_type: str = Field(
        ...,
        description="MIME type"
    )
    uploaded_at: datetime = Field(
        default_factory=datetime.utcnow,
        description="Upload timestamp"
    )
    
    class Config:
        """Pydantic configuration"""
        json_schema_extra = {
            "example": {
                "file_id": "file_64a1b2c3d4e5f6",
                "filename": "test_submissions.pdf",
                "s3_url": "https://bucket.s3.region.amazonaws.com/uploads/test_submissions.pdf",
                "file_size": 5242880,
                "content_type": "application/pdf",
                "uploaded_at": "2025-12-21T10:30:00"
            }
        }


# ============================================================================
# Validation Error Model
# ============================================================================

class ValidationError(BaseModel):
    """
    Validation error details
    
    Provides detailed information about validation failures.
    
    Attributes:
        field: Field that failed validation
        message: Error message
        type: Error type
        value: Value that failed validation
    """
    field: str = Field(
        ...,
        description="Field name that failed validation"
    )
    message: str = Field(
        ...,
        description="Validation error message"
    )
    type: str = Field(
        ...,
        description="Error type"
    )
    value: Optional[Any] = Field(
        None,
        description="Value that failed validation"
    )
    
    class Config:
        """Pydantic configuration"""
        json_schema_extra = {
            "example": {
                "field": "roll_number",
                "message": "Roll number should contain only letters and numbers",
                "type": "value_error",
                "value": "2024@10A"
            }
        }


# ============================================================================
# ID Response (for creation operations)
# ============================================================================

class IDResponse(BaseModel):
    """
    Simple ID response
    
    Returned after creating a resource.
    Contains only the new resource ID.
    
    Attributes:
        id: Created resource ID
        message: Success message
        created_at: Creation timestamp
    """
    id: str = Field(
        ...,
        description="Created resource ID"
    )
    message: str = Field(
        ...,
        description="Success message"
    )
    created_at: datetime = Field(
        default_factory=datetime.utcnow,
        description="Creation timestamp"
    )
    
    class Config:
        """Pydantic configuration"""
        json_schema_extra = {
            "example": {
                "id": "resource_64a1b2c3d4e5f6",
                "message": "Resource created successfully",
                "created_at": "2025-12-21T10:30:00"
            }
        }


# ============================================================================
# Delete Response
# ============================================================================

class DeleteResponse(BaseModel):
    """
    Response after deletion
    
    Confirms successful resource deletion.
    
    Attributes:
        id: Deleted resource ID
        message: Confirmation message
        deleted_at: Deletion timestamp
    """
    id: str = Field(
        ...,
        description="Deleted resource ID"
    )
    message: str = Field(
        ...,
        description="Confirmation message"
    )
    deleted_at: datetime = Field(
        default_factory=datetime.utcnow,
        description="Deletion timestamp"
    )
    
    class Config:
        """Pydantic configuration"""
        json_schema_extra = {
            "example": {
                "id": "resource_64a1b2c3d4e5f6",
                "message": "Resource deleted successfully",
                "deleted_at": "2025-12-21T10:30:00"
            }
        }


# ============================================================================
# Notes on Common Models Design
# ============================================================================

"""
Why these common models?

1. APIResponse & SuccessResponse:
   - Consistent response structure across all endpoints
   - Clients can reliably parse responses
   - Easy to add metadata (timestamps, request IDs, etc.)

2. ErrorResponse:
   - Standardized error format
   - Detailed error information for debugging
   - Path and timestamp help with troubleshooting

3. PaginatedResponse:
   - Generic (works with any data type)
   - Includes all pagination metadata
   - has_next/has_previous simplify client-side logic
   - Factory method create() handles calculation

4. OperationStatus:
   - Track long-running background tasks
   - Progress indication for better UX
   - Consistent status checking across operations

5. HealthCheckResponse:
   - Comprehensive health information
   - Helps with monitoring and alerting
   - Version and environment for debugging

Best Practices:
- Use APIResponse for all successful operations
- Use ErrorResponse for all errors
- Use PaginatedResponse for all list endpoints
- Include timestamps in all responses
- Provide human-readable messages

Example Usage:

# Success response
return APIResponse(
    status=ResponseStatus.SUCCESS,
    message="Student created successfully",
    data=StudentResponse(...)
)

# Error response
return ErrorResponse(
    error="ValidationError",
    message="Invalid roll number",
    path="/api/students",
    details={"field": "roll_number"}
)

# Paginated response
return PaginatedResponse.create(
    items=students,
    total=100,
    page=1,
    limit=50
)
"""

