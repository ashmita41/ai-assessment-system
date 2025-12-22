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
            # Step 5: Upload Images to S3 (for record keeping)
            # ================================================================
            print(f"\n☁️  Step 5: Uploading page images to S3...")
            
            page_urls = []
            for i, image_bytes in enumerate(image_bytes_list, 1):
                image_url = await upload_file_to_s3(
                    image_bytes,
                    f"{submission_id}_page_{i}.png",
                    "extracted-pages",
                    "image/png"
                )
                page_urls.append(image_url)
            
            print(f"  ✓ Uploaded {len(page_urls)} page images")
            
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
            # Step 6: Extract Student Metadata (First Page)
            # ================================================================
            print(f"\n👤 Step 6: Extracting student metadata...")
            
            # Convert first page to base64 for GPT-4 Vision
            from app.services.gpt_vision_service import get_gpt_vision_service
            gpt_service = get_gpt_vision_service()
            first_page_data_url = gpt_service.encode_image_to_data_url(
                image_bytes_list[0],
                "image/png"
            )
            
            # Extract metadata
            metadata = await self.metadata_extractor.extract_metadata(first_page_data_url)
            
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

