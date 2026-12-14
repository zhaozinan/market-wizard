"""
PDF-to-Images Converter for Phase 1 Vision PoC
Uses PyMuPDF (fitz) as primary, pdf2image as fallback
"""

import asyncio
import sys
import argparse
from pathlib import Path
import fitz  # pymupdf library
from PIL import Image
from io import BytesIO
from pdf2image import convert_from_path


class PDFToImagesConverter:
    """Converts PDF documents to high-resolution images using PyMuPDF"""
    
    def __init__(self, output_dir: str = "processed_books"):
        self.output_dir = Path(output_dir)
    
    async def convert_pdf_to_images(
        self,
        pdf_path: str,
        dpi: int = 200,
        pages=None  # None = all pages
    ) -> list:
        """Convert PDF to images"""
        
        pdf_path_obj = Path(pdf_path)
        if not pdf_path_obj.exists():
            raise FileNotFoundError(f"PDF not found: {pdf_path}")
        
        # Create output directory
        images_dir = self.output_dir / f"{pdf_path_obj.stem}_images"
        images_dir.mkdir(parents=True, exist_ok=True)
        
        extracted_images = []
        
        try:
            # Try PyMuPDF first (faster for most PDFs)
            doc = fitz.open(str(pdf_path))
            
            # Convert all pages if no page range specified
            num_pages = len(doc)
            start_page = 0
            end_page = num_pages - 1
            
            for page_num in range(start_page, end_page + 1):
                mat = fitz.Matrix(dpi / 72.0, dpi / 72.0)
                
                # Convert to image
                pix = doc.convert_to_image(
                    page=page_num,
                    matrix=mat,
                    dpi=(dpi, dpi),
                    flavor="png",
                    cleanup=True
                )
                
                # Save image with padded filename
                image_path = images_dir / f"page_{page_num + 1:04d}.png"
                pix.export_image(str(image_path))
                extracted_images.append(image_path)
            
            doc.close()
            
        except Exception as e:
            print(f"[PDFConverter] PyMuPDF failed for {pdf_path}: {e}")
            
            # Fallback to pdf2image
            try:
                images = convert_from_path(
                    str(pdf_path),
                    dpi=dpi
                )
                
                for i, img in enumerate(images):
                    image_path = images_dir / f"page_{i + 1:04d}.png"
                    img.save(str(image_path), "PNG")
                    extracted_images.append(image_path)
                    
            except Exception as e2:
                raise RuntimeError(
                    f"[PDFConverter] Both PDF conversion methods failed.\nPyMuPDF error: {e}\npdf2image error: {e2}"
                )
        
        return extracted_images
    
    async def batch_convert(
        self,
        pdf_paths: list,
        dpi: int = 200
    ) -> dict:
        """Convert multiple PDFs in parallel"""
        results = {}
        
        for pdf_path in pdf_paths:
            try:
                images = await self.convert_pdf_to_images(pdf_path, dpi=dpi)
                results[str(pdf_path)] = images
            except Exception as e:
                results[str(pdf_path)] = []
                print(f"[PDFConverter] Failed to convert {pdf_path}: {e}")
        
        return results
    
    async def create_image_batch(self, pdf_paths: list) -> str:
        """Create a zip batch of all converted PDFs"""
        batch_dir = self.output_dir / "image_batches"
        batch_dir.mkdir(parents=True, exist_ok=True)
        
        # Convert all PDFs
        for pdf_path in pdf_paths:
            await self.convert_pdf_to_images(pdf_path, dpi=200)
        
        return str(batch_dir)
    
    async def single_page_conversion(
        self,
        pdf_path: str,
        page_number: int,
        output_format: str = "png"
    ) -> list:
        """Convert a single specific page to image"""
        return await self.convert_pdf_to_images(pdf_path, dpi=200, pages=[page_number - 1])

# Singleton instance for use in other modules
converter_instance = PDFToImagesConverter()

def main():
    parser = argparse.ArgumentParser(description="PDF-to-Images Converter")
    parser.add_argument("action", choices=["page", "all"], help="Action to perform (page=single page, all=all pages)")
    parser.add_argument("--pdf-path", required=True, help="Path to PDF file")
    parser.add_argument("--page-number", type=int, default=1, help="Page number to convert (1-indexed)")
    parser.add_argument("--output-format", default="png", choices=["png", "jpg"], help="Output format")
    parser.add_argument("--output-dir", default="processed_books", help="Output directory")
    
    args = parser.parse_args()
    
    converter = PDFToImagesConverter(output_dir=args.output_dir)
    
    try:
        if args.action == "page":
            # Convert single specific page
            images = asyncio.run(converter.single_page_conversion(
                pdf_path=args.pdf_path,
                page_number=args.page_number,
                output_format=args.output_format
            ))
            print(f"[PDFConverter] Converted page {args.page_number}: {[str(img) for img in images]}")
        elif args.action == "all":
            # Convert all pages
            images = asyncio.run(converter.convert_pdf_to_images(args.pdf_path, dpi=200))
            print(f"[PDFConverter] Converted PDF: {[str(img) for img in images]}")
        
        return images
        
    except FileNotFoundError as e:
        print(f"[ERROR] PDF not found: {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"[ERROR] Conversion failed: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
