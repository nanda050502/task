"""Excel output utility for writing LLM results to workbook."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Dict

import openpyxl
from openpyxl.styles import Font, PatternFill


def generate_company_id(company_name: str, excel_path: str = None) -> int:
    """Generate sequential integer company ID based on last entry in Excel file.
    
    Args:
        company_name: Company name (for context, not used in ID generation)
        excel_path: Path to Excel workbook to read last company_id from
    
    Returns:
        Next integer company ID (last_id + 1, or 1 if no previous entries)
    """
    last_id = 0
    
    # Try to read the last company ID from Excel file
    if excel_path and Path(excel_path).exists():
        try:
            wb = openpyxl.load_workbook(excel_path, data_only=True)
            
            # Check consolidated sheet first (most reliable)
            if "consolidated" in wb.sheetnames:
                ws = wb["consolidated"]
                company_id_col = None
                
                # Find company_id column header
                for col_idx, cell in enumerate(ws[1], start=1):
                    if cell.value and cell.value.lower() == "company_id":
                        company_id_col = col_idx
                        break
                
                # Read from bottom up to find last numeric company_id
                if company_id_col:
                    for row in range(ws.max_row, 1, -1):
                        cell_value = ws.cell(row=row, column=company_id_col).value
                        if cell_value and isinstance(cell_value, (int, float)):
                            last_id = int(cell_value)
                            break
                        elif cell_value and isinstance(cell_value, str):
                            try:
                                last_id = int(cell_value)
                                break
                            except ValueError:
                                continue
            
            # Fallback to llm-model sheet if consolidated didn't work
            if last_id == 0 and "llm-model" in wb.sheetnames:
                ws = wb["llm-model"]
                # company_id is column 1 in llm-model sheet
                for row in range(ws.max_row, 1, -1):
                    cell_value = ws.cell(row=row, column=1).value
                    if cell_value and isinstance(cell_value, (int, float)):
                        last_id = int(cell_value)
                        break
                    elif cell_value and isinstance(cell_value, str):
                        try:
                            last_id = int(cell_value)
                            break
                        except ValueError:
                            continue
            
            wb.close()
        except Exception as e:
            print(f"⚠ Could not read last company ID from Excel: {e}. Starting from ID 1.")
            last_id = 0
    
    # Return next ID (last_id + 1)
    next_id = last_id + 1
    return next_id


def to_snake_case(text: str) -> str:
    """Convert field name to snake_case."""
    # Handle special cases first
    text = text.replace("R&D", "r_and_d")
    text = text.replace("AI/ML", "ai_ml")
    
    # Replace spaces and special chars with underscore
    text = re.sub(r'[^\w\s]', '', text)
    text = re.sub(r'\s+', '_', text)
    
    # Convert to lowercase
    text = text.lower()
    
    # Remove duplicate underscores
    text = re.sub(r'_+', '_', text)
    
    return text.strip('_')


def map_field_to_column(field_name: str, column_headers: list) -> str | None:
    """Map a field name to Excel column header."""
    snake_field = to_snake_case(field_name)
    
    # Try exact match first
    if snake_field in column_headers:
        return snake_field
    
    # Try partial matches
    for header in column_headers:
        if snake_field in header or header in snake_field:
            return header
    
    return None


def flatten_value(value: Any, delimiter: str = ";") -> Any:
    """Flatten multi-value fields using delimiter.
    
    Args:
        value: The value to flatten
        delimiter: The delimiter to use for flattening (default: ";")
    
    Returns:
        Flattened value as string, or original if empty
    """
    if value is None:
        return ""
    
    if isinstance(value, list):
        # Flatten list items, filtering empty ones
        items = []
        for item in value:
            if isinstance(item, dict):
                items.append(str(item))
            elif isinstance(item, (str, int, float)):
                str_item = str(item).strip()
                if str_item:
                    items.append(str_item)
        return delimiter.join(items) if items else ""
    
    if isinstance(value, dict):
        return str(value)
    
    if isinstance(value, str):
        return value.strip()
    
    return str(value) if value else ""


def format_value(value: Any) -> Any:
    """Format value for Excel cell."""
    if value is None:
        return ""
    if isinstance(value, list):
        # Use semicolon delimiter for multiple values
        items = []
        for v in value:
            if v is not None:
                items.append(str(v).strip())
        return ";".join(items) if items else ""
    if isinstance(value, dict):
        return str(value)
    return value


def write_to_excel(
    result: Dict[str, Any],
    company_name: str = "Unknown",
    excel_path: str = "C:\\Users\\nnand\\Desktop\\langgraph\\output.xlsx",
) -> None:
    """Write LLM results to Excel workbook with proper data ingestion.
    
    Args:
        result: Consolidated result dictionary with 'consolidated', 'records', 'errors'
        company_name: The company name to use for ID generation and tracking
        excel_path: Path to Excel workbook
    """
    wb = openpyxl.load_workbook(excel_path)
    
    # Generate company ID (sequential integer based on last entry)
    company_id = generate_company_id(company_name, excel_path)
    
    records = result.get("records", {})
    errors = result.get("errors", {})
    consolidated_data = result.get("consolidated", {})
    
    # Provider sheet mapping
    provider_sheets = {
        "groq": "Groq",
        "gemini": "gemini",
        "openrouter": "openrouter",
    }
    
    # ========== HELPER FUNCTION: Match field to column ==========
    def find_matching_column(field_name: str, available_columns: list) -> str | None:
        """Find matching column header for a field name."""
        if not field_name or field_name.startswith("_"):
            return None
        
        snake_field = to_snake_case(field_name)
        
        # Try exact match first
        if snake_field in available_columns:
            return snake_field
        
        # Try partial matches (field contains column or vice versa)
        for col in available_columns:
            if snake_field in col or col in snake_field:
                return col
        
        return None
    
    # ========== WRITE PROVIDER SHEETS ==========
    for provider_key, sheet_name in provider_sheets.items():
        if sheet_name not in wb.sheetnames:
            continue
        
        ws = wb[sheet_name]
        provider_data = records.get(provider_key, {})
        
        # Skip if provider has error or no data
        if not provider_data or provider_data.get("_error"):
            continue
        
        # Get column headers from first row (skip empty ones)
        headers = []
        for cell in ws[1]:
            if cell.value:
                headers.append(cell.value)
        
        # Find next empty row
        next_row = ws.max_row + 1
        
        # Create a map of snake_case fields to their original values
        field_map = {}
        for field_name, value in provider_data.items():
            if not field_name.startswith("_"):
                snake_field = to_snake_case(field_name)
                field_map[snake_field] = value
        
        # Write data row-by-row, header-by-header
        for col_idx, header in enumerate(headers, start=1):
            # Handle company_id column
            if header == "company_id":
                ws.cell(row=next_row, column=col_idx, value=company_id)
                continue
            
            # Try to find matching field for this column
            cell_value = ""
            if header in field_map:
                cell_value = flatten_value(field_map[header], delimiter=";")
            
            # Write the cell value if not empty
            if cell_value != "":
                ws.cell(row=next_row, column=col_idx, value=cell_value)
    
    # ========== WRITE CONSOLIDATED SHEET ==========
    if "consolidated" in wb.sheetnames:
        ws = wb["consolidated"]
        
        # Get column headers from first row
        headers = []
        for cell in ws[1]:
            if cell.value:
                headers.append(cell.value)
        
        # Find next empty row
        next_row = ws.max_row + 1
        
        # Create a map of snake_case fields to their original values
        field_map = {}
        for field_name, value in consolidated_data.items():
            if not field_name.startswith("_"):
                snake_field = to_snake_case(field_name)
                field_map[snake_field] = value
        
        # Write consolidated data row-by-row
        for col_idx, header in enumerate(headers, start=1):
            # Handle company_id column
            if header == "company_id":
                ws.cell(row=next_row, column=col_idx, value=company_id)
                continue
            
            # Try to find matching field for this column
            cell_value = ""
            if header in field_map:
                cell_value = flatten_value(field_map[header], delimiter=";")
            
            # Write the cell value if not empty
            if cell_value != "":
                ws.cell(row=next_row, column=col_idx, value=cell_value)
    
    # ========== WRITE LLM-MODEL SHEET ==========
    if "llm-model" in wb.sheetnames:
        ws = wb["llm-model"]
        next_row = ws.max_row + 1
        
        # Define column positions (1-indexed)
        col_positions = {
            "company_id": 1,
            "company_name": 2,
            "groq_model": 3,
            "groq_result": 4,
            "gemini_model": 5,
            "gemini_result": 6,
            "openrouter_model": 7,
            "openrouter_result": 8,
        }
        
        # Write company_id  (once for the row)
        ws.cell(row=next_row, column=col_positions["company_id"], value=company_id)
        
        # Write company_name (once for the row)
        ws.cell(row=next_row, column=col_positions["company_name"], value=company_name)
        
        # Write provider info: model and result for each
        for provider_key in ["groq", "gemini", "openrouter"]:
            provider_data = records.get(provider_key, {})
            has_error = provider_key in errors or provider_data.get("_error")
            model_used = provider_data.get("_model_used", "unknown")
            
            # Model column
            model_col_key = f"{provider_key}_model"
            if model_col_key in col_positions:
                ws.cell(row=next_row, column=col_positions[model_col_key], value=model_used)
            
            # Result column with visual indicator
            result_col_key = f"{provider_key}_result"
            if result_col_key in col_positions:
                result_col = col_positions[result_col_key]
                if has_error:
                    # Red X for failure
                    cell = ws.cell(row=next_row, column=result_col, value="✗")
                    cell.font = Font(color="FF0000", bold=True, size=14)
                    cell.fill = PatternFill(start_color="FFCCCC", end_color="FFCCCC", fill_type="solid")
                else:
                    # Green checkmark for success
                    cell = ws.cell(row=next_row, column=result_col, value="✓")
                    cell.font = Font(color="008000", bold=True, size=14)
                    cell.fill = PatternFill(start_color="CCFFCC", end_color="CCFFCC", fill_type="solid")
    
    # Save workbook
    wb.save(excel_path)
    print(f"✓ Results written to {excel_path} (Company ID: {company_id})")
