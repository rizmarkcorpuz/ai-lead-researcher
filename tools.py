# tools.py — Tool definitions (Anthropic schema format) + mock dispatcher

import json
import random
from datetime import datetime


# ---------------------------------------------------------------------------
# Tool schemas — passed directly to the Anthropic API as the `tools=` list
# ---------------------------------------------------------------------------

TOOLS = [
    {
        "name": "web_search",
        "description": (
            "Search the web for information about a company. Returns structured data "
            "including company overview, industry, size, funding, tech stack, recent news, "
            "and any signals relevant to lead qualification."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": (
                        "The search query. Be specific, e.g. "
                        "'Acme Corp SaaS company overview funding tech stack'"
                    ),
                }
            },
            "required": ["query"],
        },
    },
    {
        "name": "lookup_linkedin",
        "description": (
            "Look up a person's LinkedIn profile to retrieve their current role, seniority, "
            "career history, and any buying signals (e.g. recently hired, posted about pain points)."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Full name of the contact.",
                },
                "company": {
                    "type": "string",
                    "description": "Company name where the contact currently works.",
                },
            },
            "required": ["name", "company"],
        },
    },
    {
        "name": "score_lead",
        "description": (
            "Score the lead against ICP criteria once you have gathered enough research. "
            "Pass a structured dict of observed signals; the tool returns a numeric score "
            "(0–100) and a per-dimension breakdown with reasoning."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "industry": {
                    "type": "string",
                    "description": "Observed company industry.",
                },
                "employee_count": {
                    "type": "integer",
                    "description": "Estimated number of employees.",
                },
                "funding_stage": {
                    "type": "string",
                    "description": "Most recent funding stage (e.g. 'Series B').",
                },
                "annual_revenue_usd": {
                    "type": "number",
                    "description": "Estimated annual revenue in USD.",
                },
                "tech_stack": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "List of tools/technologies the company uses.",
                },
                "contact_title": {
                    "type": "string",
                    "description": "Job title of the primary contact.",
                },
                "region": {
                    "type": "string",
                    "description": "Geographic region of the company (e.g. 'North America').",
                },
            },
            "required": [
                "industry",
                "employee_count",
                "funding_stage",
                "tech_stack",
                "contact_title",
            ],
        },
    },
]


# ---------------------------------------------------------------------------
# Mock data generators — realistic enough for the agent to reason about
# ---------------------------------------------------------------------------

def _mock_web_search(query: str) -> dict:
    """Return realistic mock company research data based on the query."""

    # Derive a plausible company name from the query
    words = query.split()
    company_candidates = [w for w in words if w[0].isupper() and len(w) > 2]
    company_name = company_candidates[0] if company_candidates else "Acme Corp"

    mock_companies = {
        "default": {
            "company_name": company_name,
            "website": f"https://www.{company_name.lower().replace(' ', '')}.io",
            "founded": 2019,
            "headquarters": "San Francisco, CA, USA",
            "region": "North America",
            "industry": "B2B SaaS",
            "description": (
                f"{company_name} is a B2B SaaS platform that helps operations and revenue teams "
                "automate repetitive workflows, consolidate data across tools, and surface actionable "
                "insights. Their platform integrates natively with CRMs, support desks, and data warehouses."
            ),
            "employee_count": 87,
            "employee_growth_6mo_pct": 22,
            "funding": {
                "stage": "Series B",
                "total_raised_usd": 18_500_000,
                "last_round_usd": 12_000_000,
                "last_round_date": "2023-09",
                "investors": ["Accel", "Sequoia Scout Fund"],
            },
            "estimated_arr_usd": 6_200_000,
            "tech_stack": [
                "HubSpot",
                "Slack",
                "Notion",
                "AWS",
                "Segment",
                "Mixpanel",
                "Intercom",
                "Linear",
            ],
            "recent_news": [
                {
                    "date": "2024-01-15",
                    "headline": f"{company_name} raises $12M Series B to expand automation platform",
                    "source": "TechCrunch",
                },
                {
                    "date": "2024-02-08",
                    "headline": f"{company_name} launches new AI-powered workflow builder",
                    "source": "ProductHunt",
                },
                {
                    "date": "2024-03-01",
                    "headline": f"{company_name} announces partnership with Salesforce AppExchange",
                    "source": "BusinessWire",
                },
            ],
            "hiring_signals": [
                "Actively hiring: Head of Revenue Operations",
                "Actively hiring: Senior Data Engineer",
                "Recently hired: VP of Sales (3 months ago)",
            ],
            "pain_point_signals": [
                "CEO posted on LinkedIn about scaling ops challenges post-Series B",
                "Job description for RevOps mentions 'consolidating 12+ tools'",
                "G2 review mentions 'too many manual processes slowing the team down'",
            ],
            "competitors": ["Zapier", "Make.com", "Workato"],
            "customers_mentioned": ["Figma", "Loom", "Deel"],
            "confidence": "high",
        }
    }

    return mock_companies["default"]


def _mock_lookup_linkedin(name: str, company: str) -> dict:
    """Return realistic mock LinkedIn profile data."""

    name_parts = name.strip().split()
    first = name_parts[0] if name_parts else "Alex"
    last = name_parts[-1] if len(name_parts) > 1 else "Johnson"

    return {
        "profile_url": f"https://linkedin.com/in/{first.lower()}-{last.lower()}",
        "name": name,
        "current_role": {
            "title": "Head of Operations",
            "company": company,
            "started": "2022-06",
            "tenure_months": 21,
        },
        "seniority": "Director-level",
        "is_decision_maker": True,
        "is_budget_holder": True,
        "career_history": [
            {
                "title": "Operations Manager",
                "company": "Stripe",
                "duration": "2019–2022",
            },
            {
                "title": "Business Analyst",
                "company": "McKinsey & Company",
                "duration": "2016–2019",
            },
        ],
        "education": "BSc Computer Science, University of Edinburgh",
        "skills": [
            "Process Automation",
            "Revenue Operations",
            "Data Analysis",
            "SQL",
            "HubSpot",
            "Salesforce",
        ],
        "recent_activity": [
            {
                "type": "post",
                "date": "2024-02-20",
                "summary": (
                    "Posted about the challenge of managing data silos across "
                    "HubSpot, Notion, and their data warehouse — mentioned looking "
                    "for a unified operations layer."
                ),
                "engagement": "47 likes, 12 comments",
            },
            {
                "type": "comment",
                "date": "2024-01-30",
                "summary": "Commented on a thread about RevOps automation tools, asked about API-first solutions.",
            },
        ],
        "connection_degree": 2,
        "mutual_connections": 3,
        "contact_email_guess": f"{first.lower()}.{last.lower()}@{company.lower().replace(' ', '')}.io",
        "confidence": "medium-high",
        "note": "Profile is public; activity data scraped from feed.",
    }


def _mock_score_lead(criteria: dict) -> dict:
    """Score the lead against ICP and return a breakdown."""

    from config import ICP_CRITERIA, SCORING_WEIGHTS, SCORE_THRESHOLDS

    scores = {}
    reasoning = {}

    # Industry fit
    industry = criteria.get("industry", "")
    industry_match = any(
        t.lower() in industry.lower() for t in ICP_CRITERIA["target_industries"]
    )
    scores["industry_fit"] = 90 if industry_match else 20
    reasoning["industry_fit"] = (
        f"'{industry}' matches target industries." if industry_match
        else f"'{industry}' is outside target industries."
    )

    # Company size fit
    emp = criteria.get("employee_count", 0)
    size_cfg = ICP_CRITERIA["company_size"]
    if size_cfg["ideal_min"] <= emp <= size_cfg["ideal_max"]:
        scores["company_size_fit"] = 95
        reasoning["company_size_fit"] = f"{emp} employees — ideal range ({size_cfg['ideal_min']}–{size_cfg['ideal_max']})."
    elif size_cfg["min"] <= emp <= size_cfg["max"]:
        scores["company_size_fit"] = 65
        reasoning["company_size_fit"] = f"{emp} employees — acceptable but not ideal."
    else:
        scores["company_size_fit"] = 15
        reasoning["company_size_fit"] = f"{emp} employees — outside target range."

    # Tech stack fit
    stack = [t.lower() for t in criteria.get("tech_stack", [])]
    positive_hits = [
        t for t in ICP_CRITERIA["tech_stack_signals"]["positive"]
        if t.lower() in stack
    ]
    negative_hits = [
        t for t in ICP_CRITERIA["tech_stack_signals"]["negative"]
        if t.lower() in stack
    ]
    stack_score = min(100, len(positive_hits) * 15) - len(negative_hits) * 20
    scores["tech_stack_fit"] = max(0, stack_score)
    reasoning["tech_stack_fit"] = (
        f"Positive signals: {positive_hits or 'none'}. "
        f"Negative signals: {negative_hits or 'none'}."
    )

    # Funding stage fit
    stage = criteria.get("funding_stage", "")
    if stage in ICP_CRITERIA["funding_stages"]["ideal"]:
        scores["funding_stage_fit"] = 90
        reasoning["funding_stage_fit"] = f"'{stage}' is in the ideal funding stage list."
    elif stage in ICP_CRITERIA["funding_stages"]["acceptable"]:
        scores["funding_stage_fit"] = 55
        reasoning["funding_stage_fit"] = f"'{stage}' is acceptable but not ideal."
    elif stage in ICP_CRITERIA["funding_stages"]["avoid"]:
        scores["funding_stage_fit"] = 10
        reasoning["funding_stage_fit"] = f"'{stage}' is in the avoid list."
    else:
        scores["funding_stage_fit"] = 40
        reasoning["funding_stage_fit"] = f"'{stage}' stage is unknown/unclassified."

    # Budget fit
    revenue = criteria.get("annual_revenue_usd", 0)
    budget_cfg = ICP_CRITERIA["budget_indicators"]
    if revenue >= budget_cfg["annual_revenue_ideal_usd"]:
        scores["budget_fit"] = 95
        reasoning["budget_fit"] = f"ARR ~${revenue:,.0f} — above ideal threshold."
    elif revenue >= budget_cfg["annual_revenue_min_usd"]:
        scores["budget_fit"] = 60
        reasoning["budget_fit"] = f"ARR ~${revenue:,.0f} — meets minimum threshold."
    else:
        scores["budget_fit"] = 20
        reasoning["budget_fit"] = f"ARR ~${revenue:,.0f} — below minimum threshold."

    # Title fit
    title = criteria.get("contact_title", "")
    title_match = any(t.lower() in title.lower() for t in ICP_CRITERIA["target_titles"])
    scores["title_fit"] = 85 if title_match else 30
    reasoning["title_fit"] = (
        f"'{title}' is a target decision-maker title." if title_match
        else f"'{title}' is not a primary target title."
    )

    # Weighted total
    total = sum(
        scores[dim] * weight
        for dim, weight in SCORING_WEIGHTS.items()
    )
    total = round(total, 1)

    # Determine bucket
    if total >= SCORE_THRESHOLDS["hot"]:
        bucket = "HOT"
        recommendation = "Prioritize immediately. Personalize outreach and aim for a same-week call."
    elif total >= SCORE_THRESHOLDS["warm"]:
        bucket = "WARM"
        recommendation = "Add to nurture sequence. Send personalized email + follow up in 5 days."
    elif total >= SCORE_THRESHOLDS["cold"]:
        bucket = "COLD"
        recommendation = "Low-touch outreach only. Add to general newsletter or low-priority sequence."
    else:
        bucket = "DISQUALIFIED"
        recommendation = "Does not meet ICP. Do not invest outreach time."

    return {
        "total_score": total,
        "bucket": bucket,
        "recommendation": recommendation,
        "dimension_scores": scores,
        "dimension_reasoning": reasoning,
        "weights_applied": SCORING_WEIGHTS,
        "icp_version": "1.0",
        "scored_at": datetime.utcnow().isoformat() + "Z",
    }


# ---------------------------------------------------------------------------
# Dispatcher — called by agent.py when a tool_use block is received
# ---------------------------------------------------------------------------

def execute_tool(name: str, inputs: dict) -> str:
    """
    Dispatch a tool call to the correct mock function.
    Returns the result as a JSON string (Anthropic expects tool results as strings).
    """
    if name == "web_search":
        result = _mock_web_search(inputs["query"])
    elif name == "lookup_linkedin":
        result = _mock_lookup_linkedin(inputs["name"], inputs["company"])
    elif name == "score_lead":
        result = _mock_score_lead(inputs)
    else:
        result = {"error": f"Unknown tool: {name}"}

    return json.dumps(result, indent=2)
