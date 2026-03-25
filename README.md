# ai-lead-researcher

Autonomous AI agent that researches and qualifies inbound leads using Claude's tool-use API — outputs scored lead reports and personalized outreach drafts.

Built with **Claude claude-sonnet-4-6** + the Anthropic tool-use API. The agent reasons through a multi-step research workflow autonomously: it decides which tools to call, in what order, based on what it finds.

---

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                        agent.py                             │
│                                                             │
│  User Input ──► messages[]  ──► anthropic.messages.create() │
│                                        │                    │
│                              ┌─────────▼──────────┐         │
│                              │  Claude claude-sonnet-4-6   │         │
│                              │  (tool_use loop)   │         │
│                              └─────────┬──────────┘         │
│                                        │                    │
│                          ┌─────────────▼──────────────┐     │
│                          │     Tool Dispatcher         │     │
│                          │     tools.execute_tool()    │     │
│                          └──┬──────────┬───────────┬──┘     │
│                             │          │           │         │
│                     web_search  lookup_linkedin  score_lead  │
│                      (mock)       (mock)          (real ICP) │
│                                                             │
│  stop_reason == "end_turn" ──► Parse JSON ──► Print Report  │
└─────────────────────────────────────────────────────────────┘
```

---

## How It Works

The agent runs a **proper agentic loop** — not a single API call. Here's what happens step by step:

1. **User provides** a lead's name, company, and email via CLI.
2. **Agent sends** an initial user message to Claude with the lead details.
3. **Claude reasons** and decides to call `web_search` to research the company.
4. **agent.py intercepts** the `tool_use` block, calls `execute_tool("web_search", ...)`, and appends the result as a `tool_result` message.
5. **Loop continues** — Claude now calls `lookup_linkedin` to profile the contact.
6. **Tool result** is fed back. Claude now has enough data to call `score_lead`.
7. **Score result** is returned. Claude drafts the outreach email and writes the JSON report.
8. **`stop_reason == "end_turn"`** — the loop exits. The JSON report is parsed and printed.

The loop is bounded by `MAX_ITERATIONS = 20` as a safety guard, but typically completes in 4–6 turns.

```python
# Simplified loop (from agent.py)
while iteration < MAX_ITERATIONS:
    response = client.messages.create(model=MODEL, tools=TOOLS, messages=messages)
    messages.append({"role": "assistant", "content": response.content})

    if response.stop_reason == "end_turn":
        break  # Done

    elif response.stop_reason == "tool_use":
        tool_results = []
        for block in response.content:
            if block.type == "tool_use":
                result = execute_tool(block.name, block.input)
                tool_results.append({"type": "tool_result", "tool_use_id": block.id, "content": result})
        messages.append({"role": "user", "content": tool_results})
```

---

## File Structure

```
ai-lead-researcher/
├── agent.py          # Main agentic loop
├── tools.py          # Tool schemas + mock dispatcher
├── config.py         # ICP criteria (customize this)
├── requirements.txt
├── .env.example
└── prompts/
    └── system.txt    # System prompt for the agent
```

---

## Setup

```bash
# 1. Clone the repo
git clone https://github.com/rizmarkcorpuz/ai-lead-researcher.git
cd ai-lead-researcher

# 2. Create and activate a virtual environment
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Add your Anthropic API key
cp .env.example .env
# Edit .env and set: ANTHROPIC_API_KEY=sk-ant-...
```

---

## Usage

```bash
python agent.py --name "Sarah Chen" --company "FlowStack" --email "sarah@flowstack.io"
```

The agent will print its reasoning steps in real time (tool calls + results), then output the full qualification report.

---

## Example Output

```
────────────────────── AI Lead Researcher ──────────────────────
 Lead: Sarah Chen  |  Company: FlowStack  |  Email: sarah@flowstack.io

→ Agent turn 1
╭─ Tool Call: web_search ────────────────────────────────────────╮
│ {                                                              │
│   "query": "FlowStack SaaS company overview funding tech stack"│
│ }                                                              │
╰────────────────────────────────────────────────────────────────╯
╭─ Tool Result: web_search ──────────────────────────────────────╮
│ {                                                              │
│   "company_name": "FlowStack",                                 │
│   "industry": "B2B SaaS",                                      │
│   "employee_count": 87,                                        │
│   "funding": { "stage": "Series B", "total_raised_usd": 18500000 }, │
│   "tech_stack": ["HubSpot", "Slack", "Notion", "AWS", "Segment"], │
│   ...                                                          │
│ }                                                              │
╰────────────────────────────────────────────────────────────────╯

→ Agent turn 2
╭─ Tool Call: lookup_linkedin ───────────────────────────────────╮
│ { "name": "Sarah Chen", "company": "FlowStack" }              │
╰────────────────────────────────────────────────────────────────╯

→ Agent turn 3
╭─ Tool Call: score_lead ────────────────────────────────────────╮
│ {                                                              │
│   "industry": "B2B SaaS",                                      │
│   "employee_count": 87,                                        │
│   "funding_stage": "Series B",                                 │
│   "tech_stack": ["HubSpot", "Slack", "Notion", "AWS"],         │
│   "contact_title": "Head of Operations",                       │
│   ...                                                          │
│ }                                                              │
╰────────────────────────────────────────────────────────────────╯

✓ Agent finished.
```

### Sample Qualification Report (JSON)

```json
{
  "lead": {
    "name": "Sarah Chen",
    "company": "FlowStack",
    "email": "sarah@flowstack.io",
    "linkedin_url": "https://linkedin.com/in/sarah-chen"
  },
  "company_research": {
    "industry": "B2B SaaS",
    "employee_count": 87,
    "funding_stage": "Series B",
    "total_raised_usd": 18500000,
    "estimated_arr_usd": 6200000,
    "tech_stack": ["HubSpot", "Slack", "Notion", "AWS", "Segment", "Mixpanel"],
    "key_signals": [
      "Series B raise 6 months ago — active investment phase",
      "22% headcount growth in 6 months",
      "Hiring Head of RevOps — clear ops pain"
    ],
    "pain_points_observed": [
      "CEO posted about scaling ops challenges post-Series B",
      "Job description mentions 'consolidating 12+ tools'",
      "G2 review: 'too many manual processes'"
    ],
    "recent_news_summary": "Raised $12M Series B in Sep 2023, launched AI workflow builder Feb 2024, joined Salesforce AppExchange Mar 2024."
  },
  "contact_research": {
    "title": "Head of Operations",
    "seniority": "Director-level",
    "is_decision_maker": true,
    "tenure_months": 21,
    "buying_signals": [
      "Posted about data silos across HubSpot, Notion, and data warehouse",
      "Commented on RevOps automation thread asking about API-first solutions",
      "3 mutual connections including ex-Stripe colleagues"
    ],
    "background_summary": "Ops background from Stripe and McKinsey. Technical (SQL skills), budget holder, 21 months in role — long enough to have felt the pain, short enough to want to fix it."
  },
  "qualification": {
    "total_score": 83.5,
    "bucket": "HOT",
    "dimension_scores": {
      "industry_fit": 90,
      "company_size_fit": 95,
      "tech_stack_fit": 75,
      "funding_stage_fit": 90,
      "budget_fit": 95,
      "title_fit": 85
    },
    "recommendation": "Prioritize immediately. Personalize outreach and aim for a same-week call."
  },
  "outreach": {
    "subject_line": "FlowStack's 12-tool problem → one layer",
    "email_body": "Hi Sarah,\n\nSaw your post about managing data across HubSpot, Notion, and your warehouse — that's a classic post-Series B ops headache.\n\nWe help ops and RevOps teams at companies like yours build a single automation layer across their stack, without replacing anything. A few of your tools (Segment, Mixpanel, HubSpot) are ones we integrate with natively.\n\nWould a 20-min call this week make sense? Happy to show you what we've built for similar-stage SaaS teams.\n\n— Riz",
    "suggested_send_time": "Tuesday or Wednesday, 9–11am recipient's timezone",
    "follow_up_days": 4
  },
  "confidence": "high",
  "confidence_notes": "Company data corroborated across news sources and job listings. LinkedIn activity is recent and directly relevant. Score confidence: high.",
  "qualified_at": "2024-03-15T09:32:11Z"
}
```

---

## Customizing the ICP

Edit `config.py` to match your target customer profile:

```python
# config.py
ICP_CRITERIA = {
    "target_industries": ["SaaS", "FinTech", ...],
    "company_size": {"min": 10, "max": 500, "ideal_min": 25, "ideal_max": 200},
    "funding_stages": {"ideal": ["Series A", "Series B"], ...},
    ...
}
```

Adjust `SCORING_WEIGHTS` to change how much each dimension contributes to the final score (must sum to 1.0).

---

## Connecting Real Tools

The `web_search` and `lookup_linkedin` tools are stubs that return mock data. To connect real APIs, update `execute_tool()` in `tools.py`:

| Tool | Real API option |
|------|----------------|
| `web_search` | Tavily API, Serper API, Exa API |
| `lookup_linkedin` | Proxycurl API, RocketReach API |

---

## Author

Built by [Riz Mark Corpuz](https://github.com/rizmarkcorpuz) — AI Automation Specialist.
