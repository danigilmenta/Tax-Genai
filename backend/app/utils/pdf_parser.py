import re
import logging
from pypdf import PdfReader

logger = logging.getLogger(__name__)

def clean_amount(amount_str: str) -> float:
    """
    Cleans an amount string by removing commas, currency symbols, and extra spaces,
    then converting it to a float.
    """
    if not amount_str:
        return 0.0
    # Remove Rs, ₹, commas, and whitespace
    cleaned = re.sub(r'[₹Rs,;\s/\\-]', '', amount_str)
    # Extract first numeric/decimal sequence
    match = re.search(r'\d+(\.\d+)?', cleaned)
    if match:
        try:
            return float(match.group(0))
        except ValueError:
            return 0.0
    return 0.0

def parse_tax_document(file_path: str) -> dict:
    """
    Parses a PDF document (Form 16 or Salary Slip) and extracts key tax parameters
    using regex keyphrase matching.
    """
    extracted_data = {}
    
    try:
        reader = PdfReader(file_path)
        full_text = ""
        for page in reader.pages:
            text = page.extract_text()
            if text:
                full_text += text + "\n"
        
        logger.info(f"Successfully extracted {len(full_text)} characters from PDF.")
        
        # --- Regular Expression Patterns ---
        # 1. Gross Salary patterns
        gross_patterns = [
            r'(?:gross\s+salary|salary\s+u/s\s+17\(1\)|total\s+gross\s+pay|gross\s+earnings|gross\s+pay)\D*?([\d,]+\.?\d*)',
            r'(?:gross\s+amount)\D*?([\d,]+\.?\d*)',
            r'(?:total\s+salary|net\s+salary)\D*?([\d,]+\.?\d*)'
        ]
        
        # 2. HRA Received patterns
        hra_patterns = [
            r'(?:hra|house\s+rent\s+allowance|allowance\s+u/s\s+10\(13a\)|10\(13a\))\D*?([\d,]+\.?\d*)',
            r'(?:house\s+rent)\D*?([\d,]+\.?\d*)'
        ]
        
        # 3. Section 80C patterns
        sec_80c_patterns = [
            r'(?:80c|section\s+80c|deduction\s+u/s\s+80c|provident\s+fund|epf|ppf|elss|lic)\D*?([\d,]+\.?\d*)'
        ]
        
        # 4. Section 80D patterns
        sec_80d_patterns = [
            r'(?:80d|section\s+80d|mediclaim|health\s+insurance|medical\s+premium)\D*?([\d,]+\.?\d*)'
        ]
        
        # 5. Section 80CCD(1B) patterns
        sec_80ccd1b_patterns = [
            r'(?:80ccd\(1b\)|section\s+80ccd\(1b\)|nps\s+voluntary|voluntary\s+nps)\D*?([\d,]+\.?\d*)'
        ]
        
        # 6. Section 80CCD(2) patterns
        sec_80ccd2_patterns = [
            r'(?:80ccd\(2\)|section\s+80ccd\(2\)|employer\s+nps|nps\s+employer)\D*?([\d,]+\.?\d*)'
        ]
        
        # 7. Home Loan Interest (Section 24b) patterns
        sec_24b_patterns = [
            r'(?:interest\s+on\s+housing\s+loan|interest\s+on\s+borrowed\s+capital|housing\s+loan\s+interest|section\s+24|24\(b\)|24b)\D*?([\d,]+\.?\d*)'
        ]

        # 8. Rent Paid patterns
        rent_patterns = [
            r'(?:rent\s+paid|monthly\s+rent|house\s+rent\s+paid)\D*?([\d,]+\.?\d*)'
        ]

        # Match functions helper
        def find_match(patterns, text):
            for pattern in patterns:
                matches = re.findall(pattern, text, re.IGNORECASE)
                if matches:
                    # Return the first match that is non-zero
                    for val in matches:
                        cleaned = clean_amount(val)
                        if cleaned > 0:
                            return cleaned
            return 0.0

        # Run matchers
        extracted_data["gross_salary"] = find_match(gross_patterns, full_text)
        extracted_data["hra_received"] = find_match(hra_patterns, full_text)
        extracted_data["sec_80c"] = find_match(sec_80c_patterns, full_text)
        extracted_data["sec_80d"] = find_match(sec_80d_patterns, full_text)
        extracted_data["sec_80ccd_1b"] = find_match(sec_80ccd1b_patterns, full_text)
        extracted_data["sec_80ccd_2"] = find_match(sec_80ccd2_patterns, full_text)
        extracted_data["sec_24b"] = find_match(sec_24b_patterns, full_text)
        extracted_data["rent_paid"] = find_match(rent_patterns, full_text)
        
        # Filter out keys with 0.0 values to avoid overwriting user values with empty matches
        extracted_data = {k: v for k, v in extracted_data.items() if v > 0.0}
        
        logger.info(f"Parsed fields from PDF: {extracted_data}")
        
    except Exception as e:
        logger.error(f"Failed to parse PDF document {file_path}: {e}")
        
    return extracted_data
