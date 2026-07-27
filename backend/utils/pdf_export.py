"""
PDF Report Generation for Face Detection System
Generates professional reports with face gallery, statistics, and analytics
"""

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter, A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import (
    SimpleDocTemplate, Table, TableStyle, Paragraph, 
    Spacer, Image, PageBreak, KeepTogether
)
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.pdfgen import canvas
from io import BytesIO
import base64
from datetime import datetime
from typing import List, Dict, Any
import tempfile
import os


def create_pdf_report(
    session_data: Dict[str, Any],
    face_gallery: List[Dict[str, Any]],
    summary: Dict[str, Any]
) -> bytes:
    """
    Generate PDF report with face detection results
    
    Args:
        session_data: Session metadata (id, type, created_at)
        face_gallery: List of detected faces with images and metadata
        summary: Processing summary statistics
        
    Returns:
        PDF file as bytes
    """
    buffer = BytesIO()
    
    # Create PDF document
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        rightMargin=0.75*inch,
        leftMargin=0.75*inch,
        topMargin=0.75*inch,
        bottomMargin=0.75*inch,
    )
    
    # Styles
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=24,
        textColor=colors.HexColor('#8B5CF6'),
        spaceAfter=30,
        alignment=TA_CENTER,
        fontName='Helvetica-Bold'
    )
    
    heading_style = ParagraphStyle(
        'CustomHeading',
        parent=styles['Heading2'],
        fontSize=16,
        textColor=colors.HexColor('#6366F1'),
        spaceAfter=12,
        spaceBefore=20,
        fontName='Helvetica-Bold'
    )
    
    normal_style = styles['Normal']
    normal_style.fontSize = 10
    normal_style.leading = 14
    
    # Build document content
    story = []
    
    # Title
    story.append(Paragraph("Face Detection Analysis Report", title_style))
    story.append(Spacer(1, 0.2*inch))
    
    # Session Info
    session_type = session_data.get('type', 'unknown').upper()
    created_at = session_data.get('created_at', datetime.now().isoformat())
    try:
        created_date = datetime.fromisoformat(created_at.replace('Z', '+00:00'))
        formatted_date = created_date.strftime("%B %d, %Y at %I:%M %p")
    except:
        formatted_date = created_at
    
    story.append(Paragraph(f"<b>Session Type:</b> {session_type}", normal_style))
    story.append(Paragraph(f"<b>Generated:</b> {formatted_date}", normal_style))
    story.append(Paragraph(f"<b>Session ID:</b> {session_data.get('id', 'N/A')}", normal_style))
    story.append(Spacer(1, 0.3*inch))
    
    # Executive Summary
    story.append(Paragraph("Executive Summary", heading_style))
    
    summary_data = [
        ['Metric', 'Value'],
        ['Total Faces Detected', str(len(face_gallery))],
        ['Unique Individuals', str(summary.get('unique_faces', len(face_gallery)))],
    ]
    
    # Add duration if available
    if 'processing_time' in summary:
        summary_data.append(['Processing Time', f"{summary['processing_time']:.2f}s"])
    if 'total_frames' in summary:
        summary_data.append(['Total Frames', str(summary['total_frames'])])
    if 'processed_frames' in summary:
        summary_data.append(['Processed Frames', str(summary['processed_frames'])])
    
    # Calculate average confidence
    confidences = [f.get('confidence', 0) for f in face_gallery if f.get('confidence')]
    if confidences:
        avg_conf = sum(confidences) / len(confidences)
        summary_data.append(['Average Confidence', f"{avg_conf*100:.1f}%"])
    
    summary_table = Table(summary_data, colWidths=[3*inch, 3*inch])
    summary_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#6366F1')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 12),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
        ('GRID', (0, 0), (-1, -1), 1, colors.grey),
        ('FONTNAME', (0, 1), (0, -1), 'Helvetica-Bold'),
    ]))
    
    story.append(summary_table)
    story.append(Spacer(1, 0.3*inch))
    
    # Face Gallery
    story.append(Paragraph("Detected Faces Gallery", heading_style))
    story.append(Paragraph(
        f"Below are the {len(face_gallery)} detected faces with their analysis.",
        normal_style
    ))
    story.append(Spacer(1, 0.2*inch))
    
    # Create face gallery grid (3 faces per row)
    faces_per_row = 3
    face_size = 1.8 * inch
    
    for i in range(0, len(face_gallery), faces_per_row):
        row_faces = face_gallery[i:i + faces_per_row]
        
        # Create table row with faces
        table_data = []
        image_row = []
        info_row = []
        
        for face in row_faces:
            # Decode base64 image
            try:
                img_data = base64.b64decode(face['image'])
                
                # Save to temp file (reportlab needs file path)
                # DON'T delete=False - keep file until PDF is built
                tmp = tempfile.NamedTemporaryFile(delete=False, suffix='.jpg')
                tmp.write(img_data)
                tmp.close()
                tmp_path = tmp.name
                
                # Create image object
                img = Image(tmp_path, width=face_size, height=face_size)
                image_row.append(img)
                
                # Store temp path for cleanup after PDF is built
                if not hasattr(create_pdf_report, 'temp_files'):
                    create_pdf_report.temp_files = []
                create_pdf_report.temp_files.append(tmp_path)
                
                # Face info
                face_info = []
                name = face.get('name', f"ID: {face.get('track_id', 'Unknown')}")
                face_info.append(f"<b>{name}</b>")
                
                if face.get('age') or face.get('gender'):
                    gender = face.get('gender', '')
                    age = f"~{face.get('age')}" if face.get('age') else ''
                    face_info.append(f"{gender}{', ' if gender and age else ''}{age}")
                
                if face.get('confidence'):
                    face_info.append(f"Conf: {face.get('confidence')*100:.0f}%")
                
                if face.get('timestamp'):
                    face_info.append(f"Time: {face.get('timestamp'):.2f}s")
                
                info_para = Paragraph("<br/>".join(face_info), normal_style)
                info_row.append(info_para)
                
            except Exception as e:
                # Skip failed images
                print(f"Failed to add face to PDF: {e}")
                continue
        
        # Fill remaining cells if row not complete
        while len(image_row) < faces_per_row:
            image_row.append("")
            info_row.append("")
        
        table_data.append(image_row)
        table_data.append(info_row)
        
        # Create table
        face_table = Table(table_data, colWidths=[2.2*inch]*faces_per_row)
        face_table.setStyle(TableStyle([
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('BACKGROUND', (0, 1), (-1, 1), colors.HexColor('#F3F4F6')),
            ('PADDING', (0, 0), (-1, -1), 8),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ]))
        
        story.append(KeepTogether(face_table))
        story.append(Spacer(1, 0.15*inch))
        
        # Page break after every 6 faces (2 rows)
        if (i + faces_per_row) % 6 == 0 and i < len(face_gallery) - faces_per_row:
            story.append(PageBreak())
    
    # Footer
    story.append(Spacer(1, 0.3*inch))
    footer_style = ParagraphStyle(
        'Footer',
        parent=styles['Normal'],
        fontSize=8,
        textColor=colors.grey,
        alignment=TA_CENTER
    )
    story.append(Paragraph(
        "Generated by Arani Face Detection System • Professional AI-Powered Analysis",
        footer_style
    ))
    story.append(Paragraph(
        f"Report ID: {session_data.get('id', 'N/A')} • {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        footer_style
    ))
    
    # Build PDF
    doc.build(story)
    
    # Clean up temp files
    if hasattr(create_pdf_report, 'temp_files'):
        for tmp_path in create_pdf_report.temp_files:
            try:
                os.unlink(tmp_path)
            except:
                pass
        create_pdf_report.temp_files = []
    
    # Get PDF bytes
    pdf_bytes = buffer.getvalue()
    buffer.close()
    
    return pdf_bytes
