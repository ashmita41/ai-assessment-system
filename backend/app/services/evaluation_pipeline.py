"""
Evaluation Pipeline - Complete Submission Processing Orchestration

This module coordinates the entire end-to-end processing workflow
for student submissions.

What is the Evaluation Pipeline?
================================
The pipeline is the "conductor" that orchestrates all services to process
a student submission from upload to evaluated results.

Complete Workflow:
1. PDF Download from S3
2. PDF → Images Conversion
3. Student Metadata Extraction (first page)
4. Handwritten Answer Extraction (all pages)
5. Answer Alignment (map answers to questions)
6. Database Updates
7. Status Management
8. Error Handling

Why Do We Need This?
====================
- **Orchestration**: Coordinates multiple services in correct order
- **State Management**: Tracks processing status at each step
- **Error Handling**: Gracefully handles failures, enables retries
- **Database Updates**: Keeps database in sync with processing state
- **Logging**: Provides visibility into what's happening
- **Modularity**: Each service does one thing, pipeline connects them

Design Decisions:
=================
- Async/await for non-blocking operations
- Atomic database updates (update status at each step)
- Detailed error messages for debugging
- Rollback capability if needed
- Extensible for future phases (evaluation, analytics)
"""

import asyncio
from typing import Dict, Any, List, Optional
from datetime import datetime
import traceback

# Database
from app.database import get_collection
from app.schemas.db_schemas import (
    COLLECTION_SUBMISSIONS,
    COLLECTION_STUDENTS,
    COLLECTION_TESTS,
    COLLECTION_EVALUATIONS
)

# Services
from app.services.pdf_processor import get_pdf_processor
from app.services.metadata_extractor import MetadataExtractor
from app.services.handwriting_extractor import HandwritingExtractor
from app.services.answer_aligner import get_answer_aligner, ExtractedAnswer
from app.services.evaluator import AnswerEvaluator
from app.services.confidence_router import ConfidenceRouter
from app.services.cheating_detector import CheatingDetector

# Utils
from app.utils.s3_handler import download_file_from_s3, upload_file_to_s3


# ============================================================================
# Processing Status
# ============================================================================

class ProcessingStatus:
    """
    Processing status constants
    
    Why constants?
    - Consistency across codebase
    - Avoid typos
    - Easy to update all at once
    """
    PENDING = "pending"
    PROCESSING = "processing"
    METADATA_EXTRACTED = "metadata_extracted"
    ANSWERS_EXTRACTED = "answers_extracted"
    ALIGNED = "aligned"
    EVALUATED = "evaluated"  # NEW: After AI evaluation
    COMPLETED = "completed"
    FAILED = "failed"


# ============================================================================
# Evaluation Pipeline
# ============================================================================

class EvaluationPipeline:
    """
    Complete submission processing pipeline
    
    This class orchestrates the entire workflow from PDF upload
    to extracted and aligned answers ready for evaluation.
    
    Responsibilities:
    - Coordinate all extraction services
    - Manage processing state
    - Update database at each step
    - Handle errors gracefully
    - Provide progress feedback
    
    Why a class?
    - Encapsulates state for a single processing run
    - Easy to test
    - Clear interface
    - Can be extended for future features
    """
    
    def __init__(self):
        """
        Initialize Evaluation Pipeline
        
        Why init services here?
        - Lazy initialization
        - Each pipeline run gets fresh service instances
        - Easy to mock for testing
        """
        self.pdf_processor = get_pdf_processor()
        self.metadata_extractor = MetadataExtractor()
        self.handwriting_extractor = HandwritingExtractor()
        self.answer_aligner = get_answer_aligner()
        
        # Phase 6: Evaluation services
        self.evaluator = AnswerEvaluator()
        self.confidence_router = ConfidenceRouter()
        self.cheating_detector = CheatingDetector()
        
        # Collections
        self.submissions_coll = get_collection(COLLECTION_SUBMISSIONS)
        self.evaluations_coll = get_collection(COLLECTION_EVALUATIONS)
        self.students_coll = get_collection(COLLECTION_STUDENTS)
        self.tests_coll = get_collection(COLLECTION_TESTS)
    
    async def process_submission(
        self,
        submission_id: str
    ) -> Dict[str, Any]:
        """
        Process complete submission workflow
        
        This is the main entry point for submission processing.
        It coordinates all services and updates the database at each step.
        
        Args:
            submission_id: Unique ID of the submission to process
            
        Returns:
            Dict with processing results:
            {
                "success": bool,
                "submission_id": str,
                "student_id": str,
                "status": str,
                "extracted_answers": List[Dict],
                "metadata": Dict,
                "errors": List[str],
                "processing_time": float
            }
        
        Why async?
        - All service calls are async (S3, OpenAI, database)
        - Enables concurrent operations where possible
        - Non-blocking for API requests
        """
        start_time = datetime.utcnow()
        errors = []
        
        separator = "=" * 70
        print(f"\n{separator}")
        print(f"🚀 Starting Submission Processing")
        print(f"{separator}")
        print(f"Submission ID: {submission_id}")
        print(f"Started at: {start_time}")
        
        try:
            # ================================================================
            # Step 1: Fetch Submission from Database
            # ================================================================
            print(f"\n📥 Step 1: Fetching submission from database...")
            
            submission = self.submissions_coll.find_one({"submission_id": submission_id})
            if not submission:
                raise ValueError(f"Submission not found: {submission_id}")
            
            # Update status to processing
            self._update_submission_status(
                submission_id,
                ProcessingStatus.PROCESSING,
                "Starting processing..."
            )
            
            test_id = submission.get("test_id")
            pdf_url = submission.get("combined_pdf_s3_url")
            
            print(f"  ✓ Submission found")
            print(f"  Test ID: {test_id}")
            print(f"  PDF URL: {pdf_url}")
            
            # ================================================================
            # Step 2: Fetch Test Information
            # ================================================================
            print(f"\n📋 Step 2: Fetching test information...")
            
            test = self.tests_coll.find_one({"test_id": test_id})
            if not test:
                raise ValueError(f"Test not found: {test_id}")
            
            question_structure = test.get("question_structure", [])
            question_numbers = [q["q_num"] for q in question_structure]
            
            print(f"  ✓ Test found")
            print(f"  Questions: {len(question_numbers)}")
            
            # ================================================================
            # Step 3: Download PDF from S3
            # ================================================================
            print(f"\n📥 Step 3: Downloading PDF from S3...")
            
            pdf_bytes = await download_file_from_s3(pdf_url)
            print(f"  ✓ PDF downloaded ({len(pdf_bytes)} bytes)")
            
            # ================================================================
            # Step 4: Convert PDF to Images
            # ================================================================
            print(f"\n🖼️  Step 4: Converting PDF to images...")
            
            image_bytes_list = await self.pdf_processor.pdf_to_images(pdf_bytes)
            print(f"  ✓ Converted to {len(image_bytes_list)} images")
            
            # ================================================================
            # Step 5: Upload Images to S3 (for record keeping) - CONCURRENT
            # ================================================================
            print(f"\n☁️  Step 5: Uploading page images to S3...")
            print(f"⚡ Uploading {len(image_bytes_list)} images concurrently...")
            
            import asyncio
            
            # Create upload tasks for ALL images simultaneously
            upload_tasks = [
                upload_file_to_s3(
                    image_bytes,
                    f"{submission_id}_page_{i}.png",
                    "extracted-pages",
                    "image/png"
                )
                for i, image_bytes in enumerate(image_bytes_list, 1)
            ]
            
            # Upload ALL images concurrently
            page_urls = await asyncio.gather(*upload_tasks)
            
            print(f"  ✓ Uploaded {len(page_urls)} page images (concurrent)")
            
            # Update submission with page URLs
            self.submissions_coll.update_one(
                {"submission_id": submission_id},
                {
                    "$set": {
                        "extracted_pages": page_urls,
                        "updated_at": datetime.utcnow()
                    }
                }
            )
            
            # ================================================================
            # Step 6: Extract Student Metadata from ALL Pages (Multi-Student Detection)
            # ================================================================
            print(f"\n👥 Step 6: Checking all {len(image_bytes_list)} pages for student metadata...")
            
            # Import required modules
            import asyncio
            from app.services.gpt_vision_service import get_gpt_vision_service
            gpt_service = get_gpt_vision_service()
            
            # Helper function to extract metadata from a single page
            async def extract_page_metadata(page_num, image_bytes):
                """Extract metadata from a single page"""
                try:
                    data_url = gpt_service.encode_image_to_data_url(image_bytes, "image/png")
                    metadata = await self.metadata_extractor.extract_metadata(data_url)
                    return (page_num, metadata)
                except Exception as e:
                    print(f"  ⚠️  Page {page_num}: Failed to extract metadata - {e}")
                    return (page_num, None)
            
            # Extract metadata from ALL pages concurrently
            metadata_tasks = [
                extract_page_metadata(i+1, img)
                for i, img in enumerate(image_bytes_list)
            ]
            
            all_page_metadata = await asyncio.gather(*metadata_tasks)
            
            # Detect unique students by roll_number
            unique_students = {}
            for page_num, metadata in all_page_metadata:
                if metadata and metadata.is_complete() and metadata.roll_number:
                    roll_key = metadata.roll_number.upper()
                    if roll_key not in unique_students:
                        unique_students[roll_key] = {
                            'metadata': metadata,
                            'pages': []
                        }
                    unique_students[roll_key]['pages'].append(page_num)
            
            print(f"  ✓ Checked {len(image_bytes_list)} pages")
            print(f"  ✓ Found {len(unique_students)} unique student(s):")
            for roll, info in unique_students.items():
                print(f"    - {info['metadata'].name} ({roll}): Pages {info['pages']}")
            
            # Handle multi-student PDF - Process each student separately
            if len(unique_students) > 1:
                print(f"\n{'='*70}")
                print(f"📋 MULTI-STUDENT PDF DETECTED - Processing Each Student Separately")
                print(f"{'='*70}")
                print(f"Found {len(unique_students)} students in this submission:")
                for roll, info in unique_students.items():
                    pages_str = ', '.join(map(str, info['pages']))
                    print(f"  👤 {info['metadata'].name} (Roll: {roll}) - Pages: {pages_str}")
                print(f"{'='*70}\n")
                
                # Mark parent submission as multi-student
                self.submissions_coll.update_one(
                    {"submission_id": submission_id},
                    {
                        "$set": {
                            "is_multi_student": True,
                            "student_count": len(unique_students),
                            "processing_status": "multi_student_processing",
                            "updated_at": datetime.utcnow()
                        }
                    }
                )
                
                # Process each student separately
                child_results = []
                for idx, (roll_key, student_info) in enumerate(unique_students.items(), 1):
                    student_metadata = student_info['metadata']
                    student_pages = student_info['pages']
                    
                    print(f"\n{'='*70}")
                    print(f"🎓 Processing Student {idx}/{len(unique_students)}: {student_metadata.name} ({roll_key})")
                    print(f"{'='*70}")
                    print(f"  Pages assigned: {student_pages}")
                    
                    try:
                        result = await self._process_single_student(
                            parent_submission_id=submission_id,
                            test_id=test_id,
                            test=test,
                            student_metadata=student_metadata,
                            student_pages=student_pages,
                            page_urls=page_urls,
                            image_bytes_list=image_bytes_list
                        )
                        child_results.append(result)
                        print(f"  ✅ Student {student_metadata.name} processed successfully!")
                    except Exception as e:
                        print(f"  ❌ Error processing {student_metadata.name}: {e}")
                        child_results.append({
                            "student": student_metadata.name,
                            "roll_number": roll_key,
                            "error": str(e)
                        })
                
                # Update parent submission with all child results
                child_submission_ids = [r.get('child_submission_id') for r in child_results if r.get('child_submission_id')]
                
                self.submissions_coll.update_one(
                    {"submission_id": submission_id},
                    {
                        "$set": {
                            "child_submissions": child_submission_ids,
                            "processing_status": "completed",
                            "processed_at": datetime.utcnow(),
                            "status_message": f"Processed {len(child_submission_ids)} students successfully",
                            "updated_at": datetime.utcnow()
                        }
                    }
                )
                
                print(f"\n{'='*70}")
                print(f"✅ Multi-Student Processing Complete!")
                print(f"{'='*70}")
                print(f"Total students processed: {len(child_results)}")
                for result in child_results:
                    if result.get('child_submission_id'):
                        print(f"  ✓ {result['student_name']} - Score: {result['percentage']:.1f}%")
                    else:
                        print(f"  ✗ {result.get('student', 'Unknown')} - Error: {result.get('error', 'Unknown')}")
                print(f"{'='*70}\n")
                
                return {
                    "status": "multi_student_success",
                    "parent_submission_id": submission_id,
                    "student_count": len(unique_students),
                    "child_results": child_results
                }
            
            elif len(unique_students) == 0:
                print(f"  ⚠️  No valid student metadata found on any page")
                print(f"  ℹ️  Processing will continue with unknown student")
                # Use metadata from first page even if incomplete
                first_page_data_url = gpt_service.encode_image_to_data_url(image_bytes_list[0], "image/png")
                metadata = await self.metadata_extractor.extract_metadata(first_page_data_url)
            else:
                # Single student detected - proceed normally
                print(f"  ✓ Single student detected, proceeding with evaluation")
                metadata = list(unique_students.values())[0]['metadata']
            
            print(f"  ✓ Metadata extracted")
            print(f"    Name: {metadata.name}")
            print(f"    Roll Number: {metadata.roll_number}")
            print(f"    Class: {metadata.class_section}")
            
            # ================================================================
            # Step 7: Find or Create Student Record
            # ================================================================
            print(f"\n👨‍🎓 Step 7: Finding/creating student record...")
            
            student_id = None
            if metadata.roll_number:
                # Try to find existing student by roll number
                student = self.students_coll.find_one({"roll_number": metadata.roll_number})
                
                if student:
                    student_id = student["student_id"]
                    print(f"  ✓ Found existing student: {student_id}")
                else:
                    # Create new student record
                    import uuid
                    student_id = str(uuid.uuid4())[:16]
                    
                    new_student = {
                        "student_id": student_id,
                        "name": metadata.name or "Unknown",
                        "roll_number": metadata.roll_number,
                        "class_section": metadata.class_section or "Unknown",
                        "email": None,
                        "phone": None,
                        "created_at": datetime.utcnow(),
                        "updated_at": datetime.utcnow()
                    }
                    
                    self.students_coll.insert_one(new_student)
                    print(f"  ✓ Created new student: {student_id}")
            else:
                print(f"  ⚠️  No roll number found, cannot create student record")
            
            # Update submission with student_id
            self._update_submission_status(
                submission_id,
                ProcessingStatus.METADATA_EXTRACTED,
                "Metadata extracted",
                student_id=student_id
            )
            
            # ================================================================
            # Step 8: Extract Handwritten Answers (All Pages)
            # ================================================================
            print(f"\n✍️  Step 8: Extracting handwritten answers...")
            
            # Convert all pages to base64
            page_data_urls = []
            for i, image_bytes in enumerate(image_bytes_list, 1):
                data_url = gpt_service.encode_image_to_data_url(image_bytes, "image/png")
                page_data_urls.append(data_url)
            
            # Extract answers
            # Returns: List[Dict] with answer_number and extracted_text
            extraction_result = await self.handwriting_extractor.extract_answers(page_data_urls)
            
            print(f"  ✓ Extracted {len(extraction_result)} answers")
            
            # Convert to ExtractedAnswer format for alignment
            extracted_answers = []
            for i, ans_dict in enumerate(extraction_result):
                # Each ans_dict has: answer_number, extracted_text
                answer_num = ans_dict.get("answer_number")
                answer_text = ans_dict.get("extracted_text", "")
                
                # Create raw_label from answer_number
                raw_label = f"Ans{answer_num}" if answer_num else f"Answer_{i+1}"
                
                # Determine which page this answer is on (approximate)
                page_num = (i // 10) + 1  # Rough estimate: ~10 answers per page
                
                extracted_answers.append(
                    ExtractedAnswer(
                        page_number=page_num,
                        answer_number=answer_num,
                        answer_text=answer_text,
                        raw_label=raw_label,
                        confidence="medium"  # Default confidence
                    )
                )
            
            # Update submission status
            self._update_submission_status(
                submission_id,
                ProcessingStatus.ANSWERS_EXTRACTED,
                f"Extracted {len(extraction_result)} answers"
            )
            
            # ================================================================
            # Step 9: Align Answers with Questions
            # ================================================================
            print(f"\n🎯 Step 9: Aligning answers with questions...")
            
            aligned_answers = await self.answer_aligner.align_answers(
                extracted_answers,
                question_numbers
            )
            
            print(f"  ✓ Aligned {len(aligned_answers)} answers")
            
            # ================================================================
            # Step 10: Save to Database
            # ================================================================
            print(f"\n💾 Step 10: Saving aligned answers to database...")
            
            # Convert aligned answers to dict format for database
            answers_data = []
            for aligned in aligned_answers:
                answers_data.append({
                    "question_number": aligned.question_number,
                    "answer_text": aligned.answer_text,
                    "page_numbers": aligned.page_numbers,
                    "alignment_confidence": aligned.alignment_confidence,
                    "flags": aligned.flags,
                    "raw_labels": aligned.raw_labels,
                    "extraction_confidence": aligned.extraction_confidence,
                    "notes": aligned.notes
                })
            
            # Update submission with extracted and aligned answers
            self.submissions_coll.update_one(
                {"submission_id": submission_id},
                {
                    "$set": {
                        "extracted_answers": answers_data,
                        "quality_issues": [],  # Quality issues handled elsewhere
                        "processing_metadata": {
                            "total_pages": len(image_bytes_list),
                            "answers_extracted": len(extraction_result),
                            "answers_aligned": len(aligned_answers),
                            "metadata_confidence": metadata.confidence,
                            "student_found": student_id is not None
                        },
                        "updated_at": datetime.utcnow()
                    }
                }
            )
            
            print(f"  ✓ Saved to database")
            
            # ================================================================
            # Step 11: Evaluate Answers with AI
            # ================================================================
            print(f"\n🎯 Step 11: Evaluating answers with AI...")
            
            # Prepare answers for evaluation
            evaluation_input = []
            for aligned in aligned_answers:
                # Get question details from test
                question_data = next(
                    (q for q in test.get("question_structure", []) 
                     if q.get("q_num") == aligned.question_number),
                    None
                )
                
                # Get model answer from answer key
                model_answer_data = next(
                    (a for a in test.get("answer_key_data", [])
                     if a.get("q_num") == aligned.question_number),
                    None
                )
                
                if question_data and model_answer_data:
                    evaluation_input.append({
                        "question_number": aligned.question_number,
                        "question_text": question_data.get("q_text", f"Question {aligned.question_number}"),
                        "model_answer": model_answer_data.get("model_answer", ""),
                        "student_answer": aligned.answer_text,
                        "max_marks": question_data.get("max_marks", 0)
                    })
            
            # Batch evaluate all answers
            evaluation_result = await self.evaluator.evaluate_batch(evaluation_input)
            
            print(f"  ✓ Evaluated {len(evaluation_result.evaluations)} answers")
            print(f"  Total Score: {evaluation_result.total_ai_score:.1f}/{evaluation_result.total_max_marks}")
            print(f"  Percentage: {evaluation_result.percentage:.1f}%")
            
            # Update submission status
            self._update_submission_status(
                submission_id,
                ProcessingStatus.EVALUATED,
                f"Evaluated with score: {evaluation_result.percentage:.1f}%"
            )
            
            # ================================================================
            # Step 12: Route Based on Confidence
            # ================================================================
            print(f"\n📊 Step 12: Routing based on confidence...")
            
            routing_result = self.confidence_router.route_batch(evaluation_result.evaluations)
            
            print(f"  ✓ Auto-approved: {routing_result.auto_approved_count}")
            print(f"  ⚠️  Needs review: {routing_result.needs_review_count}")
            
            # ================================================================
            # Step 13: Detect Cheating Patterns
            # ================================================================
            print(f"\n🔍 Step 13: Detecting cheating patterns...")
            
            cheating_result = await self.cheating_detector.detect_batch(evaluation_input)
            
            print(f"  ✓ Suspicious answers: {cheating_result.suspicious_count}")
            print(f"  Overall risk: {cheating_result.overall_risk_level.value}")
            
            # ================================================================
            # Step 14: Save Evaluation to Database
            # ================================================================
            print(f"\n💾 Step 14: Saving evaluation results...")
            
            # Convert evaluations to dict format
            evaluation_records = []
            for eval_result in evaluation_result.evaluations:
                evaluation_records.append({
                    "question_number": eval_result.question_number,
                    "question_text": eval_result.question_text,
                    "model_answer": eval_result.model_answer,
                    "student_answer": eval_result.student_answer,
                    "max_marks": eval_result.max_marks,
                    "ai_score": eval_result.ai_score,
                    "ai_justification": eval_result.ai_justification,
                    "key_points_matched": eval_result.key_points_matched,
                    "key_points_missed": eval_result.key_points_missed,
                    "ai_confidence": eval_result.ai_confidence,
                    "confidence_level": eval_result.confidence_level.value,
                    "needs_review": eval_result.needs_review,
                    "evaluated_at": eval_result.evaluated_at.isoformat(),
                    "evaluation_model": eval_result.evaluation_model,
                    "teacher_score": eval_result.teacher_score,
                    "teacher_comment": eval_result.teacher_comment,
                    "teacher_reviewed_at": eval_result.teacher_reviewed_at.isoformat() if eval_result.teacher_reviewed_at else None,
                    "final_score": eval_result.final_score
                })
            
            # Add cheating flags to each evaluation
            for i, detection in enumerate(cheating_result.detections):
                if i < len(evaluation_records):
                    evaluation_records[i]["cheating_flags"] = [flag.value for flag in detection.flags]
                    evaluation_records[i]["cheating_risk"] = detection.risk_level.value
            
            # Create evaluation document
            evaluation_doc = {
                "evaluation_id": f"eval_{submission_id.split('_')[1]}",
                "submission_id": submission_id,
                "student_id": student_id,
                "test_id": test_id,
                "answer_evaluations": evaluation_records,
                "total_ai_score": evaluation_result.total_ai_score,
                "total_max_marks": evaluation_result.total_max_marks,
                "total_final_score": evaluation_result.total_ai_score,  # No teacher overrides yet
                "percentage": evaluation_result.percentage,
                "needs_teacher_review": routing_result.requires_teacher_action,
                "low_confidence_count": routing_result.needs_review_count,
                "flagged_answers": cheating_result.flagged_questions,
                "cheating_risk": cheating_result.overall_risk_level.value,
                "evaluated_at": datetime.utcnow().isoformat(),
                "reviewed_at": None
            }
            
            # Insert or update evaluation in database (handle reprocessing)
            self.evaluations_coll.update_one(
                {"evaluation_id": evaluation_doc["evaluation_id"]},
                {"$set": evaluation_doc},
                upsert=True
            )
            
            # Update submission with evaluation reference
            self.submissions_coll.update_one(
                {"submission_id": submission_id},
                {
                    "$set": {
                        "evaluation_id": evaluation_doc["evaluation_id"],
                        "ai_score": evaluation_result.total_ai_score,
                        "max_marks": evaluation_result.total_max_marks,
                        "percentage": evaluation_result.percentage,
                        "needs_review": routing_result.requires_teacher_action,
                        "updated_at": datetime.utcnow()
                    }
                }
            )
            
            print(f"  ✓ Evaluation saved to database")
            
            # ================================================================
            # Step 15: Mark as Completed
            # ================================================================
            self._update_submission_status(
                submission_id,
                ProcessingStatus.COMPLETED,
                f"Processing completed - Score: {evaluation_result.percentage:.1f}%"
            )
            
            # Calculate processing time
            end_time = datetime.utcnow()
            processing_time = (end_time - start_time).total_seconds()
            
            print(f"\n{separator}")
            print(f"✅ Processing Complete!")
            print(f"{separator}")
            print(f"Processing time: {processing_time:.2f} seconds")
            print(f"Student ID: {student_id}")
            print(f"Answers extracted: {len(extraction_result)}")
            print(f"Answers aligned: {len(aligned_answers)}")
            print(f"Answers evaluated: {len(evaluation_result.evaluations)}")
            print(f"Final Score: {evaluation_result.total_ai_score:.1f}/{evaluation_result.total_max_marks} ({evaluation_result.percentage:.1f}%)")
            print(f"Needs Review: {routing_result.needs_review_count} questions")
            print(f"Cheating Risk: {cheating_result.overall_risk_level.value}")
            print(f"{separator}\n")
            
            # Return success result
            return {
                "success": True,
                "submission_id": submission_id,
                "student_id": student_id,
                "test_id": test_id,
                "evaluation_id": evaluation_doc["evaluation_id"],
                "status": ProcessingStatus.COMPLETED,
                "metadata": {
                    "name": metadata.name,
                    "roll_number": metadata.roll_number,
                    "class_section": metadata.class_section,
                    "confidence": metadata.confidence
                },
                "evaluation": {
                    "total_score": evaluation_result.total_ai_score,
                    "max_marks": evaluation_result.total_max_marks,
                    "percentage": evaluation_result.percentage,
                    "needs_review": routing_result.requires_teacher_action,
                    "review_count": routing_result.needs_review_count,
                    "cheating_risk": cheating_result.overall_risk_level.value,
                    "suspicious_count": cheating_result.suspicious_count
                },
                "processing_time": processing_time,
                "errors": errors
            }
            
        except Exception as e:
            # ================================================================
            # Error Handling
            # ================================================================
            error_message = str(e)
            error_trace = traceback.format_exc()
            
            print(f"\n{separator}")
            print(f"❌ Processing Failed!")
            print(f"{separator}")
            print(f"Error: {error_message}")
            print(f"Trace: {error_trace}")
            print(f"{separator}\n")
            
            # Update submission status to failed
            self._update_submission_status(
                submission_id,
                ProcessingStatus.FAILED,
                error_message
            )
            
            # Calculate processing time
            end_time = datetime.utcnow()
            processing_time = (end_time - start_time).total_seconds()
            
            # Return failure result
            return {
                "success": False,
                "submission_id": submission_id,
                "student_id": None,
                "status": ProcessingStatus.FAILED,
                "error": error_message,
                "error_trace": error_trace,
                "processing_time": processing_time,
                "errors": errors + [error_message]
            }
    
    async def _process_single_student(
        self,
        parent_submission_id: str,
        test_id: str,
        test: Dict,
        student_metadata,
        student_pages: List[int],
        page_urls: List[str],
        image_bytes_list: List[bytes]
    ) -> Dict[str, Any]:
        """
        Process a single student from a multi-student PDF
        
        Creates a child submission and processes only the pages belonging to this student.
        
        Args:
            parent_submission_id: Original parent submission ID
            test_id: Test ID
            test: Test document from database
            student_metadata: Extracted metadata for this student
            student_pages: List of page numbers belonging to this student
            page_urls: All page URLs from parent submission
            image_bytes_list: All page images from parent submission
            
        Returns:
            Dict with child submission ID, evaluation results, and score
        """
        import uuid
        
        # Create child submission ID
        child_submission_id = f"sub_{str(uuid.uuid4().hex)[:24]}"
        
        # Get only this student's page URLs and images
        student_page_urls = [page_urls[p-1] for p in student_pages]
        student_image_bytes = [image_bytes_list[p-1] for p in student_pages]
        
        print(f"  Creating child submission: {child_submission_id}")
        print(f"  Pages: {student_pages} ({len(student_pages)} pages)")
        
        # Find or create student record
        student_id = None
        if student_metadata.roll_number:
            roll_upper = student_metadata.roll_number.upper()
            student = self.students_coll.find_one({"roll_number": roll_upper})
            
            if student:
                student_id = student["student_id"]
                print(f"  ✓ Found existing student: {student_id}")
            else:
                student_id = str(uuid.uuid4())[:16]
                new_student = {
                    "student_id": student_id,
                    "name": student_metadata.name or "Unknown",
                    "roll_number": roll_upper,
                    "class_section": student_metadata.class_section or "Unknown",
                    "email": None,
                    "phone": None,
                    "created_at": datetime.utcnow(),
                    "updated_at": datetime.utcnow(),
                    "auto_registered": True,
                    "registration_source": "multi_student_pdf"
                }
                self.students_coll.insert_one(new_student)
                print(f"  ✓ Created new student: {student_id}")
        
        # Create child submission document
        child_submission = {
            "submission_id": child_submission_id,
            "parent_submission_id": parent_submission_id,
            "is_child_submission": True,
            "test_id": test_id,
            "student_id": student_id,
            "extracted_pages": student_page_urls,
            "assigned_pages": student_pages,
            "processing_status": "processing",
            "submission_timestamp": datetime.utcnow(),
            "metadata": {
                "name": student_metadata.name,
                "roll_number": student_metadata.roll_number,
                "class_section": student_metadata.class_section,
                "confidence": student_metadata.confidence,
                "page_count": len(student_pages)
            },
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow()
        }
        
        self.submissions_coll.insert_one(child_submission)
        print(f"  ✓ Child submission created: {child_submission_id}")
        
        # Extract handwritten answers from this student's pages only
        print(f"  ✍️  Extracting handwritten answers from {len(student_page_urls)} pages...")
        extraction_result = await self.handwriting_extractor.extract_answers(student_page_urls)
        print(f"  ✓ Extracted {len(extraction_result)} answers")
        
        # Convert to ExtractedAnswer format (matching the dataclass in answer_aligner.py)
        from app.services.answer_aligner import ExtractedAnswer
        extracted_answers = [
            ExtractedAnswer(
                page_number=student_pages[0] if student_pages else 1,  # Use first page
                answer_number=ans.get("answer_number", 0),
                answer_text=ans.get("extracted_text", ""),
                raw_label=f"Ans{ans.get('answer_number', 0)}",
                confidence="medium"
            )
            for ans in extraction_result
        ]
        
        # Align answers with questions
        print(f"  🎯 Aligning answers with questions...")
        aligned_answers = self.answer_aligner.align_answers(extracted_answers, test.get("question_structure", []))
        print(f"  ✓ Aligned {len(aligned_answers.aligned_answers)} answers")
        
        # Prepare evaluation data
        evaluation_data = []
        for ans in aligned_answers.aligned_answers:
            question = next(
                (q for q in test.get("question_structure", []) if q["q_num"] == ans.question_number),
                None
            )
            model_answer = next(
                (a for a in test.get("answer_key_data", []) if a["q_num"] == ans.question_number),
                None
            )
            
            if question and model_answer:
                evaluation_data.append({
                    "question_number": ans.question_number,
                    "question_text": question.get("q_text", f"Question {ans.question_number}"),
                    "model_answer": model_answer.get("model_answer", ""),
                    "student_answer": ans.answer_text,
                    "max_marks": question.get("max_marks", 2.0)
                })
        
        # Evaluate answers
        print(f"  🎯 Evaluating {len(evaluation_data)} answers with AI...")
        evaluation_result = await self.evaluator.evaluate_batch(evaluation_data)
        print(f"  ✓ Evaluation complete: {evaluation_result.total_ai_score:.1f}/{evaluation_result.total_max_marks}")
        
        # Route by confidence
        routing_result = self.confidence_router.route_evaluations(evaluation_result.evaluations)
        
        # Detect cheating
        cheating_result = await self.cheating_detector.detect_batch(evaluation_data)
        
        # Create evaluation document
        evaluation_id = f"eval_{child_submission_id[4:]}"
        evaluation_doc = {
            "evaluation_id": evaluation_id,
            "submission_id": child_submission_id,
            "parent_submission_id": parent_submission_id,
            "student_id": student_id,
            "test_id": test_id,
            "answer_evaluations": [
                {
                    "question_number": e.question_number,
                    "question_text": e.question_text,
                    "model_answer": e.model_answer,
                    "student_answer": e.student_answer,
                    "max_marks": e.max_marks,
                    "ai_score": e.ai_score,
                    "ai_justification": e.ai_justification,
                    "key_points_matched": e.key_points_matched,
                    "key_points_missed": e.key_points_missed,
                    "ai_confidence": e.ai_confidence,
                    "confidence_level": e.confidence_level,
                    "needs_review": e.needs_review,
                    "evaluated_at": e.evaluated_at,
                    "evaluation_model": e.evaluation_model,
                    "teacher_score": None,
                    "teacher_comment": None,
                    "teacher_reviewed_at": None,
                    "final_score": e.final_score,
                    "cheating_flags": next(
                        (cd.flags for cd in cheating_result.detections if cd.question_number == e.question_number),
                        []
                    ),
                    "cheating_risk": next(
                        (cd.risk_level.value for cd in cheating_result.detections if cd.question_number == e.question_number),
                        "none"
                    )
                }
                for e in evaluation_result.evaluations
            ],
            "total_ai_score": evaluation_result.total_ai_score,
            "total_final_score": evaluation_result.total_ai_score,
            "total_max_marks": evaluation_result.total_max_marks,
            "percentage": evaluation_result.percentage,
            "evaluated_at": datetime.utcnow(),
            "cheating_risk": cheating_result.overall_risk_level.value,
            "flagged_answers": cheating_result.flagged_questions,
            "low_confidence_count": evaluation_result.needs_review_count,
            "needs_teacher_review": routing_result.requires_teacher_action
        }
        
        self.evaluations_coll.insert_one(evaluation_doc)
        print(f"  ✓ Evaluation saved: {evaluation_id}")
        
        # Update child submission
        self.submissions_coll.update_one(
            {"submission_id": child_submission_id},
            {
                "$set": {
                    "processing_status": "completed",
                    "processed_at": datetime.utcnow(),
                    "ai_score": evaluation_result.total_ai_score,
                    "evaluation_id": evaluation_id,
                    "max_marks": evaluation_result.total_max_marks,
                    "percentage": evaluation_result.percentage,
                    "needs_review": routing_result.requires_teacher_action,
                    "status_message": f"Completed - Score: {evaluation_result.percentage:.1f}%",
                    "updated_at": datetime.utcnow()
                }
            }
        )
        
        return {
            "child_submission_id": child_submission_id,
            "evaluation_id": evaluation_id,
            "student_id": student_id,
            "student_name": student_metadata.name,
            "roll_number": student_metadata.roll_number,
            "total_score": evaluation_result.total_ai_score,
            "max_marks": evaluation_result.total_max_marks,
            "percentage": evaluation_result.percentage
        }
    
    def _update_submission_status(
        self,
        submission_id: str,
        status: str,
        message: str,
        student_id: Optional[str] = None
    ):
        """
        Update submission processing status in database
        
        Why separate method?
        - Reusable across pipeline steps
        - Consistent status updates
        - Easy to add logging/monitoring
        
        Args:
            submission_id: Submission ID
            status: New status (use ProcessingStatus constants)
            message: Status message
            student_id: Optional student ID to associate
        """
        update_data = {
            "processing_status": status,
            "status_message": message,
            "updated_at": datetime.utcnow()
        }
        
        # Add processed_at timestamp when completed or failed
        if status in [ProcessingStatus.COMPLETED, ProcessingStatus.FAILED]:
            update_data["processed_at"] = datetime.utcnow()
        
        # Add student_id if provided
        if student_id:
            update_data["student_id"] = student_id
        
        self.submissions_coll.update_one(
            {"submission_id": submission_id},
            {"$set": update_data}
        )
        
        print(f"  📊 Status updated: {status} - {message}")


# ============================================================================
# Service Singleton
# ============================================================================

_pipeline: Optional[EvaluationPipeline] = None

def get_evaluation_pipeline() -> EvaluationPipeline:
    """
    Get Evaluation Pipeline instance (singleton)
    
    Why singleton?
    - Pipeline has no persistent state
    - Save memory
    - Fast initialization
    
    Note: Each process_submission() call is independent,
    so singleton is safe.
    """
    global _pipeline
    if _pipeline is None:
        _pipeline = EvaluationPipeline()
    return _pipeline

