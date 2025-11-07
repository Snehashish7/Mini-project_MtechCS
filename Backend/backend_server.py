import os
import re
from textwrap import dedent
from flask import Flask, request, jsonify
from flask_cors import CORS
from werkzeug.utils import secure_filename
from agno.agent import Agent
from agno.models.google import Gemini
from agno.tools.duckduckgo import DuckDuckGoTools
from dotenv import load_dotenv
import PyPDF2
import docx

# Flask app setup
app = Flask(__name__)
CORS(app)
load_dotenv()

UPLOAD_FOLDER = 'uploads'
ALLOWED_EXTENSIONS = {'pdf', 'txt', 'docx'}
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = MAX_FILE_SIZE

# API Keys - Replace with your actual keys
GEMINI_API_KEY_0 = os.getenv('GEMINI_API_KEY_0')
GEMINI_API_KEY_1 = os.getenv('GEMINI_API_KEY_1')

# --- Agent 0: Document Analyzer ---
document_analyzer_agent = Agent(
    name="Research Paper Analyzer",
    model=Gemini(id="gemini-2.0-flash-exp", api_key=GEMINI_API_KEY_0),
    instructions=dedent("""\
        You are an expert at analyzing research papers and identifying their primary field of study.

        Given the text content of a research paper, you will:
        1. Analyze the abstract, introduction, and key terminology
        2. Identify the primary research field/area (e.g., "Transformers in AI", "CRISPR Gene Editing", "Quantum Computing")
        3. Be specific but concise in naming the field

        VERY IMPORTANT: Respond with ONLY the field name. Do not add any extra text, explanation, or formatting.

        Example Response:
        Transformers in Natural Language Processing
    """),
    markdown=False,
)

# --- Agent 1: Scientist Name Finder ---
scientist_finder_agent = Agent(
    name="Scientist Name Finder",
    model=Gemini(id="gemini-2.0-flash-exp", api_key=GEMINI_API_KEY_0),
    tools=[DuckDuckGoTools()],
    instructions=dedent("""\
        You find the names of top scientists in a given research field.

        IMPORTANT: Do not list the authors of the paper as the top scientist.
                        
        For any research field provided, search and identify the 3 most influential scientists/researchers.
        Focus on:
        - Foundational contributors
        - Highly cited researchers
        - Award winners in the field

        Output ONLY a simple numbered list with just the names:
        1. Full Name One
        2. Full Name Two
        3. Full Name Three

        Do NOT add any other text, explanations, or details.
    """),
    markdown=False,
)

# --- Agent 2: Contact Finder ---
contact_finder_agent = Agent(
    name="Contact Information Finder",
    model=Gemini(id='gemini-2.0-flash', api_key=GEMINI_API_KEY_1),
    tools=[DuckDuckGoTools()],
    instructions=dedent("""\
        You search for professional contact information for scientists.

        For each scientist name you receive, search for:
        1. University email addresses (.edu domains)
        2. Research lab/institute emails
        3. Official homepage URLs with contact info

        Search strategies:
        - "[Name] university email"
        - "[Name] faculty profile"
        - "[Name] contact"
        - "[Name] research group"

        For EACH scientist, respond in this EXACT format:
        NAME: [Scientist Name]
        CONTACT: [email@university.edu OR homepage URL OR "Not found"]
        ---
                        
        IMPORTANT: If you cannot find email address of the scientist find the homepage link surely.

        CRITICAL: If you cannot find contact info, write "Not found" - do NOT make up emails!
    """),
    markdown=False,
)

# --- File Processing Functions ---
def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def extract_text_from_pdf(file_path):
    """Extract text from PDF file"""
    text = ""
    try:
        with open(file_path, 'rb') as file:
            pdf_reader = PyPDF2.PdfReader(file)
            for page in pdf_reader.pages:
                text += page.extract_text()
    except Exception as e:
        raise Exception(f"Error reading PDF: {str(e)}")
    return text

def extract_text_from_docx(file_path):
    """Extract text from DOCX file"""
    try:
        doc = docx.Document(file_path)
        text = "\n".join([paragraph.text for paragraph in doc.paragraphs])
    except Exception as e:
        raise Exception(f"Error reading DOCX: {str(e)}")
    return text

def extract_text_from_txt(file_path):
    """Extract text from TXT file"""
    try:
        with open(file_path, 'r', encoding='utf-8') as file:
            text = file.read()
    except Exception as e:
        raise Exception(f"Error reading TXT: {str(e)}")
    return text

def extract_text(file_path):
    """Extract text based on file extension"""
    extension = file_path.rsplit('.', 1)[1].lower()
    if extension == 'pdf':
        return extract_text_from_pdf(file_path)
    elif extension == 'docx':
        return extract_text_from_docx(file_path)
    elif extension == 'txt':
        return extract_text_from_txt(file_path)
    else:
        raise Exception("Unsupported file type")

def extract_scientist_names(response_text):
    """Extract scientist names from numbered list"""
    names = []
    # Pattern: 1. Name, 2. Name, etc.
    pattern = r'^\s*\d+[\.\)]\s*(.+)$'
    matches = re.findall(pattern, response_text, re.MULTILINE)
    
    for match in matches:
        name = match.strip()
        # Remove any extra formatting
        name = re.sub(r'[\*\#\-\"]', '', name).strip()
        if name and len(name) > 2:  # Valid name
            names.append(name)
    
    return names[:3]  # Return top 3

def parse_contact_info(response_text, scientist_names):
    """Parse contact information from agent response"""
    contacts = {}
    
    # Split by --- separator
    sections = response_text.split('---')
    
    for section in sections:
        name_match = re.search(r'NAME:\s*(.+?)(?:\n|$)', section, re.IGNORECASE)
        contact_match = re.search(r'CONTACT:\s*(.+?)(?:\n|$)', section, re.IGNORECASE)
        
        if name_match and contact_match:
            name = name_match.group(1).strip()
            contact = contact_match.group(1).strip()
            contacts[name] = contact
    
    # If parsing failed, return "Not found" for all
    if not contacts:
        for name in scientist_names:
            contacts[name] = "Not found"
    
    return contacts

def generate_message(scientist_name, field, has_contact):
    """Generate a personalized message"""
    if has_contact:
        return f"Dear {scientist_name.split()[-1] if ' ' in scientist_name else scientist_name}, congratulations on your pioneering contributions to {field}. Your research has significantly advanced our understanding and opened new avenues for innovation in this field."
    else:
        return f"Congratulations on your groundbreaking work in {field}. Your contributions have been instrumental in shaping this research area."

# --- API Endpoints ---
@app.route('/api/analyze-paper', methods=['POST'])
def analyze_paper():
    try:
        # Check if file is present
        if 'file' not in request.files:
            return jsonify({'error': 'No file uploaded'}), 400
        
        file = request.files['file']
        
        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400
        
        if not allowed_file(file.filename):
            return jsonify({'error': 'Invalid file type. Please upload PDF, TXT, or DOCX'}), 400
        
        # Save file
        filename = secure_filename(file.filename)
        file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(file_path)
        
        try:
            print(f"\n{'='*60}")
            print(f"📄 Processing: {filename}")
            print(f"{'='*60}")
            
            # Extract text from document
            paper_text = extract_text(file_path)
            paper_text_sample = paper_text[:5000]
            
            # STAGE 1: Identify Research Field
            print("\n🔬 STAGE 1: Analyzing research field...")
            field_query = f"Analyze this research paper and identify its primary research field:\n\n{paper_text_sample}"
            field_response = document_analyzer_agent.run(field_query)
            research_field = field_response.content.strip()
            print(f"✅ Field detected: {research_field}")
            
            # STAGE 2: Find Scientist Names (MUST SUCCEED)
            print(f"\n👥 STAGE 2: Finding top scientists in {research_field}...")
            names_query = f"Find the top 3 scientists who are experts in {research_field}"
            names_response = scientist_finder_agent.run(names_query)
            print(f"📝 Raw names response:\n{names_response.content}\n")
            
            scientist_names = extract_scientist_names(names_response.content)
            
            if not scientist_names:
                print("⚠️  No names found, using fallback...")
                # Fallback: Try to extract any capitalized names from response
                fallback_names = re.findall(r'([A-Z][a-z]+\s+[A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)', names_response.content)
                scientist_names = list(set(fallback_names))[:3]
            
            if not scientist_names:
                print("❌ Fallback also failed, using generic names...")
                scientist_names = ["Expert 1", "Expert 2", "Expert 3"]
            
            print(f"✅ Found {len(scientist_names)} scientists: {', '.join(scientist_names)}")
            
            # STAGE 3: Find Contact Information (CAN FAIL)
            print(f"\n📧 STAGE 3: Searching for contact information...")
            contacts = {}
            
            if len(scientist_names) > 0:
                try:
                    contact_query = "Find contact information for these scientists:\n" + "\n".join(scientist_names)
                    contact_response = contact_finder_agent.run(contact_query)
                    print(f"📝 Contact search response:\n{contact_response.content}\n")
                    
                    contacts = parse_contact_info(contact_response.content, scientist_names)
                    
                    found_count = sum(1 for c in contacts.values() if c.lower() != "not found")
                    print(f"✅ Found contact info for {found_count}/{len(scientist_names)} scientists")
                    
                except Exception as e:
                    print(f"⚠️  Contact search failed: {e}")
                    # Set all to "Not found"
                    for name in scientist_names:
                        contacts[name] = "Not found"
            
            # STAGE 4: Build Final Results
            print(f"\n🎯 STAGE 4: Building final results...")
            scientists = []
            
            for i, name in enumerate(scientist_names, 1):
                contact = contacts.get(name, "Not found")
                has_contact = contact.lower() not in ["not found", ""]
                
                # Determine contact display message
                if has_contact and '@' in contact:
                    contact_display = contact
                    contact_status = "found"
                elif has_contact and ('http' in contact or 'www' in contact):
                    contact_display = f"Homepage: {contact}"
                    contact_status = "homepage"
                else:
                    contact_display = "Email not found via automated search. Please try: Google Scholar, university website, or ResearchGate."
                    contact_status = "not_found"
                
                scientist_data = {
                    'name': name,
                    'field': research_field,
                    'contact': contact_display,
                    'contact_status': contact_status,
                    'message': generate_message(name, research_field, has_contact)
                }
                
                scientists.append(scientist_data)
                print(f"  {i}. {name} - Contact: {contact_status}")
            
            # Clean up uploaded file
            os.remove(file_path)
            
            print(f"\n✅ SUCCESS: Returning {len(scientists)} scientists")
            print(f"{'='*60}\n")
            
            return jsonify({
                'field': research_field,
                'scientists': scientists,
                'summary': {
                    'total_scientists': len(scientists),
                    'contacts_found': sum(1 for s in scientists if s['contact_status'] == 'found'),
                    'homepages_found': sum(1 for s in scientists if s['contact_status'] == 'homepage')
                }
            })
            
        except Exception as e:
            # Clean up file on error
            if os.path.exists(file_path):
                os.remove(file_path)
            print(f"\n❌ ERROR: {str(e)}")
            raise e
            
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/health', methods=['GET'])
def health_check():
    return jsonify({'status': 'healthy'}), 200

if __name__ == '__main__':
    print("🚀 Starting Research Paper Expert Finder API...")
    print("📡 Server running on http://localhost:5000")
    print("="*60)
    app.run(debug=True, port=5000)