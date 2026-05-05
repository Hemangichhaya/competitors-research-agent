from langchain.tools import tool
import json
import importlib
from langchain_openai import AzureChatOpenAI
from dotenv import load_dotenv
from langchain.schema import HumanMessage

# Load environment variables
load_dotenv()


@tool
def classify_tool(content_str: str) -> str:
   
    """
    Tool to help classify content - NO recursive LLM calls!
    """
    if not content_str:
        return "Not Important"

    print(f"content classification: {content_str}...")  # Log first 100 chars for debugging   
    # Truncate long content to stay within token limits
    truncated_content = content_str[:6000]

    # Define the prompt with clear rules
    prompt = f"""
        You are an expert content analyst. Your job is to determine if the following content is important based on specific business and technology criteria.

        Read the content carefully and classify it as:

        - "Important" → if it relates to ANY of these areas:
            • Artificial Intelligence (AI), Machine Learning (ML), Large Language Models (LLMs)
            • Automation, RPA, bots, or workflow automation
            • Software agents, agentic AI, autonomous systems
            • Process optimization, efficiency improvements, lean operations
            • Business Process Outsourcing (BPO), offshoring, or digital transformation
            • Advanced technologies like quantum computing, AI reasoning, or AI platforms

        - "Not Important" → only if the content is clearly unrelated, such as:
            • HR announcements, marketing campaigns, event invitations
            • General news, press releases without technical depth
            • Internal company updates with no strategic or technical impact

        Use your judgment. When in doubt, classify as "Important".

        Respond with ONE WORD ONLY: "Important" or "Not Important"

        CONTENT TO ANALYZE:
        {truncated_content}
    """

    try:
        # Use Azure OpenAI directly (not the agent)
        llm = AzureChatOpenAI(
            azure_deployment="Eclair-gpt-4o",  # Use your actual deployment name
            api_version="2025-01-01-preview",
        )
        response = llm.invoke([HumanMessage(content=prompt)])
        answer = response.content.strip()

        # Normalize output
        if "Important" in answer:
            return "Important"
        elif "Not Important" in answer:
            return "Not Important"
        else:
            # If response is malformed, default to "Important" (per "when in doubt" rule)
            return "Important"
    
    except Exception as e:
        print(f"[classify_tool] Error calling LLM: {e}")
        # Safe fallback
        return "Important"


@tool
def summarize_tool(text: str) -> str:
    """Summarize the given text into 250 words."""
    prompt = f"""
        You are a summarization agent. Generate a professional summary of this Content: {text}
    """

    llm = AzureChatOpenAI(model="Eclair-gpt-4o")  # or your Azure deployment
    return llm.invoke(prompt).content

@tool
def tag_content(text: str) -> str:
    """Generate 4-6 comma-separated tags for the given content."""

    try:
        # Extract content from messages format
        if isinstance(text, dict) and "messages" in text:
            content = text["messages"][0]["content"].replace("Generate tags for this:", "").strip()
        else:
            content = str(text)
        prompt = f"""
            Generate 4 to 6 short, relevant tags for the following content.
            Rules:
            - Tags must be lowercase
            - Use only keywords (no explanations)
            - Separate with commas only
            - No numbering, no bullet points
            - Focus on topics, themes, entities, domains

            Content:
            {text}
        """
        llm = AzureChatOpenAI(model="Eclair-gpt-4o")
        return llm.invoke(prompt).content
    
    except Exception as e:
        return f"tagging_error: {str(e)}"