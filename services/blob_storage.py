import os
import json
import uuid
from datetime import datetime
from azure.storage.blob import BlobServiceClient
from dotenv import load_dotenv

load_dotenv()

def get_client():
    connection_string = os.getenv("AZURE_STORAGE_CONNECTION_STRING")
    return BlobServiceClient.from_connection_string(connection_string)

def save_result(extracted_fields, enrichment, filename):
    client = get_client()
    container = os.getenv("AZURE_STORAGE_CONTAINER")

    document_id = str(uuid.uuid4())

    result = {
        "document_id": document_id,
        "original_filename": filename,
        "processed_at": datetime.utcnow().isoformat(),
        "extracted_fields": extracted_fields,
        "enrichment": enrichment
    }

    blob_name = f"{document_id}.json"
    blob_client = client.get_blob_client(container=container, blob=blob_name)
    blob_client.upload_blob(
        json.dumps(result, indent=2),
        overwrite=True
    )

    return document_id, result

def get_result(document_id):
    client = get_client()
    container = os.getenv("AZURE_STORAGE_CONTAINER")

    blob_name = f"{document_id}.json"
    blob_client = client.get_blob_client(container=container, blob=blob_name)

    data = blob_client.download_blob().readall()
    return json.loads(data)
  