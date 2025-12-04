# NY Labor & Employment Law Document Generator

A Python tool and REST API for generating legal documents from templates for New York employment and labor law practice.

## Features

- **6 Professional Templates**: Federal complaints, answers, motions, FLSA collective actions, EEOC charges
- **Multiple Output Formats**: Text, Markdown, HTML, JSON
- **REST API**: Easy integration with web services
- **CLI Tool**: Command-line interface for local use
- **Python Library**: Import and use in your own applications

## Available Templates

| Template | Description | Aliases |
|----------|-------------|---------|
| Federal Employment Complaint | Title VII/ADA/ADEA discrimination | `complaint`, `federal_complaint` |
| Answer & Affirmative Defenses | 13 common employment defenses | `answer`, `affirmative_defenses` |
| Motion for Summary Judgment | Rule 56 with McDonnell Douglas framework | `summary_judgment`, `msj` |
| Motion to Compel | Rule 37 discovery motion | `motion_to_compel`, `compel` |
| FLSA Collective Action | Wage/hour collective action complaint | `flsa`, `collective_action`, `wage_hour` |
| EEOC Charge | Charge of Discrimination form | `eeoc`, `eeoc_charge`, `charge` |

## Installation

```bash
git clone https://github.com/Schulman-Coaching/ny-labor-law-docs.git
cd ny-labor-law-docs
pip install -r requirements.txt
```

## Usage

### Command Line

```bash
# List available templates
python document_generator.py --list

# Get template info and required fields
python document_generator.py --info complaint

# Generate a document
python document_generator.py --template eeoc \
  --field "PLAINTIFF NAME=John Doe" \
  --field "DEFENDANT COMPANY NAME=Acme Corp" \
  --format markdown \
  --output charge.md

# Generate from JSON file
python document_generator.py --template complaint \
  --fields-file case_data.json \
  --output complaint.html \
  --format html
```

### Python API

```python
from document_generator import DocumentGenerator, OutputFormat

gen = DocumentGenerator()

# List templates
templates = gen.list_templates()

# Get required fields
fields = gen.get_template_fields("complaint")

# Generate document
doc = gen.generate(
    "complaint",
    {
        "PLAINTIFF NAME": "Jane Doe",
        "DEFENDANT COMPANY NAME": "BigCorp Inc.",
        "JOB TITLE": "Senior Manager"
    },
    OutputFormat.HTML
)

# Export to file
gen.export(doc, "complaint.html")
```

### REST API

```bash
# Start the server
python app.py

# Or with gunicorn
gunicorn app:app
```

#### Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/templates` | List all templates |
| GET | `/api/templates/{name}` | Get template info |
| POST | `/api/generate` | Generate a document |
| POST | `/api/validate` | Validate fields |
| GET | `/health` | Health check |

#### Example API Call

```bash
curl -X POST http://localhost:5000/api/generate \
  -H "Content-Type: application/json" \
  -d '{
    "template": "eeoc",
    "format": "markdown",
    "fields": {
      "PLAINTIFF NAME": "John Doe",
      "DEFENDANT COMPANY NAME": "Acme Corp"
    }
  }'
```

## Deployment

### Heroku

```bash
heroku create your-app-name
git push heroku main
```

### Local Development

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Run development server
python app.py
```

## Project Structure

```
ny-labor-law-docs/
├── document_generator.py   # Core document generator
├── app.py                  # Flask web application
├── requirements.txt        # Python dependencies
├── Procfile               # Heroku process file
├── runtime.txt            # Python version
└── templates New York employment and labor law practice/
    ├── Template_1_Federal_Employment_Complaint.csv
    ├── Template_2_Answer_Affirmative_Defenses.csv
    ├── Template_4_Motion_Summary_Judgment.csv
    ├── Template_5_Motion_to_Compel.csv
    ├── Template_6_FLSA_Collective_Action.csv
    ├── Template_7_EEOC_Charge.csv
    └── README_INSTRUCTIONS.txt
```

## Disclaimer

These templates are provided for informational purposes only and do not constitute legal advice. Each case is unique and requires careful analysis of facts and law. Templates should be adapted to specific case circumstances and reviewed by qualified legal counsel.

## License

MIT License
