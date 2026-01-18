import sys
import io
from pypdf import PdfReader

def extract_pdf_text(pdf_path, max_pages=20):
    try:
        reader = PdfReader(pdf_path)
        text = ""
        pages_to_read = min(max_pages, len(reader.pages))
        for i in range(pages_to_read):
            page_text = reader.pages[i].extract_text()
            text += f"\n--- Page {i+1} ---\n"
            text += page_text + "\n"
        return text
    except Exception as e:
        return f"Error: {str(e)}"

if __name__ == "__main__":
    pdf_file = sys.argv[1] if len(sys.argv) > 1 else "srs report final 1.pdf"
    output = extract_pdf_text(pdf_file)
    # Write to file to avoid encoding issues
    with open("extracted_text.txt", "w", encoding="utf-8") as f:
        f.write(output)
    print(f"Extracted text from {pdf_file} and saved to extracted_text.txt")



