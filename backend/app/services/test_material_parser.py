"""
Test Material Parser Service

Handles automatic parsing of question papers and answer keys
after they are uploaded to S3.

This service:
1. Downloads PDF from S3
2. Converts to images
3. Uploads images to S3
4. Parses with GPT-4 Vision
5. Updates test document with parsed data
"""

from typing import List, Dict, Any
from app.database import get_collection
from app.schemas.db_schemas import COLLECTION_TESTS
from app.services.question_parser import QuestionParser
from app.services.answer_key_parser import AnswerKeyParser
from app.services.pdf_processor import get_pdf_processor
from app.utils.s3_handler import download_file_from_s3, upload_file_to_s3
from datetime import datetime


class TestMaterialParser:
    """
    Service for parsing question papers and answer keys
    
    Automatically extracts question structure and model answers
    from uploaded PDFs using GPT-4 Vision.
    """
    
    def __init__(self):
        """Initialize parsers and PDF processor"""
        self.question_parser = QuestionParser()
        self.answer_key_parser = AnswerKeyParser()
        self.pdf_processor = get_pdf_processor()
        self.tests_coll = get_collection(COLLECTION_TESTS)
    
    async def parse_question_paper(self, test_id: str, s3_url: str) -> Dict[str, Any]:
        """
        Parse question paper and update test document
        
        Args:
            test_id: Test ID to update
            s3_url: S3 URL of uploaded question paper PDF
            
        Returns:
            dict: Parsing result with question_structure and total_marks
            
        Raises:
            Exception: If parsing fails
        """
        print(f"\n{'='*70}")
        print(f"📄 Parsing Question Paper for Test: {test_id}")
        print(f"   S3 URL: {s3_url}")
        print(f"{'='*70}")
        
        try:
            # Step 1: Download PDF from S3
            print("  [1/4] Downloading PDF from S3...")
            pdf_bytes = await download_file_from_s3(s3_url)
            print(f"  ✓ Downloaded ({len(pdf_bytes)} bytes)")
            
            # Step 2: Convert PDF to images
            print("  [2/4] Converting PDF to images...")
            images = await self.pdf_processor.pdf_to_images(pdf_bytes)
            print(f"  ✓ Converted to {len(images)} images")
            
            # Step 3: Upload images to S3
            print("  [3/4] Uploading images to S3...")
            image_urls = []
            for i, image_bytes in enumerate(images, 1):
                filename = f"{test_id}_qp_page_{i}.png"
                image_url = await upload_file_to_s3(
                    file_content=image_bytes,
                    filename=filename,
                    folder="question-papers-pages",
                    content_type="image/png"
                )
                image_urls.append(image_url)
                print(f"    ✓ Uploaded page {i}")
            
            # Step 4: Parse with GPT-4 Vision
            print("  [4/4] Parsing with GPT-4 Vision...")
            question_result = await self.question_parser.parse_question_paper(image_urls)
            print(f"  ✓ Extracted {len(question_result)} questions")
            
            # Prepare question structure for database
            question_structure = []
            total_marks = 0
            
            for q in question_result:
                question_structure.append({
                    "q_num": q.q_num,
                    "q_text": q.q_text,
                    "max_marks": q.max_marks
                })
                total_marks += q.max_marks
                print(f"    Q{q.q_num}: {q.q_text[:60]}... (Max: {q.max_marks})")
            
            # Update test document
            print("\n  💾 Updating test document...")
            update_result = self.tests_coll.update_one(
                {"test_id": test_id},
                {
                    "$set": {
                        "question_structure": question_structure,
                        "total_marks": total_marks,
                        "status": "active" if self._is_test_ready(test_id) else "draft",
                        "updated_at": datetime.utcnow()
                    }
                }
            )
            
            if update_result.modified_count > 0:
                print(f"  ✓ Test document updated!")
                print(f"    Questions: {len(question_structure)}")
                print(f"    Total Marks: {total_marks}")
            else:
                print(f"  ⚠️  Test document not updated (no changes)")
            
            print(f"{'='*70}")
            print(f"✅ Question Paper Parsed Successfully!")
            print(f"{'='*70}\n")
            
            return {
                "success": True,
                "test_id": test_id,
                "questions_extracted": len(question_structure),
                "total_marks": total_marks,
                "question_structure": question_structure
            }
            
        except Exception as e:
            print(f"\n❌ Failed to parse question paper: {e}")
            import traceback
            traceback.print_exc()
            
            # Update test with error status
            self.tests_coll.update_one(
                {"test_id": test_id},
                {
                    "$set": {
                        "parsing_error": str(e),
                        "updated_at": datetime.utcnow()
                    }
                }
            )
            
            raise
    
    async def parse_answer_key(self, test_id: str, s3_url: str) -> Dict[str, Any]:
        """
        Parse answer key and update test document
        
        Args:
            test_id: Test ID to update
            s3_url: S3 URL of uploaded answer key PDF
            
        Returns:
            dict: Parsing result with answer_key_data
            
        Raises:
            Exception: If parsing fails
        """
        print(f"\n{'='*70}")
        print(f"🔑 Parsing Answer Key for Test: {test_id}")
        print(f"   S3 URL: {s3_url}")
        print(f"{'='*70}")
        
        try:
            # Step 1: Download PDF from S3
            print("  [1/4] Downloading PDF from S3...")
            pdf_bytes = await download_file_from_s3(s3_url)
            print(f"  ✓ Downloaded ({len(pdf_bytes)} bytes)")
            
            # Step 2: Convert PDF to images
            print("  [2/4] Converting PDF to images...")
            images = await self.pdf_processor.pdf_to_images(pdf_bytes)
            print(f"  ✓ Converted to {len(images)} images")
            
            # Step 3: Upload images to S3
            print("  [3/4] Uploading images to S3...")
            image_urls = []
            for i, image_bytes in enumerate(images, 1):
                filename = f"{test_id}_ak_page_{i}.png"
                image_url = await upload_file_to_s3(
                    file_content=image_bytes,
                    filename=filename,
                    folder="answer-keys-pages",
                    content_type="image/png"
                )
                image_urls.append(image_url)
                print(f"    ✓ Uploaded page {i}")
            
            # Step 4: Parse with GPT-4 Vision
            print("  [4/4] Parsing with GPT-4 Vision...")
            answer_key_result = await self.answer_key_parser.parse_answer_key(image_urls)
            print(f"  ✓ Extracted {len(answer_key_result)} model answers")
            
            # Prepare answer key data for database
            answer_key_data = []
            
            for ans in answer_key_result:
                answer_key_data.append({
                    "q_num": ans.q_num,
                    "model_answer": ans.model_answer
                })
                print(f"    Q{ans.q_num}: {ans.model_answer[:60]}...")
            
            # Update test document
            print("\n  💾 Updating test document...")
            update_result = self.tests_coll.update_one(
                {"test_id": test_id},
                {
                    "$set": {
                        "answer_key_data": answer_key_data,
                        "status": "active" if self._is_test_ready(test_id) else "draft",
                        "updated_at": datetime.utcnow()
                    }
                }
            )
            
            if update_result.modified_count > 0:
                print(f"  ✓ Test document updated!")
                print(f"    Answers: {len(answer_key_data)}")
            else:
                print(f"  ⚠️  Test document not updated (no changes)")
            
            print(f"{'='*70}")
            print(f"✅ Answer Key Parsed Successfully!")
            print(f"{'='*70}\n")
            
            return {
                "success": True,
                "test_id": test_id,
                "answers_extracted": len(answer_key_data),
                "answer_key_data": answer_key_data
            }
            
        except Exception as e:
            print(f"\n❌ Failed to parse answer key: {e}")
            import traceback
            traceback.print_exc()
            
            # Update test with error status
            self.tests_coll.update_one(
                {"test_id": test_id},
                {
                    "$set": {
                        "parsing_error": str(e),
                        "updated_at": datetime.utcnow()
                    }
                }
            )
            
            raise
    
    def _is_test_ready(self, test_id: str) -> bool:
        """
        Check if test has both question structure and answer key
        
        A test is "ready" (active) when:
        - question_structure is populated
        - answer_key_data is populated
        
        Args:
            test_id: Test ID to check
            
        Returns:
            bool: True if test is ready for submissions
        """
        test = self.tests_coll.find_one({"test_id": test_id})
        
        if not test:
            return False
        
        has_questions = bool(test.get("question_structure"))
        has_answers = bool(test.get("answer_key_data"))
        
        return has_questions and has_answers


# Global singleton instance
_test_material_parser: TestMaterialParser = None


def get_test_material_parser() -> TestMaterialParser:
    """
    Get or create singleton TestMaterialParser instance
    
    Returns:
        TestMaterialParser: Singleton parser instance
    """
    global _test_material_parser
    if _test_material_parser is None:
        _test_material_parser = TestMaterialParser()
    return _test_material_parser

