"""
Recruitment & HR APIs registration
This module provides a single function to register recruitment and HR routes
on a given Flask app instance, avoiding circular imports.
"""

from flask import request, jsonify, send_file
from datetime import datetime
import os
from werkzeug.utils import secure_filename
import io
import pandas as pd
import re
import json
import math

from auth import token_required, role_required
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


def register_recruitment_apis(app, allowed_candidate_file, log_audit, CANDIDATE_UPLOAD_FOLDER):
    """Attach recruitment and HR endpoints to the provided Flask app."""

    # ===== Recruitment Approvals =====
    @app.route('/api/recruitment/approvals', methods=['GET'])
    @token_required
    def get_approvals(current_user):
        try:
            df = recruitment_db.load_data('approvals')
            approvals = df.to_dict('records') if not df.empty else []
            # Filter by role if necessary (example behavior)
            role = current_user.get('role')
            if role and role not in ['admin', 'hr']:
                approvals = [a for a in approvals if a.get('approver_role') in [role, 'hr']]
            return jsonify({'success': True, 'data': approvals, 'count': len(approvals)})
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)}), 500

    @app.route('/api/recruitment/approvals', methods=['POST'])
    @token_required
    @role_required(['hr', 'manager', 'director', 'admin'])
    def create_approval(current_user):
        try:
            data = request.get_json() or {}
            record = {
                'approval_id': recruitment_db.generate_id('approvals'),
                'candidate_id': data.get('candidate_id', ''),
                'approver_role': data.get('approver_role', current_user.get('role')),
                'approver_name': current_user.get('name'),
                'approver_email': current_user.get('email'),
                'decision': data.get('decision', 'pending'),
                'comments': data.get('comments', ''),
                'approved_ctc': data.get('approved_ctc', ''),
                'approved_designation': data.get('approved_designation', ''),
                'approval_date': datetime.utcnow().strftime('%Y-%m-%d'),
                'created_date': datetime.utcnow().isoformat(),
                'hierarchy_level': data.get('hierarchy_level', ''),
                'next_approver': data.get('next_approver', '')
            }
            ok = recruitment_db.add_record('approvals', record)
            if not ok:
                return jsonify({'success': False, 'error': 'Failed to create approval'}), 500
            log_audit('CREATE', 'approval', record['approval_id'], current_user, None, record)
            return jsonify({'success': True, 'data': record}), 201
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)}), 500

    @app.route('/api/recruitment/approvals/<approval_id>', methods=['PUT'])
    @token_required
    def update_approval(current_user, approval_id):
        try:
            updates = request.get_json() or {}
            updates['updated_date'] = datetime.utcnow().strftime('%Y-%m-%d')
            ok = recruitment_db.update_record('approvals', approval_id, updates, id_column='approval_id')
            if not ok:
                return jsonify({'success': False, 'error': 'Failed to update approval'}), 400
            updated = recruitment_db.get_record('approvals', approval_id, id_column='approval_id')
            log_audit('UPDATE', 'approval', approval_id, current_user, None, updates)
            return jsonify({'success': True, 'data': updated})
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)}), 500

    # ===== Offers =====
    @app.route('/api/recruitment/offers', methods=['GET'])
    @token_required
    def get_offers(current_user):
        try:
            df = recruitment_db.load_data('offers')
            offers = df.to_dict('records') if not df.empty else []
            return jsonify({'success': True, 'data': offers, 'count': len(offers)})
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)}), 500

    @app.route('/api/recruitment/offers', methods=['POST'])
    @token_required
    @role_required(['hr', 'manager', 'admin'])
    def create_offer(current_user):
        try:
            data = request.get_json() or {}
            offer_id = recruitment_db.generate_id('offers')
            record = {
                'offer_id': offer_id,
                'candidate_id': data.get('candidate_id', ''),
                'offer_template': data.get('offer_template', ''),
                'designation': data.get('designation', ''),
                'department': data.get('department', ''),
                'offered_ctc': data.get('offered_ctc', ''),
                'joining_date': data.get('joining_date', ''),
                'offer_valid_until': data.get('offer_valid_until', ''),
                'status': data.get('status', 'draft'),
                'offer_letter_path': data.get('offer_letter_path', ''),
                'signed_copy_path': data.get('signed_copy_path', ''),
                'sent_date': '',
                'response_date': '',
                'created_date': datetime.utcnow().isoformat(),
                'updated_date': '',
                'terms_conditions': data.get('terms_conditions', '')
            }
            ok = recruitment_db.add_record('offers', record)
            if not ok:
                return jsonify({'success': False, 'error': 'Failed to create offer'}), 500
            log_audit('CREATE', 'offer', offer_id, current_user, None, record)
            return jsonify({'success': True, 'data': record}), 201
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)}), 500

    @app.route('/api/recruitment/offers/<offer_id>/send', methods=['POST'])
    @token_required
    @role_required(['hr', 'admin'])
    def send_offer(current_user, offer_id):
        try:
            updates = {
                'status': 'sent',
                'sent_date': datetime.utcnow().isoformat(),
                'updated_date': datetime.utcnow().isoformat()
            }
            ok = recruitment_db.update_record('offers', offer_id, updates, id_column='offer_id')
            if not ok:
                return jsonify({'success': False, 'error': 'Failed to send offer'}), 400
            updated = recruitment_db.get_record('offers', offer_id, id_column='offer_id')
            log_audit('UPDATE', 'offer', offer_id, current_user, None, updates)
            return jsonify({'success': True, 'data': updated})
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)}), 500

    # ===== Onboarding =====
    @app.route('/api/recruitment/onboarding', methods=['GET'])
    @token_required
    def get_onboarding(current_user):
        try:
            df = recruitment_db.load_data('onboarding')
            records = df.to_dict('records') if not df.empty else []
            return jsonify({'success': True, 'data': records, 'count': len(records)})
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)}), 500

    @app.route('/api/recruitment/onboarding', methods=['POST'])
    @token_required
    @role_required(['hr', 'admin'])
    def create_onboarding(current_user):
        try:
            data = request.get_json() or {}
            record = {
                'onboarding_id': recruitment_db.generate_id('onboarding'),
                'candidate_id': data.get('candidate_id', ''),
                'employee_id': data.get('employee_id', ''),
                'joining_date': data.get('joining_date', ''),
                'documents_submitted': data.get('documents_submitted', False),
                'background_verification': data.get('background_verification', False),
                'system_access_created': data.get('system_access_created', False),
                'training_scheduled': data.get('training_scheduled', False),
                'buddy_assigned': data.get('buddy_assigned', ''),
                'workspace_allocated': data.get('workspace_allocated', False),
                'equipment_issued': data.get('equipment_issued', False),
                'induction_completed': data.get('induction_completed', False),
                'probation_period': data.get('probation_period', ''),
                'status': data.get('status', 'pending'),
                'hr_contact': data.get('hr_contact', ''),
                'manager_contact': data.get('manager_contact', ''),
                'created_date': datetime.utcnow().isoformat(),
                'completion_date': '',
                'notes': data.get('notes', '')
            }
            ok = recruitment_db.add_record('onboarding', record)
            if not ok:
                return jsonify({'success': False, 'error': 'Failed to create onboarding record'}), 500
            recruitment_db.update_record('candidates', data.get('candidate_id'), {
                'status': CandidateStatus.ONBOARDING.value,
                'last_updated': datetime.utcnow().isoformat()
            })
            log_audit('CREATE', 'onboarding', record['onboarding_id'], current_user, None, record)
            return jsonify({'success': True, 'data': record}), 201
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)}), 500

    # ===== Analytics =====
    @app.route('/api/recruitment/analytics/dashboard', methods=['GET'])
    @token_required
    def get_recruitment_analytics(current_user):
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
            }
            return jsonify({'success': True, 'data': analytics})
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)}), 500

    # ===== CV Upload =====
    @app.route('/api/recruitment/candidates/upload-cv', methods=['POST'])
    @token_required
    @role_required(['hr', 'admin'])
    def upload_candidate_cv(current_user):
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

                parsed_data = {
                    'file_name': filename,
                    'file_path': file_path,
                    'upload_date': datetime.now().isoformat(),
                    'file_size': os.path.getsize(file_path),
                    'parsed_skills': [],
                    'parsed_experience': 0,
                    'parsed_education': []
                }
                return jsonify({'success': True, 'message': 'CV uploaded successfully', 'file_path': file_path, 'parsed_data': parsed_data})
            else:
                return jsonify({'success': False, 'error': 'Invalid file type'}), 400
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)}), 500

    # ===== Candidate to Employee Conversion =====
    @app.route('/api/recruitment/convert-to-employee', methods=['POST'])
    @token_required
    @role_required(['hr', 'admin'])
    def convert_candidate_to_employee(current_user):
        try:
            data = request.get_json() or {}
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

    # ===== HR: Employees =====
    @app.route('/api/hr/employees', methods=['GET'])
    @token_required
    @role_required(['hr', 'admin'])
    def list_employees(current_user):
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
            # Final safety pass to replace any lingering NaN tokens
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
            log_audit('CREATE', 'employee', employee_id, current_user, None, record)
            return jsonify({'success': True, 'data': record}), 201
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)}), 500

    @app.route('/api/hr/employees/<employee_id>', methods=['PUT'])
    @token_required
    @role_required(['hr', 'admin'])
    def update_employee(current_user, employee_id):
        try:
            updates = request.get_json() or {}
            updates['updated_date'] = datetime.utcnow().strftime('%Y-%m-%d')
            ok = recruitment_db.update_record('employees', employee_id, updates, id_column='employee_id')
            if not ok:
                return jsonify({'success': False, 'error': 'Failed to update employee'}), 400
            updated = recruitment_db.get_record('employees', employee_id, id_column='employee_id')
            log_audit('UPDATE', 'employee', employee_id, current_user, None, updates)
            return jsonify({'success': True, 'data': updated}), 200
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)}), 500

    @app.route('/api/hr/employees/<employee_id>', methods=['DELETE'])
    @token_required
    @role_required(['hr', 'admin'])
    def delete_employee(current_user, employee_id):
        try:
            ok = recruitment_db.delete_record('employees', employee_id, id_column='employee_id')
            if not ok:
                return jsonify({'success': False, 'error': 'Failed to delete employee'}), 400
            log_audit('DELETE', 'employee', employee_id, current_user, None, {})
            return jsonify({'success': True, 'message': 'deleted', 'employee_id': employee_id}), 200
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)}), 500

    @app.route('/api/hr/employees/import', methods=['POST'])
    @token_required
    @role_required(['hr', 'admin'])
    def import_employees(current_user):
        try:
            if 'file' not in request.files:
                return jsonify({'success': False, 'error': 'No file provided'}), 400
            file = request.files['file']
            filename = file.filename or ''
            if not filename.lower().endswith('.xlsx'):
                return jsonify({'success': False, 'error': 'Only .xlsx files are supported'}), 400

            incoming_df = pd.read_excel(file.stream)
            existing_df = recruitment_db.load_data('employees')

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

            log_audit('IMPORT', 'employee', None, current_user, None, {'imported': len(incoming_df)})
            return jsonify({'success': True, 'imported': len(incoming_df), 'total': len(merged)})
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)}), 500

    @app.route('/api/hr/employees/export', methods=['GET'])
    @token_required
    @role_required(['hr', 'admin'])
    def export_employees(current_user):
        try:
            df = recruitment_db.load_data('employees')
            output = io.BytesIO()
            with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
                df.to_excel(writer, index=False, sheet_name='Employees')
            output.seek(0)
            log_audit('EXPORT', 'employee', None, current_user, None, {'count': len(df)})
            return send_file(
                output,
                as_attachment=True,
                download_name='employees_export.xlsx',
                mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
            )
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)}), 500

    # ===== Salary & Compliance =====
    @app.route('/api/hr/salary-structures', methods=['GET'])
    @token_required
    @role_required(['hr', 'admin'])
    def list_salary_structures(current_user):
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
        try:
            df = recruitment_db.load_data('payroll_compliances')
            data = df.to_dict('records') if not df.empty else []
            return jsonify({'success': True, 'data': data, 'count': len(data)})
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)}), 500

    # ===== Performance =====
    @app.route('/api/hr/performance', methods=['GET'])
    @token_required
    @role_required(['hr', 'admin', 'manager', 'director', 'employee'])
    def list_performance(current_user):
        try:
            employee_id = request.args.get('employee_id')
            df = recruitment_db.load_data('performance')

            # If employee role, restrict to their own published evaluations only
            if current_user.get('role') == 'employee':
                # Find employee_id from employees table using email
                emp_df = recruitment_db.load_data('employees')
                emp_email = current_user.get('email')
                emp_id = None
                if not emp_df.empty:
                    try:
                        match = emp_df[emp_df['email'] == emp_email]
                        if not match.empty:
                            emp_id = str(match.iloc[0]['employee_id'])
                    except Exception:
                        emp_id = None
                # Require employee_id match and published evaluations
                if emp_id:
                    df = df[df['employee_id'] == emp_id]
                    if 'visible_to_employee' in df.columns:
                        df = df[df['visible_to_employee'] == True]
                else:
                    # No mapping found; return empty data for safety
                    return jsonify({'success': True, 'data': [], 'count': 0})
            else:
                # Non-employee roles may optionally filter by employee_id
                if employee_id:
                    df = df[df['employee_id'] == employee_id]

            # Replace NaN with None to ensure valid JSON
            if not df.empty:
                df = df.where(pd.notnull(df), None)
            data = df.to_dict('records') if not df.empty else []
            # Additional sanitization at dict level to catch dtype-induced NaN
            if isinstance(data, list) and data:
                for rec in data:
                    if isinstance(rec, dict):
                        for k, v in list(rec.items()):
                            try:
                                if pd.isna(v):
                                    rec[k] = None
                            except Exception:
                                # Fallback for float('nan') checks
                                try:
                                    if isinstance(v, float) and v != v:
                                        rec[k] = None
                                except Exception:
                                    pass
            return jsonify({'success': True, 'data': data, 'count': len(data)})
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)}), 500

    @app.route('/api/hr/performance', methods=['POST'])
    @token_required
    @role_required(['hr', 'admin'])
    def create_performance(current_user):
        try:
            data = request.get_json() or {}
            # Ensure IDs are consistently treated as strings in Excel by using a prefix
            evaluation_id = data.get('evaluation_id') or recruitment_db.generate_id('performance', 'PEV')

            def to_float(v):
                try:
                    if v is None:
                        return None
                    # Normalize common string sentinels to None
                    if isinstance(v, str):
                        s = v.strip().lower()
                        if s in ('', 'nan', 'null', 'none', 'n/a'):
                            return None
                    f = float(v)
                    # If float conversion results in NaN, normalize to None
                    try:
                        import numpy as np
                        if (f != f) or (hasattr(np, 'isnan') and np.isnan(f)):
                            return None
                    except Exception:
                        pass
                    return f
                except Exception:
                    return None

            kpi = to_float(data.get('kpi_score'))
            goals = to_float(data.get('goals_achieved'))
            behavior = to_float(data.get('behavior_rating'))
            overall = data.get('overall_score')
            # Normalize overall score input
            overall = to_float(overall)
            if overall is None:
                vals = [v for v in [kpi, goals, behavior] if v is not None]
                try:
                    overall = round(sum(vals) / len(vals), 2) if vals else None
                except Exception:
                    overall = None

            # Normalize key points: accept array or string, store as JSON string for consistency
            key_points_val = data.get('key_points')
            try:
                if isinstance(key_points_val, str):
                    # If looks like JSON list string, keep; else split by newlines/semicolons
                    kp = key_points_val.strip()
                    if kp.startswith('[') and kp.endswith(']'):
                        key_points_json = kp
                    else:
                        parts = [p.strip() for p in re.split(r'[\n;]', kp) if p and p.strip()]
                        key_points_json = json.dumps(parts)
                elif isinstance(key_points_val, (list, tuple)):
                    key_points_json = json.dumps(list(key_points_val))
                else:
                    key_points_json = json.dumps([])
            except Exception:
                key_points_json = "[]"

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
                # Enhanced feedback fields
                'manager_comments': data.get('manager_comments', ''),
                'hr_comments': data.get('hr_comments', ''),
                'final_approver_comments': data.get('final_approver_comments', ''),
                'key_points': key_points_json,
                # Workflow defaults
                'manager_reviewed': bool(data.get('manager_reviewed', False)),
                'manager_approved': bool(data.get('manager_approved', False)),
                'hr_reviewed': bool(data.get('hr_reviewed', False)),
                'hr_approved': bool(data.get('hr_approved', False)),
                'final_approver_reviewed': bool(data.get('final_approver_reviewed', False)),
                'final_approver_approved': bool(data.get('final_approver_approved', False)),
                'visible_to_employee': bool(data.get('visible_to_employee', False)),
                'created_date': datetime.utcnow().strftime('%Y-%m-%d'),
                'updated_date': ''
            }

            ok = recruitment_db.add_record('performance', record)
            if not ok:
                return jsonify({'success': False, 'error': 'Failed to create performance evaluation'}), 500
            log_audit('CREATE', 'performance', evaluation_id, current_user, None, record)
            # Sanitize any NaN values in the returned record (handle numpy/pandas NaN)
            if isinstance(record, dict):
                for k, v in list(record.items()):
                    try:
                        if pd.isna(v):
                            record[k] = None
                    except Exception:
                        # Fallback: treat float('nan') by equality check (nan != nan)
                        try:
                            if isinstance(v, float) and v != v:
                                record[k] = None
                        except Exception:
                            pass
            return jsonify({'success': True, 'data': record}), 201
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)}), 500

    @app.route('/api/hr/performance/<evaluation_id>', methods=['PUT'])
    @token_required
    @role_required(['hr', 'admin', 'manager', 'director'])
    def update_performance(current_user, evaluation_id):
        try:
            updates = request.get_json() or {}
            updates['updated_date'] = datetime.utcnow().strftime('%Y-%m-%d')
            ok = recruitment_db.update_record('performance', evaluation_id, updates, id_column='evaluation_id')
            if not ok:
                return jsonify({'success': False, 'error': 'Failed to update performance evaluation'}), 400
            updated = recruitment_db.get_record('performance', evaluation_id, id_column='evaluation_id')
            # Sanitize any NaN values in the returned record (handle numpy types too)
            if isinstance(updated, dict):
                for k, v in list(updated.items()):
                    try:
                        if pd.isna(v):
                            updated[k] = None
                    except Exception:
                        pass
            log_audit('UPDATE', 'performance', evaluation_id, current_user, None, updates)
            return jsonify({'success': True, 'data': updated}), 200
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)}), 500

    @app.route('/api/hr/performance/<evaluation_id>', methods=['DELETE'])
    @token_required
    @role_required(['hr', 'admin'])
    def delete_performance(current_user, evaluation_id):
        try:
            ok = recruitment_db.delete_record('performance', evaluation_id, id_column='evaluation_id')
            if not ok:
                return jsonify({'success': False, 'error': 'Failed to delete performance evaluation'}), 400
            log_audit('DELETE', 'performance', evaluation_id, current_user, None, {})
            return jsonify({'success': True, 'message': 'deleted', 'evaluation_id': evaluation_id}), 200
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)}), 500

    @app.route('/api/hr/performance/history/<employee_id>', methods=['GET'])
    @token_required
    @role_required(['hr', 'admin', 'manager', 'director'])
    def performance_history(current_user, employee_id):
        try:
            df = recruitment_db.load_data('performance')
            df = df[df['employee_id'] == employee_id]
            # Replace NaN with None to ensure valid JSON
            if not df.empty:
                df = df.where(pd.notnull(df), None)
            data = df.to_dict('records') if not df.empty else []
            # Additional sanitization at dict level to catch dtype-induced NaN
            if isinstance(data, list) and data:
                for rec in data:
                    if isinstance(rec, dict):
                        for k, v in list(rec.items()):
                            try:
                                if pd.isna(v):
                                    rec[k] = None
                            except Exception:
                                # Fallback for float('nan') checks
                                try:
                                    if isinstance(v, float) and v != v:
                                        rec[k] = None
                                except Exception:
                                    pass
            return jsonify({'success': True, 'data': data, 'count': len(data)})
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)}), 500

    @app.route('/api/hr/performance/analytics', methods=['GET'])
    @token_required
    @role_required(['hr', 'admin'])
    def performance_analytics(current_user):
        try:
            perf_df = recruitment_db.load_data('performance')
            avg = 0
            if not perf_df.empty and 'overall_score' in perf_df.columns:
                # Compute mean over non-null values; guard against NaN
                avg_val = perf_df['overall_score'].dropna().mean()
                if pd.notnull(avg_val):
                    try:
                        avg = round(float(avg_val), 2)
                    except Exception:
                        avg = 0
            summary = {
                'total_evaluations': len(perf_df),
                'avg_overall_score': avg,
            }
            return jsonify({'success': True, 'data': summary})
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)}), 500

    # Workflow actions: review, approve, send to employee
    @app.route('/api/hr/performance/<evaluation_id>/workflow', methods=['PATCH'])
    @token_required
    @role_required(['hr', 'admin', 'manager', 'director'])
    def update_performance_workflow(current_user, evaluation_id):
        try:
            data = request.get_json() or {}
            role = (data.get('role') or '').lower().strip()
            op = (data.get('op') or data.get('action') or '').lower().strip()

            # Allowed roles mapping
            if role not in ['manager', 'hr', 'final_approver', 'director']:
                return jsonify({'success': False, 'error': 'Invalid role'}), 400

            # Normalize final approver role name to director
            if role == 'final_approver':
                role = 'director'

            # Load current record
            rec = recruitment_db.get_record('performance', evaluation_id, id_column='evaluation_id')
            if not rec:
                return jsonify({'success': False, 'error': 'Evaluation not found'}), 404

            updates = {}
            if role == 'manager':
                if op == 'review':
                    updates['manager_reviewed'] = True
                elif op == 'approve':
                    # Implicitly set reviewed when approving
                    updates['manager_reviewed'] = True
                    updates['manager_approved'] = True
                else:
                    return jsonify({'success': False, 'error': 'Invalid operation for manager'}), 400
            elif role == 'hr':
                if op == 'review':
                    updates['hr_reviewed'] = True
                elif op == 'approve':
                    updates['hr_reviewed'] = True
                    updates['hr_approved'] = True
                else:
                    return jsonify({'success': False, 'error': 'Invalid operation for HR'}), 400
            elif role in ['director']:
                if op == 'review':
                    updates['final_approver_reviewed'] = True
                elif op == 'approve':
                    updates['final_approver_approved'] = True
                elif op in ['send', 'send_to_employee', 'publish']:
                    # Require prior approvals
                    if not rec.get('manager_approved') or not rec.get('hr_approved') or not rec.get('final_approver_approved'):
                        return jsonify({'success': False, 'error': 'All approvals required before sending to employee'}), 400
                    updates['visible_to_employee'] = True
                else:
                    return jsonify({'success': False, 'error': 'Invalid operation for Final Approver'}), 400

            # Always set updated date
            updates['updated_date'] = datetime.utcnow().strftime('%Y-%m-%d')

            ok = recruitment_db.update_record('performance', evaluation_id, updates, id_column='evaluation_id')
            if not ok:
                return jsonify({'success': False, 'error': 'Failed to update workflow status'}), 400
            updated = recruitment_db.get_record('performance', evaluation_id, id_column='evaluation_id')
            # Sanitize any NaN values in the returned record (handle numpy types too)
            if isinstance(updated, dict):
                for k, v in list(updated.items()):
                    try:
                        if pd.isna(v):
                            updated[k] = None
                    except Exception:
                        pass
            log_audit('UPDATE', 'performance_workflow', evaluation_id, current_user, rec, updates)
            return jsonify({'success': True, 'data': updated}), 200
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)}), 500