"""
Student Metadata Extractor Service

This module handles extraction of student information from handwritten answer sheets:
1. Extract student name from first page
2. Extract roll number
3. Extract class/section
4. Extract date (if present)
5. Determine extraction confidence

The extracted metadata is used for:
- Student identification
- Auto-registration if student doesn't exist
- Submission tracking
- Result generation

Usage:
    from app.services.metadata_extractor import MetadataExtractor
    
    extractor = MetadataExtractor()
    metadata = await extractor.extract_metadata(first_page_url)
"""

from typing import Dict, Any
from app.services.gpt_vision_service import get_gpt_vision_service
from app.models import ExtractedStudentMetadata


# ============================================================================
# GPT-4 Vision Prompts
# ============================================================================

METADATA_EXTRACTION_PROMPT = """
Analyze this handwritten student answer sheet page carefully.

This is typically the first page where students write their information.

Extract the following information if present:
1. Student Name (full name)
2. Roll Number (student ID/roll no/admission number)
3. Class/Section (e.g., "10-A", "12 Science", "Grade 10")
4. Date (if visible)

Return ONLY a JSON object in this exact format:
{
  "name": "student full name or null",
  "roll_number": "roll number or null",
  "class_section": "class/section or null",
  "date": "date or null",
  "confidence": "high|medium|low"
}

Important guidelines:
- If a field is not found or unclear, set it to null
- For roll_number, look for terms like: Roll No, Roll Number, Admission No, Student ID, ID No
- For class_section, look for: Class, Section, Grade, Standard
- Confidence levels:
  * "high": All fields clearly visible and legible
  * "medium": Some fields found but handwriting unclear or some fields missing
  * "low": Most fields missing or illegible
- Extract exactly what is written, don't make assumptions
- Preserve formatting of roll number (e.g., keep hyphens, slashes)

Common locations to check:
- Top of the page
- Header section
- Box or table at the top
- First few lines of text

Example formats you might see:
- "Name: Rahul Sharma"
- "Roll No: 2024-10-A-15"
- "Class: 10-A"
- "Date: 21/12/2024"

Return ONLY the JSON object, no other text.
"""


# ============================================================================
# Metadata Extractor Class
# ============================================================================

class MetadataExtractor:
    """
    Student Metadata Extractor
    
    Extracts student information from handwritten answer sheets using GPT-4 Vision.
    
    Focus on first page where students typically write their details.
    """
    
    def __init__(self):
        """Initialize metadata extractor"""
        self.gpt_service = get_gpt_vision_service()
        print("✓ Metadata Extractor initialized")
    
    # ========================================================================
    # Main Extraction Method
    # ========================================================================
    
    async def extract_metadata(
        self,
        first_page_url: str
    ) -> ExtractedStudentMetadata:
        """
        Extract student metadata from first page
        
        Analyzes the first page of student's answer sheet to extract:
        - Name
        - Roll number
        - Class/section
        - Date
        
        Args:
            first_page_url: S3 URL of first page image
            
        Returns:
            ExtractedStudentMetadata: Extracted information with confidence
            
        Example:
            metadata = await extractor.extract_metadata(
                "https://bucket.s3.../submission_page_1.png"
            )
            
            if metadata.is_complete():
                print(f"Found: {metadata.name} ({metadata.roll_number})")
        """
        print(f"\n{'='*70}")
        print(f"👤 Extracting Student Metadata")
        print(f"{'='*70}")
        
        try:
            # Analyze first page with GPT-4 Vision
            result = await self.gpt_service.analyze_image(
                image_url=first_page_url,
                prompt=METADATA_EXTRACTION_PROMPT,
                response_format="json"
            )
            
            if not result.get("success"):
                print(f"⚠️  Failed to extract metadata: {result.get('error')}")
                return ExtractedStudentMetadata(
                    name=None,
                    roll_number=None,
                    class_section=None,
                    date=None,
                    confidence="low"
                )
            
            # Extract data from response
            data = result.get("data", {})
            
            # Create metadata object
            metadata = ExtractedStudentMetadata(
                name=data.get("name"),
                roll_number=data.get("roll_number"),
                class_section=data.get("class_section"),
                date=data.get("date"),
                confidence=data.get("confidence", "unknown")
            )
            
            # Log extracted information
            print(f"\n✓ Metadata Extracted:")
            print(f"  Name: {metadata.name or 'Not found'}")
            print(f"  Roll Number: {metadata.roll_number or 'Not found'}")
            print(f"  Class: {metadata.class_section or 'Not found'}")
            print(f"  Date: {metadata.date or 'Not found'}")
            print(f"  Confidence: {metadata.confidence}")
            print(f"  Complete: {metadata.is_complete()}")
            
            return metadata
            
        except Exception as e:
            print(f"✗ Error extracting metadata: {e}")
            return ExtractedStudentMetadata(
                name=None,
                roll_number=None,
                class_section=None,
                date=None,
                confidence="low"
            )
    
    # ========================================================================
    # Batch Extraction
    # ========================================================================
    
    async def extract_metadata_batch(
        self,
        first_page_urls: list[str]
    ) -> list[ExtractedStudentMetadata]:
        """
        Extract metadata from multiple first pages
        
        Useful when processing batch submissions.
        
        Args:
            first_page_urls: List of first page image URLs
            
        Returns:
            list[ExtractedStudentMetadata]: List of extracted metadata
            
        Example:
            urls = [
                "https://.../student1_page1.png",
                "https://.../student2_page1.png"
            ]
            metadata_list = await extractor.extract_metadata_batch(urls)
        """
        print(f"\n{'='*70}")
        print(f"👥 Batch Extracting Metadata ({len(first_page_urls)} students)")
        print(f"{'='*70}")
        
        # Build image-prompt pairs for batch processing
        image_prompts = [
            (url, METADATA_EXTRACTION_PROMPT)
            for url in first_page_urls
        ]
        
        # Process all in parallel
        results = await self.gpt_service.analyze_multiple_images(
            image_prompts,
            response_format="json"
        )
        
        # Convert results to metadata objects
        metadata_list = []
        
        for idx, result in enumerate(results, 1):
            if isinstance(result, dict) and result.get("success"):
                data = result.get("data", {})
                metadata = ExtractedStudentMetadata(
                    name=data.get("name"),
                    roll_number=data.get("roll_number"),
                    class_section=data.get("class_section"),
                    date=data.get("date"),
                    confidence=data.get("confidence", "unknown")
                )
            else:
                # Failed extraction
                metadata = ExtractedStudentMetadata(
                    name=None,
                    roll_number=None,
                    class_section=None,
                    date=None,
                    confidence="low"
                )
            
            metadata_list.append(metadata)
            
            # Log summary
            status = "✓" if metadata.is_complete() else "⚠️"
            print(f"{status} Student {idx}: {metadata.name or 'Unknown'} ({metadata.roll_number or 'No roll'})")
        
        # Summary
        complete_count = sum(1 for m in metadata_list if m.is_complete())
        print(f"\n{'='*70}")
        print(f"✓ Batch Complete: {complete_count}/{len(metadata_list)} with complete info")
        print(f"{'='*70}")
        
        return metadata_list
    
    # ========================================================================
    # Verification & Matching
    # ========================================================================
    
    async def verify_with_database(
        self,
        metadata: ExtractedStudentMetadata,
        students_collection
    ) -> Dict[str, Any]:
        """
        Verify extracted metadata against database
        
        Checks if student exists in database and matches information.
        
        Args:
            metadata: Extracted metadata
            students_collection: MongoDB students collection
            
        Returns:
            Dict[str, Any]: Verification result
            
        Example:
            result = await extractor.verify_with_database(metadata, students_coll)
            if result["found"]:
                student_id = result["student_id"]
        """
        verification = {
            "found": False,
            "student_id": None,
            "match_quality": "none",
            "conflicts": []
        }
        
        # Can't verify without roll number
        if not metadata.roll_number:
            verification["conflicts"].append("No roll number extracted")
            return verification
        
        # Search by roll number (primary identifier)
        student = students_collection.find_one({
            "roll_number": metadata.roll_number.upper()
        })
        
        if not student:
            # Try fuzzy search by name if provided
            if metadata.name:
                # Simple name search (can be improved with fuzzy matching)
                student = students_collection.find_one({
                    "name": {"$regex": metadata.name, "$options": "i"}
                })
                
                if student:
                    verification["found"] = True
                    verification["student_id"] = student["student_id"]
                    verification["match_quality"] = "name_match"
                    verification["conflicts"].append(
                        f"Roll number mismatch: extracted '{metadata.roll_number}' "
                        f"vs database '{student['roll_number']}'"
                    )
            
            return verification
        
        # Student found by roll number
        verification["found"] = True
        verification["student_id"] = student["student_id"]
        verification["match_quality"] = "exact"
        
        # Check for conflicts in other fields
        if metadata.name and metadata.name.lower() != student["name"].lower():
            verification["conflicts"].append(
                f"Name mismatch: extracted '{metadata.name}' "
                f"vs database '{student['name']}'"
            )
            verification["match_quality"] = "partial"
        
        if metadata.class_section and metadata.class_section != student.get("class_section"):
            verification["conflicts"].append(
                f"Class mismatch: extracted '{metadata.class_section}' "
                f"vs database '{student.get('class_section')}'"
            )
        
        return verification
    
    # ========================================================================
    # Auto-Registration
    # ========================================================================
    
    async def create_student_from_metadata(
        self,
        metadata: ExtractedStudentMetadata,
        students_collection
    ) -> Dict[str, Any]:
        """
        Create new student record from extracted metadata
        
        Auto-registers student if they don't exist in database.
        
        Args:
            metadata: Extracted metadata
            students_collection: MongoDB students collection
            
        Returns:
            Dict[str, Any]: Result with student_id
            
        Example:
            if metadata.is_complete():
                result = await extractor.create_student_from_metadata(
                    metadata,
                    students_coll
                )
        """
        from app.database import generate_unique_id
        from datetime import datetime
        
        # Validate metadata is complete
        if not metadata.is_complete():
            return {
                "success": False,
                "error": "Incomplete metadata - cannot create student",
                "missing_fields": [
                    f for f in ["name", "roll_number", "class_section"]
                    if not getattr(metadata, f)
                ]
            }
        
        # Generate student ID
        student_id = generate_unique_id("student_")
        
        # Create student document
        student_doc = {
            "student_id": student_id,
            "name": metadata.name,
            "roll_number": metadata.roll_number.upper(),
            "class_section": metadata.class_section,
            "email": None,  # Not extracted from answer sheet
            "phone": None,  # Not extracted from answer sheet
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow(),
            "auto_registered": True,  # Flag for auto-registration
            "registration_source": "answer_sheet_extraction"
        }
        
        try:
            # Insert into database
            students_collection.insert_one(student_doc)
            
            print(f"✓ Auto-registered student: {metadata.name} ({metadata.roll_number})")
            
            return {
                "success": True,
                "student_id": student_id,
                "message": "Student auto-registered successfully"
            }
            
        except Exception as e:
            print(f"✗ Failed to create student: {e}")
            return {
                "success": False,
                "error": str(e)
            }


# ============================================================================
# Convenience Functions
# ============================================================================

async def extract_student_metadata(first_page_url: str) -> ExtractedStudentMetadata:
    """
    Quick helper to extract metadata
    
    Args:
        first_page_url: First page image URL
        
    Returns:
        ExtractedStudentMetadata: Extracted information
    """
    extractor = MetadataExtractor()
    return await extractor.extract_metadata(first_page_url)


# ============================================================================
# Notes on Metadata Extraction
# ============================================================================

"""
Metadata Extraction Strategy:

1. Focus on First Page:
   - Students typically write info on page 1
   - Look for header or top section
   - Check for boxes or tables
   - Scan first few lines

2. Prompt Design:
   - Specific field names to look for
   - Confidence levels
   - Null handling for missing fields
   - Format preservation

3. Confidence Levels:
   - HIGH: All fields clear and legible
   - MEDIUM: Some fields found, some unclear
   - LOW: Most fields missing or illegible
   - UNKNOWN: Extraction failed

4. Verification:
   - Match against database by roll number
   - Check for conflicts in name/class
   - Flag mismatches for review
   - Support auto-registration

5. Auto-Registration:
   - Create student if complete metadata
   - Mark as auto-registered
   - Track registration source
   - Allow manual verification later

Common Field Locations:

1. Header Box/Table:
   ```
   +---------------------------+
   | Name: Rahul Sharma       |
   | Roll No: 2024-10-A-15    |
   | Class: 10-A              |
   | Date: 21/12/2024         |
   +---------------------------+
   ```

2. Line-by-Line:
   ```
   Name: Rahul Sharma
   Roll Number: 2024-10-A-15
   Class & Section: 10-A
   ```

3. Inline:
   ```
   Rahul Sharma | Roll: 2024-10-A-15 | Class 10-A
   ```

Challenges:

1. Handwriting Variations:
   - Different styles
   - Unclear letters
   - Cursive vs print
   - GPT handles reasonably well

2. Format Variations:
   - Different field names
   - Different layouts
   - Optional fields
   - Prompt covers variations

3. Missing Information:
   - Students skip fields
   - Fields not required
   - Return null for missing
   - Handle in verification

4. Conflicting Information:
   - Extracted vs database mismatch
   - Typos in handwriting
   - Flag for manual review
   - Use roll number as primary

Best Practices:

1. Always extract from first page
2. Verify against database
3. Auto-register with caution (require complete info)
4. Flag conflicts for teacher review
5. Allow manual correction
6. Track extraction confidence

Workflow Integration:

1. Upload submission → extract pages
2. Extract metadata from page 1
3. Verify against student database
4. If found: link submission
5. If not found: auto-register (if complete)
6. If incomplete: flag for manual entry
7. Continue with answer extraction

Error Handling:

1. Extraction fails → manual entry required
2. Incomplete info → flag for review
3. Database match conflict → teacher resolves
4. Multiple matches → select most similar
5. No match + incomplete → cannot process

Testing:
- Test with clear handwriting
- Test with unclear handwriting
- Test with missing fields
- Test with wrong information
- Test database matching logic
"""

