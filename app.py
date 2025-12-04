"""
Flask web application for the NY Labor & Employment Law Document Generator.

Provides a REST API and simple web interface for generating legal documents.
"""

from flask import Flask, request, jsonify, render_template_string
from document_generator import DocumentGenerator, DocumentGeneratorAPI, OutputFormat

app = Flask(__name__)
api = DocumentGeneratorAPI()
generator = DocumentGenerator()

# Simple HTML template for the web interface
INDEX_HTML = """
<!DOCTYPE html>
<html>
<head>
    <title>NY Labor & Employment Law Document Generator</title>
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <style>
        * { box-sizing: border-box; }
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            max-width: 900px;
            margin: 0 auto;
            padding: 20px;
            background: #f5f5f5;
        }
        h1 { color: #1a365d; }
        .card {
            background: white;
            border-radius: 8px;
            padding: 20px;
            margin-bottom: 20px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }
        .template-list { display: grid; grid-template-columns: repeat(auto-fill, minmax(250px, 1fr)); gap: 15px; }
        .template-item {
            background: #edf2f7;
            padding: 15px;
            border-radius: 6px;
            border-left: 4px solid #3182ce;
        }
        .template-item h3 { margin: 0 0 8px 0; color: #2d3748; }
        .template-item p { margin: 0; font-size: 0.9em; color: #718096; }
        .endpoint {
            background: #edf2f7;
            padding: 10px 15px;
            border-radius: 4px;
            font-family: monospace;
            margin: 10px 0;
        }
        .method {
            display: inline-block;
            padding: 2px 8px;
            border-radius: 3px;
            font-weight: bold;
            font-size: 0.85em;
            margin-right: 10px;
        }
        .get { background: #c6f6d5; color: #276749; }
        .post { background: #bee3f8; color: #2b6cb0; }
        code { background: #e2e8f0; padding: 2px 6px; border-radius: 3px; }
        pre { background: #2d3748; color: #e2e8f0; padding: 15px; border-radius: 6px; overflow-x: auto; }
    </style>
</head>
<body>
    <h1>NY Labor & Employment Law Document Generator</h1>

    <div class="card">
        <h2>Available Templates</h2>
        <div class="template-list">
            {% for t in templates %}
            <div class="template-item">
                <h3>{{ t.name }}</h3>
                <p>{{ t.filename }}</p>
                <p><small>Aliases: {{ t.aliases | join(', ') }}</small></p>
            </div>
            {% endfor %}
        </div>
    </div>

    <div class="card">
        <h2>API Endpoints</h2>

        <div class="endpoint">
            <span class="method get">GET</span>
            <code>/api/templates</code> - List all templates
        </div>

        <div class="endpoint">
            <span class="method get">GET</span>
            <code>/api/templates/{name}</code> - Get template info and fields
        </div>

        <div class="endpoint">
            <span class="method post">POST</span>
            <code>/api/generate</code> - Generate a document
        </div>
    </div>

    <div class="card">
        <h2>Example Usage</h2>
        <pre>
# List templates
curl {{ request.url_root }}api/templates

# Get template info
curl {{ request.url_root }}api/templates/complaint

# Generate document
curl -X POST {{ request.url_root }}api/generate \\
  -H "Content-Type: application/json" \\
  -d '{
    "template": "eeoc",
    "format": "markdown",
    "fields": {
      "PLAINTIFF NAME": "John Doe",
      "DEFENDANT COMPANY NAME": "Acme Corp"
    }
  }'
        </pre>
    </div>
</body>
</html>
"""


@app.route('/')
def index():
    """Render the home page with template list."""
    templates = generator.list_templates()
    return render_template_string(INDEX_HTML, templates=templates)


@app.route('/api/templates', methods=['GET'])
def list_templates():
    """List all available templates."""
    return jsonify(api.list_templates())


@app.route('/api/templates/<template_name>', methods=['GET'])
def get_template(template_name):
    """Get detailed information about a template."""
    return jsonify(api.get_template(template_name))


@app.route('/api/generate', methods=['POST'])
def generate_document():
    """
    Generate a document from a template.

    Request body:
    {
        "template": "complaint",
        "format": "text|markdown|html|json",
        "fields": {
            "PLAINTIFF NAME": "John Doe",
            ...
        }
    }
    """
    data = request.get_json()

    if not data:
        return jsonify({"success": False, "error": "Request body required"}), 400

    template_name = data.get('template')
    if not template_name:
        return jsonify({"success": False, "error": "Template name required"}), 400

    output_format = data.get('format', 'text')
    fields = data.get('fields', {})

    result = api.generate(template_name, fields, output_format)

    if result['success']:
        return jsonify(result)
    else:
        return jsonify(result), 400


@app.route('/api/validate', methods=['POST'])
def validate_fields():
    """
    Validate fields for a template.

    Request body:
    {
        "template": "complaint",
        "fields": {...}
    }
    """
    data = request.get_json()

    if not data:
        return jsonify({"success": False, "error": "Request body required"}), 400

    template_name = data.get('template')
    if not template_name:
        return jsonify({"success": False, "error": "Template name required"}), 400

    fields = data.get('fields', {})
    result = api.validate(template_name, fields)

    return jsonify(result)


@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint for monitoring."""
    return jsonify({"status": "healthy", "service": "ny-labor-law-docs"})


if __name__ == '__main__':
    import os
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=True)
