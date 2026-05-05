from langchain_openai import AzureChatOpenAI
from langchain.schema import HumanMessage
import os
from dotenv import load_dotenv

load_dotenv()

# Initialize LLM
llm = AzureChatOpenAI(
    azure_deployment=os.getenv("AZURE_OPENAI_DEPLOYMENT_NAME"),  # e.g., "gpt-4o"
    api_version=os.getenv("AZURE_OPENAI_API_VERSION"),           # e.g., "2025-01-01-preview"
    azure_endpoint=os.getenv("AZURE_OPENAI_ENDPOINT"),
    api_key=os.getenv("AZURE_OPENAI_API_KEY"),
    temperature=0.0,
    max_tokens=10
)

def is_article_about_vendor_llm(article: dict, vendor: str) -> bool:
    """
    Use Azure LLM to determine if an article is about a vendor.
    Returns True if YES, False if NO.
    """
    title = article.get("title", "")
    url = article.get("url", "")  # Fixed: was "link"
    content_chunks = article.get("content_chunks", [])
    content = " ".join(content_chunks[:3])  # Use first 3 chunks (~3000 chars)

    prompt = f"""
    TASK: Determine if the following article is about the company '{vendor}'.

    RULES:
    1. Respond with ONLY ONE WORD: 'YES' or 'NO'
    2. Say 'YES' if the article discusses:
       - The company directly
       - Its products, services, or executives
       - Its technology, partnerships, or acquisitions
       - News involving the company (funding, layoffs, leadership)
    3. Say 'NO' if it's unrelated, mentions only competitors, or uses generic terms
    4. When in doubt → 'NO'

    ARTICLE:
    Title: {title}
    URL: {url}
    Content: {content[:6000]}  # Truncate to fit context

    RESPONSE:
    """

    try:
        response = llm.invoke([HumanMessage(content=prompt)])
        answer = response.content.strip().upper()
        return answer == "YES"
    except Exception as e:
        print(f"[LLM Match] Error: {e}")
        return False  # Conservative fallback

def filter_relevant_news(all_news: list, vendor: str) -> list:
    """
    Filter and return only the news articles that are about the given vendor.
    """
    print(f"🔍 Using LLM to find articles about: {vendor}")
    matched_items = []

    for i, article in enumerate(all_news):
        print(f"  → Checking article {i+1}/{len(all_news)}: '{article.get('title', 'No title')}'")
        if is_article_about_vendor_llm(article, vendor):
            print(f"    MATCH: '{article['title'][:60]}...'")
            matched_items.append(article)
        else:
            print(f" No match")

    print(f"Found {len(matched_items)} relevant articles for {vendor}")
    print(f"matched_items: {matched_items}")
    return matched_items