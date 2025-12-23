import asyncio
import os
from dotenv import load_dotenv
from app.utils.s3_handler import list_files_in_folder

load_dotenv()

async def list_all_files():
    """List all files in S3 bucket by folder"""
    
    folders = [
        "question-papers",
        "answer-keys",
        "student-submissions",
        "extracted-pages"
    ]
    
    print("\n" + "="*70)
    print("S3 BUCKET CONTENTS")
    print("="*70)
    
    for folder in folders:
        print(f"\n📁 {folder}/")
        print("-" * 70)
        files = await list_files_in_folder(folder)
        
        if files:
            for i, file_url in enumerate(files, 1):
                # Extract filename from URL
                filename = file_url.split('/')[-1]
                print(f"  {i}. {filename}")
                print(f"     URL: {file_url}")
        else:
            print("  (empty)")
    
    print("\n" + "="*70)

# Run
asyncio.run(list_all_files())

