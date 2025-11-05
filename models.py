from datetime import datetime
import pandas as pd
import os
import re
from enum import Enum
from dotenv import load_dotenv

load_dotenv()

class CandidateStatus(Enum):
    APPLIED = "applied"
    SHORTLISTED = "shortlisted"
    INTERVIEW_SCHEDULED = "interview_scheduled"
    INTERVIEWED = "interviewed"
    APPROVED = "approved"
    REJECTED = "rejected"
    OFFER_SENT = "offer_sent"
    OFFER_ACCEPTED = "offer_accepted"
    OFFER_REJECTED = "offer_rejected"
    ONBOARDING = "onboarding"
    ONBOARDED = "onboarded"

class InterviewStage(Enum):
    HR_SCREENING = "hr_screening"
    TECHNICAL = "technical"
    MANAGERIAL = "managerial"
    FINAL = "final"

class ApprovalRole(Enum):
    HR = "hr"
    MANAGER = "manager"
    DIRECTOR = "director"

class OfferStatus(Enum):
    DRAFT = "draft"
    SENT = "sent"
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    EXPIRED = "expired"

class OnboardingStatus(Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"

class WorkflowStage(Enum):
    APPLICATION = "application"
    SCREENING = "screening"
    INTERVIEW_SCHEDULED = "interview_scheduled"
    INTERVIEW_COMPLETED = "interview_completed"
    APPROVAL_PENDING = "approval_pending"
    APPROVED = "approved"
    OFFER_PREPARATION = "offer_preparation"
    OFFER_SENT = "offer_sent"
    OFFER_ACCEPTED = "offer_accepted"
    ONBOARDING = "onboarding"
    COMPLETED = "completed"
    REJECTED = "rejected"

class LifecycleEvent(Enum):
    APPLICATION_RECEIVED = "application_received"
    SCREENING_STARTED = "screening_started"
    SCREENING_COMPLETED = "screening_completed"
    INTERVIEW_SCHEDULED = "interview_scheduled"
    INTERVIEW_COMPLETED = "interview_completed"
    APPROVAL_REQUESTED = "approval_requested"
    APPROVED = "approved"
    REJECTED = "rejected"
    OFFER_PREPARED = "offer_prepared"
    OFFER_SENT = "offer_sent"
    OFFER_ACCEPTED = "offer_accepted"
    OFFER_REJECTED = "offer_rejected"
    ONBOARDING_STARTED = "onboarding_started"
    ONBOARDING_COMPLETED = "onboarding_completed"

class RecruitmentDataManager:
    def __init__(self, base_path=None):
        # Use backend-relative assets directory by default for robustness
        if base_path is None:
            base_path = os.path.join(os.path.dirname(__file__), 'assets')
        self.base_path = base_path
        # Data backend mode
        self.use_db = os.getenv('DATA_BACKEND', '').lower() == 'mysql'
        self.engine = None
        if self.use_db:
            try:
                from db import get_engine
                self.engine = get_engine()
            except Exception as e:
                print(f"Warning: Failed to initialize DB engine, falling back to Excel. Error: {e}")
                self.use_db = False
        self.excel_files = {
            'candidates': os.path.join(base_path, 'recruitment_candidates.xlsx'),
            'interviews': os.path.join(base_path, 'recruitment_interviews.xlsx'),
            'approvals': os.path.join(base_path, 'recruitment_approvals.xlsx'),
            'offers': os.path.join(base_path, 'recruitment_offers.xlsx'),
            'onboarding': os.path.join(base_path, 'recruitment_onboarding.xlsx'),
            'audit_logs': os.path.join(base_path, 'recruitment_audit_logs.xlsx'),
            'lifecycle_events': os.path.join(base_path, 'recruitment_lifecycle_events.xlsx'),
            'workflow_metrics': os.path.join(base_path, 'recruitment_workflow_metrics.xlsx'),
            # Unified candidates dataset (read-only by default, used as a fallback)
            'unified_candidates': os.path.join(base_path, 'unified_candidates.xlsx'),
            # New HRM data stores
            'employees': os.path.join(base_path, 'employees.xlsx'),
            'salary_structures': os.path.join(base_path, 'employee_salary_structures.xlsx'),
            'payroll_compliances': os.path.join(base_path, 'employee_payroll_compliances.xlsx'),
            # Performance evaluations
            'performance': os.path.join(base_path, 'employee_performance.xlsx')
        }
        # Ensure assets directory exists to avoid save/load errors
        os.makedirs(self.base_path, exist_ok=True)
        # Keep Excel initialization for fallback even in DB mode
        self.initialize_excel_files()

    def initialize_excel_files(self):
        """Initialize Excel files with proper schemas if they don't exist"""
        
        # Candidates schema
        candidates_schema = {
            'candidate_id': [],
            'name': [],
            'email': [],
            'phone': [],
            'current_location': [],
            'preferred_location': [],
            'current_company': [],
            'current_designation': [],
            'total_experience': [],
            'relevant_experience': [],
            'current_ctc': [],
            'expected_ctc': [],
            'notice_period': [],
            'skills': [],
            'education': [],
            'certifications': [],
            'cv_file_path': [],
            'parsed_cv_data': [],
            'status': [],
            'workflow_stage': [],
            'stage_entered_date': [],
            'days_in_current_stage': [],
            'total_days_in_process': [],
            'rejection_reason': [],
            'rejection_stage': [],
            'source': [],
            'recruiter_id': [],
            'applied_date': [],
            'last_updated': [],
            'notes': []
        }
        
        # Interviews schema
        interviews_schema = {
            'interview_id': [],
            'candidate_id': [],
            'stage': [],
            'interviewer_name': [],
            'interviewer_email': [],
            'scheduled_date': [],
            'scheduled_time': [],
            'duration_minutes': [],
            'meeting_link': [],
            'location': [],
            'status': [],
            'feedback': [],
            'technical_score': [],
            'communication_score': [],
            'overall_score': [],
            'recommendation': [],
            'created_date': [],
            'updated_date': [],
            'notes': []
        }
        
        # Approvals schema
        approvals_schema = {
            'approval_id': [],
            'candidate_id': [],
            'approver_role': [],
            'approver_name': [],
            'approver_email': [],
            'decision': [],
            'comments': [],
            'approved_ctc': [],
            'approved_designation': [],
            'approval_date': [],
            'created_date': [],
            'hierarchy_level': [],
            'next_approver': []
        }
        
        # Offers schema
        offers_schema = {
            'offer_id': [],
            'candidate_id': [],
            'offer_template': [],
            'designation': [],
            'department': [],
            'offered_ctc': [],
            'joining_date': [],
            'offer_valid_until': [],
            'status': [],
            'offer_letter_path': [],
            'signed_copy_path': [],
            'sent_date': [],
            'response_date': [],
            'created_date': [],
            'updated_date': [],
            'terms_conditions': []
        }
        
        # Onboarding schema
        onboarding_schema = {
            'onboarding_id': [],
            'candidate_id': [],
            'employee_id': [],
            'joining_date': [],
            'documents_submitted': [],
            'background_verification': [],
            'system_access_created': [],
            'training_scheduled': [],
            'buddy_assigned': [],
            'workspace_allocated': [],
            'equipment_issued': [],
            'induction_completed': [],
            'probation_period': [],
            'status': [],
            'hr_contact': [],
            'manager_contact': [],
            'created_date': [],
            'completion_date': [],
            'notes': []
        }
        
        # Audit logs schema
        audit_logs_schema = {
            'log_id': [],
            'action': [],
            'entity_type': [],
            'entity_id': [],
            'user_id': [],
            'user_name': [],
            'user_role': [],
            'old_values': [],
            'new_values': [],
            'ip_address': [],
            'user_agent': [],
            'timestamp': [],
            'session_id': []
        }
        
        # Lifecycle events schema
        lifecycle_events_schema = {
            'event_id': [],
            'candidate_id': [],
            'event_type': [],
            'event_description': [],
            'from_stage': [],
            'to_stage': [],
            'event_date': [],
            'triggered_by': [],
            'metadata': [],
            'duration_in_previous_stage': [],
            'notes': []
        }
        
        # Workflow metrics schema
        workflow_metrics_schema = {
            'metric_id': [],
            'candidate_id': [],
            'stage': [],
            'stage_entry_date': [],
            'stage_exit_date': [],
            'days_in_stage': [],
            'stage_outcome': [],
            'bottleneck_indicator': [],
            'efficiency_score': [],
            'benchmark_comparison': [],
            'created_date': []
        }

        # Employees schema
        employees_schema = {
            'employee_id': [],
            'candidate_id': [],
            'emp_code': [],
            'name': [],
            'email': [],
            'phone': [],
            'department': [],
            'designation': [],
            'grade': [],
            'location': [],
            'date_of_joining': [],
            'manager_id': [],
            'status': [],
            'created_date': [],
            'updated_date': []
        }

        # Salary structures schema
        salary_structures_schema = {
            'salary_structure_id': [],
            'employee_id': [],
            'effective_date': [],
            'basic': [],
            'hra': [],
            'special_allowance': [],
            'other_allowances': [],
            'gross_salary': [],
            'deductions_other': [],
            'pf_applicable': [],
            'esic_applicable': [],
            'pt_state': [],
            'pf_employee': [],
            'pf_employer': [],
            'eps_employer': [],
            'epf_employer': [],
            'esic_employee': [],
            'esic_employer': [],
            'pt_amount': [],
            'net_salary': [],
            'created_date': []
        }

        # Payroll compliances schema (monthly)
        payroll_compliances_schema = {
            'payroll_compliance_id': [],
            'employee_id': [],
            'month': [],
            'year': [],
            'gross_wage': [],
            'pf_applicable': [],
            'pf_wage': [],
            'pf_employee': [],
            'pf_employer': [],
            'eps_employer': [],
            'epf_employer': [],
            'esic_applicable': [],
            'esic_employee': [],
            'esic_employer': [],
            'pt_state': [],
            'pt_amount': [],
            'net_pay': [],
            'created_date': []
        }

        # Employee performance evaluations schema
        performance_schema = {
            'evaluation_id': [],
            'employee_id': [],
            'period': [],  # e.g., 2025-10 or Q3-2025
            'period_type': [],  # monthly, quarterly, half_yearly, yearly
            'kpi_score': [],
            'goals_achieved': [],
            'behavior_rating': [],
            'overall_score': [],
            'manager_email': [],
            'comments': [],
            # Enhanced feedback fields
            'manager_comments': [],
            'hr_comments': [],
            'final_approver_comments': [],
            # Key points captured as a JSON string (list of bullet points)
            'key_points': [],
            # Approval workflow status flags
            'manager_reviewed': [],
            'manager_approved': [],
            'hr_reviewed': [],
            'hr_approved': [],
            'final_approver_approved': [],
            'visible_to_employee': [],
            'created_date': [],
            'updated_date': []
        }
        
        schemas = {
            'candidates': candidates_schema,
            'interviews': interviews_schema,
            'approvals': approvals_schema,
            'offers': offers_schema,
            'onboarding': onboarding_schema,
            'audit_logs': audit_logs_schema,
            'lifecycle_events': lifecycle_events_schema,
            'workflow_metrics': workflow_metrics_schema,
            'employees': employees_schema,
            'salary_structures': salary_structures_schema,
            'payroll_compliances': payroll_compliances_schema,
            'performance': performance_schema
        }
        
        # Create Excel files if they don't exist
        for file_type, schema in schemas.items():
            file_path = self.excel_files[file_type]
            if not os.path.exists(file_path):
                df = pd.DataFrame(schema)
                df.to_excel(file_path, index=False)
                print(f"Created {file_type} Excel file: {file_path}")

    def load_data(self, table_name):
        """Load data from DB if configured, otherwise Excel"""
        try:
            if self.use_db and self.engine is not None:
                try:
                    return pd.read_sql_table(table_name, self.engine)
                except Exception as db_err:
                    print(f"Warning: DB read failed for '{table_name}', falling back to Excel. Error: {db_err}")
            file_path = self.excel_files.get(table_name)
            if file_path and os.path.exists(file_path):
                return pd.read_excel(file_path)
            return pd.DataFrame()
        except Exception as e:
            print(f"Error loading {table_name}: {e}")
            return pd.DataFrame()

    def save_data(self, table_name, data):
        """Save data to DB if configured, otherwise Excel"""
        try:
            if not isinstance(data, pd.DataFrame):
                df = pd.DataFrame(data)
            else:
                df = data

            if self.use_db and self.engine is not None:
                try:
                    # Replace entire table to keep behavior consistent with Excel writes
                    df.to_sql(table_name, self.engine, if_exists='replace', index=False)
                    return True
                except Exception as db_err:
                    print(f"Warning: DB write failed for '{table_name}', falling back to Excel. Error: {db_err}")

            file_path = self.excel_files.get(table_name)
            if file_path:
                df.to_excel(file_path, index=False)
                return True
            return False
        except Exception as e:
            print(f"Error saving {table_name}: {e}")
            return False

    def add_record(self, table_name, record):
        """Add a new record to the specified table"""
        try:
            df = self.load_data(table_name)
            new_df = pd.DataFrame([record])
            df = pd.concat([df, new_df], ignore_index=True)
            return self.save_data(table_name, df)
        except Exception as e:
            print(f"Error adding record to {table_name}: {e}")
            return False

    def update_record(self, table_name, record_id, updates, id_column=None):
        """Update a record in the specified table"""
        try:
            print(f"DEBUG: update_record called with table_name={table_name}, record_id={record_id} (type: {type(record_id)}), updates={updates}")
            df = self.load_data(table_name)
            print(f"DEBUG: Loaded dataframe shape: {df.shape}")
            if df.empty:
                print("DEBUG: Dataframe is empty")
                return False
            
            if id_column is None:
                id_column = f"{table_name[:-1]}_id"  # Remove 's' and add '_id'
            
            print(f"DEBUG: Using id_column: {id_column}")
            print(f"DEBUG: Available columns: {df.columns.tolist()}")
            print(f"DEBUG: Sample of id column values: {df[id_column].head().tolist() if id_column in df.columns else 'Column not found'}")
            print(f"DEBUG: Types in id column: {df[id_column].dtype if id_column in df.columns else 'Column not found'}")
            
            mask = df[id_column] == record_id
            print(f"DEBUG: Mask matches: {mask.sum()} records")
            
            if mask.sum() == 0:
                print(f"DEBUG: No records found with {id_column} = {record_id}")
                # Fallback numeric comparison to handle Excel casting (e.g., '001' -> 1)
                def _numeric_part(val):
                    try:
                        s = str(val)
                        digits = re.findall(r"\d+", s)
                        return int("".join(digits)) if digits else None
                    except Exception:
                        return None
                rec_num = _numeric_part(record_id)
                if rec_num is not None and id_column in df.columns:
                    df_nums = df[id_column].apply(_numeric_part)
                    mask = df_nums == rec_num
                    print(f"DEBUG: Fallback numeric mask matches: {mask.sum()} records")
                
                if mask.sum() == 0:
                    print(f"DEBUG: No records found with {id_column} = {record_id} after fallback")
                    return False
            
            for column, value in updates.items():
                # Handle the case where value is an iterable but we need to assign it to multiple rows
                if isinstance(value, (list, tuple)) and not isinstance(value, str):
                    # If it's a list/tuple, convert to string or handle appropriately
                    if len(value) == 1:
                        # Single item list, extract the value
                        value = value[0]
                    else:
                        # Multiple items, convert to string representation
                        value = str(value)
                
                # Ensure we're assigning a scalar value to avoid the pandas error
                try:
                    df.loc[mask, column] = value
                except ValueError as ve:
                    print(f"Warning: Error updating column '{column}': {ve}")
                    # Try converting to string as fallback
                    df.loc[mask, column] = str(value)
            
            result = self.save_data(table_name, df)
            print(f"DEBUG: Save result: {result}")
            return result
        except Exception as e:
            print(f"Error updating record in {table_name}: {e}")
            import traceback
            traceback.print_exc()
            return False

    def delete_record(self, table_name, record_id, id_column=None):
        """Delete a record from the specified table by ID"""
        try:
            df = self.load_data(table_name)
            if df.empty:
                return False

            if id_column is None:
                id_column = f"{table_name[:-1]}_id"

            if id_column not in df.columns:
                return False

            mask = df[id_column] != record_id
            if (~mask).sum() == 0:
                # Fallback numeric comparison when exact match fails
                def _numeric_part(val):
                    try:
                        s = str(val)
                        digits = re.findall(r"\d+", s)
                        return int("".join(digits)) if digits else None
                    except Exception:
                        return None
                rec_num = _numeric_part(record_id)
                if rec_num is not None:
                    df_nums = df[id_column].apply(_numeric_part)
                    mask = df_nums != rec_num
            df = df[mask]
            return self.save_data(table_name, df)
        except Exception as e:
            print(f"Error deleting record from {table_name}: {e}")
            return False

    def get_record(self, table_name, record_id, id_column=None):
        """Get a specific record from the table"""
        try:
            df = self.load_data(table_name)
            if df.empty:
                return None
            
            if id_column is None:
                id_column = f"{table_name[:-1]}_id"
            
            record = df[df[id_column] == record_id]
            if record.empty and id_column in df.columns:
                # Fallback numeric comparison when exact match fails
                def _numeric_part(val):
                    try:
                        s = str(val)
                        digits = re.findall(r"\d+", s)
                        return int("".join(digits)) if digits else None
                    except Exception:
                        return None
                rec_num = _numeric_part(record_id)
                if rec_num is not None:
                    df_nums = df[id_column].apply(_numeric_part)
                    record = df[df_nums == rec_num]
            return record.to_dict('records')[0] if not record.empty else None
        except Exception as e:
            print(f"Error getting record from {table_name}: {e}")
            return None

    def generate_id(self, table_name, prefix=""):
        """Generate a unique ID for a new record"""
        try:
            df = self.load_data(table_name)
            if df.empty:
                return f"{prefix}001"
            
            id_column = f"{table_name[:-1]}_id"
            if id_column in df.columns:
                existing_ids = df[id_column].dropna()
                if existing_ids.empty:
                    return f"{prefix}001"
                
                # Extract numeric part and find max
                numeric_ids = []
                for id_val in existing_ids:
                    try:
                        numeric_part = int(str(id_val).replace(prefix, ''))
                        numeric_ids.append(numeric_part)
                    except:
                        continue
                
                if numeric_ids:
                    next_id = max(numeric_ids) + 1
                    return f"{prefix}{next_id:03d}"
            
            return f"{prefix}001"
        except Exception as e:
            print(f"Error generating ID for {table_name}: {e}")
            return f"{prefix}001"

    def log_lifecycle_event(self, candidate_id, event_type, from_stage=None, to_stage=None, triggered_by="system", notes=""):
        """Log a lifecycle event for a candidate"""
        try:
            event_record = {
                'event_id': self.generate_id('lifecycle_events', 'EVT'),
                'candidate_id': candidate_id,
                'event_type': event_type.value if hasattr(event_type, 'value') else event_type,
                'event_description': f"Candidate moved from {from_stage} to {to_stage}" if from_stage and to_stage else f"Event: {event_type}",
                'from_stage': from_stage,
                'to_stage': to_stage,
                'event_date': datetime.now().isoformat(),
                'triggered_by': triggered_by,
                'metadata': {},
                'duration_in_previous_stage': self._calculate_stage_duration(candidate_id, from_stage) if from_stage else 0,
                'notes': notes
            }
            
            self.add_record('lifecycle_events', event_record)
            return event_record
        except Exception as e:
            print(f"Error logging lifecycle event: {e}")
            return None

    def update_candidate_workflow_stage(self, candidate_id, new_stage, triggered_by="system", notes=""):
        """Update candidate's workflow stage and log the transition"""
        try:
            # Get current candidate data
            candidate = self.get_record('candidates', candidate_id, 'candidate_id')
            if not candidate:
                return False
            
            current_stage = candidate.get('workflow_stage')
            current_time = datetime.now()
            
            # Calculate days in current stage
            stage_entered_date = candidate.get('stage_entered_date')
            days_in_current_stage = 0
            if stage_entered_date:
                try:
                    entered_date = datetime.fromisoformat(stage_entered_date)
                    days_in_current_stage = (current_time - entered_date).days
                except:
                    pass
            
            # Calculate total days in process
            applied_date = candidate.get('applied_date')
            total_days_in_process = 0
            if applied_date:
                try:
                    applied_datetime = datetime.fromisoformat(applied_date)
                    total_days_in_process = (current_time - applied_datetime).days
                except:
                    pass
            
            # Update candidate record
            updates = {
                'workflow_stage': new_stage.value if hasattr(new_stage, 'value') else new_stage,
                'stage_entered_date': current_time.isoformat(),
                'days_in_current_stage': 0,  # Reset for new stage
                'total_days_in_process': total_days_in_process,
                'last_updated': current_time.isoformat()
            }
            
            # Log the lifecycle event
            self.log_lifecycle_event(
                candidate_id=candidate_id,
                event_type=f"STAGE_TRANSITION_{new_stage}".upper(),
                from_stage=current_stage,
                to_stage=new_stage.value if hasattr(new_stage, 'value') else new_stage,
                triggered_by=triggered_by,
                notes=notes
            )
            
            # Record workflow metrics
            self._record_workflow_metrics(candidate_id, current_stage, days_in_current_stage)
            
            return self.update_record('candidates', candidate_id, updates, 'candidate_id')
            
        except Exception as e:
            print(f"Error updating candidate workflow stage: {e}")
            return False

    def _calculate_stage_duration(self, candidate_id, stage):
        """Calculate how long a candidate spent in a specific stage"""
        try:
            # Get lifecycle events for this candidate
            events_df = self.load_data('lifecycle_events')
            if events_df.empty:
                return 0
            
            candidate_events = events_df[events_df['candidate_id'] == candidate_id].sort_values('event_date')
            
            # Find stage entry and exit events
            stage_entry = None
            stage_exit = None
            
            for _, event in candidate_events.iterrows():
                if event['to_stage'] == stage:
                    stage_entry = datetime.fromisoformat(event['event_date'])
                elif event['from_stage'] == stage:
                    stage_exit = datetime.fromisoformat(event['event_date'])
                    break
            
            if stage_entry and stage_exit:
                return (stage_exit - stage_entry).days
            elif stage_entry:
                return (datetime.now() - stage_entry).days
            
            return 0
        except Exception as e:
            print(f"Error calculating stage duration: {e}")
            return 0

    def _record_workflow_metrics(self, candidate_id, stage, days_in_stage):
        """Record workflow metrics for analysis"""
        try:
            if not stage or days_in_stage is None:
                return
            
            metric_record = {
                'metric_id': self.generate_id('workflow_metrics', 'MET'),
                'candidate_id': candidate_id,
                'stage': stage,
                'stage_entry_date': (datetime.now() - pd.Timedelta(days=days_in_stage)).isoformat(),
                'stage_exit_date': datetime.now().isoformat(),
                'days_in_stage': days_in_stage,
                'stage_outcome': 'completed',
                'bottleneck_indicator': days_in_stage > 7,  # Flag if stage took more than a week
                'efficiency_score': max(0, 100 - (days_in_stage * 5)),  # Simple efficiency scoring
                'benchmark_comparison': 'average' if days_in_stage <= 5 else 'slow',
                'created_date': datetime.now().isoformat()
            }
            
            self.add_record('workflow_metrics', metric_record)
        except Exception as e:
            print(f"Error recording workflow metrics: {e}")

    # --- HRM: Conversion and Compliance Utilities ---
    def convert_candidate_to_employee(self, candidate_id, employee_details, salary_details, compliance_options=None):
        """Convert a candidate into an employee and create salary/compliance records.

        Parameters:
        - candidate_id: str
        - employee_details: dict (department, designation, grade, location, date_of_joining, manager_id)
        - salary_details: dict (basic, hra, special_allowance, other_allowances, deductions_other, effective_date)
        - compliance_options: dict (pf_applicable, esic_applicable, pt_state, pt_month)

        Returns: dict with created employee_id, salary_structure_id, payroll_compliance_id
        """
        try:
            # Try recruitment candidates store first
            candidate = self.get_record('candidates', candidate_id, 'candidate_id')
            # If not found, try unified candidates as a fallback
            if not candidate:
                unified_candidate = self._find_unified_candidate(candidate_id)
                if not unified_candidate:
                    return {'success': False, 'error': 'Candidate not found'}
                candidate = unified_candidate

            # Generate employee ID
            employee_id = self.generate_id('employees', 'EMP')
            now_iso = datetime.now().isoformat()

            # Create employee record
            employee_record = {
                'employee_id': employee_id,
                'candidate_id': candidate_id,
                'emp_code': employee_id,
                'name': candidate.get('name', ''),
                'email': candidate.get('email', ''),
                'phone': candidate.get('phone', ''),
                'department': employee_details.get('department', ''),
                'designation': employee_details.get('designation', candidate.get('current_designation', '')),
                'grade': employee_details.get('grade', ''),
                'location': employee_details.get('location', candidate.get('current_location', '')),
                'date_of_joining': employee_details.get('date_of_joining', ''),
                'manager_id': employee_details.get('manager_id', ''),
                'status': 'active',
                'created_date': now_iso,
                'updated_date': now_iso
            }
            self.add_record('employees', employee_record)

            # Create salary structure and payroll compliance
            salary_result = self._create_salary_and_compliance(employee_id, salary_details, compliance_options or {})

            # Update candidate status and workflow in recruitment store if present
            updated_in_recruitment = self.update_record('candidates', candidate_id, {
                'status': CandidateStatus.ONBOARDED.value,
                'last_updated': now_iso
            }, 'candidate_id')
            if updated_in_recruitment:
                # Only attempt workflow stage update if candidate exists in recruitment store
                self.update_candidate_workflow_stage(
                    candidate_id,
                    WorkflowStage.COMPLETED,
                    triggered_by='system',
                    notes='Converted to employee'
                )
            else:
                # If recruitment store didn't have the candidate, update unified dataset status
                self._update_unified_candidate(candidate_id, {
                    'status': CandidateStatus.ONBOARDED.value,
                    'last_updated': now_iso
                })

            # Log lifecycle event
            self.log_lifecycle_event(
                candidate_id=candidate_id,
                event_type=LifecycleEvent.ONBOARDING_COMPLETED.value,
                from_stage=candidate.get('workflow_stage'),
                to_stage=WorkflowStage.COMPLETED.value,
                triggered_by='system',
                notes=f"Converted to employee {employee_id}"
            )

            return {
                'success': True,
                'employee_id': employee_id,
                'salary_structure_id': salary_result.get('salary_structure_id'),
                'payroll_compliance_id': salary_result.get('payroll_compliance_id')
            }
        except Exception as e:
            print(f"Error converting candidate to employee: {e}")
            return {'success': False, 'error': str(e)}

    def _find_unified_candidate(self, candidate_id):
        """Find a candidate in unified_candidates by candidate_id (or close equivalents)."""
        try:
            df = self._load_unified_candidates_df()
            if df.empty:
                return None
            cid = str(candidate_id)
            for key in ['candidate_id', 'id', 'Resume ID']:
                if key in df.columns:
                    try:
                        mask = df[key].astype(str) == cid
                    except Exception:
                        mask = df[key] == cid
                    if mask.any():
                        return df.loc[mask].iloc[0].to_dict()
            return None
        except Exception:
            return None

    def _update_unified_candidate(self, candidate_id, updates):
        """Update fields in unified_candidates for a given candidate_id and persist back.

        This mirrors the app-level unified update logic but keeps models resilient when
        recruitment_candidates.xlsx doesn't have the record.
        """
        try:
            df = self._load_unified_candidates_df()
            if df.empty:
                return False
            cid = str(candidate_id)
            key = None
            for k in ['candidate_id', 'id', 'Resume ID']:
                if k in df.columns:
                    key = k
                    break
            if not key:
                return False
            try:
                mask = df[key].astype(str) == cid
            except Exception:
                mask = df[key] == cid
            if not mask.any():
                return False
            for field, value in updates.items():
                if field in df.columns:
                    df.loc[mask, field] = value
            # Save back to DB (if configured) or Excel
            if self.use_db and self.engine is not None:
                try:
                    df.to_sql('unified_candidates', self.engine, if_exists='replace', index=False)
                    return True
                except Exception:
                    pass
            path = self.excel_files.get('unified_candidates', os.path.join(self.base_path, 'unified_candidates.xlsx'))
            try:
                df.to_excel(path, index=False)
                return True
            except Exception:
                return False
        except Exception:
            return False

    def _load_unified_candidates_df(self):
        """Load unified_candidates from DB if available, otherwise Excel."""
        try:
            if self.use_db and self.engine is not None:
                try:
                    return pd.read_sql_table('unified_candidates', self.engine)
                except Exception:
                    pass
            path = self.excel_files.get('unified_candidates', os.path.join(self.base_path, 'unified_candidates.xlsx'))
            if os.path.exists(path):
                try:
                    return pd.read_excel(path)
                except Exception:
                    return pd.DataFrame()
            return pd.DataFrame()
        except Exception:
            return pd.DataFrame()

    def _create_salary_and_compliance(self, employee_id, salary_details, compliance_options):
        """Compute salary components and compliance amounts, persist records."""
        try:
            basic = float(salary_details.get('basic', 0) or 0)
            hra = float(salary_details.get('hra', 0) or 0)
            special_allowance = float(salary_details.get('special_allowance', 0) or 0)
            other_allowances = float(salary_details.get('other_allowances', 0) or 0)
            deductions_other = float(salary_details.get('deductions_other', 0) or 0)
            effective_date = salary_details.get('effective_date', datetime.now().date().isoformat())

            gross = basic + hra + special_allowance + other_allowances

            pf_applicable = bool(compliance_options.get('pf_applicable', True))
            esic_applicable = bool(compliance_options.get('esic_applicable', True))
            pt_state = (compliance_options.get('pt_state') or 'MH').upper()
            pt_month = int(compliance_options.get('pt_month') or datetime.now().month)

            # PF calculations (based on basic)
            pf_employee = 0.0
            pf_employer = 0.0
            eps_employer = 0.0
            epf_employer = 0.0
            if pf_applicable and basic > 0:
                pf_employee = round(basic * 0.12, 2)
                pf_employer = round(basic * 0.12, 2)
                eps_employer = round(min(basic * 0.0833, 1250.0), 2)
                epf_employer = round(pf_employer - eps_employer, 2)

            # ESIC calculations (threshold 21000)
            esic_employee = 0.0
            esic_employer = 0.0
            if esic_applicable and gross <= 21000:
                esic_employee = round(gross * 0.0075, 2)
                esic_employer = round(gross * 0.0325, 2)

            # PT calculation (simple Maharashtra slab; otherwise use provided pt_amount)
            pt_amount = self._calculate_pt(gross, pt_state, pt_month, compliance_options)

            net_salary = round(gross - (pf_employee + esic_employee + pt_amount + deductions_other), 2)

            now_iso = datetime.now().isoformat()
            salary_structure_id = self.generate_id('salary_structures', 'SAL')
            salary_record = {
                'salary_structure_id': salary_structure_id,
                'employee_id': employee_id,
                'effective_date': effective_date,
                'basic': basic,
                'hra': hra,
                'special_allowance': special_allowance,
                'other_allowances': other_allowances,
                'gross_salary': gross,
                'deductions_other': deductions_other,
                'pf_applicable': pf_applicable,
                'esic_applicable': esic_applicable,
                'pt_state': pt_state,
                'pf_employee': pf_employee,
                'pf_employer': pf_employer,
                'eps_employer': eps_employer,
                'epf_employer': epf_employer,
                'esic_employee': esic_employee,
                'esic_employer': esic_employer,
                'pt_amount': pt_amount,
                'net_salary': net_salary,
                'created_date': now_iso
            }

            self.add_record('salary_structures', salary_record)

            payroll_compliance_id = self.generate_id('payroll_compliances', 'PAY')
            compliance_record = {
                'payroll_compliance_id': payroll_compliance_id,
                'employee_id': employee_id,
                'month': pt_month,
                'year': int(datetime.now().year),
                'gross_wage': gross,
                'pf_applicable': pf_applicable,
                'pf_wage': basic,
                'pf_employee': pf_employee,
                'pf_employer': pf_employer,
                'eps_employer': eps_employer,
                'epf_employer': epf_employer,
                'esic_applicable': esic_applicable,
                'esic_employee': esic_employee,
                'esic_employer': esic_employer,
                'pt_state': pt_state,
                'pt_amount': pt_amount,
                'net_pay': net_salary,
                'created_date': now_iso
            }

            self.add_record('payroll_compliances', compliance_record)

            return {
                'salary_structure_id': salary_structure_id,
                'payroll_compliance_id': payroll_compliance_id
            }
        except Exception as e:
            print(f"Error creating salary/compliance: {e}")
            return {}

    def _calculate_pt(self, gross, state, month, options):
        """Calculate Professional Tax. Simple slab for Maharashtra; fallback to provided amount."""
        try:
            # Fallback explicit amount
            if 'pt_amount' in options and options['pt_amount'] is not None:
                return float(options['pt_amount'])

            amt = 0.0
            if state == 'MH':
                # Simplified: 0 up to 10000; 200 above; Feb 300
                if gross > 10000:
                    amt = 300.0 if int(month) == 2 else 200.0
                else:
                    amt = 0.0
            else:
                # Default minimal PT if unknown state
                amt = 0.0
            return float(amt)
        except Exception:
            return 0.0

    def get_candidate_lifecycle_data(self, candidate_id):
        """Get comprehensive lifecycle data for a candidate"""
        try:
            # Get candidate basic info
            candidate = self.get_record('candidates', candidate_id, 'candidate_id')
            if not candidate:
                return None
            
            # Get lifecycle events
            events_df = self.load_data('lifecycle_events')
            candidate_events = events_df[events_df['candidate_id'] == candidate_id].sort_values('event_date') if not events_df.empty else pd.DataFrame()
            
            # Get workflow metrics
            metrics_df = self.load_data('workflow_metrics')
            candidate_metrics = metrics_df[metrics_df['candidate_id'] == candidate_id] if not metrics_df.empty else pd.DataFrame()
            
            # Get interviews
            interviews_df = self.load_data('interviews')
            candidate_interviews = interviews_df[interviews_df['candidate_id'] == candidate_id] if not interviews_df.empty else pd.DataFrame()
            
            return {
                'candidate': candidate,
                'events': candidate_events.to_dict('records') if not candidate_events.empty else [],
                'metrics': candidate_metrics.to_dict('records') if not candidate_metrics.empty else [],
                'interviews': candidate_interviews.to_dict('records') if not candidate_interviews.empty else []
            }
        except Exception as e:
            print(f"Error getting candidate lifecycle data: {e}")
            return None

    def get_employee_full_profile(self, employee_id):
        """Aggregate full employee profile including salary, compliance, onboarding, and workflow/lifecycle."""
        try:
            # Employee core record
            employee = self.get_record('employees', employee_id, 'employee_id')
            if not employee:
                return None

            # Derived identifiers
            candidate_id = (employee.get('candidate_id') or '').strip()

            # Salary structures (most recent first if effective_date available)
            salary_df = self.load_data('salary_structures')
            salary_records = []
            if not salary_df.empty:
                emp_salary_df = salary_df[salary_df['employee_id'] == employee_id]
                if 'effective_date' in emp_salary_df.columns:
                    emp_salary_df = emp_salary_df.sort_values('effective_date', ascending=False)
                salary_records = emp_salary_df.to_dict('records')

            # Payroll compliance (order by year/month desc when available)
            compliance_df = self.load_data('payroll_compliances')
            compliance_records = []
            if not compliance_df.empty:
                emp_comp_df = compliance_df[compliance_df['employee_id'] == employee_id]
                sort_cols = [c for c in ['year', 'month'] if c in emp_comp_df.columns]
                if sort_cols:
                    emp_comp_df = emp_comp_df.sort_values(sort_cols, ascending=False)
                compliance_records = emp_comp_df.to_dict('records')

            # Onboarding records linked to employee
            onboarding_df = self.load_data('onboarding')
            onboarding_records = []
            if not onboarding_df.empty:
                emp_onb_df = onboarding_df[onboarding_df['employee_id'] == employee_id]
                if 'created_date' in emp_onb_df.columns:
                    emp_onb_df = emp_onb_df.sort_values('created_date', ascending=True)
                onboarding_records = emp_onb_df.to_dict('records')

            # Workflow & lifecycle based on candidate_id (if available)
            workflow_data = None
            if candidate_id:
                lifecycle = self.get_candidate_lifecycle_data(candidate_id)
                if lifecycle:
                    workflow_data = lifecycle
                else:
                    # Fallback: attempt minimal assembly even if lifecycle helper returns None
                    events_df = self.load_data('lifecycle_events')
                    metrics_df = self.load_data('workflow_metrics')
                    interviews_df = self.load_data('interviews')

                    candidate_basic = self.get_record('candidates', candidate_id, 'candidate_id')
                    if not candidate_basic and hasattr(self, '_find_unified_candidate'):
                        candidate_basic = self._find_unified_candidate(candidate_id) or {}

                    candidate_events = []
                    candidate_metrics = []
                    candidate_interviews = []
                    if not events_df.empty:
                        candidate_events = events_df[events_df['candidate_id'] == candidate_id].sort_values('event_date').to_dict('records')
                    if not metrics_df.empty:
                        candidate_metrics = metrics_df[metrics_df['candidate_id'] == candidate_id].to_dict('records')
                    if not interviews_df.empty:
                        candidate_interviews = interviews_df[interviews_df['candidate_id'] == candidate_id].to_dict('records')

                    workflow_data = {
                        'candidate': candidate_basic or {},
                        'events': candidate_events,
                        'metrics': candidate_metrics,
                        'interviews': candidate_interviews
                    }

            return {
                'employee': employee,
                'salary_structures': salary_records,
                'payroll_compliances': compliance_records,
                'onboarding': onboarding_records,
                'workflow': workflow_data
            }
        except Exception as e:
            print(f"Error getting employee full profile: {e}")
            return None

# Initialize the data manager
recruitment_db = RecruitmentDataManager()