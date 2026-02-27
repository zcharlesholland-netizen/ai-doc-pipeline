import os
from flask import Flask, request, render_template, jsonify
from werkzeug.utils import secure_filename
from services.document_intelligence import extract_document
from services.openai_service import enrich_document
from services.blob_storage import save_result, get_result
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

ALLOWED_EXTENSIONS = {'pdf', 'png', 'jpg', 'jpeg'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/process', methods=['POST'])
def process():
    if 'file' not in request.files:
        return jsonify({"error": "No file uploaded"}), 400
    
    file = request.files['file']
    
    if file.filename == '':
        return jsonify({"error": "No file selected"}), 400
    
    if not allowed_file(file.filename):
        return jsonify({"error": "File type not allowed. Use PDF, PNG, or JPG"}), 400

    filename = secure_filename(file.filename)
    file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    file.save(file_path)

    try:
        # Step 1: Extract fields with Document Intelligence
        extracted_fields = extract_document(file_path)
        
        if not extracted_fields:
            return jsonify({"error": "No fields could be extracted from this document"}), 400

        # Step 2: Enrich with Azure OpenAI
        enrichment = enrich_document(extracted_fields)

        # Step 3: Save to Blob Storage
        document_id, full_result = save_result(extracted_fields, enrichment, filename)

        return render_template(
            'results.html',
            document_id=document_id,
            filename=filename,
            extracted_fields=extracted_fields,
            enrichment=enrichment
        )

    except Exception as e:
        return jsonify({"error": str(e)}), 500

    finally:
        # Clean up the temp file after processing
        if os.path.exists(file_path):
            os.remove(file_path)

@app.route('/result/<document_id>')
def get_document_result(document_id):
    try:
        result = get_result(document_id)
        return jsonify(result)
    except Exception as e:
        return jsonify({"error": str(e)}), 404

if __name__ == '__main__':
    app.run(debug=True)