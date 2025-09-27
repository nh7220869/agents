import os
import streamlit as st
from dotenv import load_dotenv
from openai import OpenAI
from datetime import datetime, timedelta
import requests
import math
import random
import string
import re
import json
import time
import hashlib
from typing import Dict, List, Tuple, Optional
import base64

# ============ ENVIRONMENT ============
load_dotenv()
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
BASE_URL = os.getenv("BASE_URL", "https://openrouter.ai/api/v1")

# ============ AUTHENTICATION SYSTEM ============

class AuthenticationSystem:
    def __init__(self, users_file="users.json", chats_file="chats.json"):
        self.users_file = users_file
        self.chats_file = chats_file
        self._ensure_files_exist()
    
    def _ensure_files_exist(self):
        """Create necessary files if they don't exist"""
        if not os.path.exists(self.users_file):
            with open(self.users_file, 'w') as f:
                json.dump({}, f)
        
        if not os.path.exists(self.chats_file):
            with open(self.chats_file, 'w') as f:
                json.dump({}, f)
    
    def _hash_password(self, password: str) -> str:
        """Hash password using SHA-256"""
        return hashlib.sha256(password.encode()).hexdigest()
    
    def register_user(self, email: str, password: str) -> bool:
        """Register a new user"""
        try:
            with open(self.users_file, 'r') as f:
                users = json.load(f)
            
            if email in users:
                return False  # User already exists
            
            users[email] = {
                'password_hash': self._hash_password(password),
                'created_at': datetime.now().isoformat(),
                'last_login': None
            }
            
            with open(self.users_file, 'w') as f:
                json.dump(users, f, indent=2)
            
            return True
        except Exception:
            return False
    
    def login_user(self, email: str, password: str) -> bool:
        """Authenticate user"""
        try:
            with open(self.users_file, 'r') as f:
                users = json.load(f)
            
            if email not in users:
                return False
            
            if users[email]['password_hash'] == self._hash_password(password):
                # Update last login
                users[email]['last_login'] = datetime.now().isoformat()
                with open(self.users_file, 'w') as f:
                    json.dump(users, f, indent=2)
                return True
            
            return False
        except Exception:
            return False
    
    def save_chat(self, email: str, agent: str, messages: List[Dict]) -> bool:
        """Save chat history for user"""
        try:
            with open(self.chats_file, 'r') as f:
                chats = json.load(f)
            
            if email not in chats:
                chats[email] = {}
            
            chat_id = f"{agent}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            chats[email][chat_id] = {
                'agent': agent,
                'timestamp': datetime.now().isoformat(),
                'messages': messages,
                'preview': messages[-1]['content'][:100] + "..." if messages and len(messages[-1]['content']) > 100 else messages[-1]['content'] if messages else "New chat"
            }
            
            with open(self.chats_file, 'w') as f:
                json.dump(chats, f, indent=2)
            
            return True
        except Exception:
            return False
    
    def load_user_chats(self, email: str) -> Dict:
        """Load all chats for a user"""
        try:
            with open(self.chats_file, 'r') as f:
                chats = json.load(f)
            
            return chats.get(email, {})
        except Exception:
            return {}
    
    def load_chat(self, email: str, chat_id: str) -> List[Dict]:
        """Load specific chat"""
        try:
            with open(self.chats_file, 'r') as f:
                chats = json.load(f)
            
            return chats.get(email, {}).get(chat_id, {}).get('messages', [])
        except Exception:
            return []
    
    def delete_chat(self, email: str, chat_id: str) -> bool:
        """Delete specific chat"""
        try:
            with open(self.chats_file, 'r') as f:
                chats = json.load(f)
            
            if email in chats and chat_id in chats[email]:
                del chats[email][chat_id]
                
                with open(self.chats_file, 'w') as f:
                    json.dump(chats, f, indent=2)
                
                return True
            return False
        except Exception:
            return False

# ============ COMPREHENSIVE TOOL SYSTEM ============

class AdvancedToolSystem:
    def __init__(self):
        self.supported_currencies = ['USD', 'EUR', 'GBP', 'JPY', 'CAD', 'AUD', 'INR', 'CNY', 'CHF', 'SGD']
    
    # === MATHEMATICAL TOOLS ===
    def calculator(self, expression: str) -> str:
        """Advanced calculator with scientific functions"""
        try:
            # Clean and prepare expression
            expr = expression.lower()
            for phrase in ["calculate", "compute", "what is", "solve", "evaluate"]:
                expr = expr.replace(phrase, "")
            expr = expr.strip("= \n")
            
            # Replace mathematical symbols and functions
            replacements = {
                '^': '**', '×': '*', '÷': '/', 'π': 'math.pi',
                'sin': 'math.sin', 'cos': 'math.cos', 'tan': 'math.tan',
                'sqrt': 'math.sqrt', 'log': 'math.log', 'ln': 'math.log',
                'exp': 'math.exp', 'abs': 'abs', 'factorial': 'math.factorial'
            }
            
            for old, new in replacements.items():
                expr = expr.replace(old, new)
            
            # Safe math environment
            safe_dict = {
                'math': math, 'abs': abs, 'round': round, 'min': min, 'max': max, 'sum': sum,
                'sqrt': math.sqrt, 'sin': math.sin, 'cos': math.cos, 'tan': math.tan,
                'log': math.log, 'log10': math.log10, 'exp': math.exp, 'pow': math.pow,
                'pi': math.pi, 'e': math.e, 'factorial': math.factorial,
                'degrees': math.degrees, 'radians': math.radians
            }
            
            result = eval(expr, {"__builtins__": None}, safe_dict)
            return f"🧮 **Calculation Result:** \n\n`{expression} = {result}`"
        except Exception as e:
            return f"❌ **Calculation Error:** {str(e)}"
    
    def equation_solver(self, equation: str) -> str:
        """Solve algebraic equations"""
        try:
            # Simple linear equation solver
            if 'x' in equation:
                equation = equation.replace('=', '==').replace(' ', '')
                # Simple parsing for ax + b = c
                parts = equation.split('==')
                if len(parts) == 2:
                    left, right = parts
                    # Very basic solver for demonstration
                    return "🔢 **Equation Solution:** \n\n*Advanced equation solving requires specialized libraries*"
            return "❌ **Complex equation solving requires advanced mathematical libraries**"
        except Exception as e:
            return f"❌ **Equation Error:** {str(e)}"
    
    def geometry_calculator(self, shape: str, dimensions: List[float]) -> str:
        """Calculate geometry properties"""
        try:
            shape = shape.lower()
            if shape == 'circle' and len(dimensions) == 1:
                r = dimensions[0]
                area = math.pi * r ** 2
                circumference = 2 * math.pi * r
                return f"⭕ **Circle Calculations:**\n\nRadius: {r}\nArea: {area:.2f}\nCircumference: {circumference:.2f}"
            
            elif shape == 'rectangle' and len(dimensions) == 2:
                l, w = dimensions
                area = l * w
                perimeter = 2 * (l + w)
                return f"⬜ **Rectangle Calculations:**\n\nLength: {l}, Width: {w}\nArea: {area:.2f}\nPerimeter: {perimeter:.2f}"
            
            elif shape == 'triangle' and len(dimensions) == 3:
                a, b, c = dimensions
                # Heron's formula for area
                s = (a + b + c) / 2
                area = math.sqrt(s * (s - a) * (s - b) * (s - c))
                return f"🔺 **Triangle Calculations:**\n\nSides: {a}, {b}, {c}\nArea: {area:.2f}\nPerimeter: {a + b + c}"
            
            return "❌ **Unsupported shape or dimensions**"
        except Exception as e:
            return f"❌ **Geometry Error:** {str(e)}"
    
    def statistics_calculator(self, data: List[float]) -> str:
        """Calculate statistical measures"""
        try:
            if not data:
                return "❌ **Please provide data points**"
            
            mean = sum(data) / len(data)
            sorted_data = sorted(data)
            median = sorted_data[len(data)//2] if len(data) % 2 else (sorted_data[len(data)//2-1] + sorted_data[len(data)//2])/2
            variance = sum((x - mean) ** 2 for x in data) / len(data)
            std_dev = math.sqrt(variance)
            
            return f"📊 **Statistical Analysis:**\n\nData: {data}\nMean: {mean:.2f}\nMedian: {median:.2f}\nStd Dev: {std_dev:.2f}\nVariance: {variance:.2f}"
        except Exception as e:
            return f"❌ **Statistics Error:** {str(e)}"
    
    # === FINANCIAL TOOLS ===
    def compound_interest(self, principal: float, rate: float, years: int) -> str:
        """Calculate compound interest"""
        try:
            amount = principal * (1 + rate/100) ** years
            interest = amount - principal
            return f"💰 **Compound Interest:**\n\nPrincipal: ${principal:,.2f}\nRate: {rate}%\nYears: {years}\nFuture Value: ${amount:,.2f}\nInterest Earned: ${interest:,.2f}"
        except Exception as e:
            return f"❌ **Interest Calculation Error:** {str(e)}"
    
    def loan_calculator(self, principal: float, rate: float, years: int) -> str:
        """Calculate loan payments"""
        try:
            monthly_rate = rate / 100 / 12
            months = years * 12
            payment = principal * monthly_rate * (1 + monthly_rate) ** months / ((1 + monthly_rate) ** months - 1)
            total_payment = payment * months
            total_interest = total_payment - principal
            
            return f"🏦 **Loan Calculation:**\n\nPrincipal: ${principal:,.2f}\nRate: {rate}% APR\nTerm: {years} years\nMonthly Payment: ${payment:,.2f}\nTotal Interest: ${total_interest:,.2f}"
        except Exception as e:
            return f"❌ **Loan Calculation Error:** {str(e)}"
    
    def currency_converter(self, amount: float, from_currency: str, to_currency: str) -> str:
        """Convert currencies with real-time rates"""
        try:
            url = f"https://api.exchangerate.host/latest?base={from_currency.upper()}"
            response = requests.get(url, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if data.get('success', False) and to_currency.upper() in data.get('rates', {}):
                    rate = data['rates'][to_currency.upper()]
                    converted = amount * rate
                    return f"💱 **Currency Conversion:**\n\n{amount} {from_currency.upper()} = {converted:.2f} {to_currency.upper()}\nRate: 1 {from_currency.upper()} = {rate:.4f} {to_currency.upper()}"
            return "❌ **Unable to fetch exchange rates**"
        except Exception as e:
            return f"❌ **Currency Error:** {str(e)}"
    
    # === PROGRAMMING TOOLS ===
    def code_explainer(self, code_snippet: str) -> str:
        """Explain programming code"""
        return "💻 **Code Explanation:**\n\n*This tool would analyze and explain programming code*"
    
    def algorithm_complexity(self, algorithm: str) -> str:
        """Explain algorithm complexity"""
        complexities = {
            'bubble sort': 'O(n²)',
            'quick sort': 'O(n log n) average',
            'binary search': 'O(log n)',
            'linear search': 'O(n)'
        }
        algo_lower = algorithm.lower()
        if algo_lower in complexities:
            return f"⚡ **Algorithm Complexity:**\n\n{algorithm}: {complexities[algo_lower]}"
        return "❌ **Algorithm not found in database**"
    
    # === SCIENTIFIC TOOLS ===
    def unit_converter(self, value: float, from_unit: str, to_unit: str) -> str:
        """Convert scientific units"""
        conversions = {
            'm_km': 0.001, 'km_m': 1000, 'kg_g': 1000, 'g_kg': 0.001,
            'c_f': lambda x: (x * 9/5) + 32, 'f_c': lambda x: (x - 32) * 5/9
        }
        
        key = f"{from_unit}_{to_unit}"
        if key in conversions:
            conversion = conversions[key]
            result = conversion(value) if callable(conversion) else value * conversion
            return f"📏 **Unit Conversion:**\n\n{value} {from_unit} = {result:.4f} {to_unit}"
        return "❌ **Unsupported conversion**"
    
    def chemical_calculator(self, formula: str) -> str:
        """Basic chemical calculations"""
        return "🧪 **Chemical Analysis:**\n\n*Advanced chemical calculations require specialized databases*"
    
    # === PRODUCTIVITY TOOLS ===
    def password_generator(self, length: int = 12, complexity: str = "medium") -> str:
        """Generate secure passwords"""
        try:
            if length < 8 or length > 50:
                return "❌ **Length must be 8-50 characters**"
            
            if complexity == "low":
                chars = string.ascii_letters + string.digits
            elif complexity == "medium":
                chars = string.ascii_letters + string.digits + "!@#$%"
            else:  # high
                chars = string.ascii_letters + string.digits + "!@#$%^&*()_+-=[]{}|;:,.<>?"
            
            password = ''.join(random.choice(chars) for _ in range(length))
            return f"🔐 **Generated Password:**\n\n`{password}`\n\nLength: {length}, Complexity: {complexity}"
        except Exception as e:
            return f"❌ **Password Generation Error:** {str(e)}"
    
    def text_analyzer(self, text: str) -> str:
        """Analyze text statistics"""
        words = text.split()
        chars = len(text)
        sentences = len(re.findall(r'[.!?]+', text))
        
        analysis = f"📊 **Text Analysis:**\n\nWords: {len(words)}\nCharacters: {chars}\nSentences: {sentences}"
        if sentences > 0:
            analysis += f"\nWords/Sentence: {len(words)/sentences:.1f}"
        return analysis
    
    def qr_code_generator(self, data: str) -> str:
        """Generate QR code data (conceptual)"""
        return f"📱 **QR Code Data:**\n\n*Would generate QR code for: {data}*"
    
    # === CREATIVE TOOLS ===
    def color_palette_generator(self, base_color: str = None) -> str:
        """Generate color palettes"""
        colors = ["#FF6B6B", "#4ECDC4", "#45B7D1", "#96CEB4", "#FFEAA7"]
        if base_color:
            colors = [base_color] + colors[1:]
        return f"🎨 **Color Palette:**\n\n{', '.join(colors)}"
    
    def story_idea_generator(self, genre: str) -> str:
        """Generate creative story ideas"""
        ideas = {
            "fantasy": "A young mage discovers their powers in a hidden magical academy",
            "sci-fi": "AI develops emotions and must navigate human society",
            "mystery": "Detective solves cold case with supernatural elements",
            "romance": "Two rivals forced to work together discover unexpected feelings"
        }
        return f"📖 **Story Idea ({genre}):**\n\n{ideas.get(genre.lower(), 'Unexpected twist changes everything')}"
    
    # === EDUCATIONAL TOOLS ===
    def vocabulary_builder(self, word: str) -> str:
        """Provide word definitions and usage"""
        return f"📚 **Vocabulary:**\n\n*Definition and examples for {word}*"
    
    def history_timeline(self, event: str) -> str:
        """Provide historical context"""
        return f"⏳ **Historical Context:**\n\n*Timeline and significance of {event}*"

# ============ SPECIALIZED AI AGENTS ============

class SpecializedAgent:
    def __init__(self, name, specialty, instructions, allowed_tools, model):
        self.name = name
        self.specialty = specialty
        self.instructions = instructions
        self.allowed_tools = allowed_tools
        self.model = model
        self.tools = AdvancedToolSystem()
        self.client = OpenAI(api_key=OPENROUTER_API_KEY, base_url=BASE_URL)
    
    def process_query(self, query: str) -> str:
        """Process query using specialized tools and knowledge"""
        query_lower = query.lower()
        
        # Try to use specialized tools first
        tool_response = self._use_specialized_tools(query)
        if tool_response and "❌" not in tool_response:
            return tool_response
        
        # Fall back to AI with specialized instructions
        return self._call_ai(query)
    
    def _use_specialized_tools(self, query: str) -> str:
        """Use tools specific to this agent's specialty"""
        query_lower = query.lower()
        
        # Mathematical Agent Tools
        if self.specialty == "mathematics":
            if any(word in query_lower for word in ['calculate', 'compute', 'solve', 'math']):
                return self.tools.calculator(query)
            elif 'equation' in query_lower:
                return self.tools.equation_solver(query)
            elif any(word in query_lower for word in ['circle', 'rectangle', 'triangle', 'area']):
                # Extract numbers for geometry
                numbers = [float(x) for x in re.findall(r'(\d+\.?\d*)', query)]
                shape = 'circle' if 'circle' in query_lower else 'rectangle' if 'rectangle' in query_lower else 'triangle'
                return self.tools.geometry_calculator(shape, numbers[:3])
            elif any(word in query_lower for word in ['statistics', 'mean', 'median', 'average']):
                numbers = [float(x) for x in re.findall(r'(\d+\.?\d*)', query)]
                return self.tools.statistics_calculator(numbers)
        
        # Financial Agent Tools
        elif self.specialty == "finance":
            if any(word in query_lower for word in ['interest', 'compound']):
                numbers = [float(x) for x in re.findall(r'(\d+\.?\d*)', query)]
                if len(numbers) >= 3:
                    return self.tools.compound_interest(numbers[0], numbers[1], int(numbers[2]))
            elif any(word in query_lower for word in ['loan', 'mortgage', 'payment']):
                numbers = [float(x) for x in re.findall(r'(\d+\.?\d*)', query)]
                if len(numbers) >= 3:
                    return self.tools.loan_calculator(numbers[0], numbers[1], int(numbers[2]))
            elif any(word in query_lower for word in ['convert', 'currency', 'exchange']):
                numbers = [float(x) for x in re.findall(r'(\d+\.?\d*)', query)]
                amount = numbers[0] if numbers else 100
                # Simple currency detection
                for curr in self.tools.supported_currencies:
                    if curr in query.upper():
                        # This is simplified - real implementation would be more robust
                        return self.tools.currency_converter(amount, 'USD', curr)
        
        # Programming Agent Tools
        elif self.specialty == "programming":
            if any(word in query_lower for word in ['explain code', 'what does this code']):
                return self.tools.code_explainer(query)
            elif any(word in query_lower for word in ['complexity', 'algorithm', 'big o']):
                return self.tools.algorithm_complexity(query)
        
        # Science Agent Tools
        elif self.specialty == "science":
            if any(word in query_lower for word in ['convert', 'unit']):
                numbers = [float(x) for x in re.findall(r'(\d+\.?\d*)', query)]
                if numbers:
                    # Simple unit detection
                    units = ['m', 'km', 'kg', 'g', 'c', 'f']
                    found_units = [u for u in units if u in query_lower]
                    if len(found_units) >= 2:
                        return self.tools.unit_converter(numbers[0], found_units[0], found_units[1])
            elif any(word in query_lower for word in ['chemical', 'formula', 'molecule']):
                return self.tools.chemical_calculator(query)
        
        # Creative Agent Tools
        elif self.specialty == "creative":
            if any(word in query_lower for word in ['password', 'generate password']):
                length_match = re.search(r'(\d+)\s*character', query_lower)
                length = int(length_match.group(1)) if length_match else 12
                complexity = "high" if "strong" in query_lower else "medium"
                return self.tools.password_generator(length, complexity)
            elif any(word in query_lower for word in ['color', 'palette']):
                return self.tools.color_palette_generator()
            elif any(word in query_lower for word in ['story', 'idea', 'plot']):
                genres = ['fantasy', 'sci-fi', 'mystery', 'romance']
                genre = next((g for g in genres if g in query_lower), 'fantasy')
                return self.tools.story_idea_generator(genre)
        
        # Productivity Agent Tools
        elif self.specialty == "productivity":
            if any(word in query_lower for word in ['analyze text', 'word count']):
                return self.tools.text_analyzer(query)
            elif any(word in query_lower for word in ['qr code', 'generate qr']):
                return self.tools.qr_code_generator(query)
        
        # Educational Agent Tools
        elif self.specialty == "education":
            if any(word in query_lower for word in ['define', 'vocabulary', 'word meaning']):
                words = query.split()
                word = next((w for w in words if len(w) > 3), "example")
                return self.tools.vocabulary_builder(word)
            elif any(word in query_lower for word in ['history', 'timeline', 'historical']):
                return self.tools.history_timeline(query)
        
        # General Agent Tools (can use all tools)
        elif self.specialty == "general":
            # Try all tools in sequence
            tool_methods = [
                ('calculate', self.tools.calculator),
                ('equation', self.tools.equation_solver),
                ('circle|rectangle|triangle|area', self.tools.geometry_calculator),
                ('statistics|mean|median|average', self.tools.statistics_calculator),
                ('interest|compound', self.tools.compound_interest),
                ('loan|mortgage|payment', self.tools.loan_calculator),
                ('convert|currency|exchange', self.tools.currency_converter),
                ('explain code|what does this code', self.tools.code_explainer),
                ('complexity|algorithm|big o', self.tools.algorithm_complexity),
                ('convert|unit', self.tools.unit_converter),
                ('chemical|formula|molecule', self.tools.chemical_calculator),
                ('password|generate password', self.tools.password_generator),
                ('analyze text|word count', self.tools.text_analyzer),
                ('qr code|generate qr', self.tools.qr_code_generator),
                ('color|palette', self.tools.color_palette_generator),
                ('story|idea|plot', self.tools.story_idea_generator),
                ('define|vocabulary|word meaning', self.tools.vocabulary_builder),
                ('history|timeline|historical', self.tools.history_timeline)
            ]
            
            for pattern, tool_method in tool_methods:
                if re.search(pattern, query_lower):
                    # Special handling for tools that need parameters
                    if tool_method == self.tools.geometry_calculator:
                        numbers = [float(x) for x in re.findall(r'(\d+\.?\d*)', query)]
                        shape = 'circle' if 'circle' in query_lower else 'rectangle' if 'rectangle' in query_lower else 'triangle'
                        return tool_method(shape, numbers[:3])
                    elif tool_method in [self.tools.compound_interest, self.tools.loan_calculator]:
                        numbers = [float(x) for x in re.findall(r'(\d+\.?\d*)', query)]
                        if len(numbers) >= 3:
                            return tool_method(numbers[0], numbers[1], int(numbers[2]))
                    elif tool_method == self.tools.unit_converter:
                        numbers = [float(x) for x in re.findall(r'(\d+\.?\d*)', query)]
                        if numbers:
                            units = ['m', 'km', 'kg', 'g', 'c', 'f']
                            found_units = [u for u in units if u in query_lower]
                            if len(found_units) >= 2:
                                return tool_method(numbers[0], found_units[0], found_units[1])
                    elif tool_method == self.tools.password_generator:
                        length_match = re.search(r'(\d+)\s*character', query_lower)
                        length = int(length_match.group(1)) if length_match else 12
                        complexity = "high" if "strong" in query_lower else "medium"
                        return tool_method(length, complexity)
                    elif tool_method == self.tools.story_idea_generator:
                        genres = ['fantasy', 'sci-fi', 'mystery', 'romance']
                        genre = next((g for g in genres if g in query_lower), 'fantasy')
                        return tool_method(genre)
                    elif tool_method == self.tools.vocabulary_builder:
                        words = query.split()
                        word = next((w for w in words if len(w) > 3), "example")
                        return tool_method(word)
                    else:
                        return tool_method(query)
        
        return None
    
    def _call_ai(self, query: str) -> str:
        """Call AI with specialized instructions"""
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": self.instructions},
                    {"role": "user", "content": query}
                ],
                max_tokens=500,
                temperature=0.7
            )
            return response.choices[0].message.content
        except Exception as e:
            return f"❌ **Error:** {str(e)}"

# ============ AUTHENTICATION PAGE ============

def show_auth_page(auth_system):
    """Show authentication/registration page"""
    st.markdown("""
    <style>
    .auth-header {
        background: transparent;
        color: #fafafa;
        padding: 2rem;
        border-radius: 15px;
        margin: 2rem 0;
        text-align: center;
        font-size: 2rem;
        font-weight: bold;
        border: 2px solid #667eea;
    }
    .auth-tab {
        background-color: transparent;
        padding: 1.5rem;
        border-radius: 10px;
        margin: 1rem 0;
        border: 1px solid #4a4d5c;
    }
    </style>
    """, unsafe_allow_html=True)
    
    st.markdown('<div class="auth-header">🔐 AI ASSISTANT SUITE - LOGIN</div>', unsafe_allow_html=True)
    
    tab1, tab2 = st.tabs(["Login", "Register"])
    
    with tab1:
        with st.form("login_form"):
            st.subheader("Login to Your Account")
            login_email = st.text_input("Email", key="login_email")
            login_password = st.text_input("Password", type="password", key="login_password")
            login_btn = st.form_submit_button("Login", use_container_width=True)
            
            if login_btn:
                if auth_system.login_user(login_email, login_password):
                    st.session_state.logged_in = True
                    st.session_state.user_email = login_email
                    st.success("Login successful!")
                    st.rerun()
                else:
                    st.error("Invalid email or password")
    
    with tab2:
        with st.form("register_form"):
            st.subheader("Create New Account")
            reg_email = st.text_input("Email", key="reg_email")
            reg_password = st.text_input("Password", type="password", key="reg_password")
            confirm_password = st.text_input("Confirm Password", type="password", key="confirm_password")
            register_btn = st.form_submit_button("Register", use_container_width=True)
            
            if register_btn:
                if reg_password != confirm_password:
                    st.error("Passwords do not match")
                elif len(reg_password) < 6:
                    st.error("Password must be at least 6 characters")
                elif auth_system.register_user(reg_email, reg_password):
                    st.success("Registration successful! Please login.")
                else:
                    st.error("Email already exists")

# ============ MAIN APPLICATION ============

def main():
    st.set_page_config(
        page_title="Advanced AI Assistant Suite",
        page_icon="🤖",
        layout="wide",
        initial_sidebar_state="expanded"
    )
    
    # Initialize authentication system
    if 'auth_system' not in st.session_state:
        st.session_state.auth_system = AuthenticationSystem()
    
    # Check if user is logged in
    if 'logged_in' not in st.session_state:
        st.session_state.logged_in = False
    
    if not st.session_state.logged_in:
        show_auth_page(st.session_state.auth_system)
        return
    
    # Enhanced Dark Theme CSS with border-only button styling
    st.markdown("""
    <style>
    .main {
        background-color: #0e1117;
        color: #fafafa;
    }
    .sidebar .sidebar-content {
        background-color: #1a1d24;
        color: #fafafa;
    }
    
    /* Base button styling - TRANSPARENT BACKGROUND with borders only */
    .stButton > button {
        background-color: transparent !important;
        color: #fafafa !important;
        border: 2px solid #667eea !important;
        border-radius: 8px;
        font-weight: 500;
        transition: all 0.3s ease;
    }
    
    /* Primary buttons (New Chat, Login, Register) */
    .stButton > button[kind="primary"] {
        background-color: transparent !important;
        color: #667eea !important;
        border: 2px solid #667eea !important;
        font-weight: bold !important;
    }
    
    .stButton > button[kind="primary"]:hover {
        background-color: #667eea !important;
        color: white !important;
        transform: translateY(-1px);
        box-shadow: 0 4px 12px rgba(102, 126, 234, 0.3);
    }
    
    /* Secondary buttons (Logout, Clear Chat) */
    .stButton > button[kind="secondary"] {
        background-color: transparent !important;
        color: #dc3545 !important;
        border: 2px solid #dc3545 !important;
    }
    
    .stButton > button[kind="secondary"]:hover {
        background-color: #dc3545 !important;
        color: white !important;
        transform: translateY(-1px);
    }
    
    /* Regular buttons */
    .stButton > button:not([kind]):not(.chat-history-btn):not(.small-btn) {
        background-color: transparent !important;
        color: #fafafa !important;
        border: 1px solid #4a4d5c !important;
    }
    
    .stButton > button:not([kind]):not(.chat-history-btn):not(.small-btn):hover {
        background-color: #667eea !important;
        color: #fafafa !important;
        border-color: #667eea !important;
    }
    
    /* Small buttons (chat history actions) */
    .small-btn {
        min-width: auto !important;
        padding: 0.25rem 0.5rem !important;
        font-size: 0.8rem !important;
        margin: 0 !important;
        background-color: transparent !important;
        border: 1px solid #4a4d5c !important;
    }
    
    .small-btn:hover {
        background-color: #667eea !important;
        border-color: #667eea !important;
    }
    
    /* Chat history buttons */
    .chat-history-btn {
        background-color: transparent !important;
        color: #fafafa !important;
        text-align: left !important;
        justify-content: flex-start !important;
        padding: 0.75rem !important;
        margin: 0.1rem 0 !important;
        border: 1px solid #4a4d5c !important;
        border-left: 3px solid #667eea !important;
    }
    
    .chat-history-btn:hover {
        background-color: #667eea !important;
        transform: translateX(2px);
        border-color: #667eea !important;
    }
    
    /* Quick action buttons */
    .quick-action-btn {
        background-color: transparent !important;
        color: #48bb78 !important;
        border: 1px solid #48bb78 !important;
        font-size: 0.9rem !important;
        padding: 0.5rem !important;
    }
    
    .quick-action-btn:hover {
        background-color: #48bb78 !important;
        color: white !important;
    }
    
    .agent-card {
        background-color: transparent;
        padding: 1.5rem;
        border-radius: 15px;
        margin: 1rem 0;
        border: 2px solid #4a4d5c;
    }
    
    .tool-card {
        background-color: transparent;
        padding: 1rem;
        border-radius: 10px;
        margin: 0.5rem 0;
        border: 1px solid #667eea;
        border-left: 4px solid #667eea;
    }
    
    .section-header {
        background: transparent;
        color: #667eea;
        padding: 1rem;
        border-radius: 10px;
        margin: 1rem 0;
        text-align: center;
        font-weight: bold;
        border: 2px solid #667eea;
    }
    
    .chat-user {
        background-color: transparent;
        padding: 1rem;
        border-radius: 10px;
        margin: 0.5rem 0;
        border: 1px solid #4a4d5c;
        border-left: 4px solid #4a4d5c;
    }
    
    .chat-assistant {
        background-color: transparent;
        padding: 1rem;
        border-radius: 10px;
        margin: 0.5rem 0;
        border: 1px solid #667eea;
        border-left: 4px solid #667eea;
    }
    
    .metric-card {
        background-color: transparent;
        padding: 1rem;
        border-radius: 10px;
        margin: 0.5rem 0;
        text-align: center;
        border: 1px solid #4a4d5c;
    }
    
    /* Tab styling */
    .stTabs [data-baseweb="tab-list"] {
        gap: 2px;
    }
    
    .stTabs [data-baseweb="tab"] {
        height: 50px;
        white-space: pre-wrap;
        background-color: transparent;
        border-radius: 8px 8px 0px 0px;
        gap: 1px;
        padding-top: 10px;
        padding-bottom: 10px;
        border: 1px solid #4a4d5c;
        margin: 2px;
    }
    
    .stTabs [aria-selected="true"] {
        background-color: transparent;
        border-bottom: 2px solid #667eea;
        color: #667eea;
    }
    
    /* Form elements */
    .stTextInput > div > div > input {
        background-color: transparent;
        color: #fafafa;
        border: 1px solid #4a4d5c;
    }
    
    .stSelectbox > div > div {
        background-color: transparent;
        color: #fafafa;
        border: 1px solid #4a4d5c;
    }
    
    /* Success/Error messages */
    .stSuccess {
        background-color: transparent;
        border: 1px solid #28a745;
        color: #28a745;
    }
    
    .stError {
        background-color: transparent;
        border: 1px solid #dc3545;
        color: #dc3545;
    }
    
    .stWarning {
        background-color: transparent;
        border: 1px solid #ffc107;
        color: #ffc107;
    }
    
    .stInfo {
        background-color: transparent;
        border: 1px solid #17a2b8;
        color: #17a2b8;
    }
    </style>
    """, unsafe_allow_html=True)
    
    # Initialize agents (including General Agent)
    if 'agents' not in st.session_state:
        st.session_state.agents = {
            "General Assistant": SpecializedAgent(
                name="General Assistant",
                specialty="general",
                instructions="You are a versatile AI assistant capable of handling any type of query. You have access to all tools including mathematics, finance, programming, science, creativity, productivity, and education. Use the appropriate tools for each task and provide comprehensive assistance.",
                allowed_tools=['all_tools'],
                model="openai/gpt-4o-mini"
            ),
            "Mathematics Expert": SpecializedAgent(
                name="Math Expert",
                specialty="mathematics",
                instructions="You are a mathematics expert specializing in calculus, algebra, geometry, and statistics. Provide step-by-step solutions and explain mathematical concepts clearly. Use proper mathematical notation when appropriate.",
                allowed_tools=['calculator', 'equation_solver', 'geometry_calculator', 'statistics_calculator'],
                model="openai/gpt-4o-mini"
            ),
            "Finance Expert": SpecializedAgent(
                name="Finance Expert",
                specialty="finance",
                instructions="You are a financial advisor specializing in investments, loans, currency exchange, and financial planning. Provide accurate calculations and practical financial advice.",
                allowed_tools=['compound_interest', 'loan_calculator', 'currency_converter'],
                model="deepseek/deepseek-chat"
            ),
            "Programming Assistant": SpecializedAgent(
                name="Programming Assistant",
                specialty="programming",
                instructions="You are a programming expert helping with code explanation, algorithm analysis, and software development concepts. Provide clear explanations and best practices.",
                allowed_tools=['code_explainer', 'algorithm_complexity'],
                model="openai/gpt-4o-mini"
            ),
            "Science Specialist": SpecializedAgent(
                name="Science Specialist",
                specialty="science",
                instructions="You are a science expert covering physics, chemistry, biology, and engineering. Explain scientific concepts clearly and provide accurate calculations.",
                allowed_tools=['unit_converter', 'chemical_calculator'],
                model="deepseek/deepseek-chat"
            ),
            "Creative Assistant": SpecializedAgent(
                name="Creative Assistant",
                specialty="creative",
                instructions="You are a creative professional helping with writing, design, and creative projects. Provide inspiring ideas and practical creative solutions.",
                allowed_tools=['password_generator', 'color_palette_generator', 'story_idea_generator'],
                model="openai/gpt-4o-mini"
            ),
            "Productivity Tools": SpecializedAgent(
                name="Productivity Tools",
                specialty="productivity",
                instructions="You provide various productivity tools and utilities to help with work and organization. Be practical and efficient in your responses.",
                allowed_tools=['text_analyzer', 'qr_code_generator', 'password_generator'],
                model="deepseek/deepseek-chat"
            ),
            "Educational Tutor": SpecializedAgent(
                name="Educational Tutor",
                specialty="education",
                instructions="You are an educational tutor helping with learning, vocabulary, history, and academic subjects. Provide clear explanations and learning resources.",
                allowed_tools=['vocabulary_builder', 'history_timeline'],
                model="openai/gpt-4o-mini"
            )
        }
    
    if 'messages' not in st.session_state:
        st.session_state.messages = []
    
    if 'current_agent' not in st.session_state:
        st.session_state.current_agent = "General Assistant"
    
    # Sidebar
    with st.sidebar:
        st.markdown(f'<div class="section-header">👋 Welcome, {st.session_state.user_email}</div>', unsafe_allow_html=True)
        
        # New Chat Button - Primary
        if st.button("🆕 New Chat", use_container_width=True, key="new_chat_btn", type="primary"):
            st.session_state.messages = []
            st.rerun()
        
        # Logout button - Secondary
        if st.button("🚪 Logout", use_container_width=True, type="secondary"):
            st.session_state.logged_in = False
            st.session_state.messages = []
            st.rerun()
        
        # Chat history section
        st.markdown('<div class="section-header">💾 CHAT HISTORY</div>', unsafe_allow_html=True)
        
        # Load user's chat history
        user_chats = st.session_state.auth_system.load_user_chats(st.session_state.user_email)
        
        if user_chats:
            for chat_id, chat_info in sorted(user_chats.items(), 
                                           key=lambda x: x[1]['timestamp'], 
                                           reverse=True)[:10]:  # Show last 10 chats
                col1, col2, col3 = st.columns([3, 1, 1])
                with col1:
                    # Display chat preview with timestamp
                    chat_time = datetime.fromisoformat(chat_info['timestamp']).strftime("%m/%d %H:%M")
                    chat_preview = f"{chat_info['agent']} - {chat_time}"
                    
                    # Use custom CSS class for chat history buttons
                    if st.button(chat_preview, key=chat_id, use_container_width=True):
                        # Load this chat
                        st.session_state.messages = st.session_state.auth_system.load_chat(
                            st.session_state.user_email, chat_id)
                        st.session_state.current_agent = chat_info['agent']
                        st.rerun()
                
                with col2:
                    # Quick preview button - small
                    if st.button("👁️", key=f"view_{chat_id}", help="Quick preview"):
                        preview_messages = st.session_state.auth_system.load_chat(st.session_state.user_email, chat_id)
                        if preview_messages:
                            last_message = preview_messages[-1]['content'] if preview_messages else "No messages"
                            st.info(f"Last message: {last_message[:100]}...")
                
                with col3:
                    # Delete button - small
                    if st.button("🗑️", key=f"del_{chat_id}", help="Delete chat"):
                        if st.session_state.auth_system.delete_chat(st.session_state.user_email, chat_id):
                            st.success("Chat deleted!")
                            st.rerun()
        else:
            st.info("No chat history yet. Start a new conversation!")
        
        st.markdown('<div class="section-header">🤖 AI AGENTS</div>', unsafe_allow_html=True)
        
        # Agent selection
        agent_choice = st.selectbox(
            "Select Your AI Assistant:",
            options=list(st.session_state.agents.keys()),
            index=0
        )
        
        if agent_choice != st.session_state.current_agent:
            st.session_state.current_agent = agent_choice
        
        current_agent = st.session_state.agents[agent_choice]
        
        # Agent info card
        st.markdown(f'''
        <div class="agent-card">
            <h3>🎯 {current_agent.name}</h3>
            <p><strong>Specialty:</strong> {current_agent.specialty.title()}</p>
            <p>{current_agent.instructions[:150]}...</p>
        </div>
        ''', unsafe_allow_html=True)
        
        # Agent-specific tools
        st.markdown('<div class="section-header">🛠️ AVAILABLE TOOLS</div>', unsafe_allow_html=True)
        
        tool_descriptions = {
            'calculator': 'Advanced mathematical calculations',
            'equation_solver': 'Solve algebraic equations',
            'geometry_calculator': 'Calculate shapes and areas',
            'statistics_calculator': 'Statistical analysis',
            'compound_interest': 'Financial growth calculations',
            'loan_calculator': 'Loan and mortgage analysis',
            'currency_converter': 'Real-time exchange rates',
            'code_explainer': 'Programming code analysis',
            'algorithm_complexity': 'Algorithm performance',
            'unit_converter': 'Scientific unit conversion',
            'chemical_calculator': 'Chemical formula analysis',
            'password_generator': 'Secure password creation',
            'text_analyzer': 'Text statistics and analysis',
            'qr_code_generator': 'QR code generation',
            'color_palette_generator': 'Color scheme creation',
            'story_idea_generator': 'Creative writing inspiration',
            'vocabulary_builder': 'Word definitions and usage',
            'history_timeline': 'Historical context'
        }
        
        for tool in current_agent.allowed_tools:
            if tool in tool_descriptions:
                st.markdown(f'''
                <div class="tool-card">
                    <strong>🔧 {tool.replace('_', ' ').title()}</strong>
                    <p>{tool_descriptions[tool]}</p>
                </div>
                ''', unsafe_allow_html=True)
        
        # Quick actions based on agent type
        st.markdown('<div class="section-header">⚡ QUICK ACTIONS</div>', unsafe_allow_html=True)
        
        if current_agent.specialty == "general":
            col1, col2 = st.columns(2)
            with col1:
                if st.button("💰 Interest", use_container_width=True):
                    st.session_state.messages.append({"role": "user", "content": "Calculate compound interest for $1000 at 5% for 10 years"})
                    response = current_agent.process_query("Calculate compound interest for $1000 at 5% for 10 years")
                    st.session_state.messages.append({"role": "assistant", "content": response})
                    st.rerun()
            with col2:
                if st.button("🔐 Password", use_container_width=True):
                    st.session_state.messages.append({"role": "user", "content": "Generate a strong 16-character password"})
                    response = current_agent.process_query("Generate a strong 16-character password")
                    st.session_state.messages.append({"role": "assistant", "content": response})
                    st.rerun()
        
        elif current_agent.specialty == "mathematics":
            col1, col2 = st.columns(2)
            with col1:
                if st.button("🧮 Calculate", use_container_width=True):
                    st.session_state.messages.append({"role": "user", "content": "Calculate 15 * 24 + 100"})
                    response = current_agent.process_query("Calculate 15 * 24 + 100")
                    st.session_state.messages.append({"role": "assistant", "content": response})
                    st.rerun()
            with col2:
                if st.button("📐 Geometry", use_container_width=True):
                    st.session_state.messages.append({"role": "user", "content": "Calculate area of circle with radius 5"})
                    response = current_agent.process_query("Calculate area of circle with radius 5")
                    st.session_state.messages.append({"role": "assistant", "content": response})
                    st.rerun()
        
        elif current_agent.specialty == "finance":
            col1, col2 = st.columns(2)
            with col1:
                if st.button("💸 Loan", use_container_width=True):
                    st.session_state.messages.append({"role": "user", "content": "Calculate loan for $10000 at 3.5% for 5 years"})
                    response = current_agent.process_query("Calculate loan for $10000 at 3.5% for 5 years")
                    st.session_state.messages.append({"role": "assistant", "content": response})
                    st.rerun()
            with col2:
                if st.button("💱 Currency", use_container_width=True):
                    st.session_state.messages.append({"role": "user", "content": "Convert 100 USD to EUR"})
                    response = current_agent.process_query("Convert 100 USD to EUR")
                    st.session_state.messages.append({"role": "assistant", "content": response})
                    st.rerun()
    
    # Main content area
    col1, col2 = st.columns([3, 1])
    
    with col1:
        # Header with current chat info
        current_chat_info = ""
        if st.session_state.messages:
            current_chat_info = f" - {len(st.session_state.messages)} messages"
        
        st.markdown(f'<div class="section-header">💬 CHAT WITH {st.session_state.current_agent.upper()}{current_chat_info}</div>', unsafe_allow_html=True)
        
        # Display chat messages
        for i, message in enumerate(st.session_state.messages):
            if message["role"] == "user":
                st.markdown(f'''
                <div class="chat-user">
                    <strong>👤 You:</strong> {message["content"]}
                </div>
                ''', unsafe_allow_html=True)
            else:
                st.markdown(f'''
                <div class="chat-assistant">
                    <strong>🤖 {st.session_state.current_agent}:</strong> {message["content"]}
                </div>
                ''', unsafe_allow_html=True)
        
        # Auto-scroll to bottom
        if st.session_state.messages:
            st.markdown("""
            <script>
            window.addEventListener('load', function() {
                const elements = window.parent.document.querySelectorAll('[data-testid="stVerticalBlock"]');
                if (elements.length > 0) {
                    elements[elements.length - 1].scrollIntoView();
                }
            });
            </script>
            """, unsafe_allow_html=True)
        
        # Chat input
        if prompt := st.chat_input(f"Ask {st.session_state.current_agent}..."):
            st.session_state.messages.append({"role": "user", "content": prompt})
            
            current_agent = st.session_state.agents[st.session_state.current_agent]
            with st.spinner(f"🔍 {st.session_state.current_agent} is thinking..."):
                response = current_agent.process_query(prompt)
            
            st.session_state.messages.append({"role": "assistant", "content": response})
            
            # Save chat to history
            st.session_state.auth_system.save_chat(
                st.session_state.user_email,
                st.session_state.current_agent,
                st.session_state.messages
            )
            
            st.rerun()
    
    with col2:
        st.markdown('<div class="section-header">📊 AGENT STATS</div>', unsafe_allow_html=True)
        
        st.markdown(f'''
        <div class="metric-card">
            <h3>Active Agent</h3>
            <p>{st.session_state.current_agent}</p>
        </div>
        ''', unsafe_allow_html=True)
        
        st.markdown(f'''
        <div class="metric-card">
            <h3>Messages</h3>
            <p>{len(st.session_state.messages)}</p>
        </div>
        ''', unsafe_allow_html=True)
        
        st.markdown(f'''
        <div class="metric-card">
            <h3>Available Tools</h3>
            <p>{len(current_agent.allowed_tools)}</p>
        </div>
        ''', unsafe_allow_html=True)
        
        # Chat actions
        st.markdown('<div class="section-header">🔧 CHAT ACTIONS</div>', unsafe_allow_html=True)
        
        col1, col2 = st.columns(2)
        with col1:
            if st.button("📥 Save Chat", use_container_width=True):
                if st.session_state.messages:
                    success = st.session_state.auth_system.save_chat(
                        st.session_state.user_email,
                        st.session_state.current_agent,
                        st.session_state.messages
                    )
                    if success:
                        st.success("Chat saved!")
                    else:
                        st.error("Failed to save chat")
                else:
                    st.warning("No messages to save")
        
        with col2:
            if st.button("🗑️ Clear Chat", use_container_width=True, type="secondary"):
                st.session_state.messages = []
                st.rerun()
        
        st.markdown('<div class="section-header">🎯 AGENT SPECIALTIES</div>', unsafe_allow_html=True)
        
        specialties = {
            "General Assistant": "All tools and capabilities",
            "Mathematics Expert": "Advanced math, equations, geometry",
            "Finance Expert": "Investments, loans, currency",
            "Programming Assistant": "Code, algorithms, development",
            "Science Specialist": "Physics, chemistry, engineering",
            "Creative Assistant": "Writing, design, creativity",
            "Productivity Tools": "Organization, utilities, analysis",
            "Educational Tutor": "Learning, vocabulary, history"
        }
        
        for agent, specialty in specialties.items():
            if agent == st.session_state.current_agent:
                st.markdown(f"**✅ {agent}**")
                st.caption(specialty)
            else:
                st.markdown(f"◾ {agent}")
                st.caption(specialty)

if __name__ == "__main__":
    main()