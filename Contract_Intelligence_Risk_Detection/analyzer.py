"""
analyzer.py
Core NDA Clause Identification, Reference Comparison, Risk Scoring, and Report Generation.

Supports two clearly distinguished modes:
1. AI Semantic Analysis (OpenAI API with structured JSON output)
2. Offline Keyword & Heuristic Fallback Screening (for offline/no-API-key demos)
"""

import json
import os
import re
from datetime import datetime
from typing import Any

try:
    from openai import OpenAI, AuthenticationError, APIConnectionError, RateLimitError, APIError
    OPENAI_SDK_AVAILABLE = True
except ImportError:
    OPENAI_SDK_AVAILABLE = False

# Transparent Risk Scoring Constants
RISK_POINTS = {
    "Low Risk": 10,
    "Medium Risk": 50,
    "High Risk": 90,
}

MAX_CONTRACT_CHARS = 45000


def load_standard_clauses(standards_path: str = "data/nda_standards.json") -> dict:
    """Loads the predefined standard NDA reference library from JSON."""
    if not os.path.exists(standards_path):
        raise FileNotFoundError(f"Standard NDA reference library not found at: {standards_path}")
    with open(standards_path, "r", encoding="utf-8") as f:
        return json.load(f)


def calculate_risk_score(clause_results: list[dict], standards_list: list[dict]) -> dict:
    """
    Calculates a transparent, weighted 0-100 overall screening risk score.

    Formula:
        Each clause is assigned base points by risk level:
            - Low Risk    = 10 points
            - Medium Risk = 50 points
            - High Risk   = 90 points
        Each point value is multiplied by the clause's baseline importance weight
        (from nda_standards.json) and normalized against the maximum possible weighted
        score (90 * weight) to yield a 0-100 indicator.
    """
    weight_map = {item["id"]: float(item.get("weight", 1.0)) for item in standards_list}

    weighted_sum = 0.0
    max_possible_sum = 0.0

    high_count = 0
    medium_count = 0
    low_count = 0

    present_count = 0
    needs_review_count = 0
    missing_count = 0

    for clause in clause_results:
        cid = clause.get("clause_id", "")
        weight = weight_map.get(cid, 1.0)
        risk = clause.get("risk_level", "Medium Risk")
        status = clause.get("status", "Needs Review")

        if risk == "High Risk":
            high_count += 1
        elif risk == "Medium Risk":
            medium_count += 1
        else:
            low_count += 1

        if status == "Present":
            present_count += 1
        elif status == "Missing / Not Detected":
            missing_count += 1
        else:
            needs_review_count += 1

        points = RISK_POINTS.get(risk, 50)
        weighted_sum += points * weight
        max_possible_sum += 90.0 * weight

    overall_score = round((weighted_sum / max_possible_sum) * 100) if max_possible_sum > 0 else 0
    overall_score = max(0, min(100, overall_score))

    if overall_score <= 30:
        overall_category = "Low Risk"
    elif overall_score <= 64:
        overall_category = "Medium Risk"
    else:
        overall_category = "High Risk"

    formula_note = (
        f"Weighted normalized score across {len(clause_results)} standard NDA clauses "
        f"(Low = 10 pts, Medium = 50 pts, High = 90 pts, scaled by clause importance weights 1.0x–1.2x). "
        f"Thresholds: 0–30 Low Risk, 31–64 Medium Risk, 65–100 High Risk. "
        f"Note: This is a preliminary screening indicator, not a legal probability."
    )

    return {
        "overall_score": overall_score,
        "overall_category": overall_category,
        "clauses_reviewed": len(clause_results),
        "high_risk_count": high_count,
        "medium_risk_count": medium_count,
        "low_risk_count": low_count,
        "present_count": present_count,
        "needs_review_count": needs_review_count,
        "missing_count": missing_count,
        "formula_explanation": formula_note,
    }


def _normalize_clause_outputs(raw_clauses: list[dict], standards_list: list[dict]) -> list[dict]:
    """
    Ensures every standard clause (A through J) is represented cleanly in order
    with valid status and risk_level labels, even if an LLM omits or varies a label.
    """
    by_id = {}
    for item in raw_clauses:
        cid = str(item.get("clause_id", "")).strip().upper()
        if cid:
            by_id[cid] = item

    valid_statuses = {"Present", "Needs Review", "Missing / Not Detected"}
    valid_risks = {"Low Risk", "Medium Risk", "High Risk"}

    normalized = []
    for std in standards_list:
        cid = std["id"]
        found = by_id.get(cid, {})

        status = str(found.get("status", "Missing / Not Detected")).strip()
        if status not in valid_statuses:
            lower_s = status.lower()
            if "present" in lower_s and "not" not in lower_s:
                status = "Present"
            elif "missing" in lower_s or "not detected" in lower_s:
                status = "Missing / Not Detected"
            else:
                status = "Needs Review"

        risk = str(found.get("risk_level", "")).strip()
        if risk not in valid_risks:
            if status == "Missing / Not Detected":
                risk = "High Risk"
            elif status == "Needs Review":
                risk = "Medium Risk"
            else:
                risk = "Low Risk"

        evidence = str(found.get("extracted_evidence") or "").strip()
        if not evidence:
            evidence = (
                "No matching clause wording detected in the uploaded document."
                if status == "Missing / Not Detected"
                else "Clause topic referenced in contract text."
            )

        normalized.append({
            "clause_id": cid,
            "clause_name": std["name"],
            "status": status,
            "risk_level": risk,
            "extracted_evidence": evidence,
            "standard_baseline": std["standard_description"],
            "expected_purpose": std["expected_purpose"],
            "difference_explanation": str(
                found.get("difference_explanation")
                or (
                    "This standard NDA clause was not found in the contract."
                    if status == "Missing / Not Detected"
                    else "Clause aligns with expected baseline principles."
                )
            ).strip(),
            "potential_implication": str(
                found.get("potential_implication")
                or (
                    "Absence of this clause leaves a protective gap in the agreement."
                    if status == "Missing / Not Detected"
                    else "Standard mutual protection appears intact."
                )
            ).strip(),
            "suggested_action": str(
                found.get("suggested_action")
                or (
                    f"Insert a balanced '{std['name']}' clause before signing."
                    if status == "Missing / Not Detected"
                    else "Verify party names and specific commercial terms during final review."
                )
            ).strip(),
        })

    return normalized


def analyze_with_openai(
    contract_text: str,
    standards_data: dict,
    api_key: str,
    model: str = "gpt-4o-mini",
) -> dict:
    """
    Performs semantic NDA clause identification, baseline comparison, and risk explanation
    using the OpenAI Chat Completions API with structured JSON output.
    """
    if not OPENAI_SDK_AVAILABLE:
        return {
            "success": False,
            "error": "The 'openai' Python package is not installed. Run: pip install openai",
        }

    if not api_key or not api_key.strip():
        return {
            "success": False,
            "error": "No OpenAI API key provided.",
        }

    standards_list = standards_data.get("clauses", [])
    trimmed_text = contract_text[:MAX_CONTRACT_CHARS]
    was_truncated = len(contract_text) > MAX_CONTRACT_CHARS

    baseline_summary = [
        {
            "clause_id": c["id"],
            "clause_name": c["name"],
            "standard_description": c["standard_description"],
            "expected_purpose": c["expected_purpose"],
            "important_elements": c["important_elements"],
        }
        for c in standards_list
    ]

    system_prompt = (
        "You are an educational legal-tech contract analysis assistant designed to help students "
        "and small businesses perform preliminary screening of Mutual Non-Disclosure Agreements (NDAs). "
        "Analyze the contract semantically against the 10 provided standard NDA clause categories (A through J). "
        "Do NOT flag benign stylistic phrasing differences as risks; evaluate actual meaning, scope, mutuality, "
        "duration, and missing protections. Return strictly valid JSON matching the requested schema."
    )

    user_prompt = f"""Analyze the following NDA contract text against the 10 standard NDA clause baselines below.

STANDARD NDA REFERENCE BASELINE (Categories A to J):
{json.dumps(baseline_summary, indent=2)}

EXTRACTED NDA CONTRACT TEXT:
--- BEGIN CONTRACT TEXT ---
{trimmed_text}
--- END CONTRACT TEXT ---

Return a JSON object with this exact structure:
{{
  "executive_summary": "A clear 3-5 sentence plain-English overview of the NDA, its overall balance, key strengths, and main concerns.",
  "top_review_priorities": [
    "Priority action item 1 in plain English",
    "Priority action item 2 in plain English",
    "Priority action item 3 in plain English"
  ],
  "clauses": [
    {{
      "clause_id": "A",
      "clause_name": "Definition of Confidential Information",
      "status": "Present | Needs Review | Missing / Not Detected",
      "risk_level": "Low Risk | Medium Risk | High Risk",
      "extracted_evidence": "Exact quote or concise excerpt from the contract supporting your finding, or 'Not found in contract' if missing.",
      "difference_explanation": "Plain-English explanation comparing the contract clause to the standard baseline.",
      "potential_implication": "What this means practically for the parties signing the NDA.",
      "suggested_action": "Practical suggestion for further human or legal review."
    }}
  ]
}}

Rules:
1. Include ALL 10 clause IDs (A, B, C, D, E, F, G, H, I, J) in the 'clauses' array.
2. Use 'Present' + 'Low Risk' when the clause reasonably covers the expected elements without major red flags.
3. Use 'Needs Review' + 'Medium Risk' (or 'High Risk' if severely one-sided/unusual, such as perpetual duration or uncapped liability) when the clause exists but has gaps, ambiguity, or unusual terms.
4. Use 'Missing / Not Detected' + 'High Risk' when the expected clause is absent from the contract.
5. Keep explanations clear, objective, and understandable to non-lawyers.
"""

    try:
        client = OpenAI(api_key=api_key.strip())
        response = client.chat.completions.create(
            model=model,
            temperature=0.1,
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        )
        raw_content = response.choices[0].message.content or ""
        parsed = json.loads(raw_content)
    except AuthenticationError:
        return {
            "success": False,
            "error": "Authentication failed: The provided OpenAI API key is invalid or expired.",
        }
    except RateLimitError:
        return {
            "success": False,
            "error": "OpenAI API rate limit or quota exceeded. Check your billing/usage limits or switch to Offline Keyword Mode.",
        }
    except APIConnectionError:
        return {
            "success": False,
            "error": "Network connection error while reaching OpenAI API. Check your internet connection.",
        }
    except APIError as exc:
        return {
            "success": False,
            "error": f"OpenAI API returned an error: {exc}",
        }
    except json.JSONDecodeError:
        return {
            "success": False,
            "error": "The AI model returned an invalid JSON response. Please retry the analysis.",
        }
    except Exception as exc:
        return {
            "success": False,
            "error": f"Unexpected error during AI analysis: {exc}",
        }

    normalized_clauses = _normalize_clause_outputs(parsed.get("clauses", []), standards_list)
    score_summary = calculate_risk_score(normalized_clauses, standards_list)

    priorities = parsed.get("top_review_priorities") or []
    if not isinstance(priorities, list) or not priorities:
        priorities = [
            f"Address missing or high-risk clause: {c['clause_name']}"
            for c in normalized_clauses
            if c["risk_level"] == "High Risk"
        ][:4] or ["Perform standard verification of party names, dates, and signature blocks."]

    exec_summary = str(parsed.get("executive_summary") or "").strip()
    if not exec_summary:
        exec_summary = (
            f"AI semantic review examined {len(normalized_clauses)} standard NDA categories. "
            f"{score_summary['present_count']} clauses appear adequately present, "
            f"{score_summary['needs_review_count']} require closer review, and "
            f"{score_summary['missing_count']} were not detected."
        )

    if was_truncated:
        exec_summary += " (Note: Contract text exceeded 45,000 characters and was truncated for API processing.)"

    return {
        "success": True,
        "error": None,
        "analysis_mode": f"AI Semantic Analysis (OpenAI • {model})",
        "is_ai_powered": True,
        "executive_summary": exec_summary,
        "top_review_priorities": [str(p) for p in priorities],
        "score_summary": score_summary,
        "clauses": normalized_clauses,
    }


def _split_into_paragraphs(text: str) -> list[str]:
    """Splits extracted contract text into clean paragraphs/blocks for evidence lookup."""
    cleaned = re.sub(r"--- Page \\d+ ---", "\\n", text)
    raw_blocks = re.split(r"\\n\\s*\\n+", cleaned)
    paragraphs = []
    for block in raw_blocks:
        line = " ".join(block.split()).strip()
        if len(line) >= 25:
            paragraphs.append(line)
    if not paragraphs:
        paragraphs = [s.strip() for s in cleaned.split(".") if len(s.strip()) >= 25]
    return paragraphs


def analyze_with_keywords(contract_text: str, standards_data: dict) -> dict:
    """
    Offline Keyword & Heuristic Fallback Screening Mode.
    Does NOT claim semantic understanding; instead matches domain keywords,
    checks red-flag phrases, and extracts supporting paragraphs so the system
    can be demonstrated without an API key or internet access.
    """
    standards_list = standards_data.get("clauses", [])
    paragraphs = _split_into_paragraphs(contract_text)
    lower_full_text = contract_text.lower()

    clause_results = []

    for std in standards_list:
        cid = std["id"]
        cname = std["name"]
        keywords = [kw.lower() for kw in std.get("keywords", [])]
        red_flags = [rf.lower() for rf in std.get("red_flag_indicators", [])]

        matched_keywords = [kw for kw in keywords if kw in lower_full_text]
        matched_red_flags = [rf for rf in red_flags if rf in lower_full_text]

        # Find best matching paragraph for evidence snippet
        best_para = ""
        best_score = 0
        for para in paragraphs:
            p_lower = para.lower()
            score = sum(1 for kw in keywords if kw in p_lower)
            if score > best_score:
                best_score = score
                best_para = para

        if len(best_para) > 420:
            best_para = best_para[:417].rstrip() + "..."

        coverage_ratio = len(matched_keywords) / max(len(keywords), 1)

        if len(matched_keywords) == 0 or (len(matched_keywords) == 1 and best_score == 0):
            status = "Missing / Not Detected"
            risk_level = "High Risk"
            evidence = "No matching keywords or clause section detected via heuristic screening."
            diff_exp = (
                f"Keyword screening did not locate standard terminology associated with '{cname}' "
                f"(searched terms such as: {', '.join(keywords[:4])})."
            )
            implication = (
                "If this clause is genuinely absent, the agreement lacks standard contractual protection "
                "for this area. Manual verification is recommended because unusual phrasing can evade keyword rules."
            )
            action = f"Manually inspect the contract for '{cname}', and add a balanced standard clause if omitted."
        elif matched_red_flags:
            status = "Needs Review"
            risk_level = "High Risk" if cid in {"D", "H", "C"} else "Medium Risk"
            evidence = best_para or f"Matched keywords: {', '.join(matched_keywords[:5])}"
            diff_exp = (
                f"Clause terms were detected ({', '.join(matched_keywords[:4])}), but heuristic rules flagged "
                f"potentially restrictive or unusual phrasing: '{', '.join(matched_red_flags)}'."
            )
            implication = (
                "Potentially one-sided, indefinite, or overly broad terms may increase legal or operational exposure."
            )
            action = f"Review the highlighted wording carefully and consider aligning it with standard mutual NDA terms."
        elif len(matched_keywords) >= 3 or coverage_ratio >= 0.30:
            status = "Present"
            risk_level = "Low Risk"
            evidence = best_para or f"Matched keywords: {', '.join(matched_keywords[:5])}"
            diff_exp = (
                f"Relevant terminology detected ({', '.join(matched_keywords[:5])}), indicating the topic "
                "is addressed in the contract. Note: Keyword mode cannot verify nuanced legal exceptions."
            )
            implication = "Appears to address the expected baseline topic based on keyword presence."
            action = "Perform a quick human read-through of the extracted passage to confirm mutual obligations."
        else:
            status = "Needs Review"
            risk_level = "Medium Risk"
            evidence = best_para or f"Matched keywords: {', '.join(matched_keywords[:4])}"
            diff_exp = (
                f"Only limited terminology matched ({', '.join(matched_keywords)}), suggesting the clause may be "
                "brief, incomplete, or phrased non-standardly."
            )
            implication = "Key sub-elements expected in the standard reference baseline may be missing or ambiguous."
            action = f"Compare this section against the standard '{cname}' checklist to ensure full coverage."

        clause_results.append({
            "clause_id": cid,
            "clause_name": cname,
            "status": status,
            "risk_level": risk_level,
            "extracted_evidence": evidence,
            "standard_baseline": std["standard_description"],
            "expected_purpose": std["expected_purpose"],
            "difference_explanation": diff_exp,
            "potential_implication": implication,
            "suggested_action": action,
        })

    score_summary = calculate_risk_score(clause_results, standards_list)

    priorities = []
    for c in clause_results:
        if c["risk_level"] == "High Risk":
            priorities.append(f"[{c['status']}] {c['clause_name']} — {c['suggested_action']}")
    for c in clause_results:
        if c["risk_level"] == "Medium Risk" and len(priorities) < 5:
            priorities.append(f"[{c['status']}] {c['clause_name']} — {c['suggested_action']}")
    if not priorities:
        priorities.append("All 10 baseline clause topics matched keyword checks; conduct a final human review.")

    exec_summary = (
        f"Offline Keyword & Heuristic Screening evaluated the contract against {len(clause_results)} standard NDA "
        f"categories. {score_summary['present_count']} clauses showed strong keyword coverage, "
        f"{score_summary['needs_review_count']} were flagged for closer review, and "
        f"{score_summary['missing_count']} were not detected. "
        "Important: Keyword fallback mode relies on lexical matching rather than AI semantic reasoning; "
        "connect an OpenAI API key for deeper contextual understanding."
    )

    return {
        "success": True,
        "error": None,
        "analysis_mode": "Offline Keyword & Heuristic Screening (Non-Semantic Fallback)",
        "is_ai_powered": False,
        "executive_summary": exec_summary,
        "top_review_priorities": priorities,
        "score_summary": score_summary,
        "clauses": clause_results,
    }


def analyze_contract(
    contract_text: str,
    standards_data: dict,
    mode: str = "auto",
    api_key: str = "",
    model: str = "gpt-4o-mini",
) -> dict:
    """
    Unified entry point for contract analysis.

    Args:
        contract_text: Extracted plain text from the NDA PDF.
        standards_data: Loaded dictionary from data/nda_standards.json.
        mode: 'auto' (use OpenAI if api_key provided, else fallback),
              'openai' (require OpenAI API), or
              'keyword' (force offline keyword fallback).
        api_key: OpenAI API key string.
        model: OpenAI chat model identifier.
    """
    normalized_mode = mode.strip().lower()

    if normalized_mode == "keyword":
        result = analyze_with_keywords(contract_text, standards_data)
        result["fallback_notice"] = None
        return result

    if normalized_mode == "openai":
        result = analyze_with_openai(contract_text, standards_data, api_key=api_key, model=model)
        result["fallback_notice"] = None
        return result

    # Default 'auto' mode
    if api_key and api_key.strip() and OPENAI_SDK_AVAILABLE:
        ai_result = analyze_with_openai(contract_text, standards_data, api_key=api_key, model=model)
        if ai_result.get("success"):
            ai_result["fallback_notice"] = None
            return ai_result
        # Automatically degrade gracefully to keyword fallback if API call fails
        fb_result = analyze_with_keywords(contract_text, standards_data)
        fb_result["fallback_notice"] = (
            f"AI API unavailable ({ai_result.get('error')}). "
            "Automatically switched to Offline Keyword & Heuristic Screening Mode."
        )
        return fb_result

    fb_result = analyze_with_keywords(contract_text, standards_data)
    fb_result["fallback_notice"] = (
        "No OpenAI API key configured. Running in Offline Keyword & Heuristic Screening Mode."
    )
    return fb_result


def generate_markdown_report(analysis_result: dict, doc_info: dict) -> str:
    """Generates a clean, structured Markdown contract analysis report."""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    score = analysis_result["score_summary"]
    clauses = analysis_result["clauses"]

    lines = [
        "# AI Contract Intelligence & Risk Detection System — Analysis Report",
        "",
        f"- **Generated On:** {timestamp}",
        f"- **Contract File:** `{doc_info.get('filename', 'Unknown.pdf')}`",
        f"- **Document Stats:** {doc_info.get('page_count', 0)} page(s) | {doc_info.get('word_count', 0)} words",
        f"- **Analysis Engine:** {analysis_result.get('analysis_mode', 'Standard Screening')}",
        "",
        "---",
        "",
        "## 1. Overall Risk Assessment",
        "",
        f"- **Overall Risk Score:** **{score['overall_score']} / 100** ({score['overall_category']})",
        f"- **Clauses Reviewed:** {score['clauses_reviewed']}",
        f"- **High-Risk Findings:** {score['high_risk_count']}",
        f"- **Medium-Risk Findings:** {score['medium_risk_count']}",
        f"- **Low-Risk Findings:** {score['low_risk_count']}",
        f"- **Status Breakdown:** {score['present_count']} Present | {score['needs_review_count']} Needs Review | {score['missing_count']} Missing / Not Detected",
        "",
        f"> **Scoring Methodology:** {score['formula_explanation']}",
        "",
        "## 2. Executive Summary",
        "",
        analysis_result.get("executive_summary", ""),
        "",
        "## 3. Recommended Review Priorities",
        "",
    ]

    for idx, priority in enumerate(analysis_result.get("top_review_priorities", []), start=1):
        lines.append(f"{idx}. {priority}")

    lines.extend([
        "",
        "## 4. Clause-by-Clause Summary Matrix",
        "",
        "| ID | Clause Category | Status | Risk Level |",
        "| :--- | :--- | :--- | :--- |",
    ])

    for c in clauses:
        lines.append(f"| {c['clause_id']} | {c['clause_name']} | {c['status']} | {c['risk_level']} |")

    lines.extend([
        "",
        "## 5. Detailed Clause Comparison & Risk Explanations",
        "",
    ])

    for c in clauses:
        lines.extend([
            f"### {c['clause_id']}. {c['clause_name']} — [{c['status']} | {c['risk_level']}]",
            "",
            f"- **Extracted Contract Wording / Evidence:** {c['extracted_evidence']}",
            f"- **Standard Baseline Reference:** {c['standard_baseline']}",
            f"- **Comparison & Difference Explanation:** {c['difference_explanation']}",
            f"- **Potential Implication:** {c['potential_implication']}",
            f"- **Suggested Action for Review:** {c['suggested_action']}",
            "",
        ])

    missing_list = [c["clause_name"] for c in clauses if c["status"] == "Missing / Not Detected"]
    lines.extend([
        "## 6. Identified Missing Clauses",
        "",
    ])
    if missing_list:
        for m in missing_list:
            lines.append(f"- {m}")
    else:
        lines.append("- None. All 10 standard NDA clause categories were detected.")

    lines.extend([
        "",
        "---",
        "",
        "## Important Limitations & Legal Disclaimer",
        "",
        "- This report was generated by an academic preliminary contract screening tool (**AI Contract Intelligence & Risk Detection System**).",
        "- Risk scores and classifications are screening indicators based on an educational NDA baseline and do **not** represent a legally validated probability of legal risk.",
        "- This tool does **not** constitute legal advice and does **not** replace review by a qualified attorney.",
    ])

    return "\n".join(lines)


def generate_json_report(analysis_result: dict, doc_info: dict) -> str:
    """Generates a structured JSON analysis report for programmatic inspection or export."""
    payload = {
        "application": "AI Contract Intelligence & Risk Detection System",
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "document_metadata": {
            "filename": doc_info.get("filename"),
            "page_count": doc_info.get("page_count"),
            "empty_pages": doc_info.get("empty_pages"),
            "word_count": doc_info.get("word_count"),
            "char_count": doc_info.get("char_count"),
        },
        "analysis_mode": analysis_result.get("analysis_mode"),
        "is_ai_powered": analysis_result.get("is_ai_powered"),
        "overall_assessment": analysis_result.get("score_summary"),
        "executive_summary": analysis_result.get("executive_summary"),
        "recommended_review_priorities": analysis_result.get("top_review_priorities"),
        "missing_clauses": [
            c["clause_name"]
            for c in analysis_result.get("clauses", [])
            if c["status"] == "Missing / Not Detected"
        ],
        "clause_comparisons": analysis_result.get("clauses", []),
        "disclaimer": (
            "Preliminary academic screening output only. Not authoritative legal advice. "
            "Consult a qualified legal professional before executing binding contracts."
        ),
    }
    return json.dumps(payload, indent=2, ensure_ascii=False)
