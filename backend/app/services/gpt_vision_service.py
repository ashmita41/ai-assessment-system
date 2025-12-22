"""
GPT-4 Vision API Service

This module provides the core integration with OpenAI's GPT-4 Vision API:
1. Image analysis and text extraction
2. Structured data extraction from images
3. Retry logic for reliability
4. Error handling and rate limiting
5. Response parsing and validation

Why GPT-4 Vision?
- Superior handwriting recognition compared to traditional OCR
- Understands context and layout
- Can extract structured data (JSON)
- Single API for both extraction and evaluation
- Handles various handwriting styles

Usage:
    from app.services.gpt_vision_service import GPTVisionService
    
    service = GPTVisionService()
    result = await service.analyze_image(image_url, prompt)
"""

import asyncio
import json
from typing import Optional, Any, Dict
from openai import OpenAI, AsyncOpenAI
from openai.types.chat import ChatCompletion
import base64

from app.config import get_settings


# ============================================================================
# GPT Vision Service Class
# ============================================================================

class GPTVisionService:
    """
    GPT-4 Vision API integration service
    
    Handles all interactions with OpenAI's GPT-4 Vision API including:
    - Image analysis
    - Text extraction
    - Structured data extraction
    - Retry logic
    - Error handling
    
    Why a class?
    - Encapsulates API configuration
    - Maintains client instance
    - Reusable across different use cases
    - Easy to mock for testing
    """
    
    def __init__(self):
        """
        Initialize GPT Vision service
        
        Sets up OpenAI client and configuration.
        """
        self.settings = get_settings()
        
        # Initialize OpenAI client
        # Using async client for better performance
        self.client = AsyncOpenAI(
            api_key=self.settings.OPENAI_API_KEY
        )
        
        # Model configuration
        self.model = self.settings.GPT_MODEL
        self.max_tokens = self.settings.GPT_MAX_TOKENS
        self.temperature = self.settings.GPT_TEMPERATURE
        
        # Retry configuration
        self.max_retries = self.settings.MAX_RETRIES
        self.retry_delay = self.settings.RETRY_DELAY_SECONDS
        
        print(f"✓ GPT Vision Service initialized")
        print(f"  Model: {self.model}")
        print(f"  Max Tokens: {self.max_tokens}")
        print(f"  Temperature: {self.temperature}")
    
    # ========================================================================
    # Core API Methods
    # ========================================================================
    
    async def analyze_image(
        self,
        image_url: str,
        prompt: str,
        response_format: str = "json",
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None
    ) -> Dict[str, Any]:
        """
        Analyze image with GPT-4 Vision
        
        Sends image and prompt to GPT-4 Vision API.
        Automatically retries on failure.
        
        Args:
            image_url: URL of image to analyze (can be S3 URL or data URL)
            prompt: Text prompt describing what to extract
            response_format: Expected response format ("json" or "text")
            max_tokens: Optional max tokens override
            temperature: Optional temperature override
            
        Returns:
            Dict[str, Any]: API response with extracted data
            
        Raises:
            Exception: If API call fails after retries
            
        Example:
            result = await service.analyze_image(
                image_url="https://bucket.s3.amazonaws.com/image.png",
                prompt="Extract student name and roll number from this page",
                response_format="json"
            )
        """
        max_tokens = max_tokens or self.max_tokens
        temperature = temperature or self.temperature
        
        # Convert S3 URLs to base64 for better reliability
        # OpenAI has issues downloading from private S3 buckets
        if image_url.startswith("https://") and (".s3." in image_url or "s3.amazonaws.com" in image_url):
            print(f"🔄 Detected S3 URL - converting to base64 for better reliability...")
            try:
                # Import here to avoid circular dependency
                from app.utils.s3_handler import download_file_from_s3
                
                # Download image from S3
                image_bytes = await download_file_from_s3(image_url)
                
                # Determine MIME type from URL
                if image_url.lower().endswith('.png'):
                    mime_type = "image/png"
                elif image_url.lower().endswith(('.jpg', '.jpeg')):
                    mime_type = "image/jpeg"
                else:
                    mime_type = "image/png"  # Default to PNG
                
                # Encode to base64 data URL
                image_url = self.encode_image_to_data_url(image_bytes, mime_type)
                print(f"✓ Converted to base64 data URL ({len(image_url)} chars)")
                
            except Exception as e:
                print(f"⚠️  Failed to convert S3 URL to base64: {e}")
                print(f"  Will attempt to use original URL...")
        
        # Build messages for API
        messages = [
            {
                "role": "system",
                "content": (
                    "You are an expert at analyzing handwritten documents. "
                    "Extract information accurately and return it in the requested format. "
                    "If information is unclear or missing, indicate this clearly."
                )
            },
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": prompt
                    },
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": image_url,
                            "detail": "high"  # High detail for better quality
                        }
                    }
                ]
            }
        ]
        
        # Retry logic
        for attempt in range(self.max_retries):
            try:
                print(f"📤 Sending request to GPT-4 Vision (attempt {attempt + 1}/{self.max_retries})")
                
                # Call API
                response = await self.client.chat.completions.create(
                    model=self.model,
                    messages=messages,
                    max_tokens=max_tokens,
                    temperature=temperature
                )
                
                # Extract response content
                content = response.choices[0].message.content
                
                print(f"✓ Received response from GPT-4 Vision")
                print(f"  Tokens used: {response.usage.total_tokens}")
                
                # Parse response based on format
                if response_format == "json":
                    # Try to parse as JSON
                    try:
                        parsed_content = json.loads(content)
                        return {
                            "success": True,
                            "data": parsed_content,
                            "raw_content": content,
                            "tokens_used": response.usage.total_tokens,
                            "model": response.model
                        }
                    except json.JSONDecodeError as e:
                        print(f"⚠️  Failed to parse JSON response: {e}")
                        print(f"  Raw content: {content}")
                        
                        # Try to extract JSON from markdown code blocks
                        if "```json" in content:
                            json_str = content.split("```json")[1].split("```")[0].strip()
                            parsed_content = json.loads(json_str)
                            return {
                                "success": True,
                                "data": parsed_content,
                                "raw_content": content,
                                "tokens_used": response.usage.total_tokens,
                                "model": response.model
                            }
                        
                        # Return as text if JSON parsing fails
                        return {
                            "success": False,
                            "error": "Failed to parse JSON response",
                            "raw_content": content,
                            "tokens_used": response.usage.total_tokens,
                            "model": response.model
                        }
                else:
                    # Return as text
                    return {
                        "success": True,
                        "data": content,
                        "raw_content": content,
                        "tokens_used": response.usage.total_tokens,
                        "model": response.model
                    }
                
            except Exception as e:
                print(f"✗ API call failed (attempt {attempt + 1}/{self.max_retries}): {e}")
                
                # If last attempt, raise error
                if attempt == self.max_retries - 1:
                    raise Exception(f"GPT-4 Vision API failed after {self.max_retries} attempts: {str(e)}")
                
                # Wait before retry
                await asyncio.sleep(self.retry_delay * (attempt + 1))  # Exponential backoff
    
    # ========================================================================
    # Image Encoding (for local images)
    # ========================================================================
    
    def encode_image_to_data_url(
        self,
        image_bytes: bytes,
        mime_type: str = "image/png"
    ) -> str:
        """
        Encode image bytes to data URL
        
        Converts image bytes to base64 data URL for direct API use.
        Useful when image is not yet uploaded to S3.
        
        Args:
            image_bytes: Image file bytes
            mime_type: Image MIME type (image/png or image/jpeg)
            
        Returns:
            str: Data URL (data:image/png;base64,...)
            
        Example:
            data_url = service.encode_image_to_data_url(image_bytes)
            result = await service.analyze_image(data_url, prompt)
        """
        # Encode to base64
        base64_image = base64.b64encode(image_bytes).decode('utf-8')
        
        # Create data URL
        data_url = f"data:{mime_type};base64,{base64_image}"
        
        return data_url
    
    # ========================================================================
    # Batch Processing
    # ========================================================================
    
    async def analyze_multiple_images(
        self,
        image_prompts: list[tuple[str, str]],
        response_format: str = "json"
    ) -> list[Dict[str, Any]]:
        """
        Analyze multiple images in parallel
        
        Processes multiple images concurrently for better performance.
        
        Args:
            image_prompts: List of (image_url, prompt) tuples
            response_format: Expected response format
            
        Returns:
            list[Dict[str, Any]]: List of responses (one per image)
            
        Example:
            image_prompts = [
                ("https://...page1.png", "Extract questions from page 1"),
                ("https://...page2.png", "Extract questions from page 2"),
            ]
            results = await service.analyze_multiple_images(image_prompts)
        """
        # Create tasks for all images
        tasks = [
            self.analyze_image(image_url, prompt, response_format)
            for image_url, prompt in image_prompts
        ]
        
        # Execute all tasks concurrently
        print(f"📤 Processing {len(tasks)} images in parallel")
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Handle exceptions in results
        processed_results = []
        for idx, result in enumerate(results):
            if isinstance(result, Exception):
                print(f"✗ Image {idx + 1} failed: {result}")
                processed_results.append({
                    "success": False,
                    "error": str(result)
                })
            else:
                processed_results.append(result)
        
        print(f"✓ Completed processing {len(processed_results)} images")
        return processed_results
    
    # ========================================================================
    # Response Validation
    # ========================================================================
    
    def validate_json_response(
        self,
        response: Dict[str, Any],
        required_fields: list[str]
    ) -> tuple[bool, Optional[str]]:
        """
        Validate JSON response has required fields
        
        Args:
            response: API response
            required_fields: List of required field names
            
        Returns:
            tuple[bool, Optional[str]]: (is_valid, error_message)
            
        Example:
            is_valid, error = service.validate_json_response(
                response,
                required_fields=["name", "roll_number"]
            )
        """
        if not response.get("success"):
            return False, "API call failed"
        
        data = response.get("data", {})
        
        # Check required fields
        missing_fields = [
            field for field in required_fields
            if field not in data
        ]
        
        if missing_fields:
            return False, f"Missing required fields: {', '.join(missing_fields)}"
        
        return True, None
    
    # ========================================================================
    # Token Usage Tracking
    # ========================================================================
    
    def estimate_cost(self, tokens_used: int) -> float:
        """
        Estimate API call cost
        
        Based on GPT-4 Vision pricing (as of Dec 2024):
        - $0.01 per 1K tokens (input)
        - $0.03 per 1K tokens (output)
        - Images: $0.00765 per image (high detail)
        
        This is a rough estimate for tracking purposes.
        
        Args:
            tokens_used: Total tokens used
            
        Returns:
            float: Estimated cost in USD
        """
        # Simplified calculation
        # Assumes 50/50 input/output split
        cost_per_1k = 0.02  # Average of input and output
        cost = (tokens_used / 1000) * cost_per_1k
        
        # Add image cost
        image_cost = 0.00765
        
        total_cost = cost + image_cost
        
        return round(total_cost, 4)


# ============================================================================
# Singleton Instance
# ============================================================================

_service: Optional[GPTVisionService] = None

def get_gpt_vision_service() -> GPTVisionService:
    """
    Get GPT Vision service singleton instance
    
    Returns:
        GPTVisionService: Shared service instance
        
    Why singleton?
    - Reuse OpenAI client across requests
    - Avoid reinitializing configuration
    - Consistent behavior
    """
    global _service
    if _service is None:
        _service = GPTVisionService()
    return _service


# ============================================================================
# Convenience Functions
# ============================================================================

async def analyze_image(
    image_url: str,
    prompt: str,
    response_format: str = "json"
) -> Dict[str, Any]:
    """
    Quick helper to analyze image
    
    Args:
        image_url: Image URL
        prompt: Analysis prompt
        response_format: Response format
        
    Returns:
        Dict[str, Any]: Analysis result
    """
    service = get_gpt_vision_service()
    return await service.analyze_image(image_url, prompt, response_format)


# ============================================================================
# Notes on GPT-4 Vision Integration
# ============================================================================

"""
GPT-4 Vision Best Practices:

1. Image Quality:
   - Use high resolution (200+ DPI)
   - PNG format for text/handwriting
   - Good lighting and contrast
   - Clear, focused images

2. Prompt Engineering:
   - Be specific about what to extract
   - Request JSON format explicitly
   - Provide examples in prompt
   - Specify handling of unclear/missing data

3. Response Handling:
   - Always validate JSON parsing
   - Handle markdown code blocks (```json)
   - Check for required fields
   - Graceful degradation on errors

4. Performance:
   - Use parallel processing for multiple images
   - Implement retry logic
   - Exponential backoff on failures
   - Monitor token usage

5. Cost Management:
   - Track tokens used
   - Estimate costs
   - Use appropriate detail level
   - Batch process when possible

6. Error Handling:
   - Retry on transient failures
   - Clear error messages
   - Log failures for debugging
   - Fallback strategies

Common Issues:

1. Rate Limits:
   - OpenAI has rate limits (RPM, TPM)
   - Implement exponential backoff
   - Consider queuing for large batches
   - Monitor usage

2. JSON Parsing Failures:
   - GPT sometimes adds markdown formatting
   - Extract JSON from code blocks
   - Validate structure
   - Have fallback parsing

3. Unclear Handwriting:
   - GPT may return partial data
   - Check confidence indicators
   - Flag for manual review
   - Request human verification

4. Token Limits:
   - Images consume many tokens
   - Large images = more tokens
   - Optimize image size
   - Split very large documents

Prompt Design Patterns:

1. Extraction Prompt:
```
Analyze this [document type] and extract:
1. [Field 1]
2. [Field 2]

Return ONLY a JSON object:
{
  "field1": "value or null",
  "field2": "value or null"
}
```

2. Evaluation Prompt:
```
You are a teacher evaluating a student answer.

Question: [question text]
Model Answer: [correct answer]
Student Answer: [student's answer]

Evaluate and return JSON:
{
  "score": <number>,
  "confidence": "high|medium|low",
  "feedback": "brief feedback"
}
```

3. Analysis Prompt:
```
Analyze this student's answer for:
1. Key concepts mentioned
2. Missing concepts
3. Errors or misconceptions

Return JSON with arrays for each category.
```
"""

