"""
PDF Processing Service

This module handles PDF file operations:
1. Converting PDF pages to images (for GPT-4 Vision)
2. Splitting multi-page PDFs
3. Extracting metadata from PDFs
4. Image optimization for AI processing

Why convert PDF to images?
- GPT-4 Vision API requires images (PNG, JPG)
- Images allow handwriting analysis
- Each page becomes a separate image for processing
- Better quality control over image resolution

Dependencies:
- PyPDF2: PDF manipulation
- pdf2image: PDF to image conversion
- Pillow (PIL): Image processing
- poppler-utils: Required system dependency for pdf2image

Usage:
    from app.services.pdf_processor import PDFProcessor
    
    processor = PDFProcessor()
    images = await processor.pdf_to_images(pdf_bytes)
    metadata = processor.get_pdf_metadata(pdf_bytes)
"""

import io
from typing import List, Tuple, Optional
from PIL import Image
import PyPDF2
from pdf2image import convert_from_bytes
from pdf2image.exceptions import PDFPageCountError, PDFInfoNotInstalledError

from app.config import get_settings
import os


# ============================================================================
# PDF Processor Class
# ============================================================================

class PDFProcessor:
    """
    PDF processing service
    
    Handles all PDF-related operations including:
    - Converting PDFs to images
    - Extracting PDF metadata
    - Splitting PDFs by page
    - Image optimization
    
    Why a class?
    - Encapsulates PDF operations
    - Can maintain configuration
    - Reusable across the application
    - Easy to test and mock
    """
    
    def __init__(self):
        """
        Initialize PDF processor
        
        Loads configuration and sets up processing parameters.
        """
        self.settings = get_settings()
        
        # Image conversion settings
        # DPI (dots per inch) affects image quality
        # Higher DPI = better quality but larger file size
        # 200 DPI is good balance for handwriting recognition
        self.dpi = 200
        
        # Image format for output
        # JPEG: Smaller files, slight quality loss
        # PNG: Larger files, no quality loss
        # For handwriting, PNG is better
        self.image_format = "PNG"
        
        # JPEG quality (if using JPEG)
        # Range: 1-100, higher = better quality
        self.jpeg_quality = 95
    
    # ========================================================================
    # PDF to Image Conversion
    # ========================================================================
    
    async def pdf_to_images(
        self,
        pdf_bytes: bytes,
        dpi: Optional[int] = None,
        fmt: Optional[str] = None
    ) -> List[bytes]:
        """
        Convert PDF to list of image bytes
        
        Converts each page of PDF to a separate image.
        Images are returned as bytes (ready for S3 upload).
        
        Args:
            pdf_bytes: PDF file contents as bytes
            dpi: Optional DPI override (default: 200)
            fmt: Optional format override (default: PNG)
            
        Returns:
            List[bytes]: List of image bytes (one per page)
            
        Raises:
            PDFPageCountError: If PDF has no pages
            PDFInfoNotInstalledError: If poppler not installed
            ValueError: If PDF is invalid or corrupted
            
        Example:
            pdf_bytes = open("test.pdf", "rb").read()
            images = await processor.pdf_to_images(pdf_bytes)
            # images[0] = first page as PNG bytes
            # images[1] = second page as PNG bytes
        """
        try:
            # Use provided values or defaults
            dpi = dpi or self.dpi
            fmt = fmt or self.image_format
            
            # Convert PDF to PIL Image objects
            # pdf2image uses poppler library under the hood
            # Returns list of PIL Image objects (one per page)
            
            # Get Poppler path from config (Windows only)
            settings = get_settings()
            poppler_path = settings.POPPLER_PATH if settings.POPPLER_PATH else None
            
            pil_images = convert_from_bytes(
                pdf_bytes,
                dpi=dpi,
                fmt=fmt.lower(),
                thread_count=2,  # Use 2 threads for faster processing
                poppler_path=poppler_path  # Poppler binary path (Windows)
            )
            
            # Convert PIL Images to bytes
            image_bytes_list = []
            
            for idx, pil_image in enumerate(pil_images):
                # Create in-memory buffer
                buffer = io.BytesIO()
                
                # Save image to buffer
                if fmt.upper() == "JPEG":
                    # JPEG format with quality setting
                    pil_image.save(
                        buffer,
                        format="JPEG",
                        quality=self.jpeg_quality,
                        optimize=True  # Optimize file size
                    )
                else:
                    # PNG format (lossless)
                    pil_image.save(
                        buffer,
                        format="PNG",
                        optimize=True
                    )
                
                # Get bytes from buffer
                image_bytes = buffer.getvalue()
                image_bytes_list.append(image_bytes)
                
                # Close buffer to free memory
                buffer.close()
                
                print(f"✓ Converted page {idx + 1} to {fmt} ({len(image_bytes)} bytes)")
            
            print(f"✓ Successfully converted {len(pil_images)} pages to images")
            return image_bytes_list
            
        except PDFInfoNotInstalledError:
            # Poppler not installed
            raise PDFInfoNotInstalledError(
                "Poppler is not installed. Please install:\n"
                "Ubuntu/Debian: sudo apt-get install poppler-utils\n"
                "macOS: brew install poppler\n"
                "Windows: Download from https://github.com/oschwartz10612/poppler-windows"
            )
        
        except PDFPageCountError:
            raise ValueError("PDF file has no pages or is corrupted")
        
        except Exception as e:
            print(f"✗ Failed to convert PDF to images: {e}")
            raise ValueError(f"Failed to process PDF: {str(e)}")
    
    # ========================================================================
    # PDF Metadata Extraction
    # ========================================================================
    
    def get_pdf_metadata(self, pdf_bytes: bytes) -> dict:
        """
        Extract metadata from PDF
        
        Gets information about the PDF:
        - Number of pages
        - File size
        - PDF metadata (title, author, etc.)
        
        Args:
            pdf_bytes: PDF file contents as bytes
            
        Returns:
            dict: PDF metadata including page count, size, etc.
            
        Example:
            metadata = processor.get_pdf_metadata(pdf_bytes)
            # {
            #     "page_count": 10,
            #     "file_size": 1234567,
            #     "title": "Test Paper",
            #     "author": "Teacher Name",
            #     "is_encrypted": False
            # }
        """
        try:
            # Create PDF reader from bytes
            pdf_file = io.BytesIO(pdf_bytes)
            pdf_reader = PyPDF2.PdfReader(pdf_file)
            
            # Extract basic info
            page_count = len(pdf_reader.pages)
            file_size = len(pdf_bytes)
            is_encrypted = pdf_reader.is_encrypted
            
            # Extract metadata (if available)
            # Not all PDFs have metadata
            metadata = pdf_reader.metadata if pdf_reader.metadata else {}
            
            result = {
                "page_count": page_count,
                "file_size": file_size,
                "file_size_mb": round(file_size / (1024 * 1024), 2),
                "is_encrypted": is_encrypted,
                "title": metadata.get("/Title", ""),
                "author": metadata.get("/Author", ""),
                "subject": metadata.get("/Subject", ""),
                "creator": metadata.get("/Creator", ""),
            }
            
            print(f"✓ PDF metadata: {page_count} pages, {result['file_size_mb']} MB")
            return result
            
        except Exception as e:
            print(f"✗ Failed to extract PDF metadata: {e}")
            raise ValueError(f"Failed to read PDF metadata: {str(e)}")
    
    # ========================================================================
    # PDF Validation
    # ========================================================================
    
    def validate_pdf(
        self,
        pdf_bytes: bytes,
        max_size_mb: Optional[int] = None,
        max_pages: Optional[int] = None
    ) -> Tuple[bool, Optional[str]]:
        """
        Validate PDF file
        
        Checks if PDF is valid and meets requirements.
        
        Args:
            pdf_bytes: PDF file contents
            max_size_mb: Maximum file size in MB (default from config)
            max_pages: Maximum number of pages (default from config)
            
        Returns:
            Tuple[bool, Optional[str]]: (is_valid, error_message)
            
        Example:
            is_valid, error = processor.validate_pdf(pdf_bytes)
            if not is_valid:
                print(f"Invalid PDF: {error}")
        """
        try:
            # Use config defaults if not provided
            max_size_mb = max_size_mb or self.settings.MAX_FILE_SIZE_MB
            max_pages = max_pages or self.settings.MAX_PAGES_PER_STUDENT * 10  # Reasonable max
            
            # Check file size
            file_size_mb = len(pdf_bytes) / (1024 * 1024)
            if file_size_mb > max_size_mb:
                return False, f"File size ({file_size_mb:.2f} MB) exceeds maximum ({max_size_mb} MB)"
            
            # Check if it's a valid PDF
            try:
                pdf_file = io.BytesIO(pdf_bytes)
                pdf_reader = PyPDF2.PdfReader(pdf_file)
                page_count = len(pdf_reader.pages)
            except Exception:
                return False, "Invalid or corrupted PDF file"
            
            # Check page count
            if page_count == 0:
                return False, "PDF has no pages"
            
            if page_count > max_pages:
                return False, f"PDF has too many pages ({page_count} > {max_pages})"
            
            # Check if encrypted
            if pdf_reader.is_encrypted:
                return False, "Encrypted PDFs are not supported"
            
            print(f"✓ PDF validation passed: {page_count} pages, {file_size_mb:.2f} MB")
            return True, None
            
        except Exception as e:
            return False, f"Validation error: {str(e)}"
    
    # ========================================================================
    # PDF Splitting (by page ranges)
    # ========================================================================
    
    def split_pdf(
        self,
        pdf_bytes: bytes,
        page_ranges: List[Tuple[int, int]]
    ) -> List[bytes]:
        """
        Split PDF into multiple PDFs based on page ranges
        
        Useful for splitting combined submissions if we know page boundaries.
        
        Args:
            pdf_bytes: Original PDF bytes
            page_ranges: List of (start_page, end_page) tuples (1-indexed)
            
        Returns:
            List[bytes]: List of PDF bytes for each range
            
        Example:
            # Split into 3 PDFs:
            # Student 1: pages 1-3
            # Student 2: pages 4-7
            # Student 3: pages 8-10
            page_ranges = [(1, 3), (4, 7), (8, 10)]
            pdfs = processor.split_pdf(pdf_bytes, page_ranges)
        """
        try:
            pdf_file = io.BytesIO(pdf_bytes)
            pdf_reader = PyPDF2.PdfReader(pdf_file)
            
            split_pdfs = []
            
            for start_page, end_page in page_ranges:
                # Create new PDF for this range
                pdf_writer = PyPDF2.PdfWriter()
                
                # Add pages (convert to 0-indexed)
                for page_num in range(start_page - 1, end_page):
                    if page_num < len(pdf_reader.pages):
                        pdf_writer.add_page(pdf_reader.pages[page_num])
                
                # Write to bytes
                output_buffer = io.BytesIO()
                pdf_writer.write(output_buffer)
                pdf_bytes_split = output_buffer.getvalue()
                split_pdfs.append(pdf_bytes_split)
                
                output_buffer.close()
                
                print(f"✓ Split PDF pages {start_page}-{end_page} ({len(pdf_bytes_split)} bytes)")
            
            return split_pdfs
            
        except Exception as e:
            print(f"✗ Failed to split PDF: {e}")
            raise ValueError(f"Failed to split PDF: {str(e)}")
    
    # ========================================================================
    # Image Optimization
    # ========================================================================
    
    def optimize_image(
        self,
        image_bytes: bytes,
        max_width: int = 2000,
        max_height: int = 2000
    ) -> bytes:
        """
        Optimize image for GPT-4 Vision
        
        Reduces image size while maintaining quality:
        - Resize if too large
        - Compress if needed
        - Convert to optimal format
        
        Args:
            image_bytes: Original image bytes
            max_width: Maximum width in pixels
            max_height: Maximum height in pixels
            
        Returns:
            bytes: Optimized image bytes
            
        Why optimize?
        - GPT-4 Vision has input size limits
        - Smaller images = faster upload/processing
        - Lower API costs
        - Maintains sufficient quality for handwriting
        """
        try:
            # Load image
            image = Image.open(io.BytesIO(image_bytes))
            
            # Get original size
            orig_width, orig_height = image.size
            
            # Calculate new size (maintain aspect ratio)
            if orig_width > max_width or orig_height > max_height:
                # Calculate scaling factor
                width_ratio = max_width / orig_width
                height_ratio = max_height / orig_height
                scale_factor = min(width_ratio, height_ratio)
                
                # Calculate new dimensions
                new_width = int(orig_width * scale_factor)
                new_height = int(orig_height * scale_factor)
                
                # Resize image
                image = image.resize(
                    (new_width, new_height),
                    Image.Resampling.LANCZOS  # High-quality downsampling
                )
                
                print(f"✓ Resized image: {orig_width}x{orig_height} → {new_width}x{new_height}")
            
            # Convert to RGB if necessary (for JPEG)
            if image.mode != "RGB" and self.image_format == "JPEG":
                image = image.convert("RGB")
            
            # Save optimized image
            buffer = io.BytesIO()
            
            if self.image_format == "JPEG":
                image.save(buffer, format="JPEG", quality=self.jpeg_quality, optimize=True)
            else:
                image.save(buffer, format="PNG", optimize=True)
            
            optimized_bytes = buffer.getvalue()
            buffer.close()
            
            # Log optimization results
            orig_size_kb = len(image_bytes) / 1024
            new_size_kb = len(optimized_bytes) / 1024
            reduction = ((orig_size_kb - new_size_kb) / orig_size_kb) * 100
            
            print(f"✓ Optimized image: {orig_size_kb:.1f}KB → {new_size_kb:.1f}KB ({reduction:.1f}% reduction)")
            
            return optimized_bytes
            
        except Exception as e:
            print(f"✗ Failed to optimize image: {e}")
            # Return original if optimization fails
            return image_bytes


# ============================================================================
# Convenience Functions
# ============================================================================

# Singleton instance
_processor: Optional[PDFProcessor] = None

def get_pdf_processor() -> PDFProcessor:
    """
    Get PDF processor singleton instance
    
    Returns:
        PDFProcessor: Shared PDF processor instance
        
    Why singleton?
    - Reuse configuration across requests
    - Avoid reinitializing settings
    - Consistent behavior
    """
    global _processor
    if _processor is None:
        _processor = PDFProcessor()
    return _processor


# ============================================================================
# Module-level convenience functions
# ============================================================================

async def convert_pdf_to_images(pdf_bytes: bytes) -> List[bytes]:
    """
    Quick helper to convert PDF to images
    
    Args:
        pdf_bytes: PDF file bytes
        
    Returns:
        List[bytes]: List of image bytes
    """
    processor = get_pdf_processor()
    return await processor.pdf_to_images(pdf_bytes)


def validate_pdf_file(pdf_bytes: bytes) -> Tuple[bool, Optional[str]]:
    """
    Quick helper to validate PDF
    
    Args:
        pdf_bytes: PDF file bytes
        
    Returns:
        Tuple[bool, Optional[str]]: (is_valid, error_message)
    """
    processor = get_pdf_processor()
    return processor.validate_pdf(pdf_bytes)


# ============================================================================
# Notes on PDF Processing
# ============================================================================

"""
PDF Processing Best Practices:

1. DPI Selection:
   - 150 DPI: Minimum for readable text
   - 200 DPI: Good balance (we use this)
   - 300 DPI: High quality but large files
   - 600 DPI: Excessive for handwriting

2. Image Format:
   - PNG: Lossless, better for text/handwriting
   - JPEG: Lossy, smaller files
   - We use PNG for quality

3. File Size Management:
   - Validate size before processing
   - Optimize images after conversion
   - Set reasonable limits

4. Error Handling:
   - Validate PDF before processing
   - Handle corrupted files gracefully
   - Provide clear error messages

5. Performance:
   - Use threading for multi-page conversion
   - Optimize images to reduce upload time
   - Process in background for large PDFs

Common Issues:

1. "Poppler not found":
   - Install poppler-utils on system
   - See installation instructions in error

2. "Out of memory":
   - Process one page at a time
   - Reduce DPI setting
   - Optimize images immediately

3. "PDF encrypted":
   - Cannot process encrypted PDFs
   - Ask teacher to remove password

4. "Corrupted PDF":
   - Validate PDF before processing
   - Try repairing with external tool
   - Ask for re-upload
"""

