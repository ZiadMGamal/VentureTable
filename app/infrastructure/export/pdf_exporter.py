"""PDF Exporter - Jinja2 template to PDF via WeasyPrint."""
import asyncio
from datetime import date, datetime
from typing import Optional

from weasyprint import HTML, CSS
from jinja2 import Environment, FileSystemLoader, select_autoescape
from pathlib import Path

from app.domain.entities import BusinessPlan, Venture, Citation
from app.domain.repository import Repository


# Jinja2 template for the business plan
PLAN_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>{{ venture.name }} - Business Plan</title>
    <style>
        @page {
            size: A4;
            margin: 2.5cm;
            @bottom-center {
                content: "Page " counter(page) " of " counter(pages);
                font-size: 9pt;
                color: #666;
            }
        }

        * { box-sizing: border-box; }

        body {
            font-family: 'Georgia', 'Times New Roman', serif;
            font-size: 11pt;
            line-height: 1.6;
            color: #222;
            background: white;
        }

        /* Cover Page */
        .cover-page {
            text-align: center;
            padding-top: 8cm;
            page-break-after: always;
        }

        .cover-page h1 {
            font-family: 'Helvetica Neue', 'Arial', sans-serif;
            font-weight: 300;
            font-size: 36pt;
            color: #1a1a2e;
            margin-bottom: 0.5em;
            letter-spacing: -1px;
        }

        .cover-page .subtitle {
            font-family: 'Georgia', serif;
            font-size: 14pt;
            color: #555;
            margin-bottom: 3em;
            font-style: italic;
        }

        .cover-page .meta {
            font-family: 'Helvetica Neue', 'Arial', sans-serif;
            font-size: 11pt;
            color: #666;
        }

        .cover-page .meta div {
            margin: 0.5em 0;
        }

        .accent-line {
            width: 60px;
            height: 3px;
            background: #2a9d8f;
            margin: 2em auto;
            border: none;
        }

        /* Document Body */
        .document {
            max-width: none;
        }

        h2 {
            font-family: 'Helvetica Neue', 'Arial', sans-serif;
            font-weight: 500;
            font-size: 18pt;
            color: #1a1a2e;
            border-bottom: 2px solid #2a9d8f;
            padding-bottom: 0.3em;
            margin-top: 2.5em;
            margin-bottom: 1em;
            page-break-after: avoid;
        }

        h3 {
            font-family: 'Helvetica Neue', 'Arial', sans-serif;
            font-weight: 500;
            font-size: 13pt;
            color: #333;
            margin-top: 1.5em;
            margin-bottom: 0.5em;
            page-break-after: avoid;
        }

        p {
            margin: 0.8em 0;
            text-align: justify;
            hyphens: auto;
        }

        /* Tables */
        .data-table {
            width: 100%;
            border-collapse: collapse;
            margin: 1.5em 0;
            font-size: 10pt;
            font-family: 'Helvetica Neue', 'Arial', sans-serif;
        }

        .data-table th,
        .data-table td {
            border: 1px solid #ddd;
            padding: 8px 12px;
            text-align: left;
        }

        .data-table th {
            background: #f5f5f5;
            font-weight: 600;
            color: #333;
        }

        .data-table tr:nth-child(even) td {
            background: #fafafa;
        }

        .data-table caption {
            caption-side: top;
            font-weight: 600;
            margin-bottom: 0.5em;
            font-size: 11pt;
            color: #333;
        }

        /* Figures boxes */
        .figures-box {
            background: #f8f9fa;
            border-left: 4px solid #2a9d8f;
            padding: 1em 1.5em;
            margin: 1.5em 0;
            font-family: 'Helvetica Neue', 'Arial', sans-serif;
            font-size: 10pt;
        }

        .figures-box h4 {
            margin: 0 0 0.8em 0;
            font-size: 11pt;
            color: #1a1a2e;
        }

        .figures-box .figure-row {
            display: flex;
            justify-content: space-between;
            margin: 0.4em 0;
            padding: 0.2em 0;
        }

        .figures-box .figure-label {
            color: #555;
        }

        .figures-box .figure-value {
            font-weight: 600;
            color: #1a1a2e;
        }

        /* Citations */
        .citations {
            margin-top: 2em;
            padding-top: 1em;
            border-top: 1px solid #eee;
            font-size: 9pt;
            color: #666;
        }

        .citations h4 {
            margin: 0 0 0.5em 0;
            font-size: 10pt;
            color: #333;
        }

        .citation-item {
            margin: 0.3em 0;
            padding-left: 1em;
            text-indent: -1em;
        }

        .citation-source {
            font-weight: 600;
        }

        .citation-date {
            color: #888;
        }

        /* Assumption notice */
        .assumption-notice {
            background: #fff8e1;
            border: 1px solid #ffecb3;
            border-radius: 4px;
            padding: 1em;
            margin: 1em 0;
            font-size: 9.5pt;
            color: #5d4e00;
        }

        .assumption-notice strong {
            color: #333;
        }

        /* Header/Footer for content pages */
        .page-header {
            display: none; /* WeasyPrint handles via @page */
        }

        /* Section spacing */
        .section {
            margin-bottom: 2em;
        }

        /* Number formatting */
        .number {
            font-family: 'Helvetica Neue', 'Arial', sans-serif;
            font-variant-numeric: tabular-nums;
        }
    </style>
</head>
<body>
    <!-- Cover Page -->
    <div class="cover-page">
        <h1>Business Plan</h1>
        <div class="subtitle">{{ venture.name }}</div>
        <hr class="accent-line">
        <div class="meta">
            <div><strong>Cuisine:</strong> {{ venture.cuisine }}</div>
            <div><strong>Seats:</strong> {{ venture.seats }}</div>
            <div><strong>Budget:</strong> ${{ venture.budget|format_number }}</div>
            <div><strong>Location:</strong> {{ venture.location_type|title }} - {{ venture.location_value }}</div>
            <div><strong>Generated:</strong> {{ generated_at }}</div>
        </div>
        <div style="margin-top: 4em; font-size: 9pt; color: #999;">
            Prepared by VentureTable — AI Restaurant Launch Advisor<br>
            All figures traceable to cited sources
        </div>
    </div>

    <!-- Document Body -->
    <div class="document">
        {% for section_key, section in sections.items() %}
        <div class="section">
            <h2>{{ section.title }}</h2>

            {% if section.figures and section.figures %}
            <div class="figures-box">
                <h4>Key Figures</h4>
                {% for key, value in section.figures.items() %}
                {% if value is not none and value != '' %}
                <div class="figure-row">
                    <span class="figure-label">{{ key|replace('_', ' ')|title }}</span>
                    <span class="figure-value number">{{ value|format_number }}</span>
                </div>
                {% endif %}
                {% endfor %}
            </div>
            {% endif %}

            <div class="content">
                {{ section.content|safe }}
            </div>

            {% if section.citations %}
            <div class="citations">
                <h4>Sources</h4>
                {% for cite in section.citations %}
                <div class="citation-item">
                    <span class="citation-source">{{ cite.source }}</span>
                    <span class="citation-date"> — As of {{ cite.as_of_date }}</span>
                    {% if cite.url %}
                    <span class="citation-date"> ({{ cite.url }})</span>
                    {% endif %}
                </div>
                {% endfor %}
            </div>
            {% endif %}
        </div>
        {% endfor %}
    </div>
</body>
</html>
"""


def format_number(value):
    """Format numbers with commas."""
    if isinstance(value, (int, float)):
        if isinstance(value, float):
            return f"{value:,.1f}"
        return f"{value:,}"
    if isinstance(value, dict):
        return str(value)
    if isinstance(value, list):
        return ", ".join(str(v) for v in value)
    return str(value)


async def export_plan_to_pdf(plan: BusinessPlan, venture: Venture, repo: Repository) -> bytes:
    """Export business plan to PDF."""
    # Get citations
    citations = await repo.get_citations_by_plan(plan.id)
    citations_by_section = {}
    for cite in citations:
        if cite.section not in citations_by_section:
            citations_by_section[cite.section] = []
        citations_by_section[cite.section].append({
            'source': cite.source,
            'as_of_date': cite.as_of_date.isoformat() if cite.as_of_date else 'N/A',
            'url': cite.url
        })

    # Prepare sections with citations
    sections = plan.get_sections()
    for key, section in sections.items():
        section['citations'] = citations_by_section.get(key, [])

    # Render template
    env = Environment(autoescape=select_autoescape(['html', 'xml']))
    env.filters['format_number'] = format_number
    template = env.from_string(PLAN_TEMPLATE)

    generated_at = plan.completed_at.strftime('%B %d, %Y') if plan.completed_at else datetime.utcnow().strftime('%B %d, %Y')

    html = template.render(
        venture=venture,
        sections=sections,
        generated_at=generated_at
    )

    # Generate PDF
    pdf_bytes = HTML(string=html).write_pdf()

    return pdf_bytes


async def export_plan_to_json(plan: BusinessPlan, venture: Venture, repo: Repository) -> str:
    """Export business plan to JSON."""
    citations = await repo.get_citations_by_plan(plan.id)

    export_data = {
        "plan_id": plan.id,
        "venture_id": plan.venture_id,
        "venture_name": venture.name,
        "generated_at": plan.completed_at.isoformat() if plan.completed_at else plan.created_at.isoformat(),
        "sections": plan.get_sections(),
        "citations": [
            {
                "section": c.section,
                "source": c.source,
                "as_of_date": c.as_of_date.isoformat() if c.as_of_date else None,
                "url": c.url
            }
            for c in citations
        ]
    }

    import json
    return json.dumps(export_data, ensure_ascii=False, indent=2)

