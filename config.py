# config.py — ICP (Ideal Customer Profile) criteria
# Customize these values to match your target customer profile

ICP_CRITERIA = {
    # Target industries (exact match or substring match against company industry)
    "target_industries": [
        "SaaS",
        "FinTech",
        "B2B Software",
        "E-commerce",
        "MarTech",
        "HR Tech",
        "DevTools",
        "Cybersecurity",
        "AI/ML",
        "Cloud Infrastructure",
    ],

    # Company headcount range (min, max employees)
    "company_size": {
        "min": 10,
        "max": 500,
        "ideal_min": 25,
        "ideal_max": 200,
    },

    # Tech stack signals that indicate a good fit
    "tech_stack_signals": {
        "positive": [
            "Salesforce",
            "HubSpot",
            "Slack",
            "Notion",
            "Linear",
            "Zapier",
            "Make",
            "Airtable",
            "Intercom",
            "Segment",
            "Mixpanel",
            "AWS",
            "GCP",
            "Azure",
        ],
        "negative": [
            "SAP",
            "Oracle ERP",
            "legacy CRM",
        ],
    },

    # Funding stage signals (ordered from most to least desirable)
    "funding_stages": {
        "ideal": ["Series A", "Series B", "Series C"],
        "acceptable": ["Seed", "Series D"],
        "avoid": ["Pre-seed", "Bootstrapped", "Public", "Acquired"],
    },

    # Budget indicators
    "budget_indicators": {
        "annual_revenue_min_usd": 1_000_000,    # $1M ARR minimum
        "annual_revenue_ideal_usd": 5_000_000,  # $5M+ ARR ideal
        "raised_total_min_usd": 500_000,
    },

    # Job title signals on the contact side
    "target_titles": [
        "CEO",
        "CTO",
        "COO",
        "VP of Operations",
        "VP of Sales",
        "Head of Growth",
        "Director of Marketing",
        "Head of RevOps",
        "Founder",
        "Co-Founder",
    ],

    # Geographic focus
    "target_regions": [
        "North America",
        "United Kingdom",
        "Australia",
        "Western Europe",
    ],
}

# Scoring weights (must sum to 1.0)
SCORING_WEIGHTS = {
    "industry_fit":      0.25,
    "company_size_fit":  0.20,
    "tech_stack_fit":    0.20,
    "funding_stage_fit": 0.15,
    "budget_fit":        0.10,
    "title_fit":         0.10,
}

# Score thresholds
SCORE_THRESHOLDS = {
    "hot":    80,   # >= 80 → Hot lead, prioritize outreach
    "warm":   55,   # >= 55 → Warm lead, nurture
    "cold":   30,   # >= 30 → Cold lead, low effort only
                    # <  30 → Disqualify
}
