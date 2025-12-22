"""
AWS S3 File Handler

This module provides utilities for interacting with AWS S3:
1. Upload files to S3
2. Download files from S3
3. Generate presigned URLs for secure temporary access
4. Delete files from S3
5. List files in S3 folders

Why S3?
- Scalable: No server disk space limitations
- Durable: 99.999999999% durability (11 nines)
- Available: 99.99% availability
- Cost-effective: Pay only for storage used
- Accessible: Files accessible from anywhere with proper credentials

S3 Concepts:
- Bucket: Container for objects (like a root folder)
- Object: Individual file stored in S3
- Key: Unique identifier for an object (like file path)
- Presigned URL: Temporary URL for secure access without credentials

Usage:
    from app.utils.s3_handler import upload_file_to_s3, download_file_from_s3
    
    # Upload
    s3_url = await upload_file_to_s3(file_bytes, "test.pdf", "question-papers")
    
    # Download
    file_bytes = await download_file_from_s3(s3_url)
"""

import boto3
from botocore.exceptions import ClientError, NoCredentialsError
from typing import Optional, BinaryIO
import io
from datetime import timedelta

from app.config import get_settings


# ============================================================================
# S3 Client Initialization
# ============================================================================

def get_s3_client():
    """
    Get AWS S3 client instance
    
    Creates a boto3 S3 client with credentials from configuration.
    Client is used for all S3 operations (upload, download, delete).
    
    Returns:
        boto3.client: S3 client instance
        
    Raises:
        NoCredentialsError: If AWS credentials are not configured
    """
    settings = get_settings()
    
    try:
        client = boto3.client(
            's3',
            aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
            aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
            region_name=settings.AWS_REGION
        )
        return client
    except NoCredentialsError:
        raise NoCredentialsError(
            "AWS credentials not found. Please check your .env file:\n"
            "1. AWS_ACCESS_KEY_ID is set\n"
            "2. AWS_SECRET_ACCESS_KEY is set\n"
            "3. Values are correct"
        )


# ============================================================================
# Upload Operations
# ============================================================================

async def upload_file_to_s3(
    file_content: bytes,
    filename: str,
    folder: str,
    content_type: Optional[str] = None
) -> str:
    """
    Upload a file to S3 and return its URL
    
    Args:
        file_content: File contents as bytes
        filename: Name of the file (e.g., "test.pdf")
        folder: S3 folder to upload to (e.g., "question-papers")
        content_type: MIME type (e.g., "application/pdf")
        
    Returns:
        str: S3 URL of the uploaded file
        
    Raises:
        ClientError: If upload fails
        
    Example:
        url = await upload_file_to_s3(
            file_bytes,
            "test_123.pdf",
            "question-papers",
            "application/pdf"
        )
        # Returns: "https://bucket.s3.region.amazonaws.com/question-papers/test_123.pdf"
    """
    settings = get_settings()
    s3_client = get_s3_client()
    
    # Construct S3 key (path in bucket)
    # Format: folder/filename
    s3_key = f"{folder}/{filename}"
    
    try:
        # Prepare upload parameters
        upload_params = {
            'Bucket': settings.S3_BUCKET_NAME,
            'Key': s3_key,
            'Body': file_content,
        }
        
        # Add content type if provided
        # This ensures browsers display files correctly
        if content_type:
            upload_params['ContentType'] = content_type
        
        # Perform upload
        # put_object is for uploading from memory
        # For large files (>5GB), use multipart upload
        s3_client.put_object(**upload_params)
        
        # Construct public URL
        s3_url = f"https://{settings.S3_BUCKET_NAME}.s3.{settings.AWS_REGION}.amazonaws.com/{s3_key}"
        
        print(f"✓ Uploaded to S3: {s3_key}")
        return s3_url
        
    except ClientError as e:
        error_code = e.response['Error']['Code']
        error_message = e.response['Error']['Message']
        print(f"✗ S3 upload failed: {error_code} - {error_message}")
        raise Exception(f"Failed to upload file to S3: {error_message}")


async def upload_multiple_files_to_s3(
    files: list[tuple[bytes, str]],
    folder: str,
    content_type: Optional[str] = None
) -> list[str]:
    """
    Upload multiple files to S3
    
    Useful for uploading extracted pages from a PDF.
    
    Args:
        files: List of tuples (file_content, filename)
        folder: S3 folder to upload to
        content_type: MIME type for all files
        
    Returns:
        list[str]: List of S3 URLs
        
    Example:
        files = [
            (page1_bytes, "submission_1_page_1.jpg"),
            (page2_bytes, "submission_1_page_2.jpg")
        ]
        urls = await upload_multiple_files_to_s3(files, "extracted-pages", "image/jpeg")
    """
    urls = []
    
    for file_content, filename in files:
        try:
            url = await upload_file_to_s3(file_content, filename, folder, content_type)
            urls.append(url)
        except Exception as e:
            print(f"✗ Failed to upload {filename}: {e}")
            # Continue with other files even if one fails
            urls.append(None)
    
    return urls


# ============================================================================
# Download Operations
# ============================================================================

async def download_file_from_s3(s3_url: str) -> bytes:
    """
    Download a file from S3 using its URL
    
    Args:
        s3_url: Full S3 URL (e.g., "https://bucket.s3.region.amazonaws.com/folder/file.pdf")
        
    Returns:
        bytes: File contents
        
    Raises:
        ClientError: If download fails
        ValueError: If URL format is invalid
        
    Example:
        file_bytes = await download_file_from_s3(
            "https://bucket.s3.us-east-1.amazonaws.com/question-papers/test.pdf"
        )
    """
    settings = get_settings()
    s3_client = get_s3_client()
    
    try:
        # Extract S3 key from URL
        # URL format: https://bucket.s3.region.amazonaws.com/folder/file.pdf
        # We need: folder/file.pdf
        parts = s3_url.split(f"{settings.S3_BUCKET_NAME}.s3.{settings.AWS_REGION}.amazonaws.com/")
        if len(parts) != 2:
            raise ValueError(f"Invalid S3 URL format: {s3_url}")
        
        s3_key = parts[1]
        
        # Download file
        # get_object returns a dictionary with file metadata and body
        response = s3_client.get_object(
            Bucket=settings.S3_BUCKET_NAME,
            Key=s3_key
        )
        
        # Read file contents from response body
        file_content = response['Body'].read()
        
        print(f"✓ Downloaded from S3: {s3_key} ({len(file_content)} bytes)")
        return file_content
        
    except ClientError as e:
        error_code = e.response['Error']['Code']
        
        if error_code == 'NoSuchKey':
            raise FileNotFoundError(f"File not found in S3: {s3_url}")
        else:
            error_message = e.response['Error']['Message']
            print(f"✗ S3 download failed: {error_code} - {error_message}")
            raise


# ============================================================================
# Presigned URL Generation
# ============================================================================

async def generate_presigned_url(
    s3_url: str,
    expiration: int = 3600
) -> str:
    """
    Generate a presigned URL for temporary secure access
    
    Presigned URLs allow temporary access to private S3 objects without
    exposing AWS credentials. Useful for:
    - Sharing files with students (time-limited access)
    - Frontend file downloads without backend proxy
    - Secure file sharing
    
    Args:
        s3_url: Full S3 URL
        expiration: URL validity in seconds (default: 1 hour)
        
    Returns:
        str: Presigned URL valid for specified duration
        
    Example:
        # Generate URL valid for 1 hour
        presigned_url = await generate_presigned_url(s3_url, expiration=3600)
        # Share this URL with student - expires after 1 hour
    """
    settings = get_settings()
    s3_client = get_s3_client()
    
    try:
        # Extract S3 key from URL
        parts = s3_url.split(f"{settings.S3_BUCKET_NAME}.s3.{settings.AWS_REGION}.amazonaws.com/")
        if len(parts) != 2:
            raise ValueError(f"Invalid S3 URL format: {s3_url}")
        
        s3_key = parts[1]
        
        # Generate presigned URL
        presigned_url = s3_client.generate_presigned_url(
            'get_object',
            Params={
                'Bucket': settings.S3_BUCKET_NAME,
                'Key': s3_key
            },
            ExpiresIn=expiration
        )
        
        print(f"✓ Generated presigned URL for: {s3_key} (expires in {expiration}s)")
        return presigned_url
        
    except ClientError as e:
        print(f"✗ Failed to generate presigned URL: {e}")
        raise


# ============================================================================
# Delete Operations
# ============================================================================

async def delete_file_from_s3(s3_url: str) -> bool:
    """
    Delete a file from S3
    
    Args:
        s3_url: Full S3 URL of file to delete
        
    Returns:
        bool: True if deleted successfully, False otherwise
        
    Example:
        success = await delete_file_from_s3(
            "https://bucket.s3.region.amazonaws.com/temp/test.pdf"
        )
    """
    settings = get_settings()
    s3_client = get_s3_client()
    
    try:
        # Extract S3 key from URL
        parts = s3_url.split(f"{settings.S3_BUCKET_NAME}.s3.{settings.AWS_REGION}.amazonaws.com/")
        if len(parts) != 2:
            raise ValueError(f"Invalid S3 URL format: {s3_url}")
        
        s3_key = parts[1]
        
        # Delete object
        s3_client.delete_object(
            Bucket=settings.S3_BUCKET_NAME,
            Key=s3_key
        )
        
        print(f"✓ Deleted from S3: {s3_key}")
        return True
        
    except ClientError as e:
        print(f"✗ Failed to delete from S3: {e}")
        return False


# ============================================================================
# List Operations
# ============================================================================

async def list_files_in_folder(folder: str) -> list[str]:
    """
    List all files in an S3 folder
    
    Args:
        folder: Folder name (e.g., "question-papers")
        
    Returns:
        list[str]: List of S3 URLs in the folder
        
    Example:
        files = await list_files_in_folder("question-papers")
        # Returns: ["https://bucket.../question-papers/test1.pdf", ...]
    """
    settings = get_settings()
    s3_client = get_s3_client()
    
    try:
        # List objects with specified prefix
        response = s3_client.list_objects_v2(
            Bucket=settings.S3_BUCKET_NAME,
            Prefix=f"{folder}/"
        )
        
        # Extract keys and construct URLs
        files = []
        if 'Contents' in response:
            for obj in response['Contents']:
                s3_key = obj['Key']
                s3_url = f"https://{settings.S3_BUCKET_NAME}.s3.{settings.AWS_REGION}.amazonaws.com/{s3_key}"
                files.append(s3_url)
        
        print(f"✓ Listed {len(files)} files in {folder}/")
        return files
        
    except ClientError as e:
        print(f"✗ Failed to list files: {e}")
        return []


# ============================================================================
# Utility Functions
# ============================================================================

def get_file_extension(filename: str) -> str:
    """
    Extract file extension from filename
    
    Args:
        filename: File name (e.g., "test.pdf")
        
    Returns:
        str: File extension (e.g., "pdf")
    """
    return filename.split('.')[-1].lower() if '.' in filename else ''


def get_content_type(filename: str) -> str:
    """
    Determine content type from filename
    
    Args:
        filename: File name
        
    Returns:
        str: MIME type
    """
    extension = get_file_extension(filename)
    
    content_types = {
        'pdf': 'application/pdf',
        'png': 'image/png',
        'jpg': 'image/jpeg',
        'jpeg': 'image/jpeg',
        'gif': 'image/gif',
        'json': 'application/json',
        'txt': 'text/plain',
    }
    
    return content_types.get(extension, 'application/octet-stream')


# ============================================================================
# Module Test (for development)
# ============================================================================

if __name__ == "__main__":
    """
    Test S3 operations
    
    Run: python -m app.utils.s3_handler
    """
    import asyncio
    
    async def test_s3():
        """Test S3 upload and download"""
        print("Testing S3 operations...")
        
        # Test upload
        test_content = b"Hello, S3!"
        test_filename = "test.txt"
        
        try:
            url = await upload_file_to_s3(
                test_content,
                test_filename,
                "test-folder",
                "text/plain"
            )
            print(f"✓ Upload successful: {url}")
            
            # Test download
            downloaded = await download_file_from_s3(url)
            print(f"✓ Download successful: {downloaded.decode()}")
            
            # Test delete
            deleted = await delete_file_from_s3(url)
            print(f"✓ Delete successful: {deleted}")
            
        except Exception as e:
            print(f"✗ Test failed: {e}")
    
    asyncio.run(test_s3())

