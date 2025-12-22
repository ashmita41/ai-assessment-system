"""
Services Package - Business Logic Layer

This package contains all business logic separated from API routing:
- pdf_processor.py: PDF to image conversion
- gpt_vision_service.py: GPT-4 Vision API integration
- metadata_extractor.py: Student information extraction
- question_parser.py: Question paper parsing
- answer_key_parser.py: Answer key parsing
- handwriting_extractor.py: Student answer extraction
- answer_aligner.py: Answer alignment logic
- evaluator.py: AI evaluation engine
- cheating_detector.py: Suspicious content detection
- evaluation_pipeline.py: Complete evaluation orchestration
- student_analytics.py: Performance analytics generation

Why separate services from routes?
- Better code organization
- Easier to test (can test logic without HTTP)
- Reusable across different endpoints
- Follows Single Responsibility Principle
"""

