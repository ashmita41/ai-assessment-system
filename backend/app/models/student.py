"""
Student Models - Pydantic Models for Student Management

This module defines data models for student information including:
- Student metadata
- Registration data
- Performance tracking

These models are used for:
1. Student registration (manual or auto-extracted from submissions)
2. Student information retrieval
3. Performance analytics

Why separate Student model?
- Students exist independently of submissions
- Same student can have multiple submissions across tests
- Enables student performance tracking over time
- Normalization: Store student info once, reference by ID

Collection in MongoDB: 'students'
"""

from pydantic import BaseModel, Field, validator, EmailStr
from typing import Optional
from datetime import datetime
import re


# ============================================================================
# Student Creation/Update Models (API Request)
# ============================================================================

class StudentCreate(BaseModel):
    """
    Model for creating/registering a new student
    
    Used when:
    1. Teacher manually registers students
    2. Auto-registration from first submission
    
    Attributes:
        name: Student's full name
        roll_number: Unique roll number (within institution)
        class_section: Class and section (e.g., "10-A", "12-Science")
        email: Optional student email
        phone: Optional contact number
    """
    name: str = Field(
        ...,
        description="Student's full name",
        min_length=1,
        max_length=200
    )
    roll_number: str = Field(
        ...,
        description="Unique roll number",
        min_length=1,
        max_length=50
    )
    class_section: str = Field(
        ...,
        description="Class and section (e.g., '10-A')",
        min_length=1,
        max_length=50
    )
    email: Optional[EmailStr] = Field(
        None,
        description="Student's email address"
    )
    phone: Optional[str] = Field(
        None,
        description="Contact number",
        max_length=20
    )
    
    @validator('name')
    def name_must_not_be_empty(cls, v):
        """Ensure name is not just whitespace"""
        if not v or not v.strip():
            raise ValueError('Name cannot be empty or whitespace')
        return v.strip()
    
    @validator('roll_number')
    def roll_number_format(cls, v):
        """
        Validate roll number format
        
        Roll numbers should be alphanumeric (letters and numbers).
        Remove leading/trailing whitespace.
        """
        if not v or not v.strip():
            raise ValueError('Roll number cannot be empty')
        
        cleaned = v.strip()
        
        # Allow alphanumeric, hyphens, and underscores
        if not re.match(r'^[A-Za-z0-9_-]+$', cleaned):
            raise ValueError(
                'Roll number should contain only letters, numbers, '
                'hyphens, and underscores'
            )
        
        return cleaned.upper()  # Standardize to uppercase
    
    @validator('class_section')
    def class_section_must_not_be_empty(cls, v):
        """Ensure class/section is not just whitespace"""
        if not v or not v.strip():
            raise ValueError('Class/section cannot be empty')
        return v.strip()
    
    @validator('phone')
    def phone_format(cls, v):
        """
        Basic phone number validation
        
        Removes spaces and special characters except + and -
        """
        if v is None:
            return v
        
        # Remove spaces
        cleaned = v.strip().replace(' ', '')
        
        # Allow numbers, +, and -
        if not re.match(r'^[\d+()-]+$', cleaned):
            raise ValueError(
                'Phone number should contain only digits, +, -, (, )'
            )
        
        return cleaned
    
    class Config:
        """Pydantic configuration"""
        json_schema_extra = {
            "example": {
                "name": "Rahul Sharma",
                "roll_number": "2024-10-A-15",
                "class_section": "10-A",
                "email": "rahul.sharma@school.edu",
                "phone": "+91-9876543210"
            }
        }


class StudentUpdate(BaseModel):
    """
    Model for updating student information
    
    All fields are optional - only provided fields will be updated.
    Roll number typically shouldn't change, but included for flexibility.
    """
    name: Optional[str] = Field(
        None,
        description="Student's full name",
        min_length=1,
        max_length=200
    )
    roll_number: Optional[str] = Field(
        None,
        description="Unique roll number",
        min_length=1,
        max_length=50
    )
    class_section: Optional[str] = Field(
        None,
        description="Class and section",
        min_length=1,
        max_length=50
    )
    email: Optional[EmailStr] = Field(
        None,
        description="Student's email address"
    )
    phone: Optional[str] = Field(
        None,
        description="Contact number",
        max_length=20
    )
    
    @validator('name')
    def name_must_not_be_empty(cls, v):
        """Ensure name is not just whitespace if provided"""
        if v is not None and (not v or not v.strip()):
            raise ValueError('Name cannot be empty or whitespace')
        return v.strip() if v else v
    
    @validator('roll_number')
    def roll_number_format(cls, v):
        """Validate roll number format if provided"""
        if v is None:
            return v
        
        if not v or not v.strip():
            raise ValueError('Roll number cannot be empty')
        
        cleaned = v.strip()
        
        if not re.match(r'^[A-Za-z0-9_-]+$', cleaned):
            raise ValueError(
                'Roll number should contain only letters, numbers, '
                'hyphens, and underscores'
            )
        
        return cleaned.upper()


# ============================================================================
# Student Response Models (API Response)
# ============================================================================

class StudentResponse(BaseModel):
    """
    Complete student information (API response)
    
    Returned when fetching student details.
    Includes all metadata and registration info.
    
    Attributes:
        student_id: Unique student identifier (generated)
        name: Student's full name
        roll_number: Roll number
        class_section: Class and section
        email: Email address (if available)
        phone: Contact number (if available)
        created_at: When student was registered
        total_submissions: Number of submissions made
        average_score: Average score across all tests (if any)
    """
    student_id: str = Field(
        ...,
        description="Unique student identifier"
    )
    name: str = Field(
        ...,
        description="Student's full name"
    )
    roll_number: str = Field(
        ...,
        description="Unique roll number"
    )
    class_section: str = Field(
        ...,
        description="Class and section"
    )
    email: Optional[str] = Field(
        None,
        description="Email address"
    )
    phone: Optional[str] = Field(
        None,
        description="Contact number"
    )
    created_at: datetime = Field(
        ...,
        description="Registration timestamp"
    )
    total_submissions: int = Field(
        0,
        description="Total number of submissions",
        ge=0
    )
    average_score: Optional[float] = Field(
        None,
        description="Average score percentage across all tests"
    )
    
    class Config:
        """Pydantic configuration"""
        json_schema_extra = {
            "example": {
                "student_id": "student_64a1b2c3d4e5f6",
                "name": "Rahul Sharma",
                "roll_number": "2024-10-A-15",
                "class_section": "10-A",
                "email": "rahul.sharma@school.edu",
                "phone": "+91-9876543210",
                "created_at": "2025-12-01T10:00:00",
                "total_submissions": 5,
                "average_score": 78.5
            }
        }


class StudentSummary(BaseModel):
    """
    Brief student information (for lists)
    
    Used when returning multiple students.
    Contains only essential identification info.
    """
    student_id: str = Field(..., description="Unique student identifier")
    name: str = Field(..., description="Student's full name")
    roll_number: str = Field(..., description="Roll number")
    class_section: str = Field(..., description="Class and section")
    
    class Config:
        """Pydantic configuration"""
        json_schema_extra = {
            "example": {
                "student_id": "student_64a1b2c3d4e5f6",
                "name": "Rahul Sharma",
                "roll_number": "2024-10-A-15",
                "class_section": "10-A"
            }
        }


# ============================================================================
# Student Metadata Extraction (from submission)
# ============================================================================

class ExtractedStudentMetadata(BaseModel):
    """
    Student information extracted from handwritten submission
    
    GPT-4 Vision extracts this from the first page of student's answer sheet.
    Used for auto-registration if student doesn't exist.
    
    Attributes:
        name: Extracted student name (null if not found)
        roll_number: Extracted roll number (null if not found)
        class_section: Extracted class/section (null if not found)
        date: Extracted date if visible (null if not found)
        confidence: Extraction confidence (high/medium/low)
    """
    name: Optional[str] = Field(
        None,
        description="Extracted student name"
    )
    roll_number: Optional[str] = Field(
        None,
        description="Extracted roll number"
    )
    class_section: Optional[str] = Field(
        None,
        description="Extracted class/section"
    )
    date: Optional[str] = Field(
        None,
        description="Extracted date from answer sheet"
    )
    confidence: str = Field(
        "unknown",
        description="Extraction confidence level"
    )
    
    @validator('roll_number')
    def standardize_roll_number(cls, v):
        """Standardize extracted roll number to uppercase"""
        return v.upper() if v else v
    
    def is_complete(self) -> bool:
        """
        Check if all essential fields are extracted
        
        Returns:
            bool: True if name, roll_number, and class_section are present
        """
        return bool(self.name and self.roll_number and self.class_section)
    
    class Config:
        """Pydantic configuration"""
        json_schema_extra = {
            "example": {
                "name": "Rahul Sharma",
                "roll_number": "2024-10-A-15",
                "class_section": "10-A",
                "date": "2025-12-21",
                "confidence": "high"
            }
        }


# ============================================================================
# Student Search/Filter Models
# ============================================================================

class StudentSearchParams(BaseModel):
    """
    Parameters for searching/filtering students
    
    Used for finding students by various criteria.
    All fields optional - combines filters with AND logic.
    """
    name: Optional[str] = Field(
        None,
        description="Search by name (partial match)"
    )
    roll_number: Optional[str] = Field(
        None,
        description="Search by roll number (exact match)"
    )
    class_section: Optional[str] = Field(
        None,
        description="Filter by class/section"
    )
    limit: int = Field(
        50,
        description="Maximum results to return",
        ge=1,
        le=1000
    )
    offset: int = Field(
        0,
        description="Results to skip (for pagination)",
        ge=0
    )
    
    class Config:
        """Pydantic configuration"""
        json_schema_extra = {
            "example": {
                "class_section": "10-A",
                "limit": 50,
                "offset": 0
            }
        }


# ============================================================================
# Student Bulk Operations
# ============================================================================

class StudentBulkCreate(BaseModel):
    """
    Model for bulk student registration
    
    Used when teacher uploads a CSV/Excel file with student list.
    """
    students: list[StudentCreate] = Field(
        ...,
        description="List of students to register",
        min_items=1,
        max_items=1000  # Prevent abuse
    )
    
    @validator('students')
    def check_duplicate_roll_numbers(cls, v):
        """
        Ensure no duplicate roll numbers in the batch
        
        Prevents accidental duplicates in bulk upload.
        """
        roll_numbers = [student.roll_number for student in v]
        if len(roll_numbers) != len(set(roll_numbers)):
            raise ValueError('Duplicate roll numbers found in batch')
        return v
    
    class Config:
        """Pydantic configuration"""
        json_schema_extra = {
            "example": {
                "students": [
                    {
                        "name": "Rahul Sharma",
                        "roll_number": "2024-10-A-15",
                        "class_section": "10-A"
                    },
                    {
                        "name": "Priya Singh",
                        "roll_number": "2024-10-A-16",
                        "class_section": "10-A"
                    }
                ]
            }
        }


class StudentBulkResponse(BaseModel):
    """
    Response after bulk student registration
    
    Reports success/failure for each student in the batch.
    """
    total: int = Field(..., description="Total students in request")
    successful: int = Field(..., description="Successfully registered")
    failed: int = Field(..., description="Failed to register")
    errors: list[dict] = Field(
        default_factory=list,
        description="List of errors for failed registrations"
    )
    student_ids: list[str] = Field(
        default_factory=list,
        description="IDs of successfully registered students"
    )
    
    class Config:
        """Pydantic configuration"""
        json_schema_extra = {
            "example": {
                "total": 2,
                "successful": 2,
                "failed": 0,
                "errors": [],
                "student_ids": [
                    "student_64a1b2c3d4e5f6",
                    "student_64a1b2c3d4e5f7"
                ]
            }
        }


# ============================================================================
# Notes on Student Model Design
# ============================================================================

"""
Why these validations?

1. Roll Number Standardization:
   - Converted to uppercase: "2024-10-a-15" → "2024-10-A-15"
   - Prevents duplicate entries due to case differences
   - Easier to search and match

2. Name/Class Trimming:
   - Removes leading/trailing whitespace
   - Prevents "Rahul" vs "Rahul " duplicates
   - Cleaner data storage

3. Phone Format:
   - Flexible format (allows +, -, (), digits)
   - Accommodates different country formats
   - Basic validation without being too strict

4. Email Validation:
   - Uses EmailStr from Pydantic
   - Ensures valid email format
   - Optional field (not all students have email)

Design Decisions:

1. student_id vs roll_number:
   - student_id: System-generated, globally unique
   - roll_number: School-assigned, may change or have collisions
   - Always use student_id for internal references

2. Separate Create/Update/Response:
   - Create: What teacher provides during registration
   - Update: Partial updates (all fields optional)
   - Response: Complete info including computed fields

3. ExtractedStudentMetadata:
   - Different from StudentCreate (no validation)
   - May have null fields (extraction failed)
   - Used for matching existing students or creating new ones

4. Bulk Operations:
   - Prevents duplicate roll numbers in same batch
   - Limited to 1000 students per request (prevent abuse)
   - Detailed error reporting per student
"""

