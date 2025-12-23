import asyncio
import os
from dotenv import load_dotenv
from app.services.pdf_processor import get_pdf_processor
from app.services.metadata_extractor import MetadataExtractor
from app.utils.s3_handler import download_file_from_s3, upload_file_to_s3, generate_presigned_url

# Add Poppler to PATH (Windows)
poppler_path = r"C:\Users\HP\Downloads\Release-25.12.0-0\poppler-25.12.0\Library\bin"
if os.path.exists(poppler_path):
    os.environ['PATH'] = poppler_path + ';' + os.environ.get('PATH', '')
    print(f"✓ Poppler path added: {poppler_path}")
else:
    print(f"⚠ Poppler not found at: {poppler_path}")

load_dotenv()

async def test_metadata_extraction():
    # Get student submission from S3
    submission_url = "https://ai-assessment-bucket.s3.eu-north-1.amazonaws.com/student-submissions/student-submissions_319fd3e6_Image to PDF 20251221 18.33.28.pdf"       # From Test 3.5
    
    # Convert to images
    processor = get_pdf_processor()
    pdf_bytes = await download_file_from_s3(submission_url)
    image_bytes_list = await processor.pdf_to_images(pdf_bytes)
    
    # Get first page (where metadata usually is)
    first_page_bytes = image_bytes_list[0]
    
    # Upload to S3
    first_page_url = await upload_file_to_s3(
        first_page_bytes,
        "student_page_1.png",
        "extracted-pages",
        "image/png"
    )
    
    # Extract metadata with GPT-4 Vision
    # The service will automatically convert S3 URL to base64!
    print("✓ Testing automatic S3 to base64 conversion...")
    extractor = MetadataExtractor()
    metadata = await extractor.extract_metadata(first_page_url)
    
    # Display results
    print(f"\n{'='*70}")
    print(f"STUDENT METADATA EXTRACTION RESULTS")
    print(f"{'='*70}")
    print(f"Name: {metadata.name or 'Not found'}")
    print(f"Roll Number: {metadata.roll_number or 'Not found'}")
    print(f"Class: {metadata.class_section or 'Not found'}")
    print(f"Date: {metadata.date or 'Not found'}")
    print(f"Confidence: {metadata.confidence}")
    print(f"Complete: {metadata.is_complete()}")
    
    return metadata

metadata = asyncio.run(test_metadata_extraction())