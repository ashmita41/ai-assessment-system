import asyncio
from app.services.pdf_processor import get_pdf_processor
from app.utils.s3_handler import download_file_from_s3
import os
from dotenv import load_dotenv

# Add Poppler to PATH (Windows)
# Replace this path with your actual Poppler bin directory
poppler_path = r"C:\Users\HP\Downloads\Release-25.12.0-0\poppler-25.12.0\Library\bin"
if os.path.exists(poppler_path):
    os.environ['PATH'] = poppler_path + ';' + os.environ.get('PATH', '')
    print(f"✓ Poppler path added: {poppler_path}")
else:
    print(f"⚠ Poppler not found at: {poppler_path}")
    print("Please install Poppler or update the path above")

load_dotenv()

async def test_pdf_conversion():
    # Get S3 URLs from previous uploads
    # Replace with actual URLs from Test 3.3, 3.4, 3.5
    
    question_paper_url = "https://ai-assessment-bucket.s3.eu-north-1.amazonaws.com/question-papers/question-papers_a330e2ae_class5_science_question_paper.pdf"  # From Test 3.3
    answer_key_url = "https://ai-assessment-bucket.s3.eu-north-1.amazonaws.com/answer-keys/answer-keys_2613fd08_class5_science_answer_sheet.pdf"      # From Test 3.4
    submission_url = "https://ai-assessment-bucket.s3.eu-north-1.amazonaws.com/student-submissions/student-submissions_319fd3e6_Image+to+PDF+20251221+18.33.28.pdf"       # From Test 3.5
    
    processor = get_pdf_processor()
    
    # Test question paper
    print("Converting question paper...")
    pdf_bytes = await download_file_from_s3(question_paper_url)
    images = await processor.pdf_to_images(pdf_bytes)
    print(f"✓ Converted {len(images)} pages")
    
    return images  # Returns list of image bytes

# Run test
asyncio.run(test_pdf_conversion())