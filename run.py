import time
import schedule
from typing import Dict, List
from workflow.graph import multi_agent_graph
from core.press_relase_working import scrape_recent_press_releases
from match import filter_relevant_news
from core.my_youtube_scraper import fetch_latest_videos
from delivery.email_notification import send_email_notification
from core.store_chromadb import print_and_store_results

COMPANIES = [
    {
        "vendor": "Microsoft Azure",
        "url": "https://azure.microsoft.com/en-us/blog/"
    },
    # {
    #     "vendor": "ServiceNow",
    #     "url": "https://www.servicenow.com/blogs"
    # },
    # {
    #     "vendor": "UiPath",
    #     "url": "https://www.uipath.com/blog"
    # },
    # {
    #     "vendor": "Automation Anywhere",
    #     "url": "https://www.automationanywhere.com/company/blog"
    # },
    # {
    #     "vendor": "Appian",
    #     "url": "https://appian.com/blog/"
    # }
]

press_relase_links = [
    "https://news.microsoft.com/source/topics/ai/",
    # "https://news.microsoft.com/source/view-all/",
    # "https://appian.com/about/explore/press-releases",
    # "https://www.servicenow.com/company/media.html",
    # "https://www.automationanywhere.com/company/press-room",
    # "https://www.theverge.com/ai-artificial-intelligence",
    # "https://techcrunch.com/category/artificial-intelligence/",
    # "https://techcrunch.com/latest/"
]

def run_pipeline():
    """Run the complete pipeline for all companies"""
    print(f"\n Starting pipeline run at {time.strftime('%Y-%m-%d %H:%M:%S')}")
    all_results = []

    all_news = []
    # 1. Scrape recent press releases
    print(" Scraping recent press releases...")
    for link in press_relase_links:
        press_relase = scrape_recent_press_releases(link)
        if press_relase:
            all_news.extend(press_relase)
            print(f" Scraped {len(press_relase)} press releases from {link}")

    for site in COMPANIES:
        print(f"\n=== Processing {site['vendor']} ===")
        state: Dict = {
            "vendor": site["vendor"],
            "url": site["url"],
            "items": []  # Will be filled by ingest
        }

        # print(f"state: {state}")
        try:
            final_state = multi_agent_graph.invoke(state)
            print(f"final state output: {final_state['items']}")
            # print(f"Finished {site['vendor']}: {len(final_state['items'])} items processed.")

            vendor_news = filter_relevant_news(all_news, site["vendor"])
            
            if vendor_news:
                print(" Adding matched press articles to blog content...")
                # Optionally add source tag
                for news in vendor_news:
                    news["source_type"] = "press"
                for blog in final_state["items"]:
                    blog["source_type"] = "blog"

                # Combine blog + matched press
                final_state["items"] = final_state["items"] + vendor_news
                print(f"Total combined items: {len(final_state['items'])}")
            else:
                print(" No relevant press articles found.")

            # youtube_data = fetch_latest_videos(site["vendor"])

            print(" Storing results in database...")
            store_database = print_and_store_results(final_state["items"])
           
            # 4. Filter for important content only
            # important_items = filter_important_content(final_state["items"])

            print(f"final_state: {final_state['items']}")
            email_sent = send_email_notification(final_state['items'], final_state["vendor"])

            # if len(important_items) > 0:
            #     print(" Sending email notification...")
            #     email_sent = send_email_notification(important_items, final_state["vendor"])
            #     if email_sent:
            #         print(f" Email sent successfully for {final_state['vendor']}")
            # else:
            #     print(f" No important items found for {final_state['vendor']}. No email sent.")
            
            all_results.extend(final_state["items"])

        except Exception as e:
            print(f" Error processing {site['vendor']}: {e}")
            continue

    # Print all results summary
    print(f"\n Total results processed: {len(all_results)}")

    return all_results

def filter_important_content(items: List[Dict]) -> List[Dict]:
        """Filter only important content for notifications"""
        for item in items:
            print(f"items: {item.get('classification')}")
        return [item for item in items if item.get("classification") == "Important"]

def run_once():
    """Run the pipeline once and exit"""
    results = run_pipeline()
    print("Single run completed")
    return results

def run_scheduled(schedule_time="17:02"):
    """Run the pipeline on a schedule"""
    print(f"Starting scheduled pipeline runner for {schedule_time}...")
    
    # Clear any existing schedules
    schedule.clear()
    
    # Schedule at the specific time
    schedule.every().day.at(schedule_time).do(run_pipeline)
    
    print("Scheduled jobs:")
    for job in schedule.jobs:
        print(f"  - {job}")
    
    print(f"\n Waiting for {schedule_time}. Press Ctrl+C to exit.")
    
    try:
        while True:
            schedule.run_pending()
            time.sleep(60)  # Check every minute
    except KeyboardInterrupt:
        print("\n Stopping scheduler...")

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='Run the vendor pipeline')
    parser.add_argument('--schedule', action='store_true', help='Run on a schedule')
    parser.add_argument('--time', type=str, default="17:02", help='Specific time to run (format: HH:MM, default: 17:02)')
    parser.add_argument('--once', action='store_true', help='Run once and exit')
    
    args = parser.parse_args()
    
    if args.schedule:
        run_scheduled(args.time)
    elif args.once:
        run_once()
    else:
        # Default behavior: run once
        run_once()