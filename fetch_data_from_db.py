# hybrid_qa_system.py
import chromadb
from chromadb.config import Settings
import os
from dotenv import load_dotenv
import warnings

# Suppress the ONNX warning
warnings.filterwarnings("ignore", message="Unsupported Windows version")

class HybridQASystem:
    def __init__(self, db_path: str = "./chroma_db"):
        try:
            # Use persistent client to access your stored data
            self.client = chromadb.PersistentClient(
                path=db_path,
                settings=Settings(anonymized_telemetry=False)
            )
            
            self.collection = self.client.get_collection("content_analysis")
            self.db_connected = True
            print(" ChromaDB connected successfully")
            
            # Verify data exists
            count = self.collection.count()
            print(f" Database contains {count} items")
            
        except Exception as e:
            print(f" ChromaDB connection failed: {e}")
            # Try to create collection if it doesn't exist
            try:
                self.collection = self.client.get_or_create_collection(
                    name="content_analysis",
                    metadata={"hnsw:space": "cosine"}
                )
                self.db_connected = True
                print(" Created new collection")
            except:
                self.db_connected = False
                self.collection = None
        
        # Initialize LLM (only when needed)
        self.llm = None
        load_dotenv()
    
    def check_db_health(self):
        """Check if ChromaDB is working properly"""
        if not self.db_connected or not self.collection:
            return False
        
        try:
            count = self.collection.count()
            print(f" Database health check: {count} items")
            return count > 0
        except Exception as e:
            print(f" Database health check failed: {e}")
            return False
    
    def get_relevant_content(self, query: str, similarity_threshold: float = 0.2, max_results: int = 5):
        """Get relevant content from ChromaDB with similarity scoring"""
        if not self.check_db_health():
            print(" ChromaDB not available or empty, skipping knowledge base check")
            return []
        
        try:
            print(f" Searching for: '{query}'")
            results = self.collection.query(
                query_texts=[query],
                n_results=max_results,
                include=['metadatas', 'documents', 'distances']
            )
            
            print(f" Raw results: {len(results['ids'][0]) if results['ids'] else 0} items found")
            
            relevant_content = []
            for metadata, document, distance in zip(results['metadatas'][0], results['documents'][0], results['distances'][0]):
                similarity = 1 - distance
                print(f"   - Similarity: {similarity:.1%} - {metadata.get('title', 'Unknown')}")
                
                if similarity >= similarity_threshold:
                    relevant_content.append({
                        'content': document,
                        'metadata': metadata,
                        'similarity': similarity
                    })
            
            print(f" Relevant items after threshold: {len(relevant_content)}")
            return relevant_content
            
        except Exception as e:
            print(f" Error querying ChromaDB: {e}")
            return []
    
    def initialize_llm(self):
        """Initialize LLM only when needed"""
        if self.llm is None:
            try:
                from langchain_openai import AzureChatOpenAI
                self.llm = AzureChatOpenAI(
                    model= os.getenv("AZURE_OPENAI_DEPLOYMENT_NAME"),
                    api_key=os.getenv("AZURE_OPENAI_API_KEY"),
                    api_version="2025-01-01-preview",
                    azure_endpoint=os.getenv("AZURE_OPENAI_ENDPOINT"),
                    temperature=0.1
                )
                print(" LLM initialized successfully")
            except Exception as e:
                print(f" LLM initialization failed: {e}")
                self.llm = None
    
    def generate_llm_response(self, query: str):
        """Generate response using LLM when no relevant content is found"""
        self.initialize_llm()
        
        if self.llm is None:
            return "I apologize, but the AI service is currently unavailable. Please try again later."
        
        prompt = f"""
        You are an expert assistant specializing in business automation, AI, and enterprise software.
        Please provide a helpful and accurate response to the following question.
        
        Question: {query}
        
        Please provide a comprehensive, well-structured answer. Focus on:
        - Recent developments and updates
        - Practical applications and benefits
        - Industry trends and insights
        
        If you're unsure about any information, please indicate that clearly.
        
        Answer:
        """
        
        try:
            from langchain.schema import HumanMessage
            response = self.llm.invoke([HumanMessage(content=prompt)])
            return response.content
        except Exception as e:
            return f"I apologize, but I encountered an error generating a response: {str(e)}"
    
    def generate_answer_from_content(self, query: str, relevant_content: list):
        """Generate answer using the relevant content from ChromaDB"""
        self.initialize_llm()
        
        if self.llm is None:
            return self.generate_llm_response(query)
        
        # Prepare context from relevant content
        context = "\n\n".join([
            f"Source {i+1} (Relevance: {content['similarity']:.0%}):\n"
            f"Title: {content['metadata'].get('title', 'Unknown')}\n"
            f"Date: {content['metadata'].get('publish_date', 'Unknown')}\n"
            f"Content: {content['content']}\n"
            f"URL: {content['metadata'].get('url', 'No URL')}"
            f"classification: {content['metadata'].get('classification', 'Not classified')}\n"
            f"Summary: {content['metadata'].get('summary', 'No summary')}\n"
            f"Tags: {content['metadata'].get('tags', [])}\n"
            for i, content in enumerate(relevant_content)
        ])
        
        prompt = f"""
        Based EXCLUSIVELY on the following context from our knowledge base, please answer the user's question.
        Do not use any external knowledge or information not present in the context.
        
        Context:
        {context}
        
        Question: {query}
        
        Requirements:
        1. Answer using ONLY the information provided in the context
        2. If the context doesn't contain enough information to answer the question, say: "I don't have enough specific information about this in my knowledge base."
        3. Cite specific sources by number (e.g., "According to Source 1...")
        4. Be precise and factual
        5. If different sources conflict, mention this
        
        Answer:
        """
        
        try:
            from langchain.schema import HumanMessage
            response = self.llm.invoke([HumanMessage(content=prompt)])
            return response.content
        except Exception as e:
            return f"I apologize, but I encountered an error generating a response: {str(e)}"
    
    def ask_question(self, query: str, similarity_threshold: float = 0.2):
        """
        Main function to answer questions
        - First checks ChromaDB for relevant content
        - If found, generates answer from that content
        - If not found, uses LLM to generate response
        """
        print(f"\n Question: {query}")
        print("="*60)
        
        # Step 1: Check ChromaDB for relevant content
        relevant_content = self.get_relevant_content(query, similarity_threshold)
        
        if relevant_content:
            print(f" Found {len(relevant_content)} relevant documents in knowledge base")
            print(" Top relevance scores:")
            for content in relevant_content:
                print(f"   - {content['similarity']:.0%}: {content['metadata'].get('title', 'Unknown')}")
            
            # Step 2: Generate answer from relevant content
            print("\n Generating answer from knowledge base...")
            answer = self.generate_answer_from_content(query, relevant_content)
            source = "knowledge_base"
            
        else:
            print(" No relevant content found in knowledge base")
            print(" Falling back to LLM for general response...")
            
            # Step 3: Use LLM to generate response
            answer = self.generate_llm_response(query)
            source = "llm"
        
        return {
            "answer": answer,
            "source": source,
            "relevant_content": relevant_content,
            "has_knowledge_base": self.check_db_health()
        }
    
    def format_response(self, response: dict):
        """Format the response for display"""
        print("\n" + "="*60)
        print(" ANSWER")
        print("="*60)
        
        if response['source'] == 'knowledge_base':
            print(" Source: Knowledge Base (Based on scraped content)")
            print("\n Answer:")
            print(response['answer'])
            
            if response['relevant_content']:
                print("\n References:")
                for i, content in enumerate(response['relevant_content'], 1):
                    print(f"{i}. {content['metadata'].get('title', 'Unknown')}")
                    print(f"   Relevance: {content['similarity']:.0%}")
                    if content['metadata'].get('publish_date'):
                        print(f"   Date: {content['metadata'].get('publish_date')}")
                    if content['metadata'].get('url'):
                        print(f"   URL: {content['metadata'].get('url')}")
                    if content['metadata'].get('classification'):
                        print(f"   Classification: {content['metadata'].get('classification')}")
                    if content['metadata'].get('summary'):
                        print(f"   Summary: {content['metadata'].get('summary')}")
                    if content['metadata'].get('tags'):
                        print(f"   Tags: {', '.join(content['metadata'].get('tags', []))}")
                    print()
                
        else:
            print(" Source: AI Model (General knowledge)")
            if not response['has_knowledge_base']:
                print(" Note: Knowledge base is currently unavailable.")
            print("\n Answer:")
            print(response['answer'])

# Test function to verify ChromaDB connection
def test_chromadb_connection():
    print("Testing ChromaDB connection...")
    try:
        qa_system = HybridQASystem()
        if qa_system.check_db_health():
            print(" ChromaDB is working correctly!")
            
            # Test with a simple query
            test_query = "test connection"
            results = qa_system.collection.query(
                query_texts=[test_query],
                n_results=1
            )
            print(f"Database contains {len(results['ids'][0]) if results['ids'] else 0} items")
        else:
            print(" ChromaDB is not available")
            
    except Exception as e:
        print(f" ChromaDB test failed: {e}")

# Interactive mode
def interactive_hybrid_qa():
    qa_system = HybridQASystem()
    
    print(" HYBRID QUESTION ANSWERING SYSTEM")
    print("="*60)
    print("System status:")
    print(f" Knowledge Base: {' Available' if qa_system.check_db_health() else ' Unavailable'}")
    print(" AI Model: Ready")
    print("="*60)
    print("I'll first check our knowledge base, then use AI if needed.")
    print("Type 'exit' to quit")
    print("="*60)
    
    while True:
        query = input("\n Your question: ").strip()
        
        if query.lower() in ['exit', 'quit', 'bye']:
            print(" Goodbye!")
            break
        
        if not query:
            continue
        
        # Get answer
        response = qa_system.ask_question(query)
        
        # Format and display response
        qa_system.format_response(response)

if __name__ == "__main__":
    # First test the connection
    test_chromadb_connection()
    
    print("\n" + "="*60)
    # Then run interactive mode
    interactive_hybrid_qa()