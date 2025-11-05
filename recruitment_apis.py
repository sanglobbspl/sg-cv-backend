# Additional APIs to be added to app.py
from flask import request, jsonify, send_file
from datetime import datetime
import os
from werkzeug.utils import secure_filename
import io
import pandas as pd
import math

# Import app and shared utilities from main application
from app import app, token_required, role_required, log_audit, allowed_candidate_file, CANDIDATE_UPLOAD_FOLDER

# Import data models and database helpers
from models import CandidateStatus, recruitment_db


def _replace_nan_with_none(obj):
    """Recursively replace NaN/Infinity with None for JSON safety."""
    # Detect NaN: works for float('nan'), numpy.nan, pandas NA
    try:
        if obj != obj:
            return None
    except Exception:
        pass
    # Pandas/Numpy NA detection
    try:
        import pandas as _pd
        if _pd.isna(obj):
            return None
    except Exception:
        pass
    # Detect Infinity for floats
    try:
        if isinstance(obj, float) and math.isinf(obj):
            return None
    except Exception:
        pass
    # String representations of NaN/Infinity
    if isinstance(obj, str):
        lowered = obj.strip().lower()
        if lowered in ("nan", "inf", "infinity", "-inf", "-infinity"):
            return None
    if isinstance(obj, dict):
        return {k: _replace_nan_with_none(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_replace_nan_with_none(v) for v in obj]
    return obj

# Approval Management APIs
@app.route('/api/recruitment/approvals', methods=['GET'])
@token_required
def get_approvals(current_user):
    """Get approvals based on user role"""
    try:
        df = recruitment_db.load_data('approvals')
        approvals = df.to_dict('records') if not df.empty else []
        
        # Filter based on user role
        user_role = current_user.get('role')
        user_email = current_user.get('email')
        
        if user_role == 'hr':
            # HR can see all approvals
            pass
        elif user_role in ['manager', 'director']:
            # Managers/Directors see approvals assigned to them
            approvals = [a for a in approvals if a.get('approver_email') == user_email]
        
        return jsonify({
            'success': True,
            'data': approvals,
            'count': len(approvals)
        })
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/recruitment/approvals', methods=['POST'])
@token_required
@role_required(['hr', 'manager', 'director', 'admin'])
def create_approval(current_user):
    """Create approval request"""
    try:
        data = request.get_json()
        
        approval_record = {
            'approval_id': recruitment_db.generate_id('approvals', 'APP'),
            'candidate_id': data.get('candidate_id'),
            'approver_role': data.get('approver_role'),
            'approver_name': data.get('approver_name'),
            'approver_email': data.get('approver_email'),
            'decision': 'pending',
            'comments': '',
            'approved_ctc': data.get('approved_ctc', 0),
            'approved_designation': data.get('approved_designation', ''),
            'approval_date': '',
            'created_date': datetime.now().isoformat(),
            'hierarchy_level': data.get('hierarchy_level', 1),
            'next_approver': data.get('next_approver', '')
        }
        
        success = recruitment_db.add_record('approvals', approval_record)
        
        if success:
            log_audit('CREATE', 'approval', approval_record['approval_id'], current_user, None, approval_record)
            return jsonify({
                'success': True,
                'message': 'Approval request created successfully',
                'approval_id': approval_record['approval_id']
            })
        else:
            return jsonify({'success': False, 'error': 'Failed to create approval'}), 500
            
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/recruitment/approvals/<approval_id>', methods=['PUT'])
@token_required
def update_approval(current_user, approval_id):
    """Update approval decision"""
    try:
        data = request.get_json()
        
        old_record = recruitment_db.get_record('approvals', approval_id)
        
        updates = {
            'decision': data.get('decision'),
            'comments': data.get('comments', ''),
            'approval_date': datetime.now().isoformat() if data.get('decision') in ['approved', 'rejected'] else ''
        }
        
        success = recruitment_db.update_record('approvals', approval_id, updates)
        
        if success:
            # Update candidate status based on approval decision
            approval = recruitment_db.get_record('approvals', approval_id)
            if approval and data.get('decision') == 'approved':
                recruitment_db.update_record('candidates', approval['candidate_id'], {
                    'status': CandidateStatus.APPROVED.value,
                    'last_updated': datetime.now().isoformat()
                })
            elif approval and data.get('decision') == 'rejected':
                recruitment_db.update_record('candidates', approval['candidate_id'], {
                    'status': CandidateStatus.REJECTED.value,
                    'last_updated': datetime.now().isoformat()
                })
            
            log_audit('UPDATE', 'approval', approval_id, current_user, old_record, updates)
            return jsonify({'success': True, 'message': 'Approval updated successfully'})
        else:
            return jsonify({'success': False, 'error': 'Failed to update approval'}), 500
            
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

# Offer Management APIs
@app.route('/api/recruitment/offers', methods=['GET'])
@token_required
def get_offers(current_user):
    """Get offers"""
    try:
        df = recruitment_db.load_data('offers')
        offers = df.to_dict('records') if not df.empty else []
        
        return jsonify({
            'success': True,
            'data': offers,
            'count': len(offers)
        })
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/recruitment/offers', methods=['POST'])
@token_required
@role_required(['hr', 'manager', 'admin'])
def create_offer(current_user):
    """Create job offer"""
    try:
        data = request.get_json()
        
        offer_record = {
            'offer_id': recruitment_db.generate_id('offers', 'OFF'),
            'candidate_id': data.get('candidate_id'),
            'offer_template': data.get('offer_template', 'standard'),
            'designation': data.get('designation'),
            'department': data.get('department'),
            'offered_ctc': data.get('offered_ctc'),
            'joining_date': data.get('joining_date'),
            'offer_valid_until': data.get('offer_valid_until'),
            'status': OfferStatus.DRAFT.value,
            'offer_letter_path': '',
            'signed_copy_path': '',
            'sent_date': '',
            'response_date': '',
            'created_date': datetime.now().isoformat(),
            'updated_date': datetime.now().isoformat(),
            'terms_conditions': data.get('terms_conditions', '')
        }
        
        success = recruitment_db.add_record('offers', offer_record)
        
        if success:
            log_audit('CREATE', 'offer', offer_record['offer_id'], current_user, None, offer_record)
            return jsonify({
                'success': True,
                'message': 'Offer created successfully',
                'offer_id': offer_record['offer_id']
            })
        else:
            return jsonify({'success': False, 'error': 'Failed to create offer'}), 500
            
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/recruitment/offers/<offer_id>/send', methods=['POST'])
@token_required
@role_required(['hr', 'admin'])
def send_offer(current_user, offer_id):
    """Send offer to candidate"""
    try:
        updates = {
            'status': OfferStatus.SENT.value,
            'sent_date': datetime.now().isoformat(),
            'updated_date': datetime.now().isoformat()
        }
        
        success = recruitment_db.update_record('offers', offer_id, updates)
        
        if success:
            # Update candidate status
            offer = recruitment_db.get_record('offers', offer_id)
            if offer:
                recruitment_db.update_record('candidates', offer['candidate_id'], {
                    'status': CandidateStatus.OFFER_SENT.value,
                    'last_updated': datetime.now().isoformat()
                })
            
            log_audit('UPDATE', 'offer', offer_id, current_user, None, updates)
            return jsonify({'success': True, 'message': 'Offer sent successfully'})
        else:
            return jsonify({'success': False, 'error': 'Failed to send offer'}), 500
            
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

# Onboarding Management APIs
@app.route('/api/recruitment/onboarding', methods=['GET'])
@token_required
def get_onboarding(current_user):
    """Get onboarding records"""
    try:
        df = recruitment_db.load_data('onboarding')
        onboarding = df.to_dict('records') if not df.empty else []
        
        return jsonify({
            'success': True,
            'data': onboarding,
            'count': len(onboarding)
        })
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/recruitment/onboarding', methods=['POST'])
@token_required
@role_required(['hr', 'admin'])
def create_onboarding(current_user):
    """Create onboarding record"""
    try:
        data = request.get_json()
        
        onboarding_record = {
            'onboarding_id': recruitment_db.generate_id('onboarding', 'ONB'),
            'candidate_id': data.get('candidate_id'),
            'employee_id': data.get('employee_id', ''),
            'joining_date': data.get('joining_date'),
            'documents_submitted': 'pending',
            'background_verification': 'pending',
            'system_access_created': 'pending',
            'training_scheduled': 'pending',
            'buddy_assigned': 'pending',
            'workspace_allocated': 'pending',
            'equipment_issued': 'pending',
            'induction_completed': 'pending',
            'probation_period': data.get('probation_period', '6 months'),
            'status': OnboardingStatus.PENDING.value,
            'hr_contact': data.get('hr_contact', current_user.get('email')),
            'manager_contact': data.get('manager_contact', ''),
            'created_date': datetime.now().isoformat(),
            'completion_date': '',
            'notes': data.get('notes', '')
        }
        
        success = recruitment_db.add_record('onboarding', onboarding_record)
        
        if success:
            # Update candidate status
            recruitment_db.update_record('candidates', data.get('candidate_id'), {
                'status': CandidateStatus.ONBOARDING.value,
                'last_updated': datetime.now().isoformat()
            })
            
            log_audit('CREATE', 'onboarding', onboarding_record['onboarding_id'], current_user, None, onboarding_record)
            return jsonify({
                'success': True,
                'message': 'Onboarding record created successfully',
                'onboarding_id': onboarding_record['onboarding_id']
            })
        else:
            return jsonify({'success': False, 'error': 'Failed to create onboarding record'}), 500
            
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

# Analytics APIs
@app.route('/api/recruitment/analytics/dashboard', methods=['GET'])
@token_required
def get_recruitment_analytics(current_user):
    """Get recruitment analytics dashboard data"""
    try:
        candidates_df = recruitment_db.load_data('candidates')
        interviews_df = recruitment_db.load_data('interviews')
        offers_df = recruitment_db.load_data('offers')
        
        analytics = {
            'total_candidates': len(candidates_df),
            'candidates_by_status': candidates_df['status'].value_counts().to_dict() if not candidates_df.empty else {},
            'total_interviews': len(interviews_df),
            'interviews_by_stage': interviews_df['stage'].value_counts().to_dict() if not interviews_df.empty else {},
            'total_offers': len(offers_df),
            'offers_by_status': offers_df['status'].value_counts().to_dict() if not offers_df.empty else {},
            'conversion_rates': {
                'application_to_interview': 0,
                'interview_to_offer': 0,
                'offer_to_acceptance': 0
            }
        }
        
        # Calculate conversion rates
        if not candidates_df.empty:
            total_applied = len(candidates_df)
            interviewed = len(candidates_df[candidates_df['status'].isin(['interviewed', 'approved', 'offer_sent', 'offer_accepted'])])
            offered = len(candidates_df[candidates_df['status'].isin(['offer_sent', 'offer_accepted'])])
            accepted = len(candidates_df[candidates_df['status'] == 'offer_accepted'])
            
            if total_applied > 0:
                analytics['conversion_rates']['application_to_interview'] = round((interviewed / total_applied) * 100, 2)
            if interviewed > 0:
                analytics['conversion_rates']['interview_to_offer'] = round((offered / interviewed) * 100, 2)
            if offered > 0:
                analytics['conversion_rates']['offer_to_acceptance'] = round((accepted / offered) * 100, 2)
        
        return jsonify({
            'success': True,
            'data': analytics
        })
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

# CV Upload and Parsing API
@app.route('/api/recruitment/candidates/upload-cv', methods=['POST'])
@token_required
@role_required(['hr', 'admin'])
def upload_candidate_cv(current_user):
    """Upload and parse candidate CV"""
    try:
        if 'cv_file' not in request.files:
            return jsonify({'success': False, 'error': 'No CV file provided'}), 400
        
        file = request.files['cv_file']
        if file.filename == '':
            return jsonify({'success': False, 'error': 'No file selected'}), 400
        
        if file and allowed_candidate_file(file.filename):
            filename = secure_filename(file.filename)
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"{timestamp}_{filename}"
            file_path = os.path.join(CANDIDATE_UPLOAD_FOLDER, filename)
            file.save(file_path)
            
            # Basic CV parsing (can be enhanced with AI/ML)
            parsed_data = {
                'file_name': filename,
                'file_path': file_path,
                'upload_date': datetime.now().isoformat(),
                'file_size': os.path.getsize(file_path),
                'parsed_skills': [],  # Can be enhanced with NLP
                'parsed_experience': 0,  # Can be enhanced with parsing
                'parsed_education': []  # Can be enhanced with parsing
            }
            
            return jsonify({
                'success': True,
                'message': 'CV uploaded successfully',
                'file_path': file_path,
                'parsed_data': parsed_data
            })
        else:
            return jsonify({'success': False, 'error': 'Invalid file type'}), 400
            
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

# --- Candidate to Employee Conversion & HRM APIs ---
@app.route('/api/recruitment/convert-to-employee', methods=['POST'])
@token_required
@role_required(['hr', 'admin'])
def convert_candidate_to_employee(current_user):
    """Convert a candidate into an employee, create salary and compliance records."""
    try:
        data = request.get_json()
        candidate_id = data.get('candidate_id')
        if not candidate_id:
            return jsonify({'success': False, 'error': 'candidate_id is required'}), 400

        employee_details = {
            'department': data.get('department', ''),
            'designation': data.get('designation', ''),
            'grade': data.get('grade', ''),
            'location': data.get('location', ''),
            'date_of_joining': data.get('date_of_joining', ''),
            'manager_id': data.get('manager_id', '')
        }

        salary_details = data.get('salary', {})
        compliance_options = data.get('compliance', {})

        result = recruitment_db.convert_candidate_to_employee(
            candidate_id=candidate_id,
            employee_details=employee_details,
            salary_details=salary_details,
            compliance_options=compliance_options
        )

        if result.get('success'):
            # Audit log
            log_audit('CREATE', 'employee', result['employee_id'], current_user, None, {
                'candidate_id': candidate_id,
                'employee_details': employee_details,
                'salary_details': salary_details,
                'compliance_options': compliance_options
            })
            return jsonify({
                'success': True,
                'message': 'Candidate converted to employee successfully',
                'employee_id': result['employee_id'],
                'salary_structure_id': result.get('salary_structure_id'),
                'payroll_compliance_id': result.get('payroll_compliance_id')
            })
        else:
            error_msg = result.get('error', 'Conversion failed')
            status_code = 404 if error_msg == 'Candidate not found' else 500
            return jsonify({'success': False, 'error': error_msg}), status_code
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/hr/employees', methods=['GET'])
@token_required
@role_required(['hr', 'admin'])
def list_employees(current_user):
    """List all employees."""
    try:
        df = recruitment_db.load_data('employees')
        if not df.empty:
            try:
                df = df.where(pd.notnull(df), None)
            except Exception:
                pass
            data = df.to_dict('records')
        else:
            data = []
        data = _replace_nan_with_none(data)
        return jsonify({'success': True, 'data': data, 'count': len(data)})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/hr/employees/<employee_id>/details', methods=['GET'])
@token_required
@role_required(['hr', 'admin'])
def employee_details(current_user, employee_id):
    """Get aggregated employee details including salary, compliance, onboarding, and workflow."""
    try:
        profile = recruitment_db.get_employee_full_profile(employee_id)
        if not profile:
            return jsonify({'success': False, 'error': 'Employee not found'}), 404
        safe_profile = _replace_nan_with_none(profile)
        return jsonify({'success': True, 'data': safe_profile})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/hr/employees', methods=['POST'])
@token_required
@role_required(['hr', 'admin'])
def create_employee(current_user):
    """Create a new employee record."""
    try:
        data = request.get_json() or {}
        employee_id = data.get('employee_id') or recruitment_db.generate_id('employees')
        record = {
            'employee_id': employee_id,
            'candidate_id': data.get('candidate_id', ''),
            'emp_code': data.get('emp_code', ''),
            'name': data.get('name', ''),
            'email': data.get('email', ''),
            'phone': data.get('phone', ''),
            'department': data.get('department', ''),
            'designation': data.get('designation', ''),
            'grade': data.get('grade', ''),
            'location': data.get('location', ''),
            'date_of_joining': data.get('date_of_joining', ''),
            'manager_id': data.get('manager_id', ''),
            'status': data.get('status', 'active'),
            'created_date': datetime.utcnow().strftime('%Y-%m-%d'),
            'updated_date': ''
        }
        ok = recruitment_db.add_record('employees', record)
        if not ok:
            return jsonify({'success': False, 'error': 'Failed to create employee'}), 500
        # Audit
        log_audit('CREATE', 'employee', employee_id, current_user, None, record)
        return jsonify({'success': True, 'data': record}), 201
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/hr/employees/<employee_id>', methods=['PUT'])
@token_required
@role_required(['hr', 'admin'])
def update_employee(current_user, employee_id):
    """Update an existing employee record."""
    try:
        updates = request.get_json() or {}
        updates['updated_date'] = datetime.utcnow().strftime('%Y-%m-%d')
        ok = recruitment_db.update_record('employees', employee_id, updates, id_column='employee_id')
        if not ok:
            return jsonify({'success': False, 'error': 'Failed to update employee'}), 400
        updated = recruitment_db.get_record('employees', employee_id, id_column='employee_id')
        # Audit
        log_audit('UPDATE', 'employee', employee_id, current_user, None, updates)
        return jsonify({'success': True, 'data': updated}), 200
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/hr/employees/<employee_id>', methods=['DELETE'])
@token_required
@role_required(['hr', 'admin'])
def delete_employee(current_user, employee_id):
    """Delete an employee record by ID."""
    try:
        ok = recruitment_db.delete_record('employees', employee_id, id_column='employee_id')
        if not ok:
            return jsonify({'success': False, 'error': 'Failed to delete employee'}), 400
        # Audit
        log_audit('DELETE', 'employee', employee_id, current_user, None, {})
        return jsonify({'success': True, 'message': 'deleted', 'employee_id': employee_id}), 200
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/hr/employees/import', methods=['POST'])
@token_required
@role_required(['hr', 'admin'])
def import_employees(current_user):
    """Import employee records from an uploaded Excel (.xlsx) file."""
    try:
        if 'file' not in request.files:
            return jsonify({'success': False, 'error': 'No file provided'}), 400
        file = request.files['file']
        filename = file.filename or ''
        if not filename.lower().endswith('.xlsx'):
            return jsonify({'success': False, 'error': 'Only .xlsx files are supported'}), 400

        incoming_df = pd.read_excel(file.stream)
        existing_df = recruitment_db.load_data('employees')

        # Normalize columns
        for col in existing_df.columns:
            if col not in incoming_df.columns:
                incoming_df[col] = None
        if 'employee_id' not in incoming_df.columns:
            incoming_df['employee_id'] = None
        incoming_df['employee_id'] = incoming_df['employee_id'].fillna('')
        incoming_df['employee_id'] = incoming_df['employee_id'].astype(str)

        def ensure_id(row):
            return row['employee_id'] or recruitment_db.generate_id('employees')
        incoming_df['employee_id'] = incoming_df.apply(ensure_id, axis=1)

        merged = pd.concat([existing_df, incoming_df[existing_df.columns]], ignore_index=True)
        ok = recruitment_db.save_data('employees', merged)
        if not ok:
            return jsonify({'success': False, 'error': 'Failed to save imported data'}), 500

        # Audit
        log_audit('IMPORT', 'employee', None, current_user, None, {'imported': len(incoming_df)})
        return jsonify({'success': True, 'imported': len(incoming_df), 'total': len(merged)})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/hr/employees/export', methods=['GET'])
@token_required
@role_required(['hr', 'admin'])
def export_employees(current_user):
    """Export employee records to an Excel file."""
    try:
        df = recruitment_db.load_data('employees')
        output = io.BytesIO()
        with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
            df.to_excel(writer, index=False, sheet_name='Employees')
        output.seek(0)
        # Audit
        log_audit('EXPORT', 'employee', None, current_user, None, {'count': len(df)})
        return send_file(
            output,
            as_attachment=True,
            download_name='employees_export.xlsx',
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/hr/salary-structures', methods=['GET'])
@token_required
@role_required(['hr', 'admin'])
def list_salary_structures(current_user):
    """List all employee salary structures."""
    try:
        df = recruitment_db.load_data('salary_structures')
        data = df.to_dict('records') if not df.empty else []
        return jsonify({'success': True, 'data': data, 'count': len(data)})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/hr/payroll-compliances', methods=['GET'])
@token_required
@role_required(['hr', 'admin'])
def list_payroll_compliances(current_user):
    """List all payroll compliance records."""
    try:
        df = recruitment_db.load_data('payroll_compliances')
        data = df.to_dict('records') if not df.empty else []
        return jsonify({'success': True, 'data': data, 'count': len(data)})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

# --- Performance Evaluation APIs ---

@app.route('/api/hr/performance', methods=['GET'])
@token_required
@role_required(['hr', 'admin'])
def list_performance(current_user):
    """List performance evaluations, optionally filtered by employee_id."""
    try:
        employee_id = request.args.get('employee_id')
        df = recruitment_db.load_data('performance')
        if employee_id:
            df = df[df['employee_id'] == employee_id]
        data = df.to_dict('records') if not df.empty else []
        return jsonify({'success': True, 'data': data, 'count': len(data)})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/hr/performance', methods=['POST'])
@token_required
@role_required(['hr', 'admin'])
def create_performance(current_user):
    """Create a new performance evaluation."""
    try:
        data = request.get_json() or {}
        # Use a prefix to ensure IDs are treated as strings consistently in Excel
        evaluation_id = data.get('evaluation_id') or recruitment_db.generate_id('performance', 'PEV')

        # Compute overall score if not provided
        def to_float(v):
            try:
                return float(v) if v is not None and v != '' else None
            except Exception:
                return None

        kpi = to_float(data.get('kpi_score'))
        goals = to_float(data.get('goals_achieved'))
        behavior = to_float(data.get('behavior_rating'))
        overall = data.get('overall_score')
        if overall is None:
            vals = [v for v in [kpi, goals, behavior] if v is not None]
            overall = round(sum(vals) / len(vals), 2) if vals else None

        record = {
            'evaluation_id': evaluation_id,
            'employee_id': data.get('employee_id', ''),
            'period': data.get('period', ''),
            'period_type': data.get('period_type', 'monthly'),
            'kpi_score': kpi,
            'goals_achieved': goals,
            'behavior_rating': behavior,
            'overall_score': overall,
            'manager_email': data.get('manager_email', ''),
            'comments': data.get('comments', ''),
            # Optional feedback/workflow fields (persist if provided)
            'manager_comments': data.get('manager_comments', ''),
            'hr_comments': data.get('hr_comments', ''),
            'final_approver_comments': data.get('final_approver_comments', ''),
            'key_points': data.get('key_points', ''),
            'created_date': datetime.utcnow().strftime('%Y-%m-%d'),
            'updated_date': ''
        }

        ok = recruitment_db.add_record('performance', record)
        if not ok:
            return jsonify({'success': False, 'error': 'Failed to create performance evaluation'}), 500
        # Audit
        log_audit('CREATE', 'performance', evaluation_id, current_user, None, record)
        return jsonify({'success': True, 'data': record}), 201
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/hr/performance/<evaluation_id>', methods=['PUT'])
@token_required
@role_required(['hr', 'admin'])
def update_performance(current_user, evaluation_id):
    """Update an existing performance evaluation."""
    try:
        updates = request.get_json() or {}
        updates['updated_date'] = datetime.utcnow().strftime('%Y-%m-%d')
        ok = recruitment_db.update_record('performance', evaluation_id, updates, id_column='evaluation_id')
        if not ok:
            return jsonify({'success': False, 'error': 'Failed to update performance evaluation'}), 400
        updated = recruitment_db.get_record('performance', evaluation_id, id_column='evaluation_id')
        # Audit
        log_audit('UPDATE', 'performance', evaluation_id, current_user, None, updates)
        return jsonify({'success': True, 'data': updated}), 200
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/hr/performance/<evaluation_id>', methods=['DELETE'])
@token_required
@role_required(['hr', 'admin'])
def delete_performance(current_user, evaluation_id):
    """Delete a performance evaluation by ID."""
    try:
        ok = recruitment_db.delete_record('performance', evaluation_id, id_column='evaluation_id')
        if not ok:
            return jsonify({'success': False, 'error': 'Failed to delete performance evaluation'}), 400
        # Audit
        log_audit('DELETE', 'performance', evaluation_id, current_user, None, {})
        return jsonify({'success': True, 'message': 'deleted', 'evaluation_id': evaluation_id}), 200
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/hr/performance/history/<employee_id>', methods=['GET'])
@token_required
@role_required(['hr', 'admin'])
def performance_history(current_user, employee_id):
    """Get performance history for a given employee."""
    try:
        df = recruitment_db.load_data('performance')
        df = df[df['employee_id'] == employee_id]
        data = df.to_dict('records') if not df.empty else []
        return jsonify({'success': True, 'data': data, 'count': len(data)})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/hr/performance/analytics', methods=['GET'])
@token_required
@role_required(['hr', 'admin'])
def performance_analytics(current_user):
    """Compute performance analytics: trends, top/low performers, summary stats."""
    try:
        perf_df = recruitment_db.load_data('performance')
        emp_df = recruitment_db.load_data('employees')

        analytics = {
            'trend_by_period': [],
            'average_scores_by_department': {},
            'top_performers_by_department': {},
            'low_performers_by_department': {},
            'summary': {
                'average_overall_score': 0,
                'evaluations_count': 0,
                'employees_evaluated': 0,
                'improvement_rate': 0
            }
        }

        if perf_df.empty:
            return jsonify({'success': True, 'data': analytics})

        # Trend by period
        try:
            trend = perf_df.groupby('period')['overall_score'].mean().reset_index()
            analytics['trend_by_period'] = trend.to_dict('records')
        except Exception:
            analytics['trend_by_period'] = []

        # Join with employees to get department
        try:
            joined = perf_df.merge(emp_df[['employee_id', 'department', 'name']], on='employee_id', how='left')
        except Exception:
            joined = perf_df.copy()
            joined['department'] = ''

        # Average by department
        try:
            dept_avg = joined.groupby('department')['overall_score'].mean().round(2).to_dict()
            analytics['average_scores_by_department'] = dept_avg
        except Exception:
            analytics['average_scores_by_department'] = {}

        # Top and low performers by department
        try:
            emp_avg = joined.groupby(['department', 'employee_id', 'name'])['overall_score'].mean().reset_index()
            for dept in emp_avg['department'].dropna().unique():
                subset = emp_avg[emp_avg['department'] == dept]
                top = subset.sort_values('overall_score', ascending=False).head(5)
                low = subset.sort_values('overall_score', ascending=True).head(5)
                analytics['top_performers_by_department'][dept] = top.to_dict('records')
                analytics['low_performers_by_department'][dept] = low.to_dict('records')
        except Exception:
            analytics['top_performers_by_department'] = {}
            analytics['low_performers_by_department'] = {}

        # Summary
        try:
            analytics['summary']['average_overall_score'] = round(perf_df['overall_score'].mean(), 2)
            analytics['summary']['evaluations_count'] = len(perf_df)
            analytics['summary']['employees_evaluated'] = int(perf_df['employee_id'].nunique())

            # Improvement rate: fraction of employees whose last score > previous
            def period_order(row):
                ptype = str(row.get('period_type', 'monthly'))
                period = str(row.get('period', ''))
                try:
                    if ptype == 'monthly' and len(period) == 7 and '-' in period:
                        y, m = period.split('-')
                        return int(y) * 12 + int(m)
                    if ptype == 'quarterly' and period.startswith('Q') and '-' in period:
                        q = int(period[1])
                        y = int(period.split('-')[1])
                        return y * 4 + q
                except Exception:
                    pass
                return 0

            perf_df['_order'] = perf_df.apply(period_order, axis=1)
            improved = 0
            considered = 0
            for emp_id, group in perf_df.groupby('employee_id'):
                group = group.sort_values('_order')
                if len(group) >= 2:
                    considered += 1
                    if group['overall_score'].iloc[-1] > group['overall_score'].iloc[-2]:
                        improved += 1
            analytics['summary']['improvement_rate'] = round((improved / considered) * 100, 2) if considered else 0
        except Exception:
            analytics['summary'] = analytics['summary']

        return jsonify({'success': True, 'data': analytics})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500