# 🤖 Autonomous Competitive Intelligence Agent

An agentic research and analysis application built with **LangGraph**, **Gemini 2.5 Flash**, and **Tavily API**. Given a competitor's name, the agent autonomously searches the web, extracts structured data (pricing tiers, strengths, weaknesses), reflects on missing information, performs self-corrective follow-up searches, and generates an executive competitive intelligence report in Markdown format.

---

## ✨ Features

* **Autonomous Search & Scraping:** Uses Tavily search to fetch up-to-date pricing, features, and user sentiment.
* **Structured Data Extraction:** Employs Gemini via Pydantic schema validation (`function_calling`) to reliably extract pricing plans, key capabilities, strengths, and vulnerabilities.
* **Reflective Feedback Loop:** Evaluates extracted output for missing information (e.g., missing pricing tiers or drawbacks) and dynamically loops back for targeted search retries.
* **Executive Report Generation:** Synthesizes structured data into a comprehensive Markdown report complete with executive summaries, pricing tables, and key strategic insights.

---

## 🔄 Agentic Architecture Workflow

```text
[ START ]
    │
    ▼
[ 🔍 Search & Scrape ] ──► Queries web via Tavily API
    │
    ▼
[ 📊 Extract Features ] ──► Parses raw context into Pydantic models using Gemini
    │
    ▼
[ 🤔 Reflect on Gaps ] ──► Identifies missing fields (pricing, strengths, limitations)
    │
    ├──► (Missing Data & Attempts < 2) ──► Re-queries Tavily targeted to missing gaps
    │
    ▼ (Data Complete or Max Retries Reached)
[ 📝 Synthesize Report ] ──► Generates executive competitive analysis in Markdown
    │
    ▼
 [ END ]
