"""
Validation Utilities

This module provides validation functions used across the application:
1. File validation (size, type, format)
2. Input validation helpers
3. Data format validators
4. Business logic validation

Why separate validation utilities?
- Reusable across different modules
- Consistent validation logic
- Easy to test independently
- Clear separation of concerns

Usage:
    from app.utils.validators import validate_file_size, validate_roll_number
    
    if not validate_file_size(file_bytes, max_mb=10):
        raise ValueError("File too large")
"""

import re
from typing import Tuple, Optional
from datetime import datetime


# ============================================================================
# File Validation
# ============================================================================

def validate_file_size(file_bytes: bytes, max_size_mb: int) -> Tuple[bool, Optional[str]]:
    """
    Validate file size
    
    Args:
        file_bytes: File contents as bytes
        max_size_mb: Maximum allowed size in MB
        
    Returns:
        Tuple[bool, Optional[str]]: (is_valid, error_message)
        
    Example:
        is_valid, error = validate_file_size(pdf_bytes, 10)
        if not is_valid:
            raise ValueError(error)
    """
    file_size_mb = len(file_bytes) / (1024 * 1024)
    
    if file_size_mb > max_size_mb:
        return False, f"File size ({file_size_mb:.2f} MB) exceeds maximum ({max_size_mb} MB)"
    
    return True, None


def validate_file_extension(filename: str, allowed_extensions: list[str]) -> Tuple[bool, Optional[str]]:
    """
    Validate file extension
    
    Args:
        filename: Name of the file
        allowed_extensions: List of allowed extensions (e.g., [".pdf", ".jpg"])
        
    Returns:
        Tuple[bool, Optional[str]]: (is_valid, error_message)
        
    Example:
        is_valid, error = validate_file_extension("test.pdf", [".pdf"])
    """
    # Get file extension (lowercase)
    ext = "." + filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    
    if ext not in [e.lower() for e in allowed_extensions]:
        return False, f"Invalid file extension. Allowed: {', '.join(allowed_extensions)}"
    
    return True, None


def validate_content_type(content_type: str, allowed_types: list[str]) -> Tuple[bool, Optional[str]]:
    """
    Validate file content type (MIME type)
    
    Args:
        content_type: File MIME type
        allowed_types: List of allowed MIME types
        
    Returns:
        Tuple[bool, Optional[str]]: (is_valid, error_message)
        
    Example:
        is_valid, error = validate_content_type("application/pdf", ["application/pdf"])
    """
    if content_type not in allowed_types:
        return False, f"Invalid content type: {content_type}. Allowed: {', '.join(allowed_types)}"
    
    return True, None


# ============================================================================
# String Validation
# ============================================================================

def validate_roll_number(roll_number: str) -> Tuple[bool, Optional[str]]:
    """
    Validate roll number format
    
    Roll numbers should be alphanumeric with hyphens/underscores.
    
    Args:
        roll_number: Roll number to validate
        
    Returns:
        Tuple[bool, Optional[str]]: (is_valid, error_message)
        
    Example:
        is_valid, error = validate_roll_number("2024-10-A-15")
    """
    if not roll_number or not roll_number.strip():
        return False, "Roll number cannot be empty"
    
    # Allow alphanumeric, hyphens, and underscores
    if not re.match(r'^[A-Za-z0-9_-]+$', roll_number.strip()):
        return False, "Roll number should contain only letters, numbers, hyphens, and underscores"
    
    return True, None


def validate_email(email: str) -> Tuple[bool, Optional[str]]:
    """
    Validate email format
    
    Basic email validation (not comprehensive).
    
    Args:
        email: Email address to validate
        
    Returns:
        Tuple[bool, Optional[str]]: (is_valid, error_message)
        
    Example:
        is_valid, error = validate_email("student@school.edu")
    """
    if not email or not email.strip():
        return False, "Email cannot be empty"
    
    # Basic email pattern
    email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    
    if not re.match(email_pattern, email.strip()):
        return False, "Invalid email format"
    
    return True, None


def validate_phone(phone: str) -> Tuple[bool, Optional[str]]:
    """
    Validate phone number format
    
    Flexible validation allowing international formats.
    
    Args:
        phone: Phone number to validate
        
    Returns:
        Tuple[bool, Optional[str]]: (is_valid, error_message)
        
    Example:
        is_valid, error = validate_phone("+91-9876543210")
    """
    if not phone or not phone.strip():
        return False, "Phone number cannot be empty"
    
    # Remove spaces for validation
    cleaned = phone.strip().replace(' ', '')
    
    # Allow digits, +, -, (, )
    if not re.match(r'^[\d+()-]+$', cleaned):
        return False, "Phone number should contain only digits, +, -, (, )"
    
    # Should have at least 10 digits
    digits_only = re.sub(r'[^\d]', '', cleaned)
    if len(digits_only) < 10:
        return False, "Phone number should have at least 10 digits"
    
    return True, None


# ============================================================================
# Numeric Validation
# ============================================================================

def validate_score(
    score: float,
    max_marks: float,
    min_marks: float = 0
) -> Tuple[bool, Optional[str]]:
    """
    Validate score value
    
    Ensures score is within valid range.
    
    Args:
        score: Score to validate
        max_marks: Maximum marks allowed
        min_marks: Minimum marks allowed (default: 0)
        
    Returns:
        Tuple[bool, Optional[str]]: (is_valid, error_message)
        
    Example:
        is_valid, error = validate_score(4.5, max_marks=5.0)
    """
    if score < min_marks:
        return False, f"Score ({score}) cannot be less than minimum ({min_marks})"
    
    if score > max_marks:
        return False, f"Score ({score}) cannot exceed maximum marks ({max_marks})"
    
    return True, None


def validate_percentage(value: float) -> Tuple[bool, Optional[str]]:
    """
    Validate percentage value (0-100)
    
    Args:
        value: Percentage value
        
    Returns:
        Tuple[bool, Optional[str]]: (is_valid, error_message)
        
    Example:
        is_valid, error = validate_percentage(85.5)
    """
    if value < 0 or value > 100:
        return False, f"Percentage ({value}) must be between 0 and 100"
    
    return True, None


# ============================================================================
# Date/Time Validation
# ============================================================================

def validate_date_range(
    start_date: datetime,
    end_date: datetime
) -> Tuple[bool, Optional[str]]:
    """
    Validate date range
    
    Ensures end date is after start date.
    
    Args:
        start_date: Start date
        end_date: End date
        
    Returns:
        Tuple[bool, Optional[str]]: (is_valid, error_message)
        
    Example:
        is_valid, error = validate_date_range(start, end)
    """
    if end_date <= start_date:
        return False, "End date must be after start date"
    
    return True, None


def validate_future_date(date: datetime) -> Tuple[bool, Optional[str]]:
    """
    Validate that date is in the future
    
    Args:
        date: Date to validate
        
    Returns:
        Tuple[bool, Optional[str]]: (is_valid, error_message)
        
    Example:
        is_valid, error = validate_future_date(deadline)
    """
    if date <= datetime.utcnow():
        return False, "Date must be in the future"
    
    return True, None


# ============================================================================
# Business Logic Validation
# ============================================================================

def validate_test_status_transition(
    current_status: str,
    new_status: str
) -> Tuple[bool, Optional[str]]:
    """
    Validate test status transition
    
    Ensures valid status transitions:
    - draft → active
    - active → completed
    - completed → archived
    - Cannot go backwards
    
    Args:
        current_status: Current status
        new_status: Desired new status
        
    Returns:
        Tuple[bool, Optional[str]]: (is_valid, error_message)
        
    Example:
        is_valid, error = validate_test_status_transition("draft", "active")
    """
    # Define valid transitions
    valid_transitions = {
        "draft": ["active"],
        "active": ["completed"],
        "completed": ["archived"],
        "archived": []  # Cannot transition from archived
    }
    
    # Check if transition is valid
    if new_status not in valid_transitions.get(current_status, []):
        return False, f"Invalid status transition: {current_status} → {new_status}"
    
    return True, None


def validate_submission_prerequisites(
    test: dict
) -> Tuple[bool, Optional[str]]:
    """
    Validate test is ready to accept submissions
    
    Checks that test has question paper and answer key.
    
    Args:
        test: Test document from database
        
    Returns:
        Tuple[bool, Optional[str]]: (is_valid, error_message)
        
    Example:
        is_valid, error = validate_submission_prerequisites(test)
    """
    if not test.get("question_paper_s3_url"):
        return False, "Test must have a question paper before accepting submissions"
    
    if not test.get("answer_key_s3_url"):
        return False, "Test must have an answer key before accepting submissions"
    
    if test.get("status") not in ["active", "completed"]:
        return False, f"Test must be active or completed to accept submissions. Current status: {test.get('status')}"
    
    return True, None


def validate_page_count(
    page_count: int,
    expected_pages_per_student: int,
    student_count: Optional[int] = None
) -> Tuple[bool, Optional[str]]:
    """
    Validate PDF page count
    
    Checks if page count matches expected.
    
    Args:
        page_count: Actual page count
        expected_pages_per_student: Expected pages per student
        student_count: Expected number of students (optional)
        
    Returns:
        Tuple[bool, Optional[str]]: (is_valid, error_message)
        
    Example:
        # Expect 3 pages per student, 10 students = 30 pages
        is_valid, error = validate_page_count(30, 3, 10)
    """
    if student_count:
        expected_total = expected_pages_per_student * student_count
        
        # Allow some variation (±20%)
        min_pages = int(expected_total * 0.8)
        max_pages = int(expected_total * 1.2)
        
        if page_count < min_pages or page_count > max_pages:
            return False, (
                f"Unexpected page count: {page_count}. "
                f"Expected approximately {expected_total} pages "
                f"({student_count} students × {expected_pages_per_student} pages)"
            )
    
    return True, None


# ============================================================================
# Batch Validation
# ============================================================================

def validate_batch_size(batch_size: int, max_batch: int = 1000) -> Tuple[bool, Optional[str]]:
    """
    Validate batch operation size
    
    Prevents overly large batch operations.
    
    Args:
        batch_size: Number of items in batch
        max_batch: Maximum allowed batch size
        
    Returns:
        Tuple[bool, Optional[str]]: (is_valid, error_message)
        
    Example:
        is_valid, error = validate_batch_size(len(students), max_batch=500)
    """
    if batch_size <= 0:
        return False, "Batch size must be greater than 0"
    
    if batch_size > max_batch:
        return False, f"Batch size ({batch_size}) exceeds maximum ({max_batch})"
    
    return True, None


def validate_unique_values(values: list, field_name: str = "value") -> Tuple[bool, Optional[str]]:
    """
    Validate that all values in list are unique
    
    Args:
        values: List of values to check
        field_name: Name of field (for error message)
        
    Returns:
        Tuple[bool, Optional[str]]: (is_valid, error_message)
        
    Example:
        roll_numbers = [s.roll_number for s in students]
        is_valid, error = validate_unique_values(roll_numbers, "roll_number")
    """
    if len(values) != len(set(values)):
        return False, f"Duplicate {field_name}s found"
    
    return True, None


# ============================================================================
# Helper Functions
# ============================================================================

def get_validation_errors(validations: list[Tuple[bool, Optional[str]]]) -> list[str]:
    """
    Collect all validation errors
    
    Useful for running multiple validations and collecting all errors.
    
    Args:
        validations: List of validation results
        
    Returns:
        list[str]: List of error messages (empty if all valid)
        
    Example:
        validations = [
            validate_file_size(file_bytes, 10),
            validate_file_extension(filename, [".pdf"]),
            validate_content_type(content_type, ["application/pdf"])
        ]
        
        errors = get_validation_errors(validations)
        if errors:
            raise ValueError("; ".join(errors))
    """
    return [error for is_valid, error in validations if not is_valid and error]


def validate_all(*validations: Tuple[bool, Optional[str]]) -> Tuple[bool, Optional[str]]:
    """
    Validate all conditions
    
    Returns first error found, or (True, None) if all valid.
    
    Args:
        *validations: Variable number of validation results
        
    Returns:
        Tuple[bool, Optional[str]]: (is_valid, error_message)
        
    Example:
        is_valid, error = validate_all(
            validate_file_size(file_bytes, 10),
            validate_file_extension(filename, [".pdf"]),
            validate_content_type(content_type, ["application/pdf"])
        )
    """
    for is_valid, error in validations:
        if not is_valid:
            return False, error
    
    return True, None


# ============================================================================
# Notes on Validation Design
# ============================================================================

"""
Validation Best Practices:

1. Consistent Return Type:
   - All validators return (bool, Optional[str])
   - Easy to compose and chain
   - Clear error messages

2. Single Responsibility:
   - Each function validates one thing
   - Easy to test
   - Reusable

3. Helpful Error Messages:
   - Include actual value and expected value
   - Clear what went wrong
   - Actionable (user knows how to fix)

4. Flexibility:
   - Optional parameters for customization
   - Reasonable defaults
   - Can be strict or lenient

5. Business Logic:
   - Separate technical validation from business rules
   - Technical: file size, format
   - Business: test prerequisites, status transitions

Usage Patterns:

# Pattern 1: Single validation
is_valid, error = validate_roll_number(roll_num)
if not is_valid:
    raise ValueError(error)

# Pattern 2: Multiple validations (fail fast)
is_valid, error = validate_all(
    validate_file_size(bytes, 10),
    validate_file_extension(name, [".pdf"])
)
if not is_valid:
    raise ValueError(error)

# Pattern 3: Collect all errors
validations = [...]
errors = get_validation_errors(validations)
if errors:
    raise ValueError("; ".join(errors))

Testing Strategy:

Each validator should have tests for:
1. Valid input (should pass)
2. Invalid input (should fail with correct message)
3. Edge cases (boundary values)
4. None/empty values
"""

