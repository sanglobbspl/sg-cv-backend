"""
Customer Onboarding Models and Data Structures
This module defines the data models for customer onboarding and management
"""

from datetime import datetime
from enum import Enum
import pandas as pd
import os
from dotenv import load_dotenv

load_dotenv()

class CustomerStatus(Enum):
    """Customer status throughout the onboarding process"""
    INQUIRY = "inquiry"                    # Initial contact/interest
    DEMO_SCHEDULED = "demo_scheduled"      # Demo meeting scheduled
    DEMO_COMPLETED = "demo_completed"      # Demo completed
    PROPOSAL_SENT = "proposal_sent"        # Proposal/quote sent
    NEGOTIATION = "negotiation"            # In negotiation phase
    CONTRACT_SENT = "contract_sent"        # Contract sent for signature
    CONTRACT_SIGNED = "contract_signed"    # Contract signed
    ONBOARDING = "onboarding"              # Technical onboarding in progress
    ACTIVE = "active"                      # Fully onboarded and active
    CHURNED = "churned"                    # Customer left
    SUSPENDED = "suspended"                # Account suspended

class CustomerType(Enum):
    """Type of customer organization"""
    STARTUP = "startup"
    SME = "sme"                           # Small/Medium Enterprise
    ENTERPRISE = "enterprise"
    AGENCY = "agency"                     # Recruitment agency
    CONSULTANT = "consultant"             # Independent consultant

class OnboardingStage(Enum):
    """Detailed onboarding stages"""
    WELCOME = "welcome"                   # Welcome email sent
    ACCOUNT_SETUP = "account_setup"       # Account creation
    SYSTEM_CONFIG = "system_config"       # System configuration
    DATA_MIGRATION = "data_migration"     # Data import/migration
    TRAINING_SCHEDULED = "training_scheduled"  # Training session scheduled
    TRAINING_COMPLETED = "training_completed"  # Training completed
    GO_LIVE = "go_live"                   # System go-live
    POST_LAUNCH_SUPPORT = "post_launch_support"  # Post-launch support
    COMPLETED = "completed"               # Onboarding completed

class PlanType(Enum):
    """Subscription plan types"""
    BASIC = "basic"                       # Basic plan
    PROFESSIONAL = "professional"        # Professional plan
    ENTERPRISE = "enterprise"            # Enterprise plan
    CUSTOM = "custom"                     # Custom plan

class CustomerDataManager:
    """Manages customer data using Excel files or MySQL when configured"""
    
    def __init__(self, base_path="assets"):
        self.base_path = base_path
        self.use_db = os.getenv('DATA_BACKEND', '').lower() == 'mysql'
        self.engine = None
        if self.use_db:
            try:
                from db import get_engine
                self.engine = get_engine()
            except Exception as e:
                print(f"Warning: Failed to initialize DB engine for customers, falling back to Excel. Error: {e}")
                self.use_db = False
        self.excel_files = {
            'customers': os.path.join(base_path, 'customers.xlsx'),
            'customer_onboarding': os.path.join(base_path, 'customer_onboarding.xlsx'),
            'customer_interactions': os.path.join(base_path, 'customer_interactions.xlsx'),
            'customer_subscriptions': os.path.join(base_path, 'customer_subscriptions.xlsx'),
            'customer_support': os.path.join(base_path, 'customer_support.xlsx')
        }
        self.initialize_excel_files()

    def initialize_excel_files(self):
        """Initialize Excel files with proper schemas if they don't exist"""
        
        # Customers schema
        customers_schema = {
            'customer_id': [],
            'company_name': [],
            'contact_person': [],
            'email': [],
            'phone': [],
            'website': [],
            'industry': [],
            'company_size': [],
            'customer_type': [],
            'status': [],
            'lead_source': [],
            'assigned_sales_rep': [],
            'created_date': [],
            'last_updated': [],
            'notes': []
        }

        # Customer Onboarding schema
        onboarding_schema = {
            'onboarding_id': [],
            'customer_id': [],
            'stage': [],
            'assigned_onboarding_manager': [],
            'start_date': [],
            'expected_completion_date': [],
            'actual_completion_date': [],
            'progress_percentage': [],
            'current_task': [],
            'blockers': [],
            'notes': [],
            'created_date': [],
            'last_updated': []
        }

        # Customer Interactions schema
        interactions_schema = {
            'interaction_id': [],
            'customer_id': [],
            'interaction_type': [],  # email, call, meeting, demo, etc.
            'subject': [],
            'description': [],
            'interaction_date': [],
            'staff_member': [],
            'outcome': [],
            'follow_up_required': [],
            'follow_up_date': [],
            'created_date': []
        }

        # Customer Subscriptions schema
        subscriptions_schema = {
            'subscription_id': [],
            'customer_id': [],
            'plan_type': [],
            'plan_name': [],
            'monthly_value': [],
            'annual_value': [],
            'start_date': [],
            'end_date': [],
            'billing_cycle': [],
            'payment_status': [],
            'auto_renewal': [],
            'created_date': [],
            'last_updated': []
        }

        # Customer Support schema
        support_schema = {
            'ticket_id': [],
            'customer_id': [],
            'subject': [],
            'description': [],
            'priority': [],
            'status': [],
            'assigned_to': [],
            'created_date': [],
            'resolved_date': [],
            'resolution_notes': [],
            'customer_satisfaction': []
        }

        schemas = {
            'customers': customers_schema,
            'customer_onboarding': onboarding_schema,
            'customer_interactions': interactions_schema,
            'customer_subscriptions': subscriptions_schema,
            'customer_support': support_schema
        }

        # Create directory if it doesn't exist
        os.makedirs(self.base_path, exist_ok=True)

        # Initialize each Excel file
        for file_key, schema in schemas.items():
            file_path = self.excel_files[file_key]
            if not os.path.exists(file_path):
                df = pd.DataFrame(schema)
                df.to_excel(file_path, index=False)
                print(f"Initialized {file_path}")

    def load_data(self, data_type):
        """Load data from DB if configured; otherwise Excel"""
        try:
            if self.use_db and self.engine is not None:
                try:
                    return pd.read_sql_table(data_type, self.engine)
                except Exception as db_err:
                    print(f"Warning: DB read failed for '{data_type}', falling back to Excel. Error: {db_err}")
            file_path = self.excel_files.get(data_type)
            if file_path and os.path.exists(file_path):
                return pd.read_excel(file_path)
            return pd.DataFrame()
        except Exception as e:
            print(f"Error loading {data_type}: {e}")
            return pd.DataFrame()

    def save_data(self, data_type, df):
        """Save data to DB if configured; otherwise Excel"""
        try:
            dataframe = df if isinstance(df, pd.DataFrame) else pd.DataFrame(df)
            if self.use_db and self.engine is not None:
                try:
                    dataframe.to_sql(data_type, self.engine, if_exists='replace', index=False)
                    return True
                except Exception as db_err:
                    print(f"Warning: DB write failed for '{data_type}', falling back to Excel. Error: {db_err}")
            file_path = self.excel_files.get(data_type)
            if file_path:
                dataframe.to_excel(file_path, index=False)
                return True
            return False
        except Exception as e:
            print(f"Error saving {data_type}: {e}")
            return False

    def generate_customer_id(self):
        """Generate unique customer ID"""
        import uuid
        return f"CUST_{uuid.uuid4().hex[:8].upper()}"

    def generate_onboarding_id(self):
        """Generate unique onboarding ID"""
        import uuid
        return f"ONB_{uuid.uuid4().hex[:8].upper()}"

    def generate_interaction_id(self):
        """Generate unique interaction ID"""
        import uuid
        return f"INT_{uuid.uuid4().hex[:8].upper()}"

    def generate_subscription_id(self):
        """Generate unique subscription ID"""
        import uuid
        return f"SUB_{uuid.uuid4().hex[:8].upper()}"

    def generate_ticket_id(self):
        """Generate unique support ticket ID"""
        import uuid
        return f"TKT_{uuid.uuid4().hex[:8].upper()}"

# Onboarding Workflow Configuration
ONBOARDING_WORKFLOW = {
    "stages": [
        {
            "stage": "welcome",
            "name": "Welcome & Initial Setup",
            "description": "Send welcome email and gather initial requirements",
            "estimated_days": 1,
            "tasks": [
                "Send welcome email",
                "Schedule kickoff call",
                "Gather requirements document",
                "Assign onboarding manager"
            ]
        },
        {
            "stage": "account_setup",
            "name": "Account Setup",
            "description": "Create customer accounts and initial configuration",
            "estimated_days": 2,
            "tasks": [
                "Create admin account",
                "Set up user roles",
                "Configure basic settings",
                "Send login credentials"
            ]
        },
        {
            "stage": "system_config",
            "name": "System Configuration",
            "description": "Configure system according to customer needs",
            "estimated_days": 3,
            "tasks": [
                "Configure job posting templates",
                "Set up interview workflows",
                "Configure approval processes",
                "Customize dashboard"
            ]
        },
        {
            "stage": "data_migration",
            "name": "Data Migration",
            "description": "Import existing candidate and job data",
            "estimated_days": 2,
            "tasks": [
                "Export data from existing system",
                "Clean and format data",
                "Import candidates",
                "Import job postings",
                "Verify data integrity"
            ]
        },
        {
            "stage": "training_scheduled",
            "name": "Training Preparation",
            "description": "Schedule and prepare training sessions",
            "estimated_days": 1,
            "tasks": [
                "Schedule training sessions",
                "Prepare training materials",
                "Send calendar invites",
                "Set up training environment"
            ]
        },
        {
            "stage": "training_completed",
            "name": "Training Delivery",
            "description": "Conduct training sessions for end users",
            "estimated_days": 2,
            "tasks": [
                "Admin training session",
                "End user training session",
                "Q&A session",
                "Provide training materials"
            ]
        },
        {
            "stage": "go_live",
            "name": "Go Live",
            "description": "Launch the system for production use",
            "estimated_days": 1,
            "tasks": [
                "Final system check",
                "Go-live announcement",
                "Monitor initial usage",
                "Address immediate issues"
            ]
        },
        {
            "stage": "post_launch_support",
            "name": "Post-Launch Support",
            "description": "Provide support during initial weeks",
            "estimated_days": 7,
            "tasks": [
                "Daily check-ins (first week)",
                "Address user questions",
                "Monitor system performance",
                "Collect feedback"
            ]
        },
        {
            "stage": "completed",
            "name": "Onboarding Complete",
            "description": "Onboarding successfully completed",
            "estimated_days": 0,
            "tasks": [
                "Onboarding completion survey",
                "Handover to support team",
                "Schedule success review",
                "Archive onboarding project"
            ]
        }
    ]
}

# Customer Dashboard Metrics Configuration
DASHBOARD_METRICS = {
    "overview": [
        "total_customers",
        "active_customers", 
        "customers_in_onboarding",
        "monthly_recurring_revenue",
        "customer_acquisition_cost",
        "customer_lifetime_value"
    ],
    "onboarding": [
        "customers_by_stage",
        "average_onboarding_time",
        "onboarding_completion_rate",
        "overdue_onboardings",
        "upcoming_milestones"
    ],
    "health": [
        "customer_satisfaction_score",
        "support_ticket_volume",
        "feature_adoption_rate",
        "churn_risk_customers",
        "renewal_pipeline"
    ]
}