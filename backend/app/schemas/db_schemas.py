"""
MongoDB Database Schemas

This module documents the MongoDB collection schemas used in the AI Assessment System.
While MongoDB is schema-less, defining expected schemas helps with:
1. Documentation: Clear understanding of data structure
2. Validation: Optional schema validation can be enabled
3. Consistency: Ensures all code follows same structure
4. Migration: Makes it easier to evolve schemas

Note: These are NOT Pydantic models. They describe MongoDB document structure.
For API models, see app/models/ package.

Collections:
1. tests: Test/assessment metadata
2. students: Student information
3. submissions: Submission tracking
4. evaluations: Evaluation results
5. logs: System logs
"""

from typing import TypedDict, Optional, List
from datetime import datetime


# ============================================================================
# Collection Names (Constants)
# ============================================================================

COLLECTION_TESTS = "tests"
COLLECTION_STUDENTS = "students"
COLLECTION_SUBMISSIONS = "submissions"
COLLECTION_EVALUATIONS = "evaluations"
COLLECTION_LOGS = "logs"


# ============================================================================
# Test Collection Schema
# ============================================================================

class QuestionStructureSchema(TypedDict):
    """Question structure within test document"""
    q_num: int                    # Question number
    q_text: str                   # Question text
    max_marks: float              # Maximum marks


class AnswerKeyDataSchema(TypedDict):
    """Answer key data within test document"""
    q_num: int                    # Question number
    model_answer: str             # Model answer text


class TestDocumentSchema(TypedDict):
    """
    MongoDB document schema for 'tests' collection
    
    Stores test metadata, question papers, and answer keys.
    
    Indexes:
    - test_id: unique
    - teacher_id: non-unique
    - status: non-unique
    """
    _id: str                                          # MongoDB ObjectId (auto-generated)
    test_id: str                                      # Unique test identifier
    teacher_id: str                                   # Teacher who created the test
    subject: str                                      # Subject name
    total_marks: float                                # Total marks for test
    test_name: Optional[str]                          # Optional test name
    description: Optional[str]                        # Optional description
    question_paper_s3_url: Optional[str]              # S3 URL of question paper PDF
    answer_key_s3_url: Optional[str]                  # S3 URL of answer key PDF
    question_structure: List[QuestionStructureSchema] # Parsed questions
    answer_key_data: List[AnswerKeyDataSchema]        # Parsed model answers
    upload_timestamp: datetime                        # When test was created
    status: str                                       # draft/active/completed/archived


# ============================================================================
# Student Collection Schema
# ============================================================================

class StudentDocumentSchema(TypedDict):
    """
    MongoDB document schema for 'students' collection
    
    Stores student information.
    
    Indexes:
    - student_id: unique
    - roll_number: non-unique (for quick lookup)
    """
    _id: str                      # MongoDB ObjectId
    student_id: str               # Unique student identifier
    name: str                     # Student full name
    roll_number: str              # Roll number (uppercase)
    class_section: str            # Class and section
    email: Optional[str]          # Email address
    phone: Optional[str]          # Contact number
    created_at: datetime          # Registration timestamp
    updated_at: datetime          # Last update timestamp


# ============================================================================
# Submission Collection Schema
# ============================================================================

class SubmissionDocumentSchema(TypedDict):
    """
    MongoDB document schema for 'submissions' collection
    
    Tracks student submission uploads and processing status.
    
    Indexes:
    - submission_id: unique
    - (test_id, student_id): compound index
    - processing_status: non-unique
    """
    _id: str                      # MongoDB ObjectId
    submission_id: str            # Unique submission identifier
    test_id: str                  # Test this submission belongs to
    student_id: Optional[str]     # Student ID (null if not yet identified)
    combined_pdf_s3_url: str      # Original combined PDF S3 URL
    extracted_pages: List[str]    # List of extracted page image S3 URLs
    processing_status: str        # pending/processing/completed/failed/manual_review
    error_message: Optional[str]  # Error message if processing failed
    submission_timestamp: datetime # When submission was uploaded
    processed_at: Optional[datetime] # When processing completed
    notes: Optional[str]          # Additional notes


# ============================================================================
# Evaluation Collection Schema
# ============================================================================

class AnswerEvaluationSchema(TypedDict):
    """Answer evaluation within evaluation document"""
    question_number: int          # Question number
    extracted_text: str           # Extracted student answer
    ai_score: Optional[float]     # AI-assigned score
    max_marks: float              # Maximum marks
    confidence_level: str         # high/medium/low
    needs_review: bool            # Whether teacher review needed
    teacher_override: Optional[float] # Teacher's score if overridden
    feedback: str                 # Feedback for student
    reasoning: str                # AI's reasoning (internal)
    is_suspicious: bool           # Flagged as suspicious
    alignment_flag: str           # matched/mismatch/missing/extra
    keywords_found: List[str]     # Keywords found
    keywords_missing: List[str]   # Keywords missing


class TeacherModificationSchema(TypedDict):
    """Teacher modification log within evaluation document"""
    question_number: int          # Question that was modified
    old_score: Optional[float]    # Original AI score
    new_score: float              # New score
    reason: str                   # Reason for modification
    timestamp: datetime           # When modification was made
    teacher_id: str               # Who made the modification


class EvaluationDocumentSchema(TypedDict):
    """
    MongoDB document schema for 'evaluations' collection
    
    Stores AI evaluation results and teacher overrides.
    
    Indexes:
    - evaluation_id: unique
    - (test_id, student_id): compound index
    - teacher_reviewed: non-unique
    """
    _id: str                                           # MongoDB ObjectId
    evaluation_id: str                                 # Unique evaluation identifier
    submission_id: str                                 # Related submission
    student_id: str                                    # Student
    test_id: str                                       # Test
    answers: List[AnswerEvaluationSchema]              # Evaluation per answer
    total_score: float                                 # Total score obtained
    max_total_score: float                             # Maximum possible score
    teacher_reviewed: bool                             # Whether teacher reviewed
    teacher_modifications: List[TeacherModificationSchema] # Log of modifications
    created_at: datetime                               # When evaluation was created
    updated_at: datetime                               # When last updated


# ============================================================================
# Logs Collection Schema
# ============================================================================

class LogDocumentSchema(TypedDict):
    """
    MongoDB document schema for 'logs' collection
    
    Stores system logs for errors and activities.
    
    Indexes:
    - timestamp: non-unique (for chronological queries)
    - log_type: non-unique (for filtering by type)
    """
    _id: str                      # MongoDB ObjectId
    log_type: str                 # error/warning/info
    module: str                   # Module where log originated
    message: str                  # Log message
    trace: Optional[str]          # Stack trace if error
    timestamp: datetime           # When log was created
    metadata: Optional[dict]      # Additional context


# ============================================================================
# Schema Validation Rules (Optional)
# ============================================================================

"""
MongoDB Schema Validation (Can be enabled for production)

MongoDB supports JSON Schema validation to enforce document structure.
Below are validation rules that can be applied to collections.

To enable validation on a collection:
```python
db.command({
    "collMod": "tests",
    "validator": TEST_VALIDATOR,
    "validationLevel": "moderate",  # or "strict"
    "validationAction": "error"     # or "warn"
})
```

Validation Levels:
- strict: All inserts and updates must pass validation
- moderate: Only updates to existing valid documents must pass

Validation Actions:
- error: Reject documents that fail validation
- warn: Log warning but allow document

For MVP, we're NOT enabling validation (flexibility during development).
For production, consider enabling with "moderate" level.
"""

# Test collection validator
TEST_VALIDATOR = {
    "$jsonSchema": {
        "bsonType": "object",
        "required": ["test_id", "teacher_id", "subject", "total_marks", "status"],
        "properties": {
            "test_id": {
                "bsonType": "string",
                "description": "Unique test identifier"
            },
            "teacher_id": {
                "bsonType": "string",
                "description": "Teacher who created test"
            },
            "subject": {
                "bsonType": "string",
                "minLength": 1,
                "description": "Subject name"
            },
            "total_marks": {
                "bsonType": "double",
                "minimum": 0,
                "description": "Total marks"
            },
            "status": {
                "enum": ["draft", "active", "completed", "archived"],
                "description": "Test status"
            }
        }
    }
}

# Student collection validator
STUDENT_VALIDATOR = {
    "$jsonSchema": {
        "bsonType": "object",
        "required": ["student_id", "name", "roll_number", "class_section"],
        "properties": {
            "student_id": {
                "bsonType": "string",
                "description": "Unique student identifier"
            },
            "name": {
                "bsonType": "string",
                "minLength": 1,
                "description": "Student name"
            },
            "roll_number": {
                "bsonType": "string",
                "minLength": 1,
                "description": "Roll number"
            },
            "class_section": {
                "bsonType": "string",
                "minLength": 1,
                "description": "Class and section"
            }
        }
    }
}

# Submission collection validator
SUBMISSION_VALIDATOR = {
    "$jsonSchema": {
        "bsonType": "object",
        "required": ["submission_id", "test_id", "processing_status"],
        "properties": {
            "submission_id": {
                "bsonType": "string",
                "description": "Unique submission identifier"
            },
            "test_id": {
                "bsonType": "string",
                "description": "Test ID"
            },
            "processing_status": {
                "enum": ["pending", "processing", "completed", "failed", "manual_review"],
                "description": "Processing status"
            }
        }
    }
}

# Evaluation collection validator
EVALUATION_VALIDATOR = {
    "$jsonSchema": {
        "bsonType": "object",
        "required": ["evaluation_id", "submission_id", "student_id", "test_id"],
        "properties": {
            "evaluation_id": {
                "bsonType": "string",
                "description": "Unique evaluation identifier"
            },
            "submission_id": {
                "bsonType": "string",
                "description": "Related submission"
            },
            "student_id": {
                "bsonType": "string",
                "description": "Student ID"
            },
            "test_id": {
                "bsonType": "string",
                "description": "Test ID"
            },
            "total_score": {
                "bsonType": "double",
                "minimum": 0,
                "description": "Total score"
            }
        }
    }
}


# ============================================================================
# Helper Functions for Schema Validation
# ============================================================================

def enable_collection_validation(db, collection_name: str, validator: dict):
    """
    Enable schema validation on a collection
    
    Args:
        db: MongoDB database instance
        collection_name: Name of collection
        validator: Validation rules dictionary
    """
    try:
        db.command({
            "collMod": collection_name,
            "validator": validator,
            "validationLevel": "moderate",
            "validationAction": "error"
        })
        print(f"✓ Schema validation enabled for {collection_name}")
    except Exception as e:
        print(f"✗ Failed to enable validation for {collection_name}: {e}")


def disable_collection_validation(db, collection_name: str):
    """
    Disable schema validation on a collection
    
    Args:
        db: MongoDB database instance
        collection_name: Name of collection
    """
    try:
        db.command({
            "collMod": collection_name,
            "validator": {},
            "validationLevel": "off"
        })
        print(f"✓ Schema validation disabled for {collection_name}")
    except Exception as e:
        print(f"✗ Failed to disable validation for {collection_name}: {e}")


# ============================================================================
# Documentation: MongoDB Best Practices
# ============================================================================

"""
MongoDB Schema Design Best Practices

1. Embedded vs Referenced Documents:
   
   Embedded (what we use):
   - question_structure embedded in test document
   - answers embedded in evaluation document
   
   Why?
   - Read efficiency: Get all data in one query
   - Atomic updates: Update test and questions together
   - Simpler queries: No joins needed
   
   Referenced (what we use):
   - submission → student (via student_id)
   - evaluation → test (via test_id)
   
   Why?
   - Avoid duplication: Student info stored once
   - Flexible updates: Update student name once, reflects everywhere
   - Large documents: Evaluation results can be large

2. Index Strategy:
   
   Unique indexes:
   - test_id, student_id, submission_id, evaluation_id
   - Prevents duplicates
   
   Compound indexes:
   - (test_id, student_id) in submissions
   - (test_id, student_id) in evaluations
   - Efficient for queries like "get submission for test X by student Y"
   
   Single field indexes:
   - status, processing_status (for filtering)
   - timestamp (for chronological queries)

3. Document Size Limits:
   
   MongoDB limit: 16MB per document
   
   Our approach:
   - Store large files (PDFs, images) in S3
   - Store only S3 URLs in MongoDB
   - Evaluation documents can be large (many answers)
   - For tests with 100+ questions, consider pagination

4. Schema Evolution:
   
   Adding new fields:
   - Just start adding them (schema-less advantage)
   - Use default values in code for old documents
   
   Renaming fields:
   - Add new field, keep old field temporarily
   - Gradually migrate data
   - Remove old field once migration complete
   
   Changing field types:
   - MongoDB doesn't enforce types
   - Application code must handle both old and new types
   - Use migration script for large collections

5. Performance Considerations:
   
   - Indexes speed up queries but slow down writes
   - Don't over-index (only index frequently queried fields)
   - Use projection to fetch only needed fields
   - Limit result sizes (pagination)
   - Consider aggregation pipeline for complex queries
"""

