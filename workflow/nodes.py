import json
import re
from dotenv import load_dotenv
from datetime import datetime, timedelta
from langchain_openai import AzureChatOpenAI

from core.ingest_working import scrape_recent_blog_posts
from agents.agents import classification_agent, summarization_agent, tagging_agent

load_dotenv()

def parse_publish_date(date_str):
    """Parse blog publish dates into datetime object."""
    if not date_str:
        return None

    # Remove 'Published' or any extra text before the date
    cleaned = re.sub(r"(?i)published", "", date_str).strip()

    # Remove commas (since sometimes they are present, sometimes not)
    cleaned = cleaned.replace(",", "")

    # Try different date formats
    formats = [
        "%B %d %Y",           # "July 29 2025"
        "%b %d %Y",           # "Jul 29 2025"
        "%Y-%m-%d",           # "2025-07-29"
        "%Y-%m-%dT%H:%M:%S%z",  # "2025-07-29T08:00:00-07:00" → %z handles timezone
        "%Y-%m-%dT%H:%M:%S",    # "2025-07-29T08:00:00" (no timezone)
        "%Y-%m-%dT%H:%M",       # "2025-07-29T08:00"
    ]
    for fmt in formats:
        try:
            return datetime.strptime(cleaned, fmt)
        except ValueError:
            continue
    return None

def node_ingest(state: dict) -> dict:
    print(f"=== Ingest Stage: {state['vendor']} ===")
    try:

        print(state)

        url = state.get("url")
        print(f"[ingest] Scraping URL: {url}")
        
        raw_output = scrape_recent_blog_posts(url, state)
        print(f"[ingest] Raw output type: {type(raw_output)}")

        posts = []

        # 🔹 Case 1: raw_output is a JSON string
        if isinstance(raw_output, str):
            try:
                parsed = json.loads(raw_output)
                if isinstance(parsed, list):
                    posts = parsed
                elif isinstance(parsed, dict):
                    posts = [parsed]
                else:
                    posts = [{"content_chunks": [str(parsed)]}]
            except json.JSONDecodeError:
                posts = [{"content_chunks": [raw_output]}]

        # 🔹 Case 2: raw_output is already a list of dicts (this is what your scraper returns!)
        elif isinstance(raw_output, list):
            posts = raw_output  # Use directly

        # 🔹 Case 3: raw_output is a single dict
        elif isinstance(raw_output, dict):
            posts = [raw_output]

        # 🔹 Case 4: anything else — convert to string
        else:
            posts = [{"content_chunks": [str(raw_output)]}]

        # 🔹 Normalize and clean posts
        state["items"] = []
        seen_urls = set()

        for post in posts:
            # Ensure post is a dict
            if not isinstance(post, dict):
                post = {"content_chunks": [str(post)]}

            # Extract fields safely
            url = post.get("url", "").strip()
            
            # Skip if URL is invalid
            if not url or not url.startswith("http"):
                continue

            if url in seen_urls:
                continue
            seen_urls.add(url)

            title = post.get("title", "") or ""
            publish_date = post.get("publish_date", "") or ""

            # Reconstruct full content
            full_content = ""
            if "content_chunks" in post and isinstance(post["content_chunks"], list):
                full_content = " ".join(str(chunk) for chunk in post["content_chunks"] if chunk)
            elif "content" in post:
                full_content = post["content"]
            else:
                full_content = ""

            # Only add if we have meaningful content
            if not full_content.strip():
                continue

            state["items"].append({
                "vendor": state["vendor"],
                "title": title,
                "content": full_content,
                "url": url,
                "publish_date": publish_date
            })

        print(f"[ingest] Retrieved {len(state['items'])} unique items.")

        # === DATE FILTERING ===
        today = datetime.today()
        three_days_ago = today - timedelta(days=20)  # adjust as needed

        filtered_items = []
        for item in state["items"]:
            parsed_date = parse_publish_date(item["publish_date"])
            if parsed_date:
                if three_days_ago.date() <= parsed_date.date() <= today.date():
                    filtered_items.append(item)
            else:
                # Optional: log unparseable dates
                print(f"[ingest] Could not parse date: '{item['publish_date']}' for {item['url']}")

        state["items"] = filtered_items
        print(f"[ingest] After date filter (last 15 days): {len(state['items'])} items remain.")

    except Exception as e:
        print(f"[ingest] ERROR: {e}")
        state["items"] = []

    return state


def node_classify(state):
    print("=== Classification Stage ===")

    for idx, item in enumerate(state["items"]):
        # Default values
        state["items"][idx]["classification"] = "Not Important"
        state["items"][idx]["classification_method"] = "none"
        
        if not item.get("content"):
            print(f"Skipping item {idx}: no content")
            continue

        title = item['title']
        content = item['content']
        # content_preview = content[:500]  # For logging

        print(f"Classifying item {idx}: '{title}'")

        # Step 1: Try classification agent first
        try:
            agent_input = {
                "input": f"Title: {title}\n\nContent: {content}"
            }
            agent_response = classification_agent.invoke(agent_input)

            # Extract output safely
            if isinstance(agent_response, dict):
                raw_output = agent_response.get("output", "").strip()
            # elif hasattr(agent_response, "content"):
            #     raw_output = agent_response.content.strip()
            else:
                raw_output = str(agent_response).strip()

            print(f"Agent raw output: {raw_output}")

            if "important" in raw_output.lower():
                state["items"][idx]["classification"] = "Important"
                state["items"][idx]["classification_method"] = "agent"
                continue
            elif "not important" in raw_output.lower():
                state["items"][idx]["classification"] = "Not Important"
                state["items"][idx]["classification_method"] = "agent"
                continue

        except Exception as e:
            print(f" Agent failed for '{title}': {e}")

        # Step 2: Fallback to direct LLM call with strict prompt
        try:
            print(f"🔁 Falling back to direct LLM classification for '{title}'")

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

            # Call Azure OpenAI directly
            llm = AzureChatOpenAI(
                azure_deployment="Eclair-gpt-4o",
                api_version="2025-01-01-preview",
                temperature=0.1,
                max_tokens=10
            )
            response = llm.invoke(prompt)
            raw_output = response.content.strip()
            print(f"LLM direct output: {raw_output}")

            if raw_output.lower() == "important":
                state["items"][idx]["classification"] = "Important"
                state["items"][idx]["classification_method"] = "llm_direct"
            elif raw_output.lower() == "not important":
                state["items"][idx]["classification"] = "Not Important"
                state["items"][idx]["classification_method"] = "llm_direct"
            else:
                # When in doubt → Important (per your rule)
                state["items"][idx]["classification"] = "Important"
                state["items"][idx]["classification_method"] = "llm_direct_uncertain"

            continue

        except Exception as e:
            print(f" Direct LLM classification failed for '{title}': {e}")
            # Final fallback: Important if uncertain
            state["items"][idx]["classification"] = "Important"
            state["items"][idx]["classification_method"] = "default_important"

    return state

def node_summarize(state):
    print("=== Summarization Stage ===")
    
    for idx, item in enumerate(state["items"]):
        state["items"][idx]["summary"] = None
        
        if not item.get("content"):
            print(f"Skipping item {idx} - no content")
            state["items"][idx]["summary"] = "No content available to summarize"
            continue
            
        try:
            print(f"Summarizing item {idx}: {item.get('title', 'Untitled')}")
            
            #  Correct input format: messages
            agent_input = {
                "messages": [
                    {
                        "role": "user",
                        "content": item['content']
                        
                    }
                ]
            }
            
            # Invoke agent
            raw_summary = summarization_agent.invoke(agent_input)
            
            # Extract final message (usually the last AIMessage)
            if isinstance(raw_summary, dict):
                last_message = raw_summary.get("messages", [])[-1]
                if hasattr(last_message, "content"):
                    summary = last_message.content
                else:
                    summary = str(last_message)
            else:
                summary = str(raw_summary)
            
            state["items"][idx]["summary"] = summary.strip()
            print(f"Successfully generated summary")
            
        except Exception as e:
            error_msg = f"Error processing item {idx}: {str(e)}"
            print(error_msg)
            state["items"][idx]["summary_error"] = error_msg
            state["items"][idx]["summary"] = "Summarization failed"
    
    return state


def node_tag(state):
    print("=== Tagging Stage ===")
    
    for idx, item in enumerate(state["items"]):
        state["items"][idx]["tags"] = []  # Initialize
        
        content = item.get("content")
        if not content:
            print(f"Skipping tagging for item {idx} - no content")
            continue

        try:
            print(f"Tagging item {idx}: {item.get('title', 'Untitled')}")

            #  Correct input: must be in 'messages'
            agent_input = {
                "messages": [
                    {
                        "role": "user",
                        "content": item['content']
                    }
                ]
            }

            # Invoke agent
            raw_result = tagging_agent.invoke(agent_input)

            # Extract last AI message content
            if isinstance(raw_result, dict):
                messages = raw_result.get("messages", [])
                # Last message is usually the AI response
                last_msg = messages[-1]
                if hasattr(last_msg, "content"):
                    tags_text = last_msg.content
                else:
                    tags_text = str(last_msg)
            else:
                tags_text = str(raw_result)

            print(f"Raw tags output: {tags_text}")

            # Parse into list
            tags_list = [t.strip() for t in tags_text.split(",") if t.strip()]

            # Limit or clean if needed
            state["items"][idx]["tags"] = tags_list

            print(f"Tags: {tags_list}")

        except Exception as e:
            print(f"[tag] ERROR processing item {idx}: {e}")
            state["items"][idx]["tags"] = []
            state["items"][idx]["tag_error"] = str(e)

    return state