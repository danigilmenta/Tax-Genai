import os
import logging
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch

logger = logging.getLogger(__name__)

def generate_pdf_report(session_id: str, calc_results: dict, recommendations: list) -> str:
    """
    Generates a PDF report containing tax comparisons and saving tips using ReportLab.
    Saves the file to static/reports/ and returns the local file path.
    """
    # Create output directory
    static_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "static", "reports")
    os.makedirs(static_dir, exist_ok=True)
    
    file_name = f"tax_report_{session_id}.pdf"
    file_path = os.path.join(static_dir, file_name)
    
    try:
        # Document Setup
        doc = SimpleDocTemplate(
            file_path,
            pagesize=letter,
            rightMargin=0.5 * inch,
            leftMargin=0.5 * inch,
            topMargin=0.5 * inch,
            bottomMargin=0.5 * inch
        )
        
        styles = getSampleStyleSheet()
        
        # Custom Styles
        title_style = ParagraphStyle(
            'ReportTitle',
            parent=styles['Heading1'],
            fontName='Helvetica-Bold',
            fontSize=24,
            leading=28,
            textColor=colors.HexColor('#1e293b'),
            alignment=1, # Centered
            spaceAfter=20
        )
        
        section_heading = ParagraphStyle(
            'SectionHeading',
            parent=styles['Heading2'],
            fontName='Helvetica-Bold',
            fontSize=14,
            leading=18,
            textColor=colors.HexColor('#0f172a'),
            spaceBefore=15,
            spaceAfter=10,
            keepWithNext=True
        )
        
        normal_text = ParagraphStyle(
            'NormalText',
            parent=styles['Normal'],
            fontName='Helvetica',
            fontSize=10,
            leading=14,
            textColor=colors.HexColor('#334155'),
            spaceAfter=6
        )
        
        header_cell = ParagraphStyle(
            'HeaderCell',
            parent=styles['Normal'],
            fontName='Helvetica-Bold',
            fontSize=10,
            leading=12,
            textColor=colors.white
        )
        
        table_cell = ParagraphStyle(
            'TableCell',
            parent=styles['Normal'],
            fontName='Helvetica',
            fontSize=9,
            leading=11,
            textColor=colors.HexColor('#1e293b')
        )
        
        bold_table_cell = ParagraphStyle(
            'BoldTableCell',
            parent=styles['Normal'],
            fontName='Helvetica-Bold',
            fontSize=9,
            leading=11,
            textColor=colors.HexColor('#0f172a')
        )

        story = []
        
        # Title
        story.append(Paragraph("AI Tax Planning Report (India)", title_style))
        story.append(Spacer(1, 10))
        
        # Meta info
        profile = calc_results["user_profile"]
        ay = profile.get("assessment_year", "AY 2026-27")
        age = profile.get("age_group", "under_60").replace('_', ' ').title()
        
        meta_text = (
            f"<b>Assessment Year:</b> {ay} &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp; "
            f"<b>Age Bracket:</b> {age} &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp; "
            f"<b>Generated On:</b> {os.path.basename(file_path).split('_')[-1].replace('.pdf', '')}"
        )
        story.append(Paragraph(meta_text, normal_text))
        story.append(Spacer(1, 10))
        story.append(Paragraph("<hr/>", normal_text))
        story.append(Spacer(1, 10))
        
        # 1. Comparison Table
        story.append(Paragraph("1. Regime Comparison Summary", section_heading))
        
        old_reg = calc_results["old_regime"]
        new_reg = calc_results["new_regime"]
        
        data = [
            [Paragraph("Item Details", header_cell), Paragraph("Old Tax Regime", header_cell), Paragraph("New Tax Regime (Default)", header_cell)],
            [Paragraph("Gross Salary + Other Income", table_cell), Paragraph(f"INR {old_reg['gross_income']:,.2f}", table_cell), Paragraph(f"INR {new_reg['gross_income']:,.2f}", table_cell)],
            [Paragraph("Standard Deduction", table_cell), Paragraph(f"INR {old_reg['standard_deduction']:,.2f}", table_cell), Paragraph(f"INR {new_reg['standard_deduction']:,.2f}", table_cell)],
            [Paragraph("Exemptions & Chapter VI-A Deductions", table_cell), Paragraph(f"INR {old_reg['exemptions_and_deductions']:,.2f}", table_cell), Paragraph(f"INR {new_reg['exemptions_and_deductions']:,.2f}", table_cell)],
            [Paragraph("Total Taxable Income", table_cell), Paragraph(f"INR {old_reg['taxable_income']:,.2f}", table_cell), Paragraph(f"INR {new_reg['taxable_income']:,.2f}", table_cell)],
            [Paragraph("Calculated Tax (Slab rates)", table_cell), Paragraph(f"INR {old_reg['raw_tax']:,.2f}", table_cell), Paragraph(f"INR {new_reg['raw_tax']:,.2f}", table_cell)],
            [Paragraph("Rebate (Section 87A)", table_cell), Paragraph(f"- INR {old_reg['rebate_87a']:,.2f}", table_cell), Paragraph(f"- INR {new_reg['rebate_87a']:,.2f}", table_cell)],
            [Paragraph("Marginal Relief", table_cell), Paragraph("-", table_cell), Paragraph(f"- INR {new_reg['marginal_relief']:,.2f}", table_cell)],
            [Paragraph("Education & Health Cess (4%)", table_cell), Paragraph(f"INR {old_reg['cess']:,.2f}", table_cell), Paragraph(f"INR {new_reg['cess']:,.2f}", table_cell)],
            [Paragraph("<b>Net Tax Payable</b>", bold_table_cell), Paragraph(f"<b>INR {old_reg['total_tax']:,.2f}</b>", bold_table_cell), Paragraph(f"<b>INR {new_reg['total_tax']:,.2f}</b>", bold_table_cell)]
        ]
        
        t = Table(data, colWidths=[2.5 * inch, 2.2 * inch, 2.3 * inch])
        t.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#1e293b')),
            ('ALIGN', (0,0), (-1,-1), 'LEFT'),
            ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
            ('BOTTOMPADDING', (0,0), (-1,0), 6),
            ('TOPPADDING', (0,0), (-1,0), 6),
            ('BACKGROUND', (0,1), (-1,-2), colors.HexColor('#f8fafc')),
            ('BACKGROUND', (0,-1), (-1,-1), colors.HexColor('#f1f5f9')),
            ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#e2e8f0')),
            ('BOTTOMPADDING', (0,1), (-1,-1), 5),
            ('TOPPADDING', (0,1), (-1,-1), 5),
        ]))
        
        story.append(t)
        story.append(Spacer(1, 15))
        
        # Recommendation note
        rec_regime = calc_results["recommended_regime"]
        diff = calc_results["difference"]
        rec_msg = f"<b>System Finding:</b> The <b>{rec_regime}</b> is recommended. "
        if diff > 0:
            rec_msg += f"It will save you <b>INR {diff:,.2f}</b> in tax payouts."
        else:
            rec_msg += "Both regimes yield equal tax liabilities."
        story.append(Paragraph(rec_msg, normal_text))
        story.append(Spacer(1, 15))
        
        # 2. Recommendations
        story.append(Paragraph("2. Actionable Tax Optimization Recommendations", section_heading))
        
        if recommendations:
            rec_data = [
                [Paragraph("Section", header_cell), Paragraph("Description & Strategy", header_cell), Paragraph("Current Value", header_cell), Paragraph("Suggested Value", header_cell), Paragraph("Potential Savings", header_cell)]
            ]
            
            for rec in recommendations:
                rec_data.append([
                    Paragraph(f"<b>{rec['section']}</b>", bold_table_cell),
                    Paragraph(rec['description'], table_cell),
                    Paragraph(f"INR {rec['current_amount']:,.2f}", table_cell),
                    Paragraph(f"INR {rec['recommended_amount']:,.2f}", table_cell),
                    Paragraph(f"INR {rec['potential_savings']:,.2f}", table_cell)
                ])
                
            rec_t = Table(rec_data, colWidths=[1.1 * inch, 2.7 * inch, 1.0 * inch, 1.1 * inch, 1.1 * inch])
            rec_t.setStyle(TableStyle([
                ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#0f766e')),
                ('ALIGN', (0,0), (-1,-1), 'LEFT'),
                ('VALIGN', (0,0), (-1,-1), 'TOP'),
                ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#cbd5e1')),
                ('BACKGROUND', (0,1), (-1,-1), colors.HexColor('#fafafa')),
                ('BOTTOMPADDING', (0,0), (-1,-1), 6),
                ('TOPPADDING', (0,0), (-1,-1), 6),
            ]))
            story.append(rec_t)
        else:
            story.append(Paragraph("No additional tax saving actions could be structured based on the inputs provided.", normal_text))
            
        story.append(Spacer(1, 25))
        story.append(Paragraph("<i>Disclaimer: This report is generated by an AI Tax planning assistant based on the details provided by you. Always verify calculations and rules with a licensed Chartered Accountant (CA) or tax professional before making investments or filing taxes.</i>", normal_text))
        
        # Build Document
        doc.build(story)
        logger.info(f"Successfully generated PDF report at {file_path}")
        
    except Exception as e:
        logger.error(f"Failed to generate PDF report: {e}")
        return ""
        
    return f"/static/reports/{file_name}"
