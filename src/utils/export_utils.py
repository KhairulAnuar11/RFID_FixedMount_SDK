"""
Export Utilities
Handles export of RFID data to various formats (CSV, Excel, PDF)
"""

import os
from datetime import datetime
from typing import List, Tuple
from reportlab.lib.pagesizes import letter, A4
from reportlab.lib import colors
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER


class ExportUtils:
    """Utility class for exporting data to various formats"""
    
    @staticmethod
    def export_to_csv(filepath: str, data: List[Tuple], headers: List[str]) -> bool:
        """
        Export data to CSV file
        
        Args:
            filepath: Output file path
            data: List of tuples containing row data
            headers: List of column headers
            
        Returns:
            True if successful, False otherwise
        """
        try:
            import csv
            
            with open(filepath, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow(headers)
                writer.writerows(data)
            
            print(f"✓ Exported to CSV: {filepath}")
            return True
            
        except Exception as e:
            print(f"✗ CSV export failed: {e}")
            return False
    
    @staticmethod
    def export_to_excel(filepath: str, data: List[Tuple], headers: List[str],
                       sheet_name: str = "RFID Data") -> bool:
        """
        Export data to Excel file
        
        Args:
            filepath: Output file path
            data: List of tuples containing row data
            headers: List of column headers
            sheet_name: Name of the Excel sheet
            
        Returns:
            True if successful, False otherwise
        """
        try:
            import pandas as pd
            from openpyxl import load_workbook
            from openpyxl.styles import Font, PatternFill, Alignment
            
            # Create DataFrame
            df = pd.DataFrame(data, columns=headers)
            
            # Export to Excel
            df.to_excel(filepath, index=False, sheet_name=sheet_name, engine='openpyxl')
            
            # Format the Excel file
            wb = load_workbook(filepath)
            ws = wb.active
            
            # Style header row
            header_fill = PatternFill(start_color="4F81BD", end_color="4F81BD", fill_type="solid")
            header_font = Font(bold=True, color="FFFFFF", size=11)
            
            for cell in ws[1]:
                cell.fill = header_fill
                cell.font = header_font
                cell.alignment = Alignment(horizontal='center', vertical='center')
            
            # Auto-adjust column widths
            for column in ws.columns:
                max_length = 0
                column_letter = column[0].column_letter
                for cell in column:
                    try:
                        if len(str(cell.value)) > max_length:
                            max_length = len(str(cell.value))
                    except:
                        pass
                adjusted_width = min(max_length + 2, 50)
                ws.column_dimensions[column_letter].width = adjusted_width
            
            # Save
            wb.save(filepath)
            
            print(f"✓ Exported to Excel: {filepath}")
            return True
            
        except ImportError as e:
            print(f"✗ Excel export failed: Missing library - {e}")
            print("Install with: pip install pandas openpyxl")
            return False
        except Exception as e:
            print(f"✗ Excel export failed: {e}")
            return False
    
    @staticmethod
    def export_to_pdf(filepath: str, data: List[Tuple], headers: List[str],
                     title: str = "RFID Tag Inventory Report") -> bool:
        """
        Export data to PDF file
        
        Args:
            filepath: Output file path
            data: List of tuples containing row data
            headers: List of column headers
            title: Report title
            
        Returns:
            True if successful, False otherwise
        """
        try:
            from reportlab.lib.pagesizes import letter, A4
            from reportlab.lib import colors
            from reportlab.lib.units import inch
            from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
            from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
            from reportlab.lib.enums import TA_CENTER
            
            # Create PDF document
            doc = SimpleDocTemplate(filepath, pagesize=A4,
                                  rightMargin=30, leftMargin=30,
                                  topMargin=30, bottomMargin=18)
            
            # Container for PDF elements
            elements = []
            
            # Styles
            styles = getSampleStyleSheet()
            title_style = ParagraphStyle(
                'CustomTitle',
                parent=styles['Heading1'],
                fontSize=16,
                textColor=colors.HexColor('#1f4788'),
                spaceAfter=12,
                alignment=TA_CENTER
            )
            
            # Add title
            elements.append(Paragraph(title, title_style))
            elements.append(Spacer(1, 0.2*inch))
            
            # Add metadata
            meta_text = f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}<br/>"
            meta_text += f"Total Records: {len(data)}"
            meta_style = ParagraphStyle('Meta', parent=styles['Normal'], fontSize=9)
            elements.append(Paragraph(meta_text, meta_style))
            elements.append(Spacer(1, 0.3*inch))
            
            # Prepare table data
            table_data = [headers] + [list(row) for row in data[:500]]  # Limit to 500 rows for PDF
            
            # Create table
            col_widths = [1.2*inch, 2.5*inch, 0.8*inch, 1.2*inch, 1*inch, 1*inch, 0.7*inch]
            
            table = Table(table_data, colWidths=col_widths)
            
            # Style table
            table.setStyle(TableStyle([
                # Header
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#4F81BD')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, 0), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 10),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                
                # Body
                ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                ('TEXTCOLOR', (0, 1), (-1, -1), colors.black),
                ('ALIGN', (0, 1), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
                ('FONTSIZE', (0, 1), (-1, -1), 8),
                ('TOPPADDING', (0, 1), (-1, -1), 6),
                ('BOTTOMPADDING', (0, 1), (-1, -1), 6),
                
                # Grid
                ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.lightgrey]),
            ]))
            
            elements.append(table)
            
            # Add footer note if data was truncated
            if len(data) > 500:
                elements.append(Spacer(1, 0.2*inch))
                note = f"Note: Only first 500 records shown out of {len(data)} total records."
                note_style = ParagraphStyle('Note', parent=styles['Normal'], 
                                          fontSize=8, textColor=colors.red)
                elements.append(Paragraph(note, note_style))
            
            # Build PDF
            doc.build(elements)
            
            print(f"✓ Exported to PDF: {filepath}")
            return True
            
        except ImportError as e:
            print(f"✗ PDF export failed: Missing library - {e}")
            print("Install with: pip install reportlab")
            return False
        except Exception as e:
            print(f"✗ PDF export failed: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    @staticmethod
    def generate_default_filename(prefix: str, extension: str) -> str:
        """
        Generate default filename with timestamp
        
        Args:
            prefix: Filename prefix
            extension: File extension (without dot)
            
        Returns:
            Filename string
        """
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        return f"{prefix}_{timestamp}.{extension}"
    
    @staticmethod
    def validate_filepath(filepath: str) -> bool:
        """
        Validate if filepath is writable
        
        Args:
            filepath: Path to check
            
        Returns:
            True if writable, False otherwise
        """
        try:
            directory = os.path.dirname(filepath)
            if directory and not os.path.exists(directory):
                os.makedirs(directory, exist_ok=True)
            return True
        except Exception as e:
            print(f"Invalid filepath: {e}")
            return False
