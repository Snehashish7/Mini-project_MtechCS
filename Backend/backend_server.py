# backend_server.py - FIXED VERSION

"""
PhD Thesis Review Management System - Backend
Installation:
pip install flask flask-cors flask-sqlalchemy werkzeug agno python-dotenv PyPDF2 python-docx apscheduler flask-jwt-extended

Setup .env file with:
GEMINI_API_KEY_0=your_key
GEMINI_API_KEY_1=your_key
SECRET_KEY=your_secret_key_change_this
MAIL_SERVER=smtp.gmail.com
MAIL_PORT=587
MAIL_USERNAME=your_email@gmail.com
MAIL_PASSWORD=your_app_password
MAIL_USE_TLS=True
"""

import os
import re
from datetime import datetime, timedelta
from textwrap import dedent
from flask import Flask, request, jsonify
from flask_cors import CORS
from flask_sqlalchemy import SQLAlchemy
from flask_jwt_extended import JWTManager, create_access_token, jwt_required, get_jwt_identity
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from apscheduler.schedulers.background import BackgroundScheduler
from dotenv import load_dotenv
import PyPDF2
import docx

# Load environment first
load_dotenv()

# Initialize Flask app
app = Flask(__name__)
CORS(app, supports_credentials=True, origins=["http://localhost:3000"], 
     allow_headers=["Content-Type", "Authorization"],
     methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"])

# Configuration
SECRET_KEY = os.getenv('SECRET_KEY', 'dev-secret-key-change-in-production-12345')
app.config['SECRET_KEY'] = SECRET_KEY
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///phd_review.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['JWT_SECRET_KEY'] = SECRET_KEY  # Use same key for simplicity
app.config['JWT_ACCESS_TOKEN_EXPIRES'] = timedelta(hours=24)
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['MAX_CONTENT_LENGTH'] = 10 * 1024 * 1024  # 10MB

os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Initialize extensions
db = SQLAlchemy(app)
jwt = JWTManager(app)

# JWT error handlers
@jwt.invalid_token_loader
def invalid_token_callback(error):
    print(f"❌ Invalid token: {error}")
    return jsonify({'error': 'Invalid token', 'message': str(error)}), 401

@jwt.unauthorized_loader
def unauthorized_callback(error):
    print(f"❌ Unauthorized: {error}")
    return jsonify({'error': 'Missing authorization header', 'message': str(error)}), 401

@jwt.expired_token_loader
def expired_token_callback(jwt_header, jwt_data):
    print(f"❌ Expired token")
    return jsonify({'error': 'Token has expired'}), 401

# API Keys
GEMINI_API_KEY_0 = os.getenv('GEMINI_API_KEY_0')
GEMINI_API_KEY_1 = os.getenv('GEMINI_API_KEY_1')

# Import AI agents after app is configured
try:
    from agno.agent import Agent
    from agno.models.google import Gemini
    from agno.tools.duckduckgo import DuckDuckGoTools
    AGENTS_AVAILABLE = True
except ImportError:
    print("⚠️  Warning: agno library not installed. AI features will be disabled.")
    AGENTS_AVAILABLE = False

# ==================== DATABASE MODELS ====================

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(200), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    role = db.Column(db.String(20), nullable=False)  # 'student', 'committee', 'reviewer'
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    papers = db.relationship('Paper', backref='student', lazy=True, foreign_keys='Paper.student_id')
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
    
    def to_dict(self):
        return {
            'id': self.id,
            'email': self.email,
            'name': self.name,
            'role': self.role
        }

class Paper(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    pdf_path = db.Column(db.String(300), nullable=False)
    research_field = db.Column(db.String(200))
    status = db.Column(db.String(50), default='Submitted')  # Submitted, Under Review, Reviews Complete
    uploaded_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    review_requests = db.relationship('ReviewRequest', backref='paper', lazy=True, cascade='all, delete-orphan')

class Expert(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), nullable=False)
    field = db.Column(db.String(200))
    contact_info = db.Column(db.String(300))
    paper_id = db.Column(db.Integer, db.ForeignKey('paper.id'), nullable=False)
    is_manual = db.Column(db.Boolean, default=False)
    added_at = db.Column(db.DateTime, default=datetime.utcnow)

class ReviewRequest(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    paper_id = db.Column(db.Integer, db.ForeignKey('paper.id'), nullable=False)
    expert_name = db.Column(db.String(100), nullable=False)
    expert_email = db.Column(db.String(120), nullable=False)
    status = db.Column(db.String(50), default='Pending')
    email_sent_count = db.Column(db.Integer, default=0)
    last_email_sent = db.Column(db.DateTime)
    response_received_at = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    response = db.relationship('ReviewResponse', backref='review_request', uselist=False, cascade='all, delete-orphan')

class ReviewResponse(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    review_request_id = db.Column(db.Integer, db.ForeignKey('review_request.id'), nullable=False)
    accepted = db.Column(db.Boolean, nullable=False)
    comments = db.Column(db.Text)
    reviewer_name = db.Column(db.String(100))
    submitted_at = db.Column(db.DateTime, default=datetime.utcnow)

# ==================== AI AGENTS ====================

if AGENTS_AVAILABLE and GEMINI_API_KEY_0:
    document_analyzer_agent = Agent(
        name="Research Paper Analyzer",
        model=Gemini(id="gemini-2.0-flash-exp", api_key=GEMINI_API_KEY_0),
        instructions=dedent("""\
            You are an expert at analyzing research papers and identifying their primary field of study.
            Given the text content of a research paper, you will:
            1. Analyze the abstract, introduction, and key terminology
            2. Identify the primary research field/area
            3. Be specific but concise in naming the field
            
            Respond with ONLY the field name. Do not add any extra text.
            Example: Transformers in Natural Language Processing
        """),
        markdown=False,
    )

    scientist_finder_agent = Agent(
        name="Scientist Finder",
        model=Gemini(id="gemini-2.0-flash-exp", api_key=GEMINI_API_KEY_0),
        tools=[DuckDuckGoTools()],
        instructions=dedent("""\
            Find the names of top 10 scientists in a given research field.
            IMPORTANT: Do not list the authors of the paper as top scientists.
            
            For any research field provided, search and identify the 10 most influential scientists/researchers.
            Focus on: foundational contributors, highly cited researchers, award winners.
            
            Output ONLY a numbered list with just the names:
            1. Full Name One
            2. Full Name Two
            ...
            10. Full Name Ten
            
            Do NOT add any other text or explanations.
        """),
        markdown=False,
    )
else:
    document_analyzer_agent = None
    scientist_finder_agent = None

if AGENTS_AVAILABLE and GEMINI_API_KEY_1:
    contact_finder_agent = Agent(
        name="Contact Finder",
        model=Gemini(id='gemini-2.0-flash-exp', api_key=GEMINI_API_KEY_1),
        tools=[DuckDuckGoTools()],
        instructions=dedent("""\
            Search for professional contact information for scientists.
            For each scientist, find: university email, research lab email, or official homepage URL.
            
            For EACH scientist, respond in this EXACT format:
            NAME: [Scientist Name]
            CONTACT: [email@university.edu OR homepage URL OR "Not found"]
            ---
            
            IMPORTANT: If email not found, find homepage link. If nothing found, write "Not found".
            CRITICAL: Do NOT make up emails!
        """),
        markdown=False,
    )
else:
    contact_finder_agent = None

# ==================== HELPER FUNCTIONS ====================

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in {'pdf', 'txt', 'docx'}

def extract_text_from_pdf(file_path):
    text = ""
    with open(file_path, 'rb') as file:
        pdf_reader = PyPDF2.PdfReader(file)
        for page in pdf_reader.pages:
            text += page.extract_text()
    return text

def extract_text_from_docx(file_path):
    doc = docx.Document(file_path)
    return "\n".join([paragraph.text for paragraph in doc.paragraphs])

def extract_text_from_txt(file_path):
    with open(file_path, 'r', encoding='utf-8') as file:
        return file.read()

def extract_text(file_path):
    extension = file_path.rsplit('.', 1)[1].lower()
    if extension == 'pdf':
        return extract_text_from_pdf(file_path)
    elif extension == 'docx':
        return extract_text_from_docx(file_path)
    elif extension == 'txt':
        return extract_text_from_txt(file_path)
    raise Exception("Unsupported file type")

def extract_scientist_names(response_text, count=10):
    names = []
    pattern = r'^\s*\d+[\.\)]\s*(.+)$'
    matches = re.findall(pattern, response_text, re.MULTILINE)
    
    for match in matches:
        name = re.sub(r'[\*\#\-\"]', '', match.strip()).strip()
        if name and len(name) > 2:
            names.append(name)
    
    return names[:count]

def parse_contact_info(response_text, scientist_names):
    contacts = {}
    sections = response_text.split('---')
    
    for section in sections:
        name_match = re.search(r'NAME:\s*(.+?)(?:\n|$)', section, re.IGNORECASE)
        contact_match = re.search(r'CONTACT:\s*(.+?)(?:\n|$)', section, re.IGNORECASE)
        
        if name_match and contact_match:
            name = name_match.group(1).strip()
            contact = contact_match.group(1).strip()
            contacts[name] = contact
    
    if not contacts:
        for name in scientist_names:
            contacts[name] = "Not found"
    
    return contacts

# ==================== AUTH ROUTES ====================

@app.route('/api/auth/register', methods=['POST'])
def register():
    try:
        data = request.json
        print(f"Register request: {data}")
        
        if User.query.filter_by(email=data['email']).first():
            return jsonify({'error': 'Email already registered'}), 400
        
        user = User(
            email=data['email'],
            name=data['name'],
            role=data['role']
        )
        user.set_password(data['password'])
        
        db.session.add(user)
        db.session.commit()
        
        access_token = create_access_token(identity=str(user.id))
        
        print(f"User registered: {user.to_dict()}")
        
        return jsonify({
            'message': 'Registration successful',
            'access_token': access_token,
            'user': user.to_dict()
        }), 201
    except Exception as e:
        print(f"Register error: {e}")
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@app.route('/api/auth/login', methods=['POST'])
def login():
    try:
        data = request.json
        print(f"Login request: {data.get('email')}")
        
        user = User.query.filter_by(email=data['email']).first()
        
        if not user or not user.check_password(data['password']):
            return jsonify({'error': 'Invalid credentials'}), 401
        
        access_token = create_access_token(identity=str(user.id))
        
        print(f"User logged in: {user.to_dict()}")
        print(f"Token created (first 50 chars): {access_token[:50]}...")
        print(f"SECRET_KEY configured: {bool(app.config.get('SECRET_KEY'))}")
        print(f"JWT_SECRET_KEY configured: {bool(app.config.get('JWT_SECRET_KEY'))}")
        
        return jsonify({
            'access_token': access_token,
            'user': user.to_dict()
        }), 200
    except Exception as e:
        print(f"Login error: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500

@app.route('/api/auth/me', methods=['GET'])
@jwt_required()
def get_current_user():
    try:
        user_id = int(get_jwt_identity())
        print(f"Auth check for user_id: {user_id}")
        
        user = User.query.get(user_id)
        
        if not user:
            return jsonify({'error': 'User not found'}), 404
        
        print(f"User found: {user.to_dict()}")
        return jsonify(user.to_dict()), 200
    except Exception as e:
        print(f"Auth error: {e}")
        return jsonify({'error': str(e)}), 500

# ==================== PAPER ROUTES ====================

@app.route('/api/papers/upload', methods=['POST'])
@jwt_required()
def upload_paper():
    user_id = int(get_jwt_identity())
    
    if 'file' not in request.files:
        return jsonify({'error': 'No file uploaded'}), 400
    
    file = request.files['file']
    title = request.form.get('title', 'Untitled')
    
    if file.filename == '' or not allowed_file(file.filename):
        return jsonify({'error': 'Invalid file'}), 400
    
    filename = secure_filename(f"{datetime.utcnow().timestamp()}_{file.filename}")
    file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    file.save(file_path)
    
    try:
        # Extract and analyze
        paper_text = extract_text(file_path)
        paper_text_sample = paper_text[:5000]
        
        # Get research field
        if document_analyzer_agent:
            field_response = document_analyzer_agent.run(
                f"Analyze this research paper and identify its primary research field:\n\n{paper_text_sample}"
            )
            research_field = field_response.content.strip()
        else:
            research_field = "General Research"
        
        # Create paper record
        paper = Paper(
            student_id=user_id,
            title=title,
            pdf_path=file_path,
            research_field=research_field,
            status='Submitted'
        )
        db.session.add(paper)
        db.session.commit()
        
        # Find experts
        if scientist_finder_agent:
            names_response = scientist_finder_agent.run(
                f"Find the top 10 scientists who are experts in {research_field}"
            )
            scientist_names = extract_scientist_names(names_response.content, count=10)
            
            # Get contact info
            if contact_finder_agent and scientist_names:
                contact_query = "Find contact information for these scientists:\n" + "\n".join(scientist_names)
                contact_response = contact_finder_agent.run(contact_query)
                contacts = parse_contact_info(contact_response.content, scientist_names)
                
                # Save experts
                for name in scientist_names:
                    contact = contacts.get(name, "Not found")
                    expert = Expert(
                        name=name,
                        email=contact if '@' in contact else '',
                        field=research_field,
                        contact_info=contact,
                        paper_id=paper.id,
                        is_manual=False
                    )
                    db.session.add(expert)
        
        db.session.commit()
        
        return jsonify({
            'message': 'Paper uploaded successfully',
            'paper': {
                'id': paper.id,
                'title': paper.title,
                'research_field': research_field,
                'status': paper.status
            }
        }), 201
        
    except Exception as e:
        print(f"Upload error: {e}")
        if os.path.exists(file_path):
            os.remove(file_path)
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@app.route('/api/papers/<int:paper_id>/experts', methods=['GET'])
@jwt_required()
def get_experts(paper_id):
    paper = Paper.query.get_or_404(paper_id)
    experts = Expert.query.filter_by(paper_id=paper_id).all()
    
    return jsonify({
        'paper': {
            'id': paper.id,
            'title': paper.title,
            'research_field': paper.research_field,
            'status': paper.status
        },
        'experts': [{
            'id': e.id,
            'name': e.name,
            'email': e.email,
            'contact_info': e.contact_info,
            'is_manual': e.is_manual
        } for e in experts]
    })

@app.route('/api/papers/<int:paper_id>/experts/add', methods=['POST'])
@jwt_required()
def add_manual_expert(paper_id):
    user_id = int(get_jwt_identity())
    user = User.query.get(user_id)
    
    if user.role != 'committee':
        return jsonify({'error': 'Unauthorized'}), 403   
    
    data = request.json
    paper = Paper.query.get_or_404(paper_id)
    
    expert = Expert(
        name=data['name'],
        email=data['email'],
        field=paper.research_field,
        contact_info=data['email'],
        paper_id=paper_id,
        is_manual=True
    )
    
    db.session.add(expert)
    db.session.commit()
    
    return jsonify({
        'message': 'Expert added successfully',
        'expert': {
            'id': expert.id,
            'name': expert.name,
            'email': expert.email
        }
    }), 201

@app.route('/api/papers/<int:paper_id>/send-requests', methods=['POST'])
@jwt_required()
def send_review_requests(paper_id):
    user_id = int(get_jwt_identity())
    user = User.query.get(user_id)
    
    if user.role != 'committee':
        return jsonify({'error': 'Unauthorized'}), 403
    
    data = request.json
    expert_ids = data.get('expert_ids', [])
    
    if len(expert_ids) != 3:
        return jsonify({'error': 'Please select exactly 3 experts'}), 400
    
    paper = Paper.query.get_or_404(paper_id)
    experts = Expert.query.filter(Expert.id.in_(expert_ids)).all()
    
    if len(experts) != 3:
        return jsonify({'error': 'Invalid expert selection'}), 400
    
    # Create review requests
    for expert in experts:
        if not expert.email or expert.email == "Not found":
            continue
        
        review_request = ReviewRequest(
            paper_id=paper_id,
            expert_name=expert.name,
            expert_email=expert.email,
            status='Email Sent',
            email_sent_count=1,
            last_email_sent=datetime.utcnow()
        )
        db.session.add(review_request)
    
    paper.status = 'Under Review'
    db.session.commit()
    
    return jsonify({
        'message': f'Review requests created successfully',
        'sent_count': len(experts)
    })

@app.route('/api/student/papers', methods=['GET'])
@jwt_required()
def get_student_papers():
    user_id = int(get_jwt_identity())
    user = User.query.get(user_id)
    
    if user.role != 'student':
        return jsonify({'error': 'Unauthorized'}), 403
    
    papers = Paper.query.filter_by(student_id=user_id).all()
    
    return jsonify({
        'papers': [{
            'id': p.id,
            'title': p.title,
            'research_field': p.research_field,
            'status': p.status,
            'uploaded_at': p.uploaded_at.isoformat()
        } for p in papers]
    })

@app.route('/api/committee/papers', methods=['GET'])
@jwt_required()
def get_committee_papers():
    try:
        user_id = int(get_jwt_identity())
        print(f"Committee papers request from user_id: {user_id}")
        
        user = User.query.get(user_id)
        
        if not user:
            return jsonify({'error': 'User not found'}), 404
        
        if user.role != 'committee':
            return jsonify({'error': 'Unauthorized'}), 403
        
        papers = Paper.query.all()
        
        papers_data = []
        for paper in papers:
            review_requests = ReviewRequest.query.filter_by(paper_id=paper.id).all()
            papers_data.append({
                'id': paper.id,
                'title': paper.title,
                'research_field': paper.research_field,
                'status': paper.status,
                'uploaded_at': paper.uploaded_at.isoformat(),
                'student': paper.student.name,
                'review_requests': [{
                    'expert_name': rr.expert_name,
                    'expert_email': rr.expert_email,
                    'status': rr.status,
                    'email_sent_count': rr.email_sent_count
                } for rr in review_requests]
            })
        
        print(f"Returning {len(papers_data)} papers")
        return jsonify({'papers': papers_data}), 200
    except Exception as e:
        print(f"Committee papers error: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500

# ==================== REVIEWER ROUTES ====================

@app.route('/api/reviewer/respond/<int:request_id>', methods=['GET'])
def get_review_request(request_id):
    review_request = ReviewRequest.query.get_or_404(request_id)
    
    return jsonify({
        'id': review_request.id,
        'paper_title': review_request.paper.title,
        'research_field': review_request.paper.research_field,
        'expert_name': review_request.expert_name,
        'status': review_request.status
    })

@app.route('/api/reviewer/respond/<int:request_id>', methods=['POST'])
def submit_review_response(request_id):
    data = request.json
    review_request = ReviewRequest.query.get_or_404(request_id)
    
    if review_request.status in ['Accepted', 'Rejected']:
        return jsonify({'error': 'Already responded'}), 400
    
    response = ReviewResponse(
        review_request_id=request_id,
        accepted=data['accepted'],
        comments=data.get('comments', ''),
        reviewer_name=data.get('reviewer_name', review_request.expert_name)
    )
    
    review_request.status = 'Accepted' if data['accepted'] else 'Rejected'
    review_request.response_received_at = datetime.utcnow()
    
    db.session.add(response)
    
    # Check if all reviewers have responded
    paper = review_request.paper
    all_requests = ReviewRequest.query.filter_by(paper_id=paper.id).all()
    if all(r.status in ['Accepted', 'Rejected'] for r in all_requests):
        paper.status = 'Reviews Complete'
    
    db.session.commit()
    
    return jsonify({
        'message': 'Response submitted successfully',
        'accepted': data['accepted']
    })

# ==================== HEALTH CHECK ====================

@app.route('/api/health', methods=['GET'])
def health():
    return jsonify({'status': 'healthy', 'timestamp': datetime.utcnow().isoformat()})

@app.route('/api/test-jwt', methods=['GET'])
def test_jwt():
    """Test endpoint to verify JWT configuration"""
    test_token = create_access_token(identity="999")
    return jsonify({
        'status': 'JWT working',
        'secret_key_configured': bool(app.config.get('SECRET_KEY')),
        'jwt_secret_key_configured': bool(app.config.get('JWT_SECRET_KEY')),
        'test_token': test_token,
        'keys_match': app.config.get('SECRET_KEY') == app.config.get('JWT_SECRET_KEY')
    })

@app.route('/api/test-protected', methods=['GET'])
@jwt_required()
def test_protected():
    """Test protected endpoint"""
    user_id = get_jwt_identity()
    return jsonify({'message': 'JWT validation working!', 'user_id': user_id})

# ==================== INITIALIZE DATABASE ====================

if __name__ == '__main__':
    with app.app_context():
        print("="*60)
        print("Initializing database...")
        db.create_all()
        print("Database created/verified: phd_review.db")
        
        # Debug: Print environment variables
        print("\nEnvironment Check:")
        print(f"   SECRET_KEY: {'✓ Set' if os.getenv('SECRET_KEY') else '✗ Missing'}")
        print(f"   GEMINI_API_KEY_0: {'✓ Set' if os.getenv('GEMINI_API_KEY_0') else '✗ Missing'}")
        print(f"   GEMINI_API_KEY_1: {'✓ Set' if os.getenv('GEMINI_API_KEY_1') else '✗ Missing'}")
        print(f"   MAIL_USERNAME: {os.getenv('MAIL_USERNAME', 'NOT SET')}")
        print(f"   MAIL_PASSWORD: {'✓ Set' if os.getenv('MAIL_PASSWORD') else '✗ Missing'}")
        
        # Create default committee user if doesn't exist
        existing_committee = User.query.filter_by(email='committee@university.edu').first()
        if not existing_committee:
            committee = User(
                email='committee@university.edu',
                name='PhD Committee',
                role='committee'
            )
            committee.set_password('committee123')
            db.session.add(committee)
            db.session.commit()
            print("\nCreated default committee user")
            print("   Email: committee@university.edu")
            print("   Password: committee123")
        else:
            print("\nCommittee user already exists")
        
        # Verify database
        user_count = User.query.count()
        print(f"Total users in database: {user_count}")
    
    print("="*60)
    print("PhD Review System Backend Starting...")
    print("Server: http://localhost:5000")
    print("JWT Auth: Enabled")
    print("Email: " + ("Configured ✓" if app.config.get('MAIL_USERNAME') else "Not configured ✗"))
    print("AI Agents: " + ("Ready ✓" if GEMINI_API_KEY_0 else "No API key ✗"))
    print("="*60)
    
    app.run(debug=True, port=5000)