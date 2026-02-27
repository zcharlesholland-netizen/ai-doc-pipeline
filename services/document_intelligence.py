import os
from azure.ai.formrecognizer import DocumentAnalysisClient
from azure.core.credentials import AzureKeyCredential
from dotenv import load_dotenv

load_dotenv()

def get_client():
    endpoint = os.getenv("DOCUMENT_INTELLIGENCE_ENDPOINT")
    key = os.getenv("DOCUMENT_INTELLIGENCE_KEY")
    return DocumentAnalysisClient(endpoint, AzureKeyCredential(key))

def extract_document(file_path):
    client = get_client()
    
    with open(file_path, "rb") as f:
        poller = client.begin_analyze_document("prebuilt-invoice", f)
        result = poller.result()
    
    extracted = {}
    
    if result.documents:
        doc = result.documents[0]
        for field_name, field in doc.fields.items():
            if field.value is not None:
                extracted[field_name] = {
                    "value": str(field.value),
                    "confidence": round(field.confidence, 2) if field.confidence else None
                }
    
    return extracted