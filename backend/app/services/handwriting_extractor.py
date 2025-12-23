"""
Handwriting Extractor Service

This module handles extraction of student answers from handwritten answer sheets:
1. Extract handwritten text from answer sheet images
2. Identify answer numbers (Ans 1, Ans 2, etc.)
3. Map answers to question numbers
4. Handle multi-page answers
5. Preserve answer structure

The extracted answers are used for:
- AI evaluation (comparing with model answers)
- Score calculation
- Feedback generation
- Performance analytics

Usage:
    from app.services.handwriting_extractor import HandwritingExtractor
    
    extractor = HandwritingExtractor()
    answers = await extractor.extract_answers(page_urls)
"""

from typing import List, Dict, Any
from app.services.gpt_vision_service import get_gpt_vision_service


# ============================================================================
# GPT-4 Vision Prompts
# ============================================================================

HANDWRITING_EXTRACTION_PROMPT = """
Analyze this handwritten student answer sheet page carefully.

Extract ALL answers written on this page.

For each answer, identify:
1. Answer number (look for: Ans 1, Answer 1, Q1, 1., etc.)
2. Complete answer text (extract ALL text the student wrote for that answer)

Return ONLY a JSON array in this exact format:
[
  {
    "answer_number": 1,
    "extracted_text": "complete answer text here"
  },
  {
    "answer_number": 2,
    "extracted_text": "complete answer text here"
  }
]

Important guidelines:
- Extract the COMPLETE answer text, even if it spans multiple lines or paragraphs
- If answer has bullet points, diagrams described, or numbered lists, include everything
- Preserve the structure and order of information
- If answer number is unclear, try to infer from context or sequence
- If no clear answer numbers, use sequential numbering (1, 2, 3...)
- If no answers are found on this page, return an empty array []
- Do NOT skip any text - extract everything the student wrote
- Include crossed-out text if it's still legible (student may have made corrections)

Common answer number formats:
- "Ans 1:" or "Ans1:"
- "Answer 1:" or "Answer1:"
- "Q1:" or "Q1."
- "1." or "1)"
- "(1)"

If a student continues an answer on the next line without repeating the number,
include all that text in the same answer.

Return ONLY the JSON array, no other text.
"""


# ============================================================================
# Handwriting Extractor Class
# ============================================================================

class HandwritingExtractor:
    """
    Handwriting Extractor
    
    Extracts handwritten answers from answer sheet images using GPT-4 Vision.
    
    Handles:
    - Multi-page answer sheets
    - Various answer numbering formats
    - Continued answers across pages
    - Unclear handwriting
    """
    
    def __init__(self):
        """Initialize handwriting extractor"""
        self.gpt_service = get_gpt_vision_service()
        print("✓ Handwriting Extractor initialized")
    
    # ========================================================================
    # Main Extraction Method
    # ========================================================================
    
    async def extract_answers(
        self,
        page_urls: List[str]
    ) -> List[Dict[str, Any]]:
        """
        Extract student answers from multiple pages
        
        Processes all pages of student's answer sheet and extracts answers.
        
        Args:
            page_urls: List of S3 URLs for answer sheet pages
            
        Returns:
            List[Dict[str, Any]]: List of extracted answers
            
        Example:
            page_urls = [
                "https://bucket.s3.../student1_page_1.png",
                "https://bucket.s3.../student1_page_2.png"
            ]
            answers = await extractor.extract_answers(page_urls)
            
            # Returns:
            # [
            #   {"answer_number": 1, "extracted_text": "..."},
            #   {"answer_number": 2, "extracted_text": "..."}
            # ]
        """
        import asyncio
        
        print(f"\n{'='*70}")
        print(f"✍️  Extracting Handwritten Answers ({len(page_urls)} pages)")
        print(f"{'='*70}")
        print(f"⚡ Processing all {len(page_urls)} pages concurrently...")
        
        # Helper function to process a single page
        async def process_page(page_num: int, page_url: str):
            """Process a single page and return answers"""
            try:
                # Analyze page with GPT-4 Vision
                result = await self.gpt_service.analyze_image(
                    image_url=page_url,
                    prompt=HANDWRITING_EXTRACTION_PROMPT,
                    response_format="json"
                )
                
                if not result.get("success"):
                    print(f"⚠️  Failed to extract from page {page_num}: {result.get('error')}")
                    return []
                
                # Extract answers from response
                page_answers = result.get("data", [])
                
                if not isinstance(page_answers, list):
                    print(f"⚠️  Invalid response format for page {page_num}")
                    return []
                
                print(f"✓ Page {page_num}: Found {len(page_answers)} answers")
                
                # Add page reference to each answer
                for answer in page_answers:
                    answer["source_page"] = page_num
                
                # Log extracted answers (preview)
                for ans in page_answers:
                    text_preview = ans.get('extracted_text', '')[:80].replace('\n', ' ')
                    print(f"  Page {page_num} Ans {ans.get('answer_number')}: {text_preview}...")
                
                return page_answers
                
            except Exception as e:
                print(f"✗ Error processing page {page_num}: {e}")
                return []
        
        # Process all pages concurrently
        page_tasks = [
            process_page(page_num, page_url)
            for page_num, page_url in enumerate(page_urls, 1)
        ]
        
        print(f"🚀 Firing {len(page_tasks)} concurrent API calls for handwriting extraction...")
        page_results = await asyncio.gather(*page_tasks)
        
        # Flatten results
        all_answers = []
        for page_answers in page_results:
            all_answers.extend(page_answers)
        
        print(f"✓ All {len(page_urls)} pages processed concurrently!")
        
        # Merge answers that span multiple pages
        merged_answers = self._merge_continued_answers(all_answers)
        
        # Sort by answer number
        merged_answers.sort(key=lambda x: x.get('answer_number', 0))
        
        print(f"\n{'='*70}")
        print(f"✓ Total Answers Extracted: {len(merged_answers)}")
        print(f"{'='*70}")
        
        return merged_answers
    
    # ========================================================================
    # Answer Merging (for continued answers)
    # ========================================================================
    
    def _merge_continued_answers(
        self,
        answers: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        Merge answers that span multiple pages
        
        If the same answer number appears on multiple pages,
        concatenate the text.
        
        SPECIAL CASE: If multiple pages have complete answer sets,
        this likely means multiple students in one PDF. In that case,
        only process the first student's answers and warn the user.
        
        Args:
            answers: List of extracted answers
            
        Returns:
            List[Dict[str, Any]]: Merged answers
        """
        # Check if this looks like a multi-student submission
        pages_with_complete_set = {}
        for answer in answers:
            page_num = answer.get('source_page', 1)
            if page_num not in pages_with_complete_set:
                pages_with_complete_set[page_num] = []
            pages_with_complete_set[page_num].append(answer)
        
        # If multiple pages have 5+ answers each, likely multi-student PDF
        complete_pages = [
            page_num for page_num, page_answers in pages_with_complete_set.items()
            if len(page_answers) >= 5
        ]
        
        if len(complete_pages) > 1:
            print(f"\n{'='*70}")
            print(f"⚠️  MULTI-STUDENT PDF DETECTED!")
            print(f"{'='*70}")
            print(f"Found {len(complete_pages)} pages with complete answer sets:")
            for page_num in complete_pages:
                ans_count = len(pages_with_complete_set[page_num])
                print(f"  Page {page_num}: {ans_count} answers")
            print(f"\n📋 Current Limitation:")
            print(f"  Only the FIRST student (Page {complete_pages[0]}) will be processed.")
            print(f"  Other students will be ignored.")
            print(f"\n💡 Solution:")
            print(f"  Please upload SEPARATE PDFs for each student.")
            print(f"{'='*70}\n")
            
            # Return only first student's answers
            first_page = complete_pages[0]
            first_student_answers = pages_with_complete_set[first_page]
            return sorted(first_student_answers, key=lambda x: x.get('answer_number', 0))
        
        # Original merging logic for single student
        # Group by answer number
        answer_groups = {}
        
        for ans in answers:
            ans_num = ans.get('answer_number')
            if not ans_num:
                continue
            
            if ans_num not in answer_groups:
                answer_groups[ans_num] = []
            
            answer_groups[ans_num].append(ans)
        
        # Merge texts for each answer number
        merged = []
        
        for ans_num, ans_list in answer_groups.items():
            # Sort by page number
            ans_list.sort(key=lambda x: x.get('source_page', 0))
            
            # Concatenate texts
            merged_text = " ".join(
                ans.get('extracted_text', '')
                for ans in ans_list
            )
            
            # Keep source pages
            source_pages = [ans.get('source_page') for ans in ans_list]
            
            merged.append({
                "answer_number": ans_num,
                "extracted_text": merged_text,
                "source_pages": source_pages,
                "page_count": len(source_pages)
            })
        
        return merged
    
    # ========================================================================
    # Answer Quality Check
    # ========================================================================
    
    def assess_answer_quality(
        self,
        answer: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Assess quality of extracted answer
        
        Checks for:
        - Empty/very short answers
        - Suspicious content
        - Length appropriateness
        
        Args:
            answer: Extracted answer dict
            
        Returns:
            Dict[str, Any]: Quality assessment
        """
        text = answer.get('extracted_text', '')
        text_length = len(text.strip())
        
        assessment = {
            "is_empty": text_length == 0,
            "is_very_short": text_length < 20,
            "is_suspicious": False,
            "word_count": len(text.split()),
            "char_count": text_length,
            "warnings": []
        }
        
        # Check for empty
        if assessment["is_empty"]:
            assessment["warnings"].append("Answer is empty")
            assessment["is_suspicious"] = True
        
        # Check for very short
        elif assessment["is_very_short"]:
            assessment["warnings"].append("Answer is very short (< 20 characters)")
        
        # Check for nonsensical patterns
        nonsense_patterns = [
            "asdf", "xxxx", "||||", "____", "....", "????",
            "abcd", "1234", "test"
        ]
        
        text_lower = text.lower()
        for pattern in nonsense_patterns:
            if pattern in text_lower:
                assessment["warnings"].append(f"Suspicious pattern detected: {pattern}")
                assessment["is_suspicious"] = True
        
        # Check if text is just repeated characters
        if text_length > 0:
            unique_chars = len(set(text))
            if unique_chars < 5 and text_length > 10:
                assessment["warnings"].append("Text appears to be repeated characters")
                assessment["is_suspicious"] = True
        
        return assessment
    
    # ========================================================================
    # Batch Processing
    # ========================================================================
    
    async def extract_answers_batch(
        self,
        submissions: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        Extract answers from multiple student submissions
        
        Processes multiple students in batch.
        
        Args:
            submissions: List of dicts with 'submission_id' and 'page_urls'
            
        Returns:
            List[Dict[str, Any]]: List of results with submission_id and answers
            
        Example:
            submissions = [
                {
                    "submission_id": "sub_123",
                    "page_urls": ["url1", "url2"]
                },
                {
                    "submission_id": "sub_456",
                    "page_urls": ["url3", "url4"]
                }
            ]
            results = await extractor.extract_answers_batch(submissions)
        """
        print(f"\n{'='*70}")
        print(f"📚 Batch Extracting Answers ({len(submissions)} submissions)")
        print(f"{'='*70}")
        
        results = []
        
        for idx, submission in enumerate(submissions, 1):
            submission_id = submission.get('submission_id')
            page_urls = submission.get('page_urls', [])
            
            print(f"\n📄 Processing submission {idx}/{len(submissions)}: {submission_id}")
            
            try:
                answers = await self.extract_answers(page_urls)
                
                results.append({
                    "submission_id": submission_id,
                    "success": True,
                    "answers": answers,
                    "answer_count": len(answers)
                })
                
                print(f"✓ Extracted {len(answers)} answers from {submission_id}")
                
            except Exception as e:
                print(f"✗ Failed to extract from {submission_id}: {e}")
                results.append({
                    "submission_id": submission_id,
                    "success": False,
                    "error": str(e),
                    "answers": []
                })
        
        # Summary
        successful = sum(1 for r in results if r.get("success"))
        print(f"\n{'='*70}")
        print(f"✓ Batch Complete: {successful}/{len(submissions)} successful")
        print(f"{'='*70}")
        
        return results
    
    # ========================================================================
    # Summary Generation
    # ========================================================================
    
    def generate_summary(
        self,
        answers: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Generate summary of extracted answers
        
        Useful for displaying to teacher for verification.
        
        Args:
            answers: List of extracted answers
            
        Returns:
            Dict[str, Any]: Summary information
        """
        if not answers:
            return {
                "total_answers": 0,
                "answers": [],
                "quality_issues": []
            }
        
        quality_issues = []
        answer_summaries = []
        
        for ans in answers:
            # Assess quality
            quality = self.assess_answer_quality(ans)
            
            # Add to summaries
            answer_summaries.append({
                "answer_number": ans.get('answer_number'),
                "text_preview": ans.get('extracted_text', '')[:100] + "...",
                "word_count": quality["word_count"],
                "warnings": quality["warnings"]
            })
            
            # Collect quality issues
            if quality["warnings"]:
                quality_issues.append({
                    "answer_number": ans.get('answer_number'),
                    "warnings": quality["warnings"]
                })
        
        return {
            "total_answers": len(answers),
            "answers": answer_summaries,
            "quality_issues": quality_issues,
            "total_words": sum(ans["word_count"] for ans in answer_summaries),
            "has_issues": len(quality_issues) > 0
        }


# ============================================================================
# Convenience Functions
# ============================================================================

async def extract_student_answers(page_urls: List[str]) -> List[Dict[str, Any]]:
    """
    Quick helper to extract answers
    
    Args:
        page_urls: List of page image URLs
        
    Returns:
        List[Dict[str, Any]]: Extracted answers
    """
    extractor = HandwritingExtractor()
    return await extractor.extract_answers(page_urls)


# ============================================================================
# Notes on Handwriting Extraction
# ============================================================================

"""
Handwriting Extraction Strategy:

1. Page-by-Page Processing:
   - Process each page independently
   - Extract all answers from each page
   - Merge answers that span pages

2. Answer Number Detection:
   - Multiple formats supported
   - Flexible pattern matching
   - Context-based inference
   - Sequential fallback

3. Text Extraction:
   - Extract complete text
   - Preserve structure
   - Handle multi-line answers
   - Include corrections

4. Merging Strategy:
   - Same answer number → merge
   - Sort by page number
   - Concatenate texts
   - Track source pages

5. Quality Assessment:
   - Empty answers
   - Very short answers
   - Suspicious patterns
   - Flag for review

Common Answer Formats:

1. Standard:
   "Ans 1: The water cycle consists of..."
   "Answer 2) Evaporation is the process..."

2. Simple Numbering:
   "1. The water cycle..."
   "2) Evaporation is..."

3. Question Reference:
   "Q1: The water cycle..."
   "Q2. Evaporation is..."

4. Parentheses:
   "(1) The water cycle..."
   "(2) Evaporation is..."

5. No Number (sequential):
   Text without numbers → use sequential (1, 2, 3...)

Challenges:

1. Unclear Numbering:
   - Handwriting unclear
   - Numbers look similar (1 vs 7)
   - GPT infers from context
   - May need verification

2. Continued Answers:
   - Answer spans multiple pages
   - Same number on multiple pages
   - Merge texts chronologically
   - Track all source pages

3. Mixed Formats:
   - Student uses different formats
   - "Ans 1" then "2)" then "Q3"
   - Flexible pattern matching
   - Normalize to numbers

4. Missing Numbers:
   - Student forgets numbers
   - Sequential numbering as fallback
   - May misalign with questions
   - Flag for verification

5. Poor Handwriting:
   - Illegible text
   - GPT does best effort
   - May have errors
   - Confidence scoring helps

Quality Checks:

1. Empty Answers:
   - Student left blank
   - Flag for zero marks
   - No evaluation needed

2. Very Short:
   - < 20 characters
   - Likely incomplete
   - Flag for review
   - May deserve partial marks

3. Suspicious:
   - Nonsense text ("asdf", "xxxx")
   - Repeated characters
   - Test patterns
   - Possible cheating/placeholder

4. Length Check:
   - Too short for question
   - Too long (possible wrong answer)
   - Compare with expected

Best Practices:

1. Extract from all pages
2. Merge continued answers
3. Assess quality of each answer
4. Flag suspicious content
5. Track source pages
6. Preserve complete text

Workflow Integration:

1. Extract metadata (page 1)
2. Extract answers (all pages)
3. Align with questions
4. Assess quality
5. Proceed to evaluation

Error Handling:

1. Page extraction fails → skip page, continue
2. No answers found → empty submission
3. Quality issues → flag for review
4. Unclear numbers → use sequential
5. Merge conflicts → concatenate

Testing:
- Test with clear handwriting
- Test with poor handwriting
- Test with multi-page answers
- Test with missing numbers
- Test with suspicious content
"""

