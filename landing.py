import os
import json
from pathlib import Path
from typing import List, Dict, Any, Optional
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

class AgenticDocumentExtractor:
    def __init__(self, api_key: Optional[str] = None, config_method: str = "env"):
        """
        Initialize the Agentic Document Extractor
        
        Args:
            api_key (str, optional): Your Vision Agent API key
            config_method (str): Method to set API key ("env", "config", "settings")
        """
        self.config_method = config_method
        self._setup_api_key(api_key)
        
        # Import after API key is set to avoid "Illegal header value" error
        from agentic_doc.parse import parse
        self.parse = parse
    
    def _setup_api_key(self, api_key: Optional[str]):
        """Set up API key using the specified method"""
        if self.config_method == "env":
            self._setup_env_api_key(api_key)
        elif self.config_method == "config":
            self._setup_config_api_key(api_key)
        elif self.config_method == "settings":
            self._setup_settings_api_key(api_key)
        else:
            raise ValueError("config_method must be 'env', 'config', or 'settings'")
    
    def _setup_env_api_key(self, api_key: Optional[str]):
        """Set API key as environment variable"""
        if api_key:
            os.environ['VISION_AGENT_API_KEY'] = api_key
        elif 'VISION_AGENT_API_KEY' not in os.environ:
            raise ValueError(
                "API key must be provided either as parameter or VISION_AGENT_API_KEY environment variable.\n"
                "Set it using:\n"
                "  - Environment variable: export VISION_AGENT_API_KEY=your_api_key\n"
                "  - .env file: VISION_AGENT_API_KEY=your_api_key\n"
                "  - Constructor parameter: AgenticDocumentExtractor(api_key='your_key')"
            )
    
    def _setup_config_api_key(self, api_key: Optional[str]):
        """Set API key using ParseConfig class (v0.3.0+)"""
        if not api_key:
            raise ValueError("API key is required when using config_method='config'")
        
        try:
            from agentic_doc.config import ParseConfig
            self.config = ParseConfig(api_key=api_key)
        except ImportError:
            raise ImportError(
                "ParseConfig is not available. This requires agentic-doc v0.3.0 or later.\n"
                "Either upgrade with 'pip install --upgrade agentic-doc' or use config_method='env'"
            )
    
    def _setup_settings_api_key(self, api_key: Optional[str]):
        """Set API key using Settings class (v0.2.10 and earlier)"""
        if not api_key:
            raise ValueError("API key is required when using config_method='settings'")
        
        try:
            from agentic_doc.config import settings
            settings.vision_agent_api_key = api_key
        except ImportError:
            raise ImportError(
                "Settings class is not available. This is for agentic-doc v0.2.10 and earlier.\n"
                "Either downgrade or use config_method='env' or config_method='config'"
            )
    
    @staticmethod
    def verify_api_key_setup():
        """Verify that the API key is properly configured"""
        status = {
            "env_variable": os.environ.get('VISION_AGENT_API_KEY') is not None,
            "env_value": os.environ.get('VISION_AGENT_API_KEY', 'Not set')[:10] + "..." if os.environ.get('VISION_AGENT_API_KEY') else 'Not set'
        }
        
        # Check for common .env file
        env_file = Path('.env')
        if env_file.exists():
            try:
                with open(env_file, 'r') as f:
                    content = f.read()
                    status["env_file_exists"] = True
                    status["env_file_has_key"] = 'VISION_AGENT_API_KEY' in content
            except:
                status["env_file_exists"] = False
                status["env_file_has_key"] = False
        else:
            status["env_file_exists"] = False
            status["env_file_has_key"] = False
        
        return status
    
    def extract_single_document(self, file_path: str, save_results: bool = False, 
                              result_save_dir: Optional[str] = None) -> Dict[str, Any]:
        """
        Extract data from a single document
        
        Args:
            file_path (str): Path to the document file (PDF, image, etc.)
            save_results (bool): Whether to save results to disk
            result_save_dir (str, optional): Directory to save results
            
        Returns:
            dict: Extracted document data with markdown and chunks
        """
        try:
            # Check if file exists
            if not Path(file_path).exists():
                return {
                    "success": False,
                    "file_path": file_path,
                    "error": f"File not found: {file_path}"
                }
            
            # Parse the document - FIXED: pass file_path directly, not as keyword argument
            if save_results and result_save_dir:
                # Create result directory if it doesn't exist
                Path(result_save_dir).mkdir(parents=True, exist_ok=True)
                result = self.parse(file_path, result_save_dir=result_save_dir)
            else:
                result = self.parse(file_path)
            
            # FIXED: Handle the result correctly - it's a list of ParsedDocument objects
            if not result or len(result) == 0:
                return {
                    "success": False,
                    "file_path": file_path,
                    "error": "No results returned from parsing"
                }
            
            # Extract the first result (assuming single document)
            doc_result = result[0]
            
            # FIXED: Access the correct attributes
            return {
                "success": True,
                "file_path": file_path,
                "markdown": doc_result.markdown,  # This should work
                "chunks": doc_result.chunks,      # This should work
                "result_path": getattr(doc_result, 'result_path', None),
                "metadata": {
                    "config_method": self.config_method,
                    "saved_to_disk": save_results and result_save_dir is not None,
                    "num_pages": getattr(doc_result, 'num_pages', None),
                    "file_size": Path(file_path).stat().st_size if Path(file_path).exists() else None
                }
            }
            
        except Exception as e:
            error_msg = str(e)
            
            # Provide specific guidance for common errors
            if "Illegal header value b'Basic '" in error_msg:
                error_msg += (
                    "\n\nThis error suggests the API key is not set correctly. Try:\n"
                    "1. Set API key before importing: os.environ['VISION_AGENT_API_KEY'] = 'your_key'\n"
                    "2. Restart your environment (terminal, IDE, Jupyter notebook)\n"
                    "3. Verify API key with AgenticDocumentExtractor.verify_api_key_setup()"
                )
            elif "User Not Found" in error_msg or "Check Your API Key" in error_msg:
                error_msg += (
                    "\n\nAPI key verification failed. Try:\n"
                    "1. Copy your key directly from the LandingAI dashboard\n"
                    "2. Restart your environment\n"
                    "3. Check for typos in your API key"
                )
            elif "Missing Authorization Header" in error_msg:
                error_msg += (
                    "\n\nAuthorization header missing. This usually means:\n"
                    "1. API key is not set correctly\n"
                    "2. You might be calling the API directly - use headers = {'Authorization': f'Basic {api_key}'}"
                )
            
            return {
                "success": False,
                "file_path": file_path,
                "error": error_msg,
                "troubleshooting_performed": True
            }
    
    def extract_batch_documents(self, file_paths: List[str], 
                              result_save_dir: Optional[str] = None) -> List[Dict[str, Any]]:
        """Extract data from multiple documents"""
        results = []
        
        for file_path in file_paths:
            print(f"Processing: {file_path}")
            result = self.extract_single_document(
                file_path, 
                save_results=bool(result_save_dir),
                result_save_dir=result_save_dir
            )
            results.append(result)
        
        return results
    
    def extract_from_directory(self, directory_path: str, 
                             file_extensions: List[str] = None,
                             result_save_dir: Optional[str] = None) -> List[Dict[str, Any]]:
        """Extract data from all documents in a directory"""
        if file_extensions is None:
            file_extensions = ['.pdf', '.png', '.jpg', '.jpeg', '.tiff', '.bmp']
        
        directory = Path(directory_path)
        if not directory.exists():
            print(f"Directory not found: {directory_path}")
            return []
        
        file_paths = []
        
        # Find all files with specified extensions
        for ext in file_extensions:
            file_paths.extend(directory.glob(f"*{ext}"))
            file_paths.extend(directory.glob(f"*{ext.upper()}"))
        
        # Convert to strings
        file_paths = [str(path) for path in file_paths]
        
        if not file_paths:
            print(f"No files found with extensions {file_extensions} in {directory_path}")
            return []
        
        print(f"Found {len(file_paths)} files to process")
        return self.extract_batch_documents(file_paths, result_save_dir)

# Utility functions for processing results
def display_extraction_results(result: Dict[str, Any]):
    """Display extraction results in a formatted way"""
    if not result["success"]:
        print(f"❌ Error processing {result['file_path']}: {result['error']}")
        return
    
    print(f"✅ Successfully processed: {result['file_path']}")
    print("\n" + "="*50)
    print("EXTRACTED MARKDOWN:")
    print("="*50)
    print(result["markdown"][:1000] + "..." if len(result["markdown"]) > 1000 else result["markdown"])
    
    print("\n" + "="*50)
    print("STRUCTURED CHUNKS:")
    print("="*50)
    print(f"Total chunks: {len(result['chunks'])}")
    for i, chunk in enumerate(result["chunks"][:3], 1):  # Show first 3 chunks
        print(f"\nChunk {i}:")
        chunk_dict = chunk.__dict__ if hasattr(chunk, '__dict__') else chunk
        if isinstance(chunk_dict, dict):
            print(f"  Type: {chunk_dict.get('type', 'Unknown')}")
            content = chunk_dict.get('content', '')
            print(f"  Content: {str(content)[:200]}...")
        else:
            print(f"  Content: {str(chunk)[:200]}...")
    
    if len(result['chunks']) > 3:
        print(f"... and {len(result['chunks']) - 3} more chunks")
    
    if result.get("result_path"):
        print(f"\n💾 Results saved to: {result['result_path']}")

def save_batch_results(results: List[Dict[str, Any]], output_file: str):
    """Save batch processing results to JSON file"""
    # Prepare data for JSON serialization
    json_results = []
    for result in results:
        json_result = {
            "file_path": result["file_path"],
            "success": result["success"]
        }
        
        if result["success"]:
            # Convert chunks to serializable format
            chunks_data = []
            for chunk in result["chunks"]:
                if hasattr(chunk, '__dict__'):
                    chunks_data.append(chunk.__dict__)
                else:
                    chunks_data.append(str(chunk))
            
            json_result.update({
                "markdown": result["markdown"],
                "chunks": chunks_data,
                "result_path": result.get("result_path"),
                "metadata": result.get("metadata", {})
            })
        else:
            json_result["error"] = result["error"]
        
        json_results.append(json_result)
    
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(json_results, f, indent=2, ensure_ascii=False)
    
    print(f"📄 Batch results saved to: {output_file}")

# FIXED: Simplified pipeline function
def run_example_pipeline(pdf_path: str = "sample.pdf"):
    """
    Process a PDF file and return the extracted data
    
    Args:
        pdf_path (str): Path to the PDF file to process
        
    Returns:
        dict: Extracted data
    """
    try:
        # Create necessary directories if they don't exist
        output_dir = Path("./processed_documents")
        output_dir.mkdir(exist_ok=True)
        
        # Initialize the extractor
        extractor = AgenticDocumentExtractor()
        
        # Process the PDF file using the fixed extract_single_document method
        print(f"Processing PDF: {pdf_path}")
        result = extractor.extract_single_document(
            pdf_path,
            save_results=True,
            result_save_dir=str(output_dir)
        )
        
        if result["success"]:
            # Save a summary JSON file
            output_file = output_dir / f"{Path(pdf_path).stem}_summary.json"
            
            # Create a clean summary
            summary = {
                'file_name': Path(pdf_path).name,
                'status': 'success',
                'markdown_length': len(result['markdown']),
                'num_chunks': len(result['chunks']),
                'markdown_preview': result['markdown'][:500] + "..." if len(result['markdown']) > 500 else result['markdown'],
                'metadata': result.get('metadata', {})
            }
            
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(summary, f, indent=2, ensure_ascii=False)
                
            print(f"✅ Processing complete! Results saved to: {output_file}")
            return result
        else:
            print(f"❌ Processing failed: {result['error']}")
            return result
            
    except Exception as e:
        error_result = {"error": str(e), "status": "failed"}
        print(f"❌ Error processing PDF: {e}")
        return error_result

# Example usage and main script
if __name__ == "__main__":
    print("=== API KEY SETUP VERIFICATION ===")
    key_status = AgenticDocumentExtractor.verify_api_key_setup()
    print("API Key Status:")
    for key, value in key_status.items():
        print(f"  {key}: {value}")
    
    try:
        extractor = AgenticDocumentExtractor(config_method="env")
        print("✅ Successfully initialized with environment variable method")
    except ValueError as e:
        print(f"❌ Environment method failed: {e}")
        exit(1)
    
    # Test with real file paths
    print("\n=== SINGLE DOCUMENT EXTRACTION ===")
    
    # Look for sample files in current directory
    sample_files = ["sample-invoice.pdf", "test.pdf", "document.pdf"]
    test_file = None
    
    for file in sample_files:
        if Path(file).exists():
            test_file = file
            break
    
    if test_file:
        print(f"Found test file: {test_file}")
        single_result = extractor.extract_single_document(test_file)
        display_extraction_results(single_result)
    else:
        print("No test files found. Place a PDF file in the current directory to test.")
        print("Looking for: sample-invoice.pdf, test.pdf, or document.pdf")
    
    # Test the pipeline function
    print("\n=== PIPELINE TEST ===")
    if test_file:
        result = run_example_pipeline(test_file)
        print("\nPipeline Result Summary:")
        if result.get("success"):
            print(f"✅ Success! Extracted {len(result['markdown'])} characters of text")
            print(f"📊 Found {len(result['chunks'])} data chunks")
        else:
            print(f"❌ Failed: {result.get('error', 'Unknown error')}")
    else:
        print("Skipping pipeline test - no PDF files found")
    
    print("\n=== SETUP COMPLETE ===")
    print("To test with your own documents:")
    print("1. Place PDF/image files in the current directory")
    print("2. Run: result = extractor.extract_single_document('your-file.pdf')")
    print("3. Or use: result = run_example_pipeline('your-file.pdf')")