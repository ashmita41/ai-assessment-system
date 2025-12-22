"""
Answer Key Parser Service

This module handles parsing of answer keys using GPT-4 Vision:
1. Extract model answers from answer key images
2. Match answers to question numbers
3. Handle multi-page answer keys
4. Support various answer key formats

The parsed answers are used for:
- AI evaluation (comparing student answers)
- Score calculation (reference for correct answers)
- Feedback generation (identifying missing concepts)

Usage:
    from app.services.answer_key_parser import AnswerKeyParser
    
    parser = AnswerKeyParser()
    answers = await parser.parse_answer_key(image_urls)
"""

from typing import List, Dict, Any
from app.services.gpt_vision_service import get_gpt_vision_service
from app.models import AnswerKeyData


# ============================================================================
# GPT-4 Vision Prompts
# ============================================================================

ANSWER_KEY_PROMPT = """
Analyze this answer key page carefully.

Extract ALL model answers visible on this page.

For each answer, identify:
1. Question number (e.g., 1, 2, 3, or Ans 1, Ans 2, etc.)
2. Complete model answer text

Return ONLY a JSON array in this exact format:
[
  {
    "q_num": 1,
    "model_answer": "complete model answer text here"
  },
  {
    "q_num": 2,
    "model_answer": "complete model answer text here"
  }
]

Important guidelines:
- Include the COMPLETE answer text, even if it spans multiple lines
- Extract ALL key points and details from the answer
- If an answer has bullet points or numbering, preserve the structure in text
- If question number is unclear, use sequential numbering
- If no answers are found on this page, return an empty array []
- Do NOT include question text, only the answer/solution
- Include all important keywords and concepts

Example answer formats to recognize:
- "1. The water cycle consists of evaporation, condensation, and precipitation..."
- "Ans 2) Evaporation is the process by which water changes from liquid to gas..."
- "Answer to Q3: Condensation occurs when water vapor cools..."

Return ONLY the JSON array, no other text.
"""


# ============================================================================
# Answer Key Parser Class
# ============================================================================

class AnswerKeyParser:
    """
    Answer Key Parser
    
    Parses answer keys using GPT-4 Vision to extract:
    - Question numbers
    - Model answers
    
    Handles multi-page answer keys by processing each page
    and combining results.
    """
    
    def __init__(self):
        """Initialize answer key parser"""
        self.gpt_service = get_gpt_vision_service()
        print("✓ Answer Key Parser initialized")
    
    # ========================================================================
    # Main Parsing Method
    # ========================================================================
    
    async def parse_answer_key(
        self,
        image_urls: List[str]
    ) -> List[AnswerKeyData]:
        """
        Parse answer key from images
        
        Processes all pages of answer key and extracts model answers.
        
        Args:
            image_urls: List of S3 URLs for answer key pages
            
        Returns:
            List[AnswerKeyData]: Parsed model answers
            
        Example:
            image_urls = [
                "https://bucket.s3.../answer_key_page_1.png",
                "https://bucket.s3.../answer_key_page_2.png"
            ]
            answers = await parser.parse_answer_key(image_urls)
        """
        print(f"\n{'='*70}")
        print(f"🔑 Parsing Answer Key ({len(image_urls)} pages)")
        print(f"{'='*70}")
        
        all_answers = []
        
        # Process each page
        for page_num, image_url in enumerate(image_urls, 1):
            print(f"\n🔑 Processing page {page_num}/{len(image_urls)}")
            
            try:
                # Analyze page with GPT-4 Vision
                result = await self.gpt_service.analyze_image(
                    image_url=image_url,
                    prompt=ANSWER_KEY_PROMPT,
                    response_format="json"
                )
                
                if not result.get("success"):
                    print(f"⚠️  Failed to parse page {page_num}: {result.get('error')}")
                    continue
                
                # Extract answers from response
                page_answers = result.get("data", [])
                
                if not isinstance(page_answers, list):
                    print(f"⚠️  Invalid response format for page {page_num}")
                    continue
                
                print(f"✓ Found {len(page_answers)} answers on page {page_num}")
                
                # Add to all answers
                all_answers.extend(page_answers)
                
                # Log extracted answers
                for ans in page_answers:
                    answer_preview = ans.get('model_answer', '')[:80].replace('\n', ' ')
                    print(f"  Ans {ans.get('q_num')}: {answer_preview}...")
                
            except Exception as e:
                print(f"✗ Error processing page {page_num}: {e}")
                continue
        
        # Remove duplicates and sort by question number
        unique_answers = self._deduplicate_answers(all_answers)
        unique_answers.sort(key=lambda x: x.get('q_num', 0))
        
        print(f"\n{'='*70}")
        print(f"✓ Total Answers Extracted: {len(unique_answers)}")
        print(f"{'='*70}")
        
        # Convert to Pydantic models
        answer_key_data = []
        for ans_data in unique_answers:
            try:
                answer = AnswerKeyData(
                    q_num=ans_data.get('q_num', 0),
                    model_answer=ans_data.get('model_answer', '')
                )
                answer_key_data.append(answer)
            except Exception as e:
                print(f"⚠️  Failed to create AnswerKeyData for Ans{ans_data.get('q_num')}: {e}")
        
        return answer_key_data
    
    # ========================================================================
    # Deduplication
    # ========================================================================
    
    def _deduplicate_answers(
        self,
        answers: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        Remove duplicate answers
        
        Sometimes GPT-4 Vision may extract the same answer from
        overlapping pages or repeated information.
        
        Args:
            answers: List of answer dictionaries
            
        Returns:
            List[Dict[str, Any]]: Unique answers
        """
        # Use question number as key for deduplication
        unique_ans = {}
        
        for ans in answers:
            q_num = ans.get('q_num')
            
            # Skip if invalid
            if not q_num or not ans.get('model_answer'):
                continue
            
            # If question number exists, keep the one with more text
            if q_num in unique_ans:
                existing = unique_ans[q_num]
                if len(ans.get('model_answer', '')) > len(existing.get('model_answer', '')):
                    unique_ans[q_num] = ans
            else:
                unique_ans[q_num] = ans
        
        return list(unique_ans.values())
    
    # ========================================================================
    # Validation
    # ========================================================================
    
    def validate_answer_key(
        self,
        answers: List[AnswerKeyData],
        expected_question_count: int
    ) -> tuple[bool, List[str]]:
        """
        Validate parsed answer key
        
        Checks for:
        - Matching question count
        - Non-empty answers
        - Sequential question numbers
        
        Args:
            answers: List of parsed answers
            expected_question_count: Expected number of questions
            
        Returns:
            tuple[bool, List[str]]: (is_valid, list of warnings)
        """
        warnings = []
        
        if not answers:
            warnings.append("No answers found in answer key")
            return False, warnings
        
        # Check if count matches expected
        if len(answers) != expected_question_count:
            warnings.append(
                f"Answer count mismatch. "
                f"Found: {len(answers)}, Expected: {expected_question_count}"
            )
        
        # Check for sequential numbering
        answer_nums = [ans.q_num for ans in answers]
        expected_nums = list(range(1, len(answers) + 1))
        
        if answer_nums != expected_nums:
            warnings.append(
                f"Answer numbering may be non-sequential. "
                f"Found: {answer_nums}, Expected: {expected_nums}"
            )
        
        # Check each answer
        for ans in answers:
            # Check if answer is too short
            if not ans.model_answer or len(ans.model_answer) < 10:
                warnings.append(f"Ans {ans.q_num}: Answer text is too short or empty")
        
        # Consider valid if we have answers even with warnings
        is_valid = len(answers) > 0
        
        return is_valid, warnings
    
    # ========================================================================
    # Answer Analysis
    # ========================================================================
    
    async def extract_keywords(
        self,
        answer: AnswerKeyData
    ) -> List[str]:
        """
        Extract important keywords from model answer
        
        Uses GPT-4 to identify key concepts and terms.
        Useful for evaluation and feedback generation.
        
        Args:
            answer: Model answer to analyze
            
        Returns:
            List[str]: List of important keywords/concepts
        """
        prompt = f"""
        Analyze this model answer and extract the most important keywords and concepts.
        
        Model Answer:
        {answer.model_answer}
        
        Return ONLY a JSON array of keywords:
        ["keyword1", "keyword2", "keyword3", ...]
        
        Focus on:
        - Key technical terms
        - Important concepts
        - Main points
        
        Limit to 5-10 most important keywords.
        """
        
        try:
            result = await self.gpt_service.analyze_image(
                image_url="",  # No image needed for text analysis
                prompt=prompt,
                response_format="json"
            )
            
            if result.get("success"):
                keywords = result.get("data", [])
                if isinstance(keywords, list):
                    return keywords
        except:
            pass
        
        # Fallback: simple keyword extraction
        # Extract words that appear to be important (capitalized, technical terms)
        words = answer.model_answer.split()
        keywords = [w.strip('.,;:') for w in words if len(w) > 5][:10]
        return keywords
    
    # ========================================================================
    # Summary Generation
    # ========================================================================
    
    def generate_summary(
        self,
        answers: List[AnswerKeyData]
    ) -> Dict[str, Any]:
        """
        Generate summary of parsed answer key
        
        Useful for displaying to teacher for verification.
        
        Args:
            answers: List of parsed answers
            
        Returns:
            Dict[str, Any]: Summary information
        """
        if not answers:
            return {
                "total_answers": 0,
                "answers": []
            }
        
        answer_summaries = [
            {
                "q_num": ans.q_num,
                "answer_preview": ans.model_answer[:150] + "..." if len(ans.model_answer) > 150 else ans.model_answer,
                "answer_length": len(ans.model_answer)
            }
            for ans in answers
        ]
        
        return {
            "total_answers": len(answers),
            "answers": answer_summaries,
            "avg_answer_length": sum(len(ans.model_answer) for ans in answers) // len(answers)
        }


# ============================================================================
# Convenience Functions
# ============================================================================

async def parse_answer_key(image_urls: List[str]) -> List[AnswerKeyData]:
    """
    Quick helper to parse answer key
    
    Args:
        image_urls: List of image URLs
        
    Returns:
        List[AnswerKeyData]: Parsed answers
    """
    parser = AnswerKeyParser()
    return await parser.parse_answer_key(image_urls)


# ============================================================================
# Notes on Answer Key Parsing
# ============================================================================

"""
Answer Key Parsing Strategy:

1. Page-by-Page Processing:
   - Process each page independently
   - Combine results at the end
   - Handle multi-page answer keys

2. Prompt Design:
   - Clear focus on answers only (not questions)
   - Preserve complete answer text
   - Handle different formats
   - Maintain structure (bullet points, etc.)

3. Deduplication:
   - Remove duplicate answers
   - Use question number as key
   - Keep version with more text

4. Validation:
   - Compare count with expected
   - Check sequential numbering
   - Validate non-empty answers
   - Generate warnings

5. Keyword Extraction:
   - Identify important concepts
   - Used for evaluation
   - Helps generate feedback
   - Useful for comparison

Common Answer Key Formats:

1. Simple numbered:
   "1. The water cycle consists of evaporation, condensation, precipitation, and collection."
   
2. With "Ans" prefix:
   "Ans 1) Water changes from liquid to gas through evaporation..."
   
3. With "Answer to Q" format:
   "Answer to Q1: Photosynthesis is the process by which plants..."
   
4. With bullet points:
   "2. Main stages:
   - Evaporation: water turns to vapor
   - Condensation: vapor forms clouds
   - Precipitation: water falls as rain"

Challenges:

1. Variable Length:
   - Some answers are brief
   - Others are detailed
   - GPT extracts complete text
   
2. Formatting:
   - Bullet points
   - Numbered lists
   - Paragraphs
   - Diagrams (described in text)

3. Mixed Content:
   - Sometimes includes question text
   - GPT instructed to extract answer only
   - May need post-processing

4. Handwritten vs Typed:
   - Answer keys may be typed or handwritten
   - GPT handles both
   - Typed generally more accurate

Best Practices:

1. Always verify extracted answers
2. Check count matches question paper
3. Review for completeness
4. Ensure key concepts present
5. Use teacher review interface

Evaluation Use:

The extracted model answers are used to:
1. Compare with student answers
2. Identify missing concepts
3. Calculate similarity scores
4. Generate feedback
5. Award partial marks

Keyword Extraction Benefits:
- Quick concept checking
- Partial mark calculation
- Feedback generation
- Student performance analysis
"""

