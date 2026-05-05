import chromadb
from chromadb.config import Settings
from datetime import datetime
from typing import List, Dict, Optional, Any
import uuid

class ChromaDBManager:
    def __init__(self, db_path: str = "./chroma_db"):
        self.client = chromadb.PersistentClient(
            path=db_path,
            settings=Settings(allow_reset=True, anonymized_telemetry=False)
        )
        self.collection = self.client.get_or_create_collection(
            name="content_analysis",
            metadata={"hnsw:space": "cosine"}
        )
    
    def store_content(self, items: List[Dict], vendor: str) -> int:
        """Store processed items in ChromaDB with metadata"""
        if not items:
            print("⚠️ No items to store")
            return 0
            
        ids = []
        documents = []
        metadatas = []
        
        for item in items:
            # Create unique ID
            content_id = str(uuid.uuid4())
            
            # Combine content for embedding
            document_text = f"{item.get('title', '')} {item.get('summary', '')} {item.get('classification', '')}"
            
            # print(f"vendor in store_content: {vendor}")
            # Prepare metadata
            metadata = {
                "title": item.get('title', ''),
                "publish_date": item.get('publish_date', ''),
                "url": item.get('url', ''),
                "classification": item.get('classification', 'Not classified'),
                "summary": item.get('summary', ''),
                "tags": ','.join(item.get('tags', [])),
                "vendor": item.get('vendor', vendor),
                "processed_at": datetime.now().isoformat(),
                "source": "blog_scraper"
            }
            
            ids.append(content_id)
            documents.append(document_text)
            metadatas.append(metadata)
        
        # Store in ChromaDB
        self.collection.add(
            ids=ids,
            documents=documents,
            metadatas=metadatas
        )
        
        return len(ids)
    
    def semantic_search(self, query: str, n_results: int = 5, filters: Optional[dict] = None):
        """Perform semantic search on stored content"""
        results = self.collection.query(
            query_texts=[query],
            n_results=n_results,
            where=filters
        )
        
        return results
    
    def get_by_vendor(self, vendor: str, n_results: int = 10):
        """Get content by specific vendor"""
        return self.collection.get(
            where={"vendor": vendor},
            limit=n_results
        )
    
    def get_by_classification(self, classification: str, n_results: int = 10):
        """Get content by classification"""
        return self.collection.get(
            where={"classification": classification},
            limit=n_results
        )
    
    def get_all_content(self, n_results: int = 100):
        """Get all stored content"""
        return self.collection.get(limit=n_results)
    
    def delete_content(self, ids: List[str]):
        """Delete specific content items"""
        self.collection.delete(ids=ids)
    
    def reset_database(self):
        """Reset the entire database (use with caution!)"""
        self.client.reset()

def print_and_store_results(state: dict, db_path: str = "./chroma_db"):
    """Print results to console and store in ChromaDB"""
    # Initialize ChromaDB

    print(f"first state: {state}")
    db_manager = ChromaDBManager(db_path)
    
    # Extract items from state - handle different possible structures
    if "items" in state and isinstance(state["items"], list):
        items = state["items"]
        # print(f"inside print_and_store_results: {state['items']} items found")
        vendor = state.get("vendor")
    elif isinstance(state, list):
        items = state
        vendor = state[0].get("vendor", "Unknown") if len(state) > 0 else "Unknown"
    else:
        print(f" Unexpected state format: {type(state)}")
        return db_manager
    
    # Store in 
    # print(f"output send state and vendor: {items}, {vendor}")
    stored_count = db_manager.store_content(items, vendor)
    print(f"\n {stored_count} items stored in ChromaDB for semantic search")

    # Return the database manager for further operations
    conte = db_manager.get_all_content(n_results=10)
    # print(conte)  # Example to show stored content
    
    return db_manager
