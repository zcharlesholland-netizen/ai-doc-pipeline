import os
import json
from openai import AzureOpenAI
from dotenv import load_dotenv

load_dotenv()

def get_client():
    return AzureOpenAI(
        azure_endpoint=os.getenv("AZURE_OPENAI_ENDPOINT"),
        api_key=os.getenv("AZURE_OPENAI_KEY"),
        api_version="2024-02-01"
    )

def enrich_document(extracted_fields):
    client = get_client()
    deployment = os.getenv("AZURE_OPENAI_DEPLOYMENT")

    fields_json = json.dumps(extracted_fields, indent=2)

    prompt = (
        "You are an intelligent document processing assistant for an accounts payable team.\n\n"
        "You have been given structured fields extracted from a document by an AI extraction service.\n"
        "Each field includes a value and a confidence score (0 to 1, where 1 is certain).\n\n"
        "Your job is to analyze these fields and return a JSON object with exactly these keys:\n\n"
        '- "validation": "PASSED" or "FAILED" - does the document data look internally consistent?\n'
        '- "category": the document type and spend category (e.g. "Invoice / Software Services")\n'
        '- "anomalies": a list of strings describing anything suspicious or worth flagging. Empty list if none.\n'
        '- "summary": a 1-2 sentence plain English summary of what this document is\n'
        '- "recommended_action": what the accounts payable team should do next\n'
        '- "confidence_flags": a list of fields that had a confidence score below 0.8\n\n'
        "Extracted fields:\n"
        + fields_json
        + "\n\nReturn only valid JSON. No explanation, no markdown, no code blocks."
    )

    response = client.chat.completions.create(
        model=deployment,
        messages=[
            {
                "role": "system",
                "content": "You are a document analysis assistant. Always respond with valid JSON only."
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        temperature=0.1,
        max_tokens=1000
    )

    raw = response.choices[0].message.content.strip()

    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return {
            "validation": "ERROR",
            "category": "Unknown",
            "anomalies": ["OpenAI response could not be parsed as JSON"],
            "summary": raw,
            "recommended_action": "Manual review required",
            "confidence_flags": []
        }
