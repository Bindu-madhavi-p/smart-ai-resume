import os
import pdfplumber
from docx import Document

def extract_text_from_pdf(pdf_path):
    text = ''
    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text()
            if page_text:
                text += page_text + '\n'
    return text

def extract_text_from_docx(docx_path):
    doc = Document(docx_path)
    text = '\n'.join([para.text for para in doc.paragraphs if para.text.strip() != ''])
    return text

def extract_text_from_doc(doc_path):
    """
    Simple fallback to read .doc files as text.
    May not extract formatting, but gets plain text content.
    """
    try:
        with open(doc_path, 'rb') as f:
            data = f.read()
        # decode as ascii ignoring errors
        text = data.decode('utf-8', errors='ignore')
        return text
    except Exception as e:
        return f"Could not extract text: {e}"

def extract_text_from_file(file_path):
    ext = file_path.rsplit('.', 1)[1].lower()
    if ext == 'pdf':
        return extract_text_from_pdf(file_path)
    elif ext == 'docx':
        return extract_text_from_docx(file_path)
    elif ext == 'doc':
        return extract_text_from_doc(file_path)
    else:
        raise ValueError("Unsupported file type. Supported: PDF, DOC, DOCX")
