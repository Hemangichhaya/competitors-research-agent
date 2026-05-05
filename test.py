import os
from langchain_openai import AzureChatOpenAI
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

def classify_content(item):
    """
    Improved classification function with proper Azure configuration
    """
    # Clean the content first
    title = item['title'].strip()
    content = item['content'].strip()
    
    # Remove any strange characters and truncate if too long
    content = content.encode('ascii', 'ignore').decode('ascii')
    content = content[:2000]  # Limit to avoid token issues
    
    prompt = f"""
    CLASSIFICATION TASK: Analyze the following content and determine if it's relevant to our focus areas.

    TITLE: {title}
    CONTENT: {content}

    FOCUS AREAS (classify as IMPORTANT if related to any):
    - Artificial Intelligence (AI, ML, LLMs, GPT, models, reasoning)
    - Automation (RPA, bots, workflows, scripting, robotic process automation)
    - Business Process Outsourcing (BPO, outsourcing, offshoring)
    - Process Optimization (efficiency, workflow improvement, lean, optimization)
    - Agents (software agents, agentic systems, autonomous systems)

    CLASSIFICATION RULES:
    1. If ANY mention of above topics → "Important"
    2. If completely unrelated (HR, marketing, events, generic news) → "Not Important"
    3. When unsure → "Important"

    Respond with ONLY ONE WORD: "Important" or "Not Important"
    """

    try:
        # Configure Azure OpenAI properly
        llm = AzureChatOpenAI(
            azure_deployment="Eclair-gpt-4o",  # Your deployment name
            api_version="2025-01-01-preview",  # Use appropriate API version
            temperature=0.1,
            max_tokens=10
        )
        
        response = llm.invoke(prompt).content.strip()
        
        # Clean and validate response
        response = response.replace('"', '').replace("'", "").strip()
        
        if "important" in response.lower():
            if "not" in response.lower():
                return "Not Important"
            else:
                return "Important"
        else:
            return "Not Important"
            
    except Exception as e:
        print(f"Classification error for '{title}': {e}")
        return "Not Important"

# Test with your content
test_item = {
    'title': 'Technical Tuesday',
    'content': 'UiPath provides a comprehensive suite of tools and resources for agentic automation, AI integration, and enterprise-level process management. Their offerings span across industries, departments, and technologies, focusing on empowering businesses with intelligent automation solutions.'
}

result = classify_content(test_item)
print(f"Classification: {result}")