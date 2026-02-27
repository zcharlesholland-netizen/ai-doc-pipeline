# Azure AI Document Processing Pipeline

An end-to-end document intelligence pipeline built on Azure-native services. Upload an invoice or structured document through a web interface — Azure Document Intelligence extracts the fields, Azure OpenAI validates and enriches the data, and the final result is stored as JSON in Azure Blob Storage.

---

## Architecture

![Architecture Diagram](architecture.svg)

---

## Services Used

| Service | Purpose | Why This Service |
|---|---|---|
| Azure Document Intelligence | Extract structured fields from documents | Pre-trained on invoices, receipts, forms — returns labeled fields with confidence scores, not just raw text |
| Azure OpenAI (gpt-4o-mini) | Validate, enrich, and categorize extracted data | Same GPT models but hosted in Azure tenant — required for enterprise data residency and compliance |
| Azure Blob Storage | Persist JSON results by document ID | Schemaless, cheap, and appropriate for variable-structure document results |

---

## Project Structure
```
ai-doc-pipeline/
│
├── app.py                          # Flask app — routing and pipeline orchestration
│
├── services/
│   ├── document_intelligence.py    # Azure Document Intelligence integration
│   ├── openai_service.py           # Azure OpenAI integration and enrichment prompt
│   └── blob_storage.py             # Azure Blob Storage save and retrieve
│
├── templates/
│   ├── index.html                  # File upload interface
│   └── results.html                # Results display page
│
├── static/
│   └── style.css                   # Frontend styling
│
├── .env                            # Azure credentials (not committed)
├── .gitignore
├── requirements.txt
└── README.md
```

---

## Setup Instructions

### Prerequisites
- Python 3.11+
- Azure account with the following resources provisioned:
  - Azure Document Intelligence (Free F0 tier sufficient for development)
  - Azure OpenAI with a gpt-4o-mini deployment
  - Azure Blob Storage account with a container named `document-results`

### 1. Clone the repository
```bash
git clone https://github.com/yourusername/ai-doc-pipeline.git
cd ai-doc-pipeline
```

### 2. Create and activate virtual environment
```bash
python -m venv venv

# Windows
venv\Scripts\activate

# Mac/Linux
source venv/bin/activate
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Configure environment variables
Create a `.env` file in the project root:
```
DOCUMENT_INTELLIGENCE_ENDPOINT=https://your-resource.cognitiveservices.azure.com/
DOCUMENT_INTELLIGENCE_KEY=your_key_here

AZURE_OPENAI_ENDPOINT=https://your-resource.openai.azure.com/
AZURE_OPENAI_KEY=your_key_here
AZURE_OPENAI_DEPLOYMENT=gpt-4o-mini-deploy

AZURE_STORAGE_CONNECTION_STRING=DefaultEndpointsProtocol=https;AccountName=...
AZURE_STORAGE_CONTAINER=document-results
```

### 5. Run the application
```bash
python app.py
```

Navigate to `http://127.0.0.1:5000` in your browser.

---

## How It Works

**1. Document Upload**
The user uploads a PDF, PNG, or JPG through the Flask web interface. Files are temporarily saved to the `uploads/` directory and deleted after processing.

**2. Field Extraction — Azure Document Intelligence**
The document is sent to the `prebuilt-invoice` model in Azure Document Intelligence. This model is pre-trained on millions of real-world invoices and returns structured key-value pairs (vendor name, invoice number, line items, totals, dates, payment terms) along with a confidence score for each field.

**3. AI Enrichment — Azure OpenAI**
The extracted fields are passed to gpt-4o-mini with a structured prompt requesting:
- **Validation** — does the data look internally consistent?
- **Category** — document type and spend classification
- **Anomalies** — anything suspicious or inconsistent
- **Confidence flags** — fields with scores below 0.8
- **Recommended action** — what the AP team should do next

The model is instructed to return strict JSON with `temperature=0.1` for deterministic output.

**4. Result Storage — Azure Blob Storage**
The combined extraction and enrichment result is serialized as JSON and uploaded to Azure Blob Storage using a UUID as the blob name. Results are retrievable at `/result/<document_id>`.

---

## Sample Output
```json
{
  "document_id": "6ee528c9-a9d1-40e0-800f-4d33a8338493",
  "original_filename": "sample_invoice.pdf",
  "processed_at": "2026-02-27T07:14:17.047175",
  "extracted_fields": {
    "VendorName": { "value": "Hartwell Construction LLC", "confidence": 0.89 },
    "InvoiceId": { "value": "INV-2024-0892", "confidence": 0.96 },
    "InvoiceDate": { "value": "2024-11-14", "confidence": 0.94 },
    "DueDate": { "value": "2024-12-14", "confidence": 0.94 },
    "SubTotal": { "value": "$27170.0", "confidence": 0.95 },
    "TotalTax": { "value": "$2173.6", "confidence": 0.94 },
    "InvoiceTotal": { "value": "$28800.2", "confidence": 0.44 },
    "PaymentTerm": { "value": "NET 30", "confidence": 0.94 }
  },
  "enrichment": {
    "validation": "FAILED",
    "category": "Invoice / Construction Services",
    "anomalies": [
      "InvoiceTotal has low confidence score — verify amount before processing",
      "Tax rate of 8% is above standard — confirm vendor location"
    ],
    "summary": "Invoice from Hartwell Construction LLC to Meridian Property Group for foundation and framing work totaling $28,800.20.",
    "recommended_action": "Review invoice amounts and verify tax rate before approving payment.",
    "confidence_flags": ["AmountDue", "BillingAddressRecipient", "InvoiceTotal", "VendorAddress"]
  }
}
```

---

## Key Design Decisions

**Why Azure Document Intelligence over a PDF parser?**
Libraries like pdfplumber extract raw text. Document Intelligence understands document structure — it knows the difference between a vendor name and a customer name, and returns confidence scores per field. This is the difference between reading a document and understanding it.

**Why Azure OpenAI over direct OpenAI API?**
For enterprise use cases, Azure OpenAI keeps data within the customer's Azure tenant. It is SOC 2 compliant and HIPAA-eligible, which is why large organizations require it over the direct API. The models and SDK are identical — only the endpoint and authentication differ.

**Why Blob Storage over a database?**
Document results are variable-structure JSON objects that differ per document type. Blob Storage is cheaper, requires no schema management, and is appropriate for storing and retrieving individual result objects by ID. A relational database would be appropriate if you needed to query across many results.

**Why temperature=0.1 for the enrichment prompt?**
Document validation requires consistent, deterministic output. Low temperature reduces variance in the model's responses and prevents creative interpretations of financial data.

---

## Tech Stack
- Python 3.11
- Flask
- azure-ai-formrecognizer
- openai (Azure-configured)
- azure-storage-blob
- python-dotenv

---

## Azure Services
- Azure Document Intelligence (prebuilt-invoice model)
- Azure OpenAI (gpt-4o-mini, Global Standard deployment)
- Azure Blob Storage (LRS, private container)