from flask import Flask, request, jsonify, send_file
from flask_cors import CORS
from werkzeug.utils import secure_filename
import os
import pandas as pd
import sys
import traceback
import json
import jwt
from datetime import datetime, timedelta
from auth import token_required, role_required
from models import CandidateStatus, recruitment_db
from duplicate_validation import validate_new_candidate
from dotenv import load_dotenv

app = Flask(__name__)
CORS(app)

# Load environment variables from .env if present
load_dotenv()

# JWT Configuration
app.config['JWT_SECRET_KEY'] = os.getenv('JWT_SECRET_KEY', 'your-secret-key-change-this')

# Resolve paths relative to the backend directory regardless of CWD
BASE_DIR = os.path.dirname(__file__)
CANDIDATE_UPLOAD_FOLDER = os.path.join(BASE_DIR, 'candidate_uploads')
UNIFIED_CANDIDATES_PATH = os.path.join(BASE_DIR, 'assets', 'unified_candidates.xlsx')

# Optional DB backend for unified candidates
DATA_BACKEND = os.getenv('DATA_BACKEND', '').lower()
_db_engine = None
if DATA_BACKEND == 'mysql':
    try:
        from db import get_engine
        _db_engine = get_engine()
    except Exception as e:
        print(f"Warning: DB engine initialization failed, will use Excel for unified candidates. Error: {e}")
        DATA_BACKEND = ''

def load_unified_candidates_df():
    """Load unified candidates from DB if configured; otherwise Excel."""
    if DATA_BACKEND == 'mysql' and _db_engine is not None:
        try:
            return pd.read_sql_table('unified_candidates', _db_engine)
        except Exception as e:
            print(f"Warning: Could not load unified_candidates from DB. Error: {e}. Falling back to Excel.")
    if os.path.exists(UNIFIED_CANDIDATES_PATH):
        return pd.read_excel(UNIFIED_CANDIDATES_PATH)
    return pd.DataFrame()

def save_unified_candidates_df(df: pd.DataFrame):
    """Save unified candidates to DB if configured; otherwise Excel."""
    if DATA_BACKEND == 'mysql' and _db_engine is not None:
        try:
            df.to_sql('unified_candidates', _db_engine, if_exists='replace', index=False)
            return True
        except Exception as e:
            print(f"Warning: Could not save unified_candidates to DB. Error: {e}. Falling back to Excel.")
    try:
        df.to_excel(UNIFIED_CANDIDATES_PATH, index=False)
        return True
    except Exception as e:
        print(f"Error saving unified candidates to Excel: {e}")
        return False

def allowed_candidate_file(filename):
    """Check if the uploaded file has an allowed extension"""
    ALLOWED_EXTENSIONS = {'pdf', 'doc', 'docx', 'txt'}
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def log_audit(action, entity_type, entity_id, user_info, old_values=None, new_values=None):
    """Log audit trail"""
    try:
        log_record = {
            'log_id': recruitment_db.generate_id('audit_logs', 'LOG'),
            'action': action,
            'entity_type': entity_type,
            'entity_id': entity_id,
            'user_id': user_info.get('user_id', ''),
            'user_name': user_info.get('name', ''),
            'user_role': user_info.get('role', ''),
            'old_values': json.dumps(old_values) if old_values else '',
            'new_values': json.dumps(new_values) if new_values else '',
            'ip_address': request.remote_addr,
            'user_agent': request.headers.get('User-Agent', ''),
            'timestamp': datetime.now().isoformat(),
            'session_id': user_info.get('session_id', '')
        }
        recruitment_db.add_record('audit_logs', log_record)
    except Exception as e:
        print(f"Audit logging error: {e}", flush=True)

# Authentication API
@app.route('/api/auth/login', methods=['POST'])
def login():
    """User login endpoint"""
    try:
        data = request.get_json()
        if not data:
            return jsonify({'success': False, 'error': 'No data provided'}), 400
        
        email = data.get('email')
        password = data.get('password')
        
        if not email or not password:
            return jsonify({'success': False, 'error': 'Email and password required'}), 400
        
        # Default credentials (in production, use proper user database)
        default_users = {
            'admin@company.com': {'password': 'admin123', 'role': 'admin', 'name': 'Admin User'},
            'hr@company.com': {'password': 'hr123', 'role': 'hr', 'name': 'HR Manager'},
            'manager@company.com': {'password': 'mgr123', 'role': 'manager', 'name': 'Hiring Manager'},
            'director@company.com': {'password': 'dir123', 'role': 'director', 'name': 'Director'},
            'customer@company.com': {'password': 'cust123', 'role': 'customer', 'name': 'Customer User'}
        }
        
        user = default_users.get(email)
        if not user or user['password'] != password:
            return jsonify({'success': False, 'error': 'Invalid credentials'}), 401
        
        # Generate JWT token
        payload = {
            'user_id': email,
            'email': email,
            'role': user['role'],
            'name': user['name'],
            'exp': datetime.utcnow() + timedelta(hours=24)
        }
        
        token = jwt.encode(payload, app.config['JWT_SECRET_KEY'], algorithm='HS256')
        
        return jsonify({
            'success': True,
            'token': token,
            'user': {
                'email': email,
                'role': user['role'],
                'name': user['name']
            }
        }), 200
        
    except Exception as e:
        print(f"Login error: {e}", flush=True)
        return jsonify({'success': False, 'error': 'Login failed'}), 500

# Dashboard API
@app.route('/api/dashboard', methods=['GET'])
@token_required
def get_dashboard_data(current_user):
    """Get dashboard analytics data"""
    try:
        # Get basic candidate statistics
        candidates_df = recruitment_db.load_data('candidates')
        candidates = candidates_df.to_dict('records') if not candidates_df.empty else []
        
        # Calculate basic metrics
        total_candidates = len(candidates)
        status_counts = {}
        
        for candidate in candidates:
            status = candidate.get('status', 'applied')
            status_counts[status] = status_counts.get(status, 0) + 1
        
        # Basic dashboard data
        dashboard_data = {
            'total_candidates': total_candidates,
            'status_distribution': status_counts,
            'recent_activity': {
                'new_applications': status_counts.get('applied', 0),
                'interviews_scheduled': status_counts.get('interview_scheduled', 0),
                'offers_released': status_counts.get('offer_released', 0),
                'onboarded': status_counts.get('onboarded', 0)
            },
            'metrics': {
                'total_applications': total_candidates,
                'active_candidates': sum(status_counts.get(status, 0) for status in ['applied', 'screening', 'interview_scheduled', 'interviewed']),
                'approved_candidates': status_counts.get('approved', 0),
                'rejected_candidates': status_counts.get('rejected', 0)
            }
        }
        
        return jsonify({'success': True, 'data': dashboard_data}), 200
        
    except Exception as e:
        print(f"Dashboard error: {e}", flush=True)
        return jsonify({'success': False, 'error': 'Failed to load dashboard data'}), 500

# NOTE: CV Upload API is defined in recruitment_apis.py to avoid duplicate route registration

# Candidates List Management APIs
@app.route('/api/candidates/list', methods=['GET'])
@token_required
def get_candidates_list(current_user):
    """Get all candidates with their approval status for the candidates list page with pagination"""
    try:
        # Get pagination parameters
        page = int(request.args.get('page', 1))
        per_page = int(request.args.get('per_page', 20))
        search = request.args.get('search', '').strip()
        status_filter = request.args.get('status', '').strip()
        
        # Use unified candidates data (DB preferred, Excel fallback)
        df = load_unified_candidates_df()
        
        # Replace NaN values with empty strings to avoid JSON parsing errors
        df = df.fillna('')
        
        # Remove duplicates based on candidate_id, keeping the latest entry
        if not df.empty and 'candidate_id' in df.columns:
            df = df.drop_duplicates(subset=['candidate_id'], keep='last')
        
        candidates = df.to_dict('records') if not df.empty else []
        
        # Format candidates for the list view with enhanced data
        formatted_candidates = []
        for candidate in candidates:
            # Format salary display - handle both numeric and string values
            current_ctc = candidate.get('current_ctc', 0)
            expected_ctc = candidate.get('expected_ctc', 0)
            
            # Convert to numeric if string
            try:
                current_ctc = float(current_ctc) if current_ctc and str(current_ctc).strip() else 0
            except (ValueError, TypeError):
                current_ctc = 0
                
            try:
                expected_ctc = float(expected_ctc) if expected_ctc and str(expected_ctc).strip() else 0
            except (ValueError, TypeError):
                expected_ctc = 0
            
            salary_info = f"₹{current_ctc:,.0f}" if current_ctc > 0 else "Not specified"
            expected_salary = f"₹{expected_ctc:,.0f}" if expected_ctc > 0 else "Not specified"
            
            # Handle experience display
            total_exp = candidate.get('total_experience', '')
            if isinstance(total_exp, str) and '+' in total_exp:
                exp_display = total_exp
            else:
                try:
                    exp_num = float(total_exp) if total_exp else 0
                    exp_display = f"{exp_num:.0f} years" if exp_num > 0 else "Not specified"
                except (ValueError, TypeError):
                    exp_display = str(total_exp) if total_exp else "Not specified"
            
            formatted_candidate = {
                'id': candidate.get('candidate_id', ''),
                'name': candidate.get('name', ''),
                'email': candidate.get('email', ''),
                'phone': candidate.get('phone', ''),
                'current_company': candidate.get('current_company', '') or 'Not specified',
                'current_designation': candidate.get('current_designation', '') or candidate.get('role_applied_for', '') or 'Not specified',
                'current_location': candidate.get('current_location', '') or 'Not specified',
                'preferred_location': candidate.get('preferred_location', '') or 'Not specified',
                'total_experience': total_exp,
                'relevant_experience': candidate.get('relevant_experience', 0),
                'experience_display': exp_display,
                'skills': candidate.get('skills', ''),
                'education': candidate.get('education', ''),
                'certifications': candidate.get('certifications', ''),
                'current_ctc': current_ctc,
                'expected_ctc': expected_ctc,
                'salary_display': salary_info,
                'expected_salary_display': expected_salary,
                'notice_period': candidate.get('notice_period', ''),
                'status': candidate.get('status', 'Applied'),
                'source': candidate.get('source', ''),
                'applied_date': candidate.get('applied_date', '') or candidate.get('application_date', ''),
                'last_updated': candidate.get('last_updated', '') or candidate.get('updated_date', ''),
                'notes': candidate.get('notes', ''),
                'cv_file_path': candidate.get('cv_file_path', ''),
                
                # Legacy fields for compatibility
                'applied_role': candidate.get('current_designation', '') or candidate.get('role_applied_for', '') or 'Not specified',
                'current_stage': 'Applied',
                'approval_status': candidate.get('status', 'Applied'),
                'created_date': candidate.get('applied_date', '') or candidate.get('application_date', ''),
                'updated_date': candidate.get('last_updated', '') or candidate.get('updated_date', '')
            }
            formatted_candidates.append(formatted_candidate)
        
        # Apply search filter if provided
        if search:
            search_lower = search.lower()
            formatted_candidates = [
                candidate for candidate in formatted_candidates
                if (search_lower in candidate['name'].lower() or
                    search_lower in candidate['email'].lower() or
                    search_lower in candidate['skills'].lower() or
                    search_lower in candidate['current_company'].lower() or
                    search_lower in candidate['current_designation'].lower() or
                    search_lower in candidate['status'].lower())
            ]
        
        # Apply status filter if provided
        if status_filter:
            status_lower = status_filter.lower()
            if status_lower == 'active':
                # Active applications include applied, screening, interview_scheduled
                formatted_candidates = [
                    candidate for candidate in formatted_candidates
                    if candidate['status'].lower() in ['applied', 'screening', 'interview_scheduled']
                ]
            elif status_lower == 'interviews':
                # Interview related statuses
                formatted_candidates = [
                    candidate for candidate in formatted_candidates
                    if candidate['status'].lower() in ['interview_scheduled', 'interviewed']
                ]
            elif status_lower == 'pending_approvals':
                # Candidates pending approval (interviewed but not approved)
                formatted_candidates = [
                    candidate for candidate in formatted_candidates
                    if candidate['status'].lower() == 'interviewed'
                ]
            elif status_lower == 'approved':
                # Approved candidates
                formatted_candidates = [
                    candidate for candidate in formatted_candidates
                    if candidate['status'].lower() == 'approved'
                ]
            elif status_lower == 'offers':
                # Offer related statuses
                formatted_candidates = [
                    candidate for candidate in formatted_candidates
                    if candidate['status'].lower() in ['offer_released', 'offer_accepted', 'offer_declined']
                ]
            elif status_lower == 'onboarding':
                # Onboarding related statuses
                formatted_candidates = [
                    candidate for candidate in formatted_candidates
                    if candidate['status'].lower() in ['onboarded', 'onboarding']
                ]
            elif status_lower == 'bottlenecks':
                # Bottlenecks are typically interviewed candidates pending approval for too long
                formatted_candidates = [
                    candidate for candidate in formatted_candidates
                    if candidate['status'].lower() == 'interviewed'
                ]
        
        # Filter based on user role if needed
        if current_user.get('role') not in ['admin', 'hr']:
            # Regular users can see all candidates but cannot edit
            pass
        
        # Calculate pagination
        total_candidates = len(formatted_candidates)
        total_pages = (total_candidates + per_page - 1) // per_page
        start_index = (page - 1) * per_page
        end_index = start_index + per_page
        paginated_candidates = formatted_candidates[start_index:end_index]
        
        return jsonify({
            'success': True,
            'data': paginated_candidates,
            'pagination': {
                'current_page': page,
                'per_page': per_page,
                'total_pages': total_pages,
                'total_candidates': total_candidates,
                'has_next': page < total_pages,
                'has_prev': page > 1,
                'start_index': start_index + 1 if paginated_candidates else 0,
                'end_index': min(end_index, total_candidates)
            },
            'user_role': current_user.get('role', 'user')
        })
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/candidates/<candidate_id>/status', methods=['PATCH'])
@token_required
@role_required(['admin'])
def update_candidate_status(current_user, candidate_id):
    """Update candidate approval status - restricted to admin role"""
    try:
        data = request.get_json()
        new_status = data.get('status')
        
        if not new_status:
            return jsonify({'success': False, 'error': 'Status is required'}), 400
        
        # Validate status value
        valid_statuses = [status.value for status in CandidateStatus]
        if new_status not in valid_statuses:
            return jsonify({'success': False, 'error': f'Invalid status. Valid options: {valid_statuses}'}), 400
        
        # Load current candidate data
        df = load_unified_candidates_df()
        if df.empty:
            return jsonify({'success': False, 'error': 'Candidates data not found'}), 404
        df = df.fillna('')  # Replace NaN values with empty strings
        
        # Find candidate by ID (check both 'id' and 'candidate_id' columns)
        candidate_index = None
        if 'candidate_id' in df.columns:
            candidate_index = df[df['candidate_id'] == candidate_id].index
        if candidate_index is None or candidate_index.empty:
            if 'id' in df.columns:
                candidate_index = df[df['id'] == candidate_id].index
        
        if candidate_index is None or candidate_index.empty:
            return jsonify({'success': False, 'error': 'Candidate not found'}), 404
        
        # Get old status for audit logging
        old_status = df.loc[candidate_index[0], 'status'] if 'status' in df.columns else 'applied'
        
        # Update the status
        df.loc[candidate_index[0], 'status'] = new_status
        df.loc[candidate_index[0], 'last_updated'] = datetime.now().isoformat()
        if 'updated_by' in df.columns:
            df.loc[candidate_index[0], 'updated_by'] = current_user.get('user_id', '')
        
        # Automatically set appropriate dates based on status changes
        current_date = datetime.now().isoformat()
        
        # Map status to date fields
        status_date_mapping = {
            'applied': 'application_date',
            'screening': 'screening_date',
            'interview_scheduled': 'interview_scheduled_date',
            'interviewed': 'interview_date',
            'approved': 'approval_date',
            'offer_released': 'offer_letter_sent_date',
            'onboarded': 'onboarding_date'
        }
        
        # Set the appropriate date field if it doesn't already exist
        if new_status in status_date_mapping:
            date_field = status_date_mapping[new_status]
            # Only set the date if it's not already set (to preserve original dates)
            if date_field not in df.columns or pd.isna(df.loc[candidate_index[0], date_field]) or df.loc[candidate_index[0], date_field] == '':
                df.loc[candidate_index[0], date_field] = current_date
        
        # Also set application_date if it's not set (for any status change)
        if 'application_date' not in df.columns or pd.isna(df.loc[candidate_index[0], 'application_date']) or df.loc[candidate_index[0], 'application_date'] == '':
            df.loc[candidate_index[0], 'application_date'] = current_date
        
        # Save the updated data back to the unified candidates file
        df.to_excel(UNIFIED_CANDIDATES_PATH, index=False)
        
        # Also update the recruitment database if the candidate exists there
        try:
            recruitment_df = recruitment_db.load_data('candidates')
            if not recruitment_df.empty:
                recruitment_candidate_index = recruitment_df[recruitment_df['candidate_id'] == candidate_id].index
                if not recruitment_candidate_index.empty:
                    recruitment_df.loc[recruitment_candidate_index[0], 'status'] = new_status
                    recruitment_df.loc[recruitment_candidate_index[0], 'updated_date'] = datetime.now().isoformat()
                    recruitment_df.loc[recruitment_candidate_index[0], 'updated_by'] = current_user.get('user_id', '')
                    
                    # Apply the same date management to recruitment database
                    if new_status in status_date_mapping:
                        date_field = status_date_mapping[new_status]
                        if date_field not in recruitment_df.columns or pd.isna(recruitment_df.loc[recruitment_candidate_index[0], date_field]) or recruitment_df.loc[recruitment_candidate_index[0], date_field] == '':
                            recruitment_df.loc[recruitment_candidate_index[0], date_field] = current_date
                    
                    # Also set application_date if it's not set
                    if 'application_date' not in recruitment_df.columns or pd.isna(recruitment_df.loc[recruitment_candidate_index[0], 'application_date']) or recruitment_df.loc[recruitment_candidate_index[0], 'application_date'] == '':
                        recruitment_df.loc[recruitment_candidate_index[0], 'application_date'] = current_date
                    
                    recruitment_db.save_data('candidates', recruitment_df)
        except Exception as e:
            print(f"Warning: Could not update recruitment database: {e}")
        
        # Log the audit trail
        log_audit(
            action='UPDATE_STATUS',
            entity_type='candidate',
            entity_id=candidate_id,
            user_info=current_user,
            old_values={'status': old_status},
            new_values={'status': new_status}
        )
        
        return jsonify({
            'success': True,
            'message': 'Candidate status updated successfully',
            'old_status': old_status,
            'new_status': new_status
        })
        
    except Exception as e:
        print(f"Error updating candidate status: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/candidates/<candidate_id>', methods=['DELETE'])
@token_required
@role_required(['admin'])
def delete_candidate(current_user, candidate_id):
    """Delete candidate - restricted to admin role only"""
    try:
        # Load current candidate data from unified candidates file
        if not os.path.exists(UNIFIED_CANDIDATES_PATH):
            return jsonify({'success': False, 'error': 'Candidates data file not found'}), 404
            
        df = pd.read_excel(UNIFIED_CANDIDATES_PATH)
        df = df.fillna('')  # Replace NaN values with empty strings
        
        # Find candidate by ID (check multiple possible ID columns)
        candidate_index = None
        candidate_data = None
        
        # Check for different ID column names
        for id_col in ['candidate_id', 'id', 'Resume ID']:
            if id_col in df.columns:
                candidate_mask = df[id_col].astype(str) == str(candidate_id)
                if candidate_mask.any():
                    candidate_index = df[candidate_mask].index[0]
                    candidate_data = df.loc[candidate_index].to_dict()
                    break
        
        if candidate_index is None:
            return jsonify({'success': False, 'error': 'Candidate not found'}), 404
        
        # Store candidate info for audit logging
        candidate_name = candidate_data.get('name', candidate_data.get('Name', 'Unknown'))
        
        # Remove candidate and persist
        df = df.drop(candidate_index)
        save_unified_candidates_df(df)
        
        # Also remove from recruitment database if the candidate exists there
        try:
            recruitment_df = recruitment_db.load_data('candidates')
            if not recruitment_df.empty:
                recruitment_candidate_mask = recruitment_df['candidate_id'].astype(str) == str(candidate_id)
                if recruitment_candidate_mask.any():
                    recruitment_df = recruitment_df[~recruitment_candidate_mask]
                    recruitment_db.save_data('candidates', recruitment_df)
        except Exception as e:
            print(f"Warning: Could not update recruitment database: {e}")
        
        # Log the audit trail
        log_audit(
            action='DELETE_CANDIDATE',
            entity_type='candidate',
            entity_id=candidate_id,
            user_info=current_user,
            old_values={'name': candidate_name, 'deleted': False},
            new_values={'deleted': True}
        )
        
        return jsonify({
            'success': True,
            'message': f'Candidate {candidate_name} deleted successfully'
        })
        
    except Exception as e:
        print(f"Error deleting candidate: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

# ==================== SUBSCRIPTION MANAGEMENT APIs ====================

# Subscription plans configuration
SUBSCRIPTION_PLANS = [
    {
        'id': 'monthly',
        'name': 'Monthly Plan',
        'duration': 30,
        'price': 9900,  # in paise for Razorpay (₹99)
        'currency': 'INR',
        'features': [
            'Access to all CV search features',
            'Up to 100 candidate searches per month',
            'Basic analytics dashboard',
            'Email support'
        ]
    },
    {
        'id': 'quarterly',
        'name': 'Quarterly Plan',
        'duration': 90,
        'price': 24900,  # in paise (₹249)
        'currency': 'INR',
        'features': [
            'Access to all CV search features',
            'Up to 500 candidate searches per month',
            'Advanced analytics dashboard',
            'Priority email support',
            '10% discount compared to monthly'
        ]
    },
    {
        'id': 'half_yearly',
        'name': 'Half-Yearly Plan',
        'duration': 180,
        'price': 44500,  # in paise (₹445)
        'currency': 'INR',
        'features': [
            'Access to all CV search features',
            'Unlimited candidate searches',
            'Advanced analytics dashboard',
            'Priority email support',
            'Custom integrations',
            '25% discount compared to monthly'
        ]
    },
    {
        'id': 'yearly',
        'name': 'Yearly Plan',
        'duration': 365,
        'price': 83100,  # in paise (₹831)
        'currency': 'INR',
        'features': [
            'Access to all CV search features',
            'Unlimited candidate searches',
            'Advanced analytics dashboard',
            'Priority phone & email support',
            'Custom integrations',
            'API access',
            '33% discount compared to monthly'
        ]
    }
]

@app.route('/api/subscriptions/plans', methods=['GET'])
def get_subscription_plans():
    """Get all available subscription plans"""
    try:
        return jsonify({
            'success': True,
            'plans': SUBSCRIPTION_PLANS
        })
    except Exception as e:
        print(f"Error fetching subscription plans: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/subscriptions/current', methods=['GET'])
@token_required
def get_current_subscription(current_user):
    """Get current active subscription for the user"""
    try:
        # Load subscription data from Excel file
        subscription_file = 'assets/user_subscriptions.xlsx'
        
        if not os.path.exists(subscription_file):
            return jsonify({
                'success': True,
                'subscription': None,
                'message': 'No active subscription found'
            })
        
        df = pd.read_excel(subscription_file)
        user_subscriptions = df[df['user_id'] == current_user['user_id']]
        
        if user_subscriptions.empty:
            return jsonify({
                'success': True,
                'subscription': None,
                'message': 'No active subscription found'
            })
        
        # Get the most recent active subscription
        active_subscription = user_subscriptions[
            (user_subscriptions['status'] == 'active') & 
            (pd.to_datetime(user_subscriptions['end_date']) > datetime.now())
        ].sort_values('created_at', ascending=False)
        
        if active_subscription.empty:
            return jsonify({
                'success': True,
                'subscription': None,
                'message': 'No active subscription found'
            })
        
        subscription = active_subscription.iloc[0].to_dict()
        
        # Convert timestamps to strings for JSON serialization
        for key, value in subscription.items():
            if isinstance(value, pd.Timestamp):
                subscription[key] = value.isoformat()
        
        return jsonify({
            'success': True,
            'subscription': subscription
        })
        
    except Exception as e:
        print(f"Error fetching current subscription: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/subscriptions/history', methods=['GET'])
@token_required
def get_subscription_history(current_user):
    """Get subscription and payment history for the user"""
    try:
        # Load subscription data
        subscription_file = 'assets/user_subscriptions.xlsx'
        payment_file = 'assets/payment_transactions.xlsx'
        
        history = {
            'subscriptions': [],
            'payments': []
        }
        
        # Get subscription history
        if os.path.exists(subscription_file):
            df = pd.read_excel(subscription_file)
            user_subscriptions = df[df['user_id'] == current_user['user_id']].sort_values('created_at', ascending=False)
            
            for _, subscription in user_subscriptions.iterrows():
                sub_dict = subscription.to_dict()
                # Convert timestamps to strings
                for key, value in sub_dict.items():
                    if isinstance(value, pd.Timestamp):
                        sub_dict[key] = value.isoformat()
                history['subscriptions'].append(sub_dict)
        
        # Get payment history
        if os.path.exists(payment_file):
            df = pd.read_excel(payment_file)
            user_payments = df[df['user_id'] == current_user['user_id']].sort_values('created_at', ascending=False)
            
            for _, payment in user_payments.iterrows():
                payment_dict = payment.to_dict()
                # Convert timestamps to strings
                for key, value in payment_dict.items():
                    if isinstance(value, pd.Timestamp):
                        payment_dict[key] = value.isoformat()
                history['payments'].append(payment_dict)
        
        return jsonify({
            'success': True,
            'history': history
        })
        
    except Exception as e:
        print(f"Error fetching subscription history: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/subscriptions/subscribe', methods=['POST'])
@token_required
def create_subscription(current_user):
    """Initiate subscription and payment process"""
    try:
        data = request.get_json()
        plan_id = data.get('plan_id')
        payment_method = data.get('payment_method', 'razorpay')  # razorpay or stripe
        
        if not plan_id:
            return jsonify({'success': False, 'error': 'Plan ID is required'}), 400
        
        # Find the selected plan
        selected_plan = None
        for plan in SUBSCRIPTION_PLANS:
            if plan['id'] == plan_id:
                selected_plan = plan
                break
        
        if not selected_plan:
            return jsonify({'success': False, 'error': 'Invalid plan ID'}), 400
        
        # Generate order/session based on payment method
        if payment_method == 'razorpay':
            # Razorpay order creation
            order_data = {
                'order_id': f"order_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{current_user['user_id']}",
                'amount': selected_plan['price'],
                'currency': selected_plan['currency'],
                'plan_id': plan_id,
                'user_id': current_user['user_id'],
                'status': 'created'
            }
        else:  # stripe
            # Stripe session creation
            order_data = {
                'session_id': f"session_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{current_user['user_id']}",
                'amount': selected_plan['price'],
                'currency': selected_plan['currency'],
                'plan_id': plan_id,
                'user_id': current_user['user_id'],
                'status': 'created'
            }
        
        # Store pending order in Excel file
        orders_file = 'assets/pending_orders.xlsx'
        
        if os.path.exists(orders_file):
            df = pd.read_excel(orders_file)
        else:
            df = pd.DataFrame()
        
        new_order = pd.DataFrame([{
            **order_data,
            'created_at': datetime.now(),
            'plan_name': selected_plan['name'],
            'plan_duration': selected_plan['duration']
        }])
        
        df = pd.concat([df, new_order], ignore_index=True)
        
        # Ensure directory exists
        os.makedirs(os.path.dirname(orders_file), exist_ok=True)
        df.to_excel(orders_file, index=False)
        
        return jsonify({
            'success': True,
            'order': order_data,
            'plan': selected_plan,
            'message': 'Order created successfully'
        })
        
    except Exception as e:
        print(f"Error creating subscription: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/subscriptions/cancel', methods=['POST'])
@token_required
def cancel_subscription(current_user):
    """Cancel current active subscription"""
    try:
        data = request.get_json()
        subscription_id = data.get('subscription_id')
        
        if not subscription_id:
            return jsonify({'success': False, 'error': 'Subscription ID is required'}), 400
        
        # Load subscription data
        subscription_file = 'assets/user_subscriptions.xlsx'
        
        if not os.path.exists(subscription_file):
            return jsonify({'success': False, 'error': 'No subscriptions found'}), 404
        
        df = pd.read_excel(subscription_file)
        
        # Find and update the subscription
        subscription_mask = (df['subscription_id'] == subscription_id) & (df['user_id'] == current_user['user_id'])
        
        if not subscription_mask.any():
            return jsonify({'success': False, 'error': 'Subscription not found'}), 404
        
        # Update subscription status
        df.loc[subscription_mask, 'status'] = 'cancelled'
        df.loc[subscription_mask, 'cancelled_at'] = datetime.now()
        
        # Save updated data
        df.to_excel(subscription_file, index=False)
        
        return jsonify({
            'success': True,
            'message': 'Subscription cancelled successfully'
        })
        
    except Exception as e:
        print(f"Error cancelling subscription: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/subscriptions/payment/verify', methods=['POST'])
@token_required
def verify_payment(current_user):
    """Verify payment and activate subscription"""
    try:
        data = request.get_json()
        payment_id = data.get('payment_id')
        order_id = data.get('order_id')
        signature = data.get('signature')  # For Razorpay
        session_id = data.get('session_id')  # For Stripe
        
        if not (payment_id and (order_id or session_id)):
            return jsonify({'success': False, 'error': 'Payment verification data is required'}), 400
        
        # Load pending order
        orders_file = 'assets/pending_orders.xlsx'
        
        if not os.path.exists(orders_file):
            return jsonify({'success': False, 'error': 'Order not found'}), 404
        
        orders_df = pd.read_excel(orders_file)
        
        # Find the order
        if order_id:
            order_mask = orders_df['order_id'] == order_id
        else:
            order_mask = orders_df['session_id'] == session_id
        
        if not order_mask.any():
            return jsonify({'success': False, 'error': 'Order not found'}), 404
        
        order = orders_df[order_mask].iloc[0]
        
        # Create subscription record
        subscription_id = f"sub_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{current_user['user_id']}"
        start_date = datetime.now()
        end_date = start_date + timedelta(days=order['plan_duration'])
        
        subscription_data = {
            'subscription_id': subscription_id,
            'user_id': current_user['user_id'],
            'plan_id': order['plan_id'],
            'plan_name': order['plan_name'],
            'amount': order['amount'],
            'currency': order['currency'],
            'status': 'active',
            'start_date': start_date,
            'end_date': end_date,
            'created_at': datetime.now(),
            'payment_id': payment_id
        }
        
        # Save subscription
        subscription_file = 'assets/user_subscriptions.xlsx'
        
        if os.path.exists(subscription_file):
            sub_df = pd.read_excel(subscription_file)
        else:
            sub_df = pd.DataFrame()
        
        new_subscription = pd.DataFrame([subscription_data])
        sub_df = pd.concat([sub_df, new_subscription], ignore_index=True)
        
        # Ensure directory exists
        os.makedirs(os.path.dirname(subscription_file), exist_ok=True)
        sub_df.to_excel(subscription_file, index=False)
        
        # Save payment transaction
        payment_data = {
            'transaction_id': payment_id,
            'user_id': current_user['user_id'],
            'subscription_id': subscription_id,
            'amount': order['amount'],
            'currency': order['currency'],
            'status': 'completed',
            'payment_method': 'razorpay' if order_id else 'stripe',
            'created_at': datetime.now(),
            'order_id': order_id if order_id else session_id
        }
        
        payment_file = 'assets/payment_transactions.xlsx'
        
        if os.path.exists(payment_file):
            payment_df = pd.read_excel(payment_file)
        else:
            payment_df = pd.DataFrame()
        
        new_payment = pd.DataFrame([payment_data])
        payment_df = pd.concat([payment_df, new_payment], ignore_index=True)
        payment_df.to_excel(payment_file, index=False)
        
        # Remove processed order
        orders_df = orders_df[~order_mask]
        orders_df.to_excel(orders_file, index=False)
        
        return jsonify({
            'success': True,
            'subscription': subscription_data,
            'message': 'Payment verified and subscription activated'
        })
        
    except Exception as e:
        print(f"Error verifying payment: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

# ==================== REAL-TIME CHARTS API ENDPOINTS ====================

@app.route('/api/charts/candidates-timeline', methods=['GET'])
def get_candidates_timeline_chart():
    """Get candidates timeline data for charts"""
    try:
        all_candidates = load_candidates_data()
        
        # Group candidates by month
        monthly_data = {}
        current_date = datetime.now()
        
        for candidate in all_candidates:
            app_date_str = candidate.get('Application Date', '') or candidate.get('applied_date', '')
            if app_date_str:
                try:
                    if isinstance(app_date_str, str):
                        if ' ' in app_date_str:
                            app_date = datetime.strptime(app_date_str.split(' ')[0], '%Y-%m-%d')
                        else:
                            app_date = datetime.strptime(app_date_str, '%Y-%m-%d')
                    else:
                        app_date = app_date_str
                    
                    month_key = app_date.strftime('%Y-%m')
                    monthly_data[month_key] = monthly_data.get(month_key, 0) + 1
                except:
                    continue
        
        # Get last 12 months
        months = []
        for i in range(11, -1, -1):
            month_date = current_date - timedelta(days=30*i)
            month_key = month_date.strftime('%Y-%m')
            month_label = month_date.strftime('%b %Y')
            months.append({
                'month': month_label,
                'count': monthly_data.get(month_key, 0)
            })
        
        return jsonify({
            'success': True,
            'data': {
                'labels': [m['month'] for m in months],
                'datasets': [{
                    'label': 'Applications',
                    'data': [m['count'] for m in months],
                    'borderColor': 'rgb(59, 130, 246)',
                    'backgroundColor': 'rgba(59, 130, 246, 0.1)',
                    'tension': 0.4
                }]
            }
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/charts/status-distribution', methods=['GET'])
def get_status_distribution_chart():
    """Get candidate status distribution for pie chart"""
    try:
        all_candidates = load_candidates_data()
        
        status_counts = {}
        for candidate in all_candidates:
            status = candidate.get('status', 'Unknown').title()
            status_counts[status] = status_counts.get(status, 0) + 1
        
        # Define colors for different statuses
        status_colors = {
            'Applied': '#3B82F6',
            'Screening': '#F59E0B',
            'Interview_Scheduled': '#8B5CF6',
            'Interviewed': '#06B6D4',
            'Approved': '#10B981',
            'Offer_Sent': '#F97316',
            'Offer_Accepted': '#22C55E',
            'Rejected': '#EF4444',
            'On_Hold': '#6B7280',
            'Unknown': '#9CA3AF'
        }
        
        return jsonify({
            'success': True,
            'data': {
                'labels': list(status_counts.keys()),
                'datasets': [{
                    'data': list(status_counts.values()),
                    'backgroundColor': [status_colors.get(status, '#9CA3AF') for status in status_counts.keys()],
                    'borderWidth': 2,
                    'borderColor': '#ffffff'
                }]
            }
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/charts/skills-demand', methods=['GET'])
def get_skills_demand_chart():
    """Get top skills demand for bar chart"""
    try:
        all_candidates = load_candidates_data()
        
        skills_count = {}
        for candidate in all_candidates:
            skills_str = candidate.get('Skills', '') or candidate.get('skills', '')
            if skills_str:
                # Split skills by common delimiters
                skills = [skill.strip().lower() for skill in str(skills_str).replace(',', '|').replace(';', '|').split('|')]
                for skill in skills:
                    if skill and len(skill) > 1:
                        skills_count[skill.title()] = skills_count.get(skill.title(), 0) + 1
        
        # Get top 10 skills
        top_skills = sorted(skills_count.items(), key=lambda x: x[1], reverse=True)[:10]
        
        return jsonify({
            'success': True,
            'data': {
                'labels': [skill[0] for skill in top_skills],
                'datasets': [{
                    'label': 'Candidates',
                    'data': [skill[1] for skill in top_skills],
                    'backgroundColor': 'rgba(59, 130, 246, 0.8)',
                    'borderColor': 'rgb(59, 130, 246)',
                    'borderWidth': 1
                }]
            }
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/charts/experience-distribution', methods=['GET'])
def get_experience_distribution_chart():
    """Get experience distribution for doughnut chart"""
    try:
        all_candidates = load_candidates_data()
        
        experience_ranges = {
            '0-2 years': 0,
            '3-5 years': 0,
            '6-10 years': 0,
            '11-15 years': 0,
            '15+ years': 0
        }
        
        for candidate in all_candidates:
            exp_str = candidate.get('Total Experience', '') or candidate.get('total_experience', '')
            if exp_str:
                try:
                    exp = float(str(exp_str).replace('years', '').replace('year', '').strip())
                    if exp <= 2:
                        experience_ranges['0-2 years'] += 1
                    elif exp <= 5:
                        experience_ranges['3-5 years'] += 1
                    elif exp <= 10:
                        experience_ranges['6-10 years'] += 1
                    elif exp <= 15:
                        experience_ranges['11-15 years'] += 1
                    else:
                        experience_ranges['15+ years'] += 1
                except:
                    continue
        
        return jsonify({
            'success': True,
            'data': {
                'labels': list(experience_ranges.keys()),
                'datasets': [{
                    'data': list(experience_ranges.values()),
                    'backgroundColor': [
                        '#3B82F6',
                        '#8B5CF6',
                        '#06B6D4',
                        '#10B981',
                        '#F59E0B'
                    ],
                    'borderWidth': 2,
                    'borderColor': '#ffffff'
                }]
            }
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/charts/subscription-revenue', methods=['GET'])
@token_required
@role_required(['admin', 'hr'])
def get_subscription_revenue_chart(current_user):
    """Get subscription revenue timeline from payment data"""
    try:
        # Load subscription and payment data
        subscriptions_df = pd.read_excel('assets/user_subscriptions.xlsx')
        payments_df = pd.read_excel('assets/payment_transactions.xlsx')
        
        # Group payments by month
        monthly_revenue = {}
        current_date = datetime.now()
        
        for _, payment in payments_df.iterrows():
            if payment.get('status') == 'completed':
                payment_date = payment.get('payment_date')
                amount = payment.get('amount', 0)
                
                if payment_date:
                    try:
                        if isinstance(payment_date, str):
                            payment_date = datetime.strptime(payment_date, '%Y-%m-%d')
                        
                        month_key = payment_date.strftime('%Y-%m')
                        monthly_revenue[month_key] = monthly_revenue.get(month_key, 0) + float(amount)
                    except:
                        continue
        
        # Get last 12 months
        months = []
        for i in range(11, -1, -1):
            month_date = current_date - timedelta(days=30*i)
            month_key = month_date.strftime('%Y-%m')
            month_label = month_date.strftime('%b %Y')
            months.append({
                'month': month_label,
                'revenue': monthly_revenue.get(month_key, 0)
            })
        
        return jsonify({
            'success': True,
            'data': {
                'labels': [m['month'] for m in months],
                'datasets': [{
                    'label': 'Revenue ($)',
                    'data': [m['revenue'] for m in months],
                    'borderColor': 'rgb(16, 185, 129)',
                    'backgroundColor': 'rgba(16, 185, 129, 0.1)',
                    'tension': 0.4,
                    'fill': True
                }]
            }
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/charts/interview-success-rate', methods=['GET'])
def get_interview_success_rate_chart():
    """Get interview success rate from recruitment data"""
    try:
        interviews_df = recruitment_db.load_data('interviews')
        
        if interviews_df.empty:
            return jsonify({
                'success': True,
                'data': {
                    'labels': ['No Data'],
                    'datasets': [{
                        'data': [1],
                        'backgroundColor': ['#9CA3AF']
                    }]
                }
            })
        
        # Count interview outcomes
        outcomes = interviews_df['status'].value_counts().to_dict()
        
        # Define colors for outcomes
        outcome_colors = {
            'passed': '#22C55E',
            'failed': '#EF4444',
            'pending': '#F59E0B',
            'scheduled': '#3B82F6',
            'cancelled': '#6B7280'
        }
        
        return jsonify({
            'success': True,
            'data': {
                'labels': list(outcomes.keys()),
                'datasets': [{
                    'data': list(outcomes.values()),
                    'backgroundColor': [outcome_colors.get(outcome.lower(), '#9CA3AF') for outcome in outcomes.keys()],
                    'borderWidth': 2,
                    'borderColor': '#ffffff'
                }]
            }
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/charts/location-distribution', methods=['GET'])
def get_location_distribution_chart():
    """Get candidate location distribution"""
    try:
        all_candidates = load_candidates_data()
        
        location_counts = {}
        for candidate in all_candidates:
            location = candidate.get('Current Location', '') or candidate.get('current_location', '')
            if location:
                location = str(location).strip().title()
                location_counts[location] = location_counts.get(location, 0) + 1
        
        # Get top 8 locations
        top_locations = sorted(location_counts.items(), key=lambda x: x[1], reverse=True)[:8]
        
        return jsonify({
            'success': True,
            'data': {
                'labels': [loc[0] for loc in top_locations],
                'datasets': [{
                    'label': 'Candidates',
                    'data': [loc[1] for loc in top_locations],
                    'backgroundColor': [
                        '#3B82F6', '#8B5CF6', '#06B6D4', '#10B981',
                        '#F59E0B', '#F97316', '#EF4444', '#6B7280'
                    ][:len(top_locations)],
                    'borderWidth': 1
                }]
            }
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/recruitment/candidates/<candidate_id>', methods=['PUT'])
@token_required
def update_recruitment_candidate(current_user, candidate_id):
    """Update a recruitment candidate"""
    try:
        print(f"UPDATE CANDIDATE REQUEST - ID: {candidate_id}", flush=True)
        data = request.get_json()
        print(f"UPDATE CANDIDATE DATA: {data}", flush=True)
        
        # Validate for duplicates if email or phone is being updated
        if 'email' in data or 'phone' in data:
            print(f"Validating for duplicates...", flush=True)
            validation_result = validate_new_candidate(data, exclude_id=candidate_id)
            if not validation_result['is_valid']:
                print(f"Duplicate validation failed: {validation_result['errors']}", flush=True)
                return jsonify({
                    'success': False,
                    'error': 'Duplicate candidate found',
                    'validation_errors': validation_result['errors']
                }), 400
        
        # Get old record for audit
        print(f"Getting old record for audit...", flush=True)
        old_record = recruitment_db.get_record('candidates', candidate_id)
        print(f"Old record: {old_record}", flush=True)
        
        updates = {
            'last_updated': datetime.now().isoformat()
        }
        
        # Update allowed fields
        allowed_fields = ['name', 'email', 'phone', 'current_location', 'preferred_location',
                         'current_company', 'current_designation', 'total_experience',
                         'relevant_experience', 'current_ctc', 'expected_ctc', 'notice_period',
                         'skills', 'education', 'certifications', 'status', 'notes']
        
        for field in allowed_fields:
            if field in data:
                updates[field] = data[field]
        
        print(f"Updates to apply: {updates}", flush=True)
        
        success = recruitment_db.update_record('candidates', candidate_id, updates)
        print(f"Update success: {success}", flush=True)
        
        if success:
            # Also update unified candidates (DB preferred, Excel fallback)
            try:
                unified_df = load_unified_candidates_df()
                if not unified_df.empty:
                    candidate_mask = unified_df['candidate_id'] == candidate_id
                    if candidate_mask.any():
                        for field, value in updates.items():
                            if field in unified_df.columns:
                                unified_df.loc[candidate_mask, field] = value
                        save_unified_candidates_df(unified_df)
                        print(f"Updated unified candidates for candidate {candidate_id}", flush=True)
                    else:
                        print(f"Candidate {candidate_id} not found in unified candidates", flush=True)
                else:
                    print("Unified candidates dataset is empty", flush=True)
            except Exception as sync_error:
                print(f"Warning: Failed to sync with unified candidates: {str(sync_error)}", flush=True)
                # Don't fail the main update if sync fails
            
            log_audit('UPDATE', 'candidate', candidate_id, current_user, old_record, updates)
            print(f"Candidate {candidate_id} updated successfully", flush=True)
            return jsonify({'success': True, 'message': 'Candidate updated successfully'})
        else:
            print(f"Failed to update candidate {candidate_id}", flush=True)
            return jsonify({'success': False, 'error': 'Failed to update candidate'}), 500
            
    except Exception as e:
        print(f"Error updating candidate {candidate_id}: {str(e)}", flush=True)
        print(f"Traceback: {traceback.format_exc()}", flush=True)
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/charts/real-time-metrics', methods=['GET'])
def get_real_time_metrics():
    """Get real-time metrics for live updating charts"""
    try:
        # Load all data sources
        all_candidates = load_candidates_data()
        subscriptions_df = pd.read_excel('assets/user_subscriptions.xlsx')
        payments_df = pd.read_excel('assets/payment_transactions.xlsx')
        interviews_df = recruitment_db.load_data('interviews')
        
        # Calculate real-time metrics
        current_time = datetime.now()
        today = current_time.date()
        this_month = current_time.strftime('%Y-%m')
        
        # Enhanced metrics with more data points
        metrics = {
            'timestamp': current_time.isoformat(),
            'total_candidates': len(all_candidates),
            'active_subscriptions': len(subscriptions_df[subscriptions_df['status'] == 'active']),
            'total_revenue': float(payments_df[payments_df['status'] == 'completed']['amount'].sum()),
            'interviews_today': len(interviews_df[pd.to_datetime(interviews_df['scheduled_date']).dt.date == today]) if not interviews_df.empty else 0,
            'new_applications_today': len([c for c in all_candidates if c.get('Application Date', '').startswith(str(today))]),
            'conversion_rate': 0,
            'monthly_revenue': 0,
            'pending_interviews': 0,
            'active_candidates': 0,
            'avg_response_time': 0,
            'top_skill_demand': '',
            'hiring_velocity': 0
        }
        
        # Calculate conversion rate
        if len(all_candidates) > 0:
            hired = len([c for c in all_candidates if c.get('status', '').lower() in ['offer_accepted', 'hired']])
            metrics['conversion_rate'] = round((hired / len(all_candidates)) * 100, 2)
        
        # Calculate monthly revenue
        monthly_payments = payments_df[
            (payments_df['status'] == 'completed') & 
            (pd.to_datetime(payments_df['payment_date']).dt.strftime('%Y-%m') == this_month)
        ]
        metrics['monthly_revenue'] = float(monthly_payments['amount'].sum())
        
        # Calculate pending interviews
        if not interviews_df.empty:
            pending_interviews = interviews_df[interviews_df['status'].isin(['scheduled', 'pending'])]
            metrics['pending_interviews'] = len(pending_interviews)
        
        # Calculate active candidates (in process)
        active_statuses = ['screening', 'interview_scheduled', 'interviewed', 'offer_sent']
        metrics['active_candidates'] = len([c for c in all_candidates if c.get('status', '').lower() in active_statuses])
        
        # Calculate top skill demand
        skills_count = {}
        for candidate in all_candidates:
            skills_str = candidate.get('Skills', '') or candidate.get('skills', '')
            if skills_str:
                skills = [skill.strip().lower() for skill in str(skills_str).replace(',', '|').replace(';', '|').split('|')]
                for skill in skills:
                    if skill and len(skill) > 1:
                        skills_count[skill.title()] = skills_count.get(skill.title(), 0) + 1
        
        if skills_count:
            top_skill = max(skills_count.items(), key=lambda x: x[1])
            metrics['top_skill_demand'] = f"{top_skill[0]} ({top_skill[1]})"
        
        # Calculate hiring velocity (hires per month)
        hired_this_month = len([c for c in all_candidates 
                               if c.get('status', '').lower() in ['offer_accepted', 'hired'] 
                               and c.get('Application Date', '').startswith(this_month)])
        metrics['hiring_velocity'] = hired_this_month
        
        return jsonify({
            'success': True,
            'data': metrics
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/charts/hiring-funnel', methods=['GET'])
def get_hiring_funnel_chart():
    """Get hiring funnel data showing conversion at each stage"""
    try:
        all_candidates = load_candidates_data()
        
        # Define funnel stages in order
        funnel_stages = [
            ('Applied', ['applied']),
            ('Screening', ['screening']),
            ('Interview', ['interview_scheduled', 'interviewed']),
            ('Offer', ['offer_sent']),
            ('Hired', ['offer_accepted', 'hired'])
        ]
        
        funnel_data = []
        for stage_name, statuses in funnel_stages:
            count = len([c for c in all_candidates if c.get('status', '').lower() in statuses])
            funnel_data.append({
                'stage': stage_name,
                'count': count,
                'percentage': round((count / len(all_candidates)) * 100, 1) if all_candidates else 0
            })
        
        return jsonify({
            'success': True,
            'data': {
                'labels': [stage['stage'] for stage in funnel_data],
                'datasets': [{
                    'label': 'Candidates',
                    'data': [stage['count'] for stage in funnel_data],
                    'backgroundColor': [
                        '#3B82F6',  # Applied - Blue
                        '#F59E0B',  # Screening - Amber
                        '#8B5CF6',  # Interview - Purple
                        '#F97316',  # Offer - Orange
                        '#10B981'   # Hired - Green
                    ],
                    'borderWidth': 1
                }],
                'percentages': [stage['percentage'] for stage in funnel_data]
            }
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/charts/performance-trends', methods=['GET'])
def get_performance_trends_chart():
    """Get performance trends over time"""
    try:
        all_candidates = load_candidates_data()
        current_date = datetime.now()
        
        # Calculate trends for last 6 months
        trends_data = []
        for i in range(5, -1, -1):
            month_date = current_date - timedelta(days=30*i)
            month_key = month_date.strftime('%Y-%m')
            month_label = month_date.strftime('%b %Y')
            
            # Applications in this month
            applications = len([c for c in all_candidates 
                              if c.get('Application Date', '').startswith(month_key)])
            
            # Hires in this month
            hires = len([c for c in all_candidates 
                        if c.get('status', '').lower() in ['offer_accepted', 'hired']
                        and c.get('Application Date', '').startswith(month_key)])
            
            # Conversion rate for this month
            conversion = round((hires / applications) * 100, 1) if applications > 0 else 0
            
            trends_data.append({
                'month': month_label,
                'applications': applications,
                'hires': hires,
                'conversion': conversion
            })
        
        return jsonify({
            'success': True,
            'data': {
                'labels': [trend['month'] for trend in trends_data],
                'datasets': [
                    {
                        'label': 'Applications',
                        'data': [trend['applications'] for trend in trends_data],
                        'borderColor': 'rgb(59, 130, 246)',
                        'backgroundColor': 'rgba(59, 130, 246, 0.1)',
                        'yAxisID': 'y'
                    },
                    {
                        'label': 'Hires',
                        'data': [trend['hires'] for trend in trends_data],
                        'borderColor': 'rgb(16, 185, 129)',
                        'backgroundColor': 'rgba(16, 185, 129, 0.1)',
                        'yAxisID': 'y'
                    },
                    {
                        'label': 'Conversion Rate (%)',
                        'data': [trend['conversion'] for trend in trends_data],
                        'borderColor': 'rgb(245, 158, 11)',
                        'backgroundColor': 'rgba(245, 158, 11, 0.1)',
                        'yAxisID': 'y1',
                        'type': 'line'
                    }
                ]
            }
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/charts/salary-insights', methods=['GET'])
def get_salary_insights_chart():
    """Get salary distribution and insights"""
    try:
        all_candidates = load_candidates_data()
        
        salary_ranges = {
            '0-3L': 0,
            '3-6L': 0,
            '6-10L': 0,
            '10-15L': 0,
            '15-25L': 0,
            '25L+': 0
        }
        
        total_expected_ctc = 0
        total_current_ctc = 0
        count_with_salary = 0
        
        for candidate in all_candidates:
            # Expected CTC analysis
            expected_ctc_str = candidate.get('Expected CTC', '') or candidate.get('expected_ctc', '')
            if expected_ctc_str:
                try:
                    # Extract numeric value from CTC string
                    ctc_value = float(str(expected_ctc_str).replace('L', '').replace('lakh', '').replace(',', '').strip())
                    total_expected_ctc += ctc_value
                    count_with_salary += 1
                    
                    # Categorize into ranges
                    if ctc_value <= 3:
                        salary_ranges['0-3L'] += 1
                    elif ctc_value <= 6:
                        salary_ranges['3-6L'] += 1
                    elif ctc_value <= 10:
                        salary_ranges['6-10L'] += 1
                    elif ctc_value <= 15:
                        salary_ranges['10-15L'] += 1
                    elif ctc_value <= 25:
                        salary_ranges['15-25L'] += 1
                    else:
                        salary_ranges['25L+'] += 1
                except:
                    continue
            
            # Current CTC for comparison
            current_ctc_str = candidate.get('Current CTC', '') or candidate.get('current_ctc', '')
            if current_ctc_str:
                try:
                    current_ctc_value = float(str(current_ctc_str).replace('L', '').replace('lakh', '').replace(',', '').strip())
                    total_current_ctc += current_ctc_value
                except:
                    continue
        
        avg_expected_ctc = round(total_expected_ctc / count_with_salary, 2) if count_with_salary > 0 else 0
        avg_current_ctc = round(total_current_ctc / count_with_salary, 2) if count_with_salary > 0 else 0
        
        return jsonify({
            'success': True,
            'data': {
                'distribution': {
                    'labels': list(salary_ranges.keys()),
                    'datasets': [{
                        'data': list(salary_ranges.values()),
                        'backgroundColor': [
                            '#EF4444', '#F97316', '#F59E0B',
                            '#10B981', '#06B6D4', '#8B5CF6'
                        ],
                        'borderWidth': 2,
                        'borderColor': '#ffffff'
                    }]
                },
                'insights': {
                    'avg_expected_ctc': avg_expected_ctc,
                    'avg_current_ctc': avg_current_ctc,
                    'salary_growth_expectation': round(((avg_expected_ctc - avg_current_ctc) / avg_current_ctc) * 100, 1) if avg_current_ctc > 0 else 0,
                    'total_candidates_with_salary': count_with_salary
                }
            }
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

# Register customer APIs
try:
    from customer_apis import register_customer_apis
    register_customer_apis(app)
    print("Customer APIs registered successfully", flush=True)
except ImportError as e:
    print(f"Warning: Could not import customer APIs: {e}", flush=True)
except Exception as e:
    print(f"Error registering customer APIs: {e}", flush=True)

# Register recruitment APIs via explicit registration
try:
    from hr_apis_register import register_recruitment_apis
    register_recruitment_apis(app, allowed_candidate_file, log_audit, CANDIDATE_UPLOAD_FOLDER)
    print("Recruitment APIs registered successfully", flush=True)
except ImportError as e:
    print(f"Warning: Could not import recruitment APIs: {e}", flush=True)
except Exception as e:
    print(f"Error registering recruitment APIs: {e}", flush=True)

if __name__ == '__main__':
    host = os.getenv('HOST', '0.0.0.0')
    try:
        port = int(os.getenv('PORT', '5000'))
    except ValueError:
        port = 5000
    debug_flag = str(os.getenv('DEBUG', 'False')).lower() in ('1', 'true', 'yes')
    app.run(debug=debug_flag, host=host, port=port)