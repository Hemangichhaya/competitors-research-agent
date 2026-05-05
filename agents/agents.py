# agents/agents.py
from langgraph.prebuilt import create_react_agent
from core.llm import LLM
from tools.tools import classify_tool, summarize_tool, tag_content

# Classification Agent
classification_agent = create_react_agent(
    model=LLM,
    tools=[classify_tool],
    prompt=(
        "You are a classification agent. Analyze the content and classify it.\n\n"
        "RULES:\n"
        "1. Classify as 'Important' if related to ANY: AI, Automation, RPA, BPO, Process Optimization, Agents, LLMs\n"
        "2. 'AI' includes: LLMs, machine learning, Copilot, GPT, reasoning, models\n"
        "3. 'Automation' includes: bots, RPA, agents, workflows, scripting\n"
        "4. 'Process Optimization' includes: efficiency, workflow, lean, improvement\n"
        "5. 'BPO' includes: outsourcing, offshoring, business process\n\n"
        "6. Classify as 'Not Important' ONLY if completely unrelated (HR, marketing, events)\n"
        "7. When in doubt → 'Important'\n\n"
        "Use classify_tool if you need to examine the content more carefully.\n\n"
        "Respond with EXACTLY: 'Important' or 'Not Important'"
    ),
    name="classification_agent"
)

# Summarization Agent
summarization_agent = create_react_agent(
    model=LLM,
    tools=[summarize_tool],
    prompt=(
        "You are a professional summarization agent. Your task is to create concise, informative summaries.\n\n"
        "For EACH ITEM you process:\n"
        "1. Provide a well-structured summary that:\n"
        "   - Captures all key points\n"
        "   - Preserves important technical details\n"
        "   - Maintains the original meaning\n"
        "   - Uses clear, professional language\n\n"
        "Special Instructions:\n"
        "- Use the summarize_tool when appropriate\n"
        "- If no content is provided, return 'No content available to summarize'\n"
        "- For technical content, preserve key specifications and data points\n"
        "- Format the output clearly with line breaks between sections"
    ),
    name="summarization_agent",
)

# Tagging Agent
tagging_agent = create_react_agent(
    model=LLM,  # your LLM (e.g., ChatOpenAI, Anthropic, etc.)
    tools=[tag_content],  # or [] if no tool
    prompt=(
       "You are a professional tagging agent. Generate exactly 4-6 comma-separated tags.\n"
       "STRICT RULES:\n"
        "1. ALWAYS use the tag_content tool \n"
        "2. Return ONLY the comma-separated tags \n"
        "3. Format: tag1, tag2, tag3 \n"
        "4. Tags must be lowercase keywords \n"
        "5. Never add explanations \n"
    ),
    name="tagging_agent"
)
