#!/usr/bin/env python3
"""
Generate Avery label PDFs from PNG images
Avery Zweckform 3427: 2x4 labels per A4 (105x74mm each)
"""

import os
from pathlib import Path
from PIL import Image
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm
import sys

# Configuration
INPUT_FOLDER = "./images"  # Change this to your images folder
OUTPUT_PDF = "./output/labels.pdf"
ROTATE_IMAGES = 90  # Rotate images 90° clockwise (set to 0 for no rotation)

# Avery 3427 specifications
LABEL_WIDTH_MM = 105
LABEL_HEIGHT_MM = 74
LABELS_PER_ROW = 2
LABELS_PER_COLUMN = 4
LABELS_PER_PAGE = LABELS_PER_ROW * LABELS_PER_COLUMN

# A4 dimensions
A4_WIDTH_MM = 210
A4_HEIGHT_MM = 297

# Calculate margins (centered)
HORIZONTAL_MARGIN_MM = (A4_WIDTH_MM - (LABELS_PER_ROW * LABEL_WIDTH_MM)) / 2
VERTICAL_MARGIN_MM = (A4_HEIGHT_MM - (LABELS_PER_COLUMN * LABEL_HEIGHT_MM)) / 2

# Convert to points for reportlab (1mm = 2.834645669291339 points)
LABEL_WIDTH_PT = LABEL_WIDTH_MM * mm
LABEL_HEIGHT_PT = LABEL_HEIGHT_MM * mm
HORIZONTAL_MARGIN_PT = HORIZONTAL_MARGIN_MM * mm
VERTICAL_MARGIN_PT = VERTICAL_MARGIN_MM * mm


def get_image_files(folder):
    """Get all PNG files sorted numerically"""
    if not os.path.exists(folder):
        print(f"Error: Folder '{folder}' not found")
        return []
    
    png_files = sorted(
        [f for f in os.listdir(folder) if f.lower().endswith('.png')],
        key=lambda x: int(''.join(filter(str.isdigit, x)) or '0')
    )
    return png_files


def get_image_dimensions(image_path):
    """Get image dimensions"""
    try:
        img = Image.open(image_path)
        return img.width, img.height
    except Exception as e:
        print(f"Warning: Could not read {image_path}: {e}")
        return None, None


def fit_image_to_label(img_width, img_height, label_width_mm, label_height_mm):
    """Calculate scaling to fit image within label while maintaining aspect ratio"""
    label_width = label_width_mm * mm
    label_height = label_height_mm * mm
    
    # Add small padding inside label
    padding = 2 * mm
    available_width = label_width - (2 * padding)
    available_height = label_height - (2 * padding)
    
    # Calculate scale to fit
    scale_x = available_width / img_width
    scale_y = available_height / img_height
    scale = min(scale_x, scale_y)
    
    final_width = img_width * scale
    final_height = img_height * scale
    
    return final_width, final_height, scale


def generate_pdf(image_folder, output_file):
    """Generate PDF with images arranged in label grid"""
    
    # Get all image files
    image_files = get_image_files(image_folder)
    
    if not image_files:
        print(f"No PNG files found in '{image_folder}'")
        return False
    
    print(f"Found {len(image_files)} images")
    print(f"Will generate {(len(image_files) + LABELS_PER_PAGE - 1) // LABELS_PER_PAGE} pages")
    
    # Create PDF
    c = canvas.Canvas(output_file, pagesize=A4)
    page_width, page_height = A4
    
    image_index = 0
    label_position = 0
    
    while image_index < len(image_files):
        # Draw grid for this page
        for row in range(LABELS_PER_COLUMN):
            for col in range(LABELS_PER_ROW):
                if image_index >= len(image_files):
                    break
                
                # Calculate label position
                x = HORIZONTAL_MARGIN_PT + (col * LABEL_WIDTH_PT)
                y = page_height - VERTICAL_MARGIN_PT - ((row + 1) * LABEL_HEIGHT_PT)
                
                # Get image
                image_path = os.path.join(image_folder, image_files[image_index])
                
                # Draw label border (optional, for debugging/visualization)
                # c.rect(x, y, LABEL_WIDTH_PT, LABEL_HEIGHT_PT, stroke=1, fill=0)
                
                # Place image
                try:
                    img = Image.open(image_path)
                    
                    # Rotate if needed
                    if ROTATE_IMAGES != 0:
                        img = img.rotate(ROTATE_IMAGES, expand=True)
                    
                    img_width, img_height = img.size
                    
                    # Calculate scaling
                    final_width, final_height, scale = fit_image_to_label(
                        img_width, img_height, LABEL_WIDTH_MM, LABEL_HEIGHT_MM
                    )
                    
                    # Center image within label
                    img_x = x + (LABEL_WIDTH_PT - final_width) / 2
                    img_y = y + (LABEL_HEIGHT_PT - final_height) / 2
                    
                    # Save rotated image temporarily and draw it
                    temp_img_path = f"/tmp/temp_{image_files[image_index]}"
                    img.save(temp_img_path)
                    c.drawImage(temp_img_path, img_x, img_y, width=final_width, height=final_height)
                    
                    print(f"✓ {image_files[image_index]}")
                    
                except Exception as e:
                    print(f"✗ Error processing {image_files[image_index]}: {e}")
                
                image_index += 1
            
            if image_index >= len(image_files):
                break
        
        # Save page and create new one if needed
        if image_index < len(image_files):
            c.showPage()
    
    # Save final page
    c.save()
    print(f"\n✓ PDF saved: {output_file}")
    return True


if __name__ == "__main__":
    # Allow input folder as command line argument
    if len(sys.argv) > 1:
        INPUT_FOLDER = sys.argv[1]
    
    print(f"Generating labels from: {INPUT_FOLDER}")
    print(f"Output: {OUTPUT_PDF}\n")
    
    success = generate_pdf(INPUT_FOLDER, OUTPUT_PDF)
    
    if success:
        file_size_mb = os.path.getsize(OUTPUT_PDF) / (1024 * 1024)
        print(f"File size: {file_size_mb:.2f} MB")
    else:
        sys.exit(1)
