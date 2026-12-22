import os
import re

def analyze_tender_content(tender):
    """
    Analyzes tender data. If GEMINI_API_KEY is configured, calls Google Gemini.
    Otherwise, gracefully generates a high-quality heuristic analysis.
    Safely handles None values for dates and monetary valuations.
    """
    api_key = os.environ.get('GEMINI_API_KEY', '').strip()
    
    # Pre-format fields safely to avoid NoneType format errors
    if tender.tender_value is not None:
        formatted_value = f"₹ {tender.tender_value:,.2f}"
    else:
        formatted_value = "Not Disclosed (Rate Contract)"

    if tender.closing_date:
        formatted_closing_date = tender.closing_date.strftime('%d-%b-%Y')
    else:
        formatted_closing_date = "Refer to tender notice"

    keywords_list = tender.keywords if tender.keywords else f"{tender.department.lower()}, {tender.category.lower()}, public-procurement"

    # 1. If API Key is present, attempt live Google Gemini API call
    if api_key:
        try:
            import google.generativeai as genai
            genai.configure(api_key=api_key)
            model = genai.GenerativeModel('gemini-1.5-flash')

            prompt = f"""
You are an expert Government Tender Intelligence Analyst.
Analyze the following tender details and provide a structured assessment:

Reference Number: {tender.reference_number}
Title: {tender.title}
Department: {tender.department}
Category: {tender.category}
Organization: {tender.organization or 'N/A'}
Location: {tender.location or 'N/A'}
Estimated Value: {formatted_value}
Closing Date: {formatted_closing_date}
Description: {tender.description or 'N/A'}
Keywords: {keywords_list}

Provide the response in the following format:
### 1. Executive Summary
(Brief summary of what this tender is about in 2-3 sentences)

### 2. Scope & Key Requirements
(Bullet points of expected products, equipment, or services required)

### 3. Critical Timeline & Evaluation
(Review the closing date, estimated budget scale, and vendor preparation advice)

### 4. Suggested Keywords & Tags
(Comma-separated key competencies)

### 5. Match Score & Classification
Score: [Provide a numeric score from 50 to 95 based on clarity and completeness]/100
Classification: [High Priority / Moderate Fit / Needs Review]
"""
            response = model.generate_content(prompt)
            raw_text = response.text

            # Extract numeric score from output using regex
            score_match = re.search(r'Score:\s*(\d{2,3})', raw_text, re.IGNORECASE)
            score = int(score_match.group(1)) if score_match else 85

            return {
                'analysis_text': raw_text,
                'relevance_score': min(max(score, 50), 99),
                'mode': 'Live AI (Google Gemini)'
            }
        except Exception:
            # If live API call fails (rate limit, invalid key, network), fallback seamlessly
            pass

    # 2. Resilient Heuristic Fallback Analysis (Zero crashes during viva / offline demo)
    score = 75
    if tender.tender_value and tender.tender_value > 1000000:
        score += 10
    if tender.description and len(tender.description) > 40:
        score += 5
    if tender.keywords:
        score += 5
    score = min(score, 95)

    classification = "High Priority Opportunity" if score >= 85 else "Moderate Opportunity"

    fallback_text = f"""### 1. Executive Summary
This tender involves procurement and execution of **{tender.title}** under the **{tender.department}** ({tender.category}). Managed by **{tender.organization or 'the designated authority'}**, this contract focuses on delivering specialized solutions in the **{tender.location or 'specified'}** region.

### 2. Scope & Key Requirements
* **Primary Objective:** Supply, deployment, and servicing aligned with {tender.category} domain specifications.
* **Technical Compliance:** Mandatory adherence to public sector quality standards and statutory regulatory compliance.
* **Documentation:** Valid vendor registration, GST compliance, past performance certificates, and bid security.

### 3. Critical Timeline & Commercial Assessment
* **Submission Deadline:** {formatted_closing_date}
* **Estimated Commercial Value:** {formatted_value}
* **Commercial Insight:** Adequate timeline available. Ensure all prerequisite technical documentation and bid guarantees are secured prior to submission.

### 4. Suggested Keywords & Capabilities
{keywords_list}

### 5. Match Score & Classification
Score: {score}/100
Classification: {classification}"""

    return {
        'analysis_text': fallback_text,
        'relevance_score': score,
        'mode': 'Simulated Intelligence Engine'
    }