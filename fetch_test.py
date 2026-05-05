# debug_chromadb.py
import chromadb
from chromadb.config import Settings

def debug_chromadb():
    print("🔍 Debugging ChromaDB...")
    
    try:
        # Connect to your persistent database
        client = chromadb.PersistentClient(
            path="./chroma_db",
            settings=Settings(anonymized_telemetry=False)
        )
        
        # Check if collection exists
        collections = client.list_collections()
        print(f"📋 Collections found: {[col.name for col in collections]}")
        
        if "content_analysis" in [col.name for col in collections]:
            collection = client.get_collection("content_analysis")
            count = collection.count()
            print(f"✅ Collection 'content_analysis' found with {count} items")
            
            # Show some sample data
            if count > 0:
                results = collection.get()
                print(f"📊 Sample data:")
                for i, (id, metadata) in enumerate(zip(results['ids'], results['metadatas'])):
                    print(f"{i+1}. ID: {id}")
                    print(f"   Title: {metadata.get('title', 'N/A')}")
                    print(f"   Vendor: {metadata.get('vendor', 'N/A')}")
                    print(f"   URL: {metadata.get('url', 'N/A')}")
                    print()
        else:
            print("❌ Collection 'content_analysis' not found")
            
    except Exception as e:
        print(f"❌ Debug failed: {e}")

if __name__ == "__main__":
    debug_chromadb()