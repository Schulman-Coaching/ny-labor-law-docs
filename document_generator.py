#!/usr/bin/env python3
"""
NY Labor & Employment Law Document Generator

A tool for generating legal documents based on CSV templates.
Designed to be integrated with other tools (CLI, API, MCP servers, etc.)

Usage:
    # As a standalone CLI tool
    python document_generator.py --template complaint --output my_complaint.txt

    # As an importable module
    from document_generator import DocumentGenerator
    gen = DocumentGenerator()
    doc = gen.generate("complaint", {"PLAINTIFF NAME": "John Doe", ...})
"""

import csv
import json
import re
import os
from pathlib import Path
from typing import Dict, List, Optional, Union, Any
from dataclasses import dataclass, field
from enum import Enum
from abc import ABC, abstractmethod


class OutputFormat(Enum):
    """Supported output formats for generated documents."""
    TEXT = "text"
    MARKDOWN = "markdown"
    HTML = "html"
    JSON = "json"


@dataclass
class TemplateSection:
    """Represents a single section of a legal document template."""
    name: str
    content: str
    placeholders: List[str] = field(default_factory=list)

    def __post_init__(self):
        """Extract placeholders from content after initialization."""
        self.placeholders = self._extract_placeholders()

    def _extract_placeholders(self) -> List[str]:
        """Extract all placeholder patterns from the content."""
        patterns = []
        # Match [PLACEHOLDER_NAME] patterns
        bracket_matches = re.findall(r'\[([^\[\]]+)\]', self.content)
        for match in bracket_matches:
            # Skip options like "SELECT ONE: a/b/c" but capture the whole thing
            patterns.append(match)
        return patterns


@dataclass
class Template:
    """Represents a complete legal document template."""
    name: str
    filename: str
    description: str
    sections: List[TemplateSection] = field(default_factory=list)

    @property
    def all_placeholders(self) -> List[str]:
        """Get all unique placeholders across all sections."""
        placeholders = []
        for section in self.sections:
            placeholders.extend(section.placeholders)
        return list(set(placeholders))

    @property
    def required_fields(self) -> List[str]:
        """Get placeholders that appear to be required fields."""
        required = []
        for p in self.all_placeholders:
            # Skip conditional/optional markers
            if not any(marker in p.upper() for marker in ['IF APPLICABLE', 'SELECT ONE', 'OPTIONAL']):
                # Extract the main field name
                if ':' not in p:
                    required.append(p)
        return list(set(required))


class TemplateLoader:
    """Loads and parses CSV templates from the templates directory."""

    def __init__(self, templates_dir: Optional[str] = None):
        """Initialize the template loader with a templates directory."""
        if templates_dir is None:
            # Default to the templates directory relative to this script
            base_dir = Path(__file__).parent
            templates_dir = base_dir / "templates New York employment and labor law practice"
        self.templates_dir = Path(templates_dir)
        self._template_cache: Dict[str, Template] = {}
        self._template_map = self._build_template_map()

    def _build_template_map(self) -> Dict[str, str]:
        """Build a mapping of short names to full template filenames."""
        template_map = {
            "complaint": "Template_1_Federal_Employment_Complaint.csv",
            "federal_complaint": "Template_1_Federal_Employment_Complaint.csv",
            "answer": "Template_2_Answer_Affirmative_Defenses.csv",
            "affirmative_defenses": "Template_2_Answer_Affirmative_Defenses.csv",
            "summary_judgment": "Template_4_Motion_Summary_Judgment.csv",
            "msj": "Template_4_Motion_Summary_Judgment.csv",
            "motion_to_compel": "Template_5_Motion_to_Compel.csv",
            "compel": "Template_5_Motion_to_Compel.csv",
            "flsa": "Template_6_FLSA_Collective_Action.csv",
            "collective_action": "Template_6_FLSA_Collective_Action.csv",
            "wage_hour": "Template_6_FLSA_Collective_Action.csv",
            "eeoc": "Template_7_EEOC_Charge.csv",
            "eeoc_charge": "Template_7_EEOC_Charge.csv",
            "charge": "Template_7_EEOC_Charge.csv",
        }
        return template_map

    def get_template_path(self, template_name: str) -> Path:
        """Resolve a template name to its full file path."""
        # Check if it's a short name
        if template_name.lower() in self._template_map:
            filename = self._template_map[template_name.lower()]
        elif template_name.endswith('.csv'):
            filename = template_name
        else:
            filename = f"{template_name}.csv"

        return self.templates_dir / filename

    def load_template(self, template_name: str) -> Template:
        """Load and parse a template by name."""
        if template_name in self._template_cache:
            return self._template_cache[template_name]

        path = self.get_template_path(template_name)
        if not path.exists():
            raise FileNotFoundError(f"Template not found: {path}")

        sections = []
        description = ""

        with open(path, 'r', encoding='utf-8') as f:
            reader = csv.reader(f)
            header = next(reader, None)  # Skip header row

            for row in reader:
                if len(row) >= 2:
                    section_name = row[0].strip()
                    content = row[1].strip() if len(row) > 1 else ""

                    # Handle multi-line content (CSV preserves newlines)
                    if section_name:
                        sections.append(TemplateSection(
                            name=section_name,
                            content=content
                        ))
                        if not description and "NATURE" in section_name.upper():
                            description = content[:200] + "..." if len(content) > 200 else content

        # Generate description from first meaningful section if not found
        if not description and sections:
            for section in sections:
                if section.content and len(section.content) > 20:
                    description = section.content[:200] + "..." if len(section.content) > 200 else section.content
                    break

        template = Template(
            name=template_name,
            filename=path.name,
            description=description,
            sections=sections
        )

        self._template_cache[template_name] = template
        return template

    def list_templates(self) -> List[Dict[str, str]]:
        """List all available templates with their short names."""
        templates = []
        seen_files = set()

        for short_name, filename in self._template_map.items():
            if filename not in seen_files:
                seen_files.add(filename)
                path = self.templates_dir / filename
                if path.exists():
                    templates.append({
                        "name": short_name,
                        "filename": filename,
                        "aliases": [k for k, v in self._template_map.items() if v == filename]
                    })

        return templates


class DocumentFormatter(ABC):
    """Abstract base class for document formatters."""

    @abstractmethod
    def format(self, sections: List[TemplateSection], metadata: Dict[str, Any]) -> str:
        """Format the document sections into the target format."""
        pass


class TextFormatter(DocumentFormatter):
    """Formats documents as plain text."""

    def format(self, sections: List[TemplateSection], metadata: Dict[str, Any]) -> str:
        output = []
        for section in sections:
            if section.name:
                output.append(f"\n{'=' * 60}")
                output.append(section.name)
                output.append('=' * 60)
            if section.content:
                output.append(section.content)
            output.append("")
        return "\n".join(output)


class MarkdownFormatter(DocumentFormatter):
    """Formats documents as Markdown."""

    def format(self, sections: List[TemplateSection], metadata: Dict[str, Any]) -> str:
        output = []

        # Add metadata header
        if metadata.get("title"):
            output.append(f"# {metadata['title']}")
            output.append("")

        for section in sections:
            if section.name:
                # Determine heading level based on section name patterns
                if any(x in section.name.upper() for x in ["CAPTION", "COUNT", "PRAYER"]):
                    output.append(f"## {section.name}")
                else:
                    output.append(f"### {section.name}")
                output.append("")
            if section.content:
                output.append(section.content)
                output.append("")

        return "\n".join(output)


class HTMLFormatter(DocumentFormatter):
    """Formats documents as HTML."""

    def format(self, sections: List[TemplateSection], metadata: Dict[str, Any]) -> str:
        output = ['<!DOCTYPE html>', '<html>', '<head>',
                  '<meta charset="UTF-8">',
                  f'<title>{metadata.get("title", "Legal Document")}</title>',
                  '<style>',
                  'body { font-family: "Times New Roman", serif; max-width: 8.5in; margin: 1in auto; line-height: 1.5; }',
                  'h1 { text-align: center; }',
                  'h2 { border-bottom: 1px solid #000; }',
                  '.section { margin-bottom: 1.5em; }',
                  '.placeholder { background-color: #ffffcc; padding: 0 4px; }',
                  '</style>',
                  '</head>', '<body>']

        for section in sections:
            output.append('<div class="section">')
            if section.name:
                output.append(f'<h2>{self._escape(section.name)}</h2>')
            if section.content:
                # Convert placeholders to highlighted spans
                content = self._escape(section.content)
                content = re.sub(
                    r'\[([^\]]+)\]',
                    r'<span class="placeholder">[\1]</span>',
                    content
                )
                # Convert newlines to paragraphs
                paragraphs = content.split('\n\n')
                for para in paragraphs:
                    if para.strip():
                        output.append(f'<p>{para.replace(chr(10), "<br>")}</p>')
            output.append('</div>')

        output.extend(['</body>', '</html>'])
        return "\n".join(output)

    def _escape(self, text: str) -> str:
        """Escape HTML special characters."""
        return (text
                .replace('&', '&amp;')
                .replace('<', '&lt;')
                .replace('>', '&gt;')
                .replace('"', '&quot;'))


class JSONFormatter(DocumentFormatter):
    """Formats documents as JSON for API integration."""

    def format(self, sections: List[TemplateSection], metadata: Dict[str, Any]) -> str:
        data = {
            "metadata": metadata,
            "sections": [
                {
                    "name": s.name,
                    "content": s.content,
                    "placeholders": s.placeholders
                }
                for s in sections
            ]
        }
        return json.dumps(data, indent=2)


class DocumentGenerator:
    """
    Main document generator class.

    This is the primary interface for generating legal documents.
    It can be used standalone or integrated with other tools.

    Example usage:
        gen = DocumentGenerator()

        # List available templates
        templates = gen.list_templates()

        # Get required fields for a template
        fields = gen.get_template_fields("complaint")

        # Generate a document
        doc = gen.generate("complaint", {
            "PLAINTIFF NAME": "John Doe",
            "DEFENDANT COMPANY NAME": "Acme Corp",
            ...
        })

        # Export to different formats
        gen.export(doc, "complaint.html", format=OutputFormat.HTML)
    """

    def __init__(self, templates_dir: Optional[str] = None):
        """Initialize the document generator."""
        self.loader = TemplateLoader(templates_dir)
        self.formatters: Dict[OutputFormat, DocumentFormatter] = {
            OutputFormat.TEXT: TextFormatter(),
            OutputFormat.MARKDOWN: MarkdownFormatter(),
            OutputFormat.HTML: HTMLFormatter(),
            OutputFormat.JSON: JSONFormatter(),
        }

    def list_templates(self) -> List[Dict[str, str]]:
        """List all available templates."""
        return self.loader.list_templates()

    def get_template_fields(self, template_name: str) -> Dict[str, List[str]]:
        """
        Get all placeholders/fields for a template.

        Returns a dict with 'required' and 'all' placeholder lists.
        """
        template = self.loader.load_template(template_name)
        return {
            "required": template.required_fields,
            "all": template.all_placeholders
        }

    def get_template_info(self, template_name: str) -> Dict[str, Any]:
        """Get detailed information about a template."""
        template = self.loader.load_template(template_name)
        return {
            "name": template.name,
            "filename": template.filename,
            "description": template.description,
            "section_count": len(template.sections),
            "sections": [s.name for s in template.sections],
            "required_fields": template.required_fields,
            "all_placeholders": template.all_placeholders
        }

    def generate(
        self,
        template_name: str,
        field_values: Optional[Dict[str, str]] = None,
        output_format: OutputFormat = OutputFormat.TEXT,
        metadata: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Generate a document from a template.

        Args:
            template_name: Name or alias of the template to use
            field_values: Dictionary mapping placeholder names to values
            output_format: Desired output format (TEXT, MARKDOWN, HTML, JSON)
            metadata: Additional metadata to include in the output

        Returns:
            The generated document as a string
        """
        template = self.loader.load_template(template_name)
        field_values = field_values or {}
        metadata = metadata or {}
        metadata.setdefault("title", template.name.replace("_", " ").title())
        metadata.setdefault("template", template.filename)

        # Process sections and replace placeholders
        processed_sections = []
        for section in template.sections:
            new_content = section.content

            # Replace provided field values
            for placeholder, value in field_values.items():
                # Match both [PLACEHOLDER] and the raw placeholder text
                pattern = re.escape(f"[{placeholder}]")
                new_content = re.sub(pattern, value, new_content, flags=re.IGNORECASE)

            processed_sections.append(TemplateSection(
                name=section.name,
                content=new_content
            ))

        # Format output
        formatter = self.formatters.get(output_format, self.formatters[OutputFormat.TEXT])
        return formatter.format(processed_sections, metadata)

    def export(
        self,
        content: str,
        output_path: str,
        encoding: str = 'utf-8'
    ) -> str:
        """
        Export generated content to a file.

        Args:
            content: The generated document content
            output_path: Path to write the file
            encoding: File encoding (default: utf-8)

        Returns:
            The absolute path of the created file
        """
        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding=encoding)
        return str(path.absolute())

    def validate_fields(
        self,
        template_name: str,
        field_values: Dict[str, str]
    ) -> Dict[str, List[str]]:
        """
        Validate that required fields are provided.

        Returns a dict with 'missing' and 'extra' field lists.
        """
        template = self.loader.load_template(template_name)
        provided = set(field_values.keys())
        required = set(template.required_fields)

        # Normalize for comparison (case-insensitive)
        provided_lower = {p.lower() for p in provided}
        required_lower = {r.lower() for r in required}

        missing = [r for r in required if r.lower() not in provided_lower]
        extra = [p for p in provided if p.lower() not in required_lower]

        return {
            "missing": missing,
            "extra": extra,
            "valid": len(missing) == 0
        }


# Integration helpers for use with other tools

class DocumentGeneratorAPI:
    """
    API wrapper for integration with web services, MCP servers, etc.

    All methods return JSON-serializable dictionaries.
    """

    def __init__(self, templates_dir: Optional[str] = None):
        self.generator = DocumentGenerator(templates_dir)

    def list_templates(self) -> Dict[str, Any]:
        """List available templates."""
        return {
            "success": True,
            "templates": self.generator.list_templates()
        }

    def get_template(self, template_name: str) -> Dict[str, Any]:
        """Get template information."""
        try:
            info = self.generator.get_template_info(template_name)
            return {"success": True, "template": info}
        except FileNotFoundError as e:
            return {"success": False, "error": str(e)}

    def generate(
        self,
        template_name: str,
        fields: Dict[str, str],
        format: str = "text"
    ) -> Dict[str, Any]:
        """Generate a document."""
        try:
            output_format = OutputFormat(format.lower())
        except ValueError:
            return {
                "success": False,
                "error": f"Invalid format: {format}. Use: text, markdown, html, json"
            }

        try:
            document = self.generator.generate(
                template_name,
                fields,
                output_format
            )
            return {
                "success": True,
                "document": document,
                "format": format
            }
        except FileNotFoundError as e:
            return {"success": False, "error": str(e)}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def validate(
        self,
        template_name: str,
        fields: Dict[str, str]
    ) -> Dict[str, Any]:
        """Validate fields for a template."""
        try:
            result = self.generator.validate_fields(template_name, fields)
            return {"success": True, **result}
        except FileNotFoundError as e:
            return {"success": False, "error": str(e)}


def create_cli():
    """Create and return the CLI argument parser."""
    import argparse

    parser = argparse.ArgumentParser(
        description="NY Labor & Employment Law Document Generator",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  List templates:
    python document_generator.py --list

  Show template info:
    python document_generator.py --info complaint

  Generate with placeholders shown:
    python document_generator.py --template complaint --output draft.txt

  Generate with field values:
    python document_generator.py --template complaint \\
      --field "PLAINTIFF NAME=John Doe" \\
      --field "DEFENDANT COMPANY NAME=Acme Corp" \\
      --output complaint.md --format markdown

  Generate from JSON fields file:
    python document_generator.py --template complaint \\
      --fields-file case_data.json \\
      --output complaint.html --format html
        """
    )

    parser.add_argument('--list', '-l', action='store_true',
                        help='List all available templates')
    parser.add_argument('--info', '-i', metavar='TEMPLATE',
                        help='Show detailed info about a template')
    parser.add_argument('--template', '-t', metavar='NAME',
                        help='Template to use for generation')
    parser.add_argument('--field', '-f', action='append', metavar='KEY=VALUE',
                        help='Field value (can be used multiple times)')
    parser.add_argument('--fields-file', '-F', metavar='FILE',
                        help='JSON file containing field values')
    parser.add_argument('--output', '-o', metavar='FILE',
                        help='Output file path')
    parser.add_argument('--format', choices=['text', 'markdown', 'html', 'json'],
                        default='text', help='Output format (default: text)')
    parser.add_argument('--validate', '-v', action='store_true',
                        help='Validate fields without generating')
    parser.add_argument('--templates-dir', metavar='DIR',
                        help='Custom templates directory')

    return parser


def main():
    """Main CLI entry point."""
    parser = create_cli()
    args = parser.parse_args()

    gen = DocumentGenerator(args.templates_dir)

    # List templates
    if args.list:
        templates = gen.list_templates()
        print("Available Templates:")
        print("-" * 60)
        for t in templates:
            print(f"  {t['name']}")
            print(f"    File: {t['filename']}")
            print(f"    Aliases: {', '.join(t['aliases'])}")
            print()
        return 0

    # Show template info
    if args.info:
        try:
            info = gen.get_template_info(args.info)
            print(f"Template: {info['name']}")
            print(f"File: {info['filename']}")
            print(f"Sections: {info['section_count']}")
            print()
            print("Sections:")
            for s in info['sections']:
                print(f"  - {s}")
            print()
            print("Required Fields:")
            for f in sorted(info['required_fields'])[:20]:
                print(f"  - {f}")
            if len(info['required_fields']) > 20:
                print(f"  ... and {len(info['required_fields']) - 20} more")
        except FileNotFoundError as e:
            print(f"Error: {e}")
            return 1
        return 0

    # Generate document
    if args.template:
        # Collect field values
        fields = {}

        if args.fields_file:
            with open(args.fields_file) as f:
                fields = json.load(f)

        if args.field:
            for fv in args.field:
                if '=' in fv:
                    key, value = fv.split('=', 1)
                    fields[key.strip()] = value.strip()

        # Validate only
        if args.validate:
            result = gen.validate_fields(args.template, fields)
            if result['valid']:
                print("All required fields provided.")
            else:
                print("Missing required fields:")
                for f in result['missing']:
                    print(f"  - {f}")
            if result['extra']:
                print("\nExtra fields provided:")
                for f in result['extra']:
                    print(f"  - {f}")
            return 0 if result['valid'] else 1

        # Generate
        try:
            output_format = OutputFormat(args.format)
            document = gen.generate(args.template, fields, output_format)

            if args.output:
                path = gen.export(document, args.output)
                print(f"Document saved to: {path}")
            else:
                print(document)
        except FileNotFoundError as e:
            print(f"Error: {e}")
            return 1

        return 0

    # No action specified
    parser.print_help()
    return 0


if __name__ == "__main__":
    exit(main())
