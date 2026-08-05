import os
from typing import List, Optional, Literal
from dotenv import load_dotenv
from pydantic import BaseModel, Field

from langchain_google_genai import ChatGoogleGenerativeAI
from tavily import TavilyClient
from langgraph.graph import StateGraph, START, END

load_dotenv()

# Initialize LLM and Tavily Client
llm = ChatGoogleGenerativeAI(model="gemini-3.6-flash", temperature=0)
tavily = TavilyClient(api_key=os.getenv("TAVILY_API_KEY"))

# ==========================================
# Block 1: Schemas & State Definition
# ==========================================

class CompetitorTier(BaseModel):
    tier_name: str = Field(description="Name of the pricing plan (e.g., Free, Pro, Enterprise)")
    price: str = Field(description="Price per month or per year (e.g., $20/mo, Free, Custom)")
    key_features: List[str] = Field(description="List of core capabilities included in this tier")

class CompetitorData(BaseModel):
    company_name: str = Field(description="Name of the company")
    pricing_tiers: List[CompetitorTier] = Field(default_factory=list)
    strengths: List[str] = Field(default_factory=list)
    weaknesses_or_limitations: List[str] = Field(default_factory=list)

class AgentState(BaseModel):
    competitor_name: str
    scraped_raw_text: str = ""
    extracted_data: Optional[CompetitorData] = None
    missing_fields: List[str] = Field(default_factory=list)
    reflection_count: int = 0
    final_report: str = ""

# ==========================================
# Block 2: Node Definitions
# ==========================================

def search_and_scrape_node(state: AgentState) -> dict:
    """Search Tavily for competitor details based on missing information."""
    query = f"{state.competitor_name} pricing tiers plan features and limitations"
    if state.missing_fields:
        query = f"{state.competitor_name} " + " ".join(state.missing_fields)
    
    print(f"\n🔍 [Search Node] Executing query: '{query}'")
    search_result = tavily.search(query=query, max_results=3)

    combined_text = state.scraped_raw_text + "\n\n"
    for res in search_result.get("results", []):
        combined_text += f"Source: {res['url']}\n Content: {res['content']}\n---\n"

    return {"scraped_raw_text": combined_text}

def extract_features_node(state: AgentState) -> dict:
    """Parse raw text using Gemini into structured JSON via Pydantic using function calling."""
    print(f"📊 [Extraction Node] Gemini is parsing the raw text for {state.competitor_name}...")

    # Using method="function_calling" prevents raw base64/protobuf dumps in stdout
    structured_llm = llm.with_structured_output(CompetitorData, method="function_calling")

    prompt = f"""
    Extract pricing, features, strengths, and weaknesses for '{state.competitor_name}' 
    from the text below:

    {state.scraped_raw_text}
    """

    extracted: CompetitorData = structured_llm.invoke(prompt)
    return {"extracted_data": extracted}

def reflection_on_gap_node(state: AgentState) -> dict:
    """Evaluates if the extracted data is complete or missing key parts."""
    print("🤔 [Reflection Node] Checking if critical intelligence is missing...")

    data = state.extracted_data
    missing = []

    if not data or not data.pricing_tiers:
        missing.append("pricing plans cost tier options")
    if not data or not data.strengths:
        missing.append("core strength differences")
    if not data or not data.weaknesses_or_limitations:
        missing.append("weakness drawbacks customer complaints")

    return {
        "missing_fields": missing,
        "reflection_count": state.reflection_count + 1
    }

def synthesize_report_node(state: AgentState) -> dict:
    """Writes the final competitive intelligence report."""
    print("📝 [Synthesis Node] Gemini is drafting the final Markdown report...")
    data = state.extracted_data

    prompt = f"""
    You are a Strategic Product Analyst. Generate an executive competitive analysis report in Markdown based on this JSON data:

    {data.model_dump_json(indent=2) if data else 'No data'}

    Include:
    1. Executive Summary
    2. Pricing Tier Comparison Table
    3. Competitor Strengths
    4. Key Vulnerabilities to Exploit
    """

    response = llm.invoke(prompt)

    # Safely extract text content whether response.content is a list or a string
    if isinstance(response.content, list):
        report_text = "".join(
            block.get("text", "") if isinstance(block, dict) else str(block)
            for block in response.content
        )
    else:
        report_text = str(response.content)

    return {"final_report": report_text}

# ==========================================
# Block 3: Conditional Routing Logic
# ==========================================

def should_continue(state: AgentState) -> Literal["search_and_scrape", "synthesize_report"]:
    """Routes back to search if information is missing and retries < 2."""
    if state.missing_fields and state.reflection_count < 2:
        print("🔄 [Router] Missing data found! Looping back to search for missing gaps.")
        return "search_and_scrape"

    print("✅ [Router] Data complete or max retries reached. Proceeding to report generation.")
    return "synthesize_report"

# ==========================================
# Block 4: Graph Assembly & Execution
# ==========================================

workflow = StateGraph(AgentState)

# Add Nodes
workflow.add_node("search_and_scrape", search_and_scrape_node)
workflow.add_node("extract_features", extract_features_node)
workflow.add_node("reflect_on_gaps", reflection_on_gap_node)
workflow.add_node("synthesize_report", synthesize_report_node)

# Add Edges
workflow.add_edge(START, "search_and_scrape")
workflow.add_edge("search_and_scrape", "extract_features")
workflow.add_edge("extract_features", "reflect_on_gaps")

# Add Conditional Edge Loop
workflow.add_conditional_edges(
    "reflect_on_gaps",
    should_continue,
    {
        "search_and_scrape": "search_and_scrape",
        "synthesize_report": "synthesize_report"
    }
)

workflow.add_edge("synthesize_report", END)

# Compile Graph App
app = workflow.compile()

if __name__ == "__main__":
    competitor = input("Enter competitor name (e.g., Notion, Figma, Vercel): ").strip()
    
    initial_state = AgentState(competitor_name=competitor)
    print(f"\n🚀 Running Agent for: {competitor}...\n")
    
    final_output = app.invoke(initial_state)
    
    print("\n" + "="*50)
    print("             FINAL REPORT             ")
    print("="*50 + "\n")
    print(final_output["final_report"])