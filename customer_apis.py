"""
Customer Management APIs
This module contains all the API endpoints for customer onboarding and management
"""

from flask import jsonify, request
from datetime import datetime, timedelta
import pandas as pd
from customer_models import (
    CustomerDataManager, CustomerStatus, CustomerType, 
    OnboardingStage, PlanType, ONBOARDING_WORKFLOW, DASHBOARD_METRICS
)
from auth import token_required, role_required

# Initialize customer data manager
customer_db = CustomerDataManager()

# ==================== CUSTOMER MANAGEMENT APIs ====================

def register_customer_apis(app):
    """Register all customer-related API endpoints"""

    @app.route('/api/customers', methods=['GET'])
    @token_required
    @role_required(['admin', 'hr', 'customer'])
    def get_customers(current_user):
        """Get all customers with filtering and pagination"""
        try:
            # Get query parameters
            page = int(request.args.get('page', 1))
            per_page = int(request.args.get('per_page', 10))
            status_filter = request.args.get('status', '')
            search_term = request.args.get('search', '')
            customer_type = request.args.get('type', '')

            # Load customers data
            df = customer_db.load_data('customers')
            
            if df.empty:
                return jsonify({
                    'success': True,
                    'data': [],
                    'pagination': {
                        'page': page,
                        'per_page': per_page,
                        'total': 0,
                        'pages': 0
                    }
                })

            # Apply filters
            if status_filter:
                df = df[df['status'] == status_filter]
            
            if customer_type:
                df = df[df['customer_type'] == customer_type]
            
            if search_term:
                search_columns = ['company_name', 'contact_person', 'email', 'industry']
                mask = df[search_columns].astype(str).apply(
                    lambda x: x.str.contains(search_term, case=False, na=False)
                ).any(axis=1)
                df = df[mask]

            # Calculate pagination
            total = len(df)
            pages = (total + per_page - 1) // per_page
            start_idx = (page - 1) * per_page
            end_idx = start_idx + per_page

            # Get paginated data
            paginated_df = df.iloc[start_idx:end_idx]
            # Replace NaN values with empty strings to avoid JSON parsing errors
            paginated_df = paginated_df.fillna('')
            customers = paginated_df.to_dict('records')

            return jsonify({
                'success': True,
                'data': customers,
                'pagination': {
                    'page': page,
                    'per_page': per_page,
                    'total': total,
                    'pages': pages
                }
            })

        except Exception as e:
            return jsonify({'success': False, 'error': str(e)}), 500

    @app.route('/api/customers', methods=['POST'])
    @token_required
    @role_required(['admin', 'hr'])
    def create_customer(current_user):
        """Create a new customer"""
        try:
            data = request.get_json()
            
            # Validate required fields
            required_fields = ['company_name', 'contact_person', 'email', 'phone']
            for field in required_fields:
                if not data.get(field):
                    return jsonify({'success': False, 'error': f'{field} is required'}), 400

            # Load existing customers
            df = customer_db.load_data('customers')
            
            # Check if customer already exists
            if not df.empty and data['email'] in df['email'].values:
                return jsonify({'success': False, 'error': 'Customer with this email already exists'}), 400

            # Create new customer record
            new_customer = {
                'customer_id': customer_db.generate_customer_id(),
                'company_name': data['company_name'],
                'contact_person': data['contact_person'],
                'email': data['email'],
                'phone': data['phone'],
                'website': data.get('website', ''),
                'industry': data.get('industry', ''),
                'company_size': data.get('company_size', ''),
                'customer_type': data.get('customer_type', CustomerType.SME.value),
                'status': CustomerStatus.INQUIRY.value,
                'lead_source': data.get('lead_source', ''),
                'assigned_sales_rep': current_user.get('email'),
                'created_date': datetime.now().isoformat(),
                'last_updated': datetime.now().isoformat(),
                'notes': data.get('notes', '')
            }

            # Add to dataframe
            new_df = pd.DataFrame([new_customer])
            if df.empty:
                df = new_df
            else:
                df = pd.concat([df, new_df], ignore_index=True)

            # Save to Excel
            customer_db.save_data('customers', df)

            # Log interaction
            interaction = {
                'interaction_id': customer_db.generate_interaction_id(),
                'customer_id': new_customer['customer_id'],
                'interaction_type': 'customer_created',
                'subject': 'Customer Created',
                'description': f'Customer {data["company_name"]} created by {current_user.get("name")}',
                'interaction_date': datetime.now().isoformat(),
                'staff_member': current_user.get('email'),
                'outcome': 'success',
                'follow_up_required': True,
                'follow_up_date': (datetime.now() + timedelta(days=1)).isoformat(),
                'created_date': datetime.now().isoformat()
            }

            interactions_df = customer_db.load_data('customer_interactions')
            new_interaction_df = pd.DataFrame([interaction])
            if interactions_df.empty:
                interactions_df = new_interaction_df
            else:
                interactions_df = pd.concat([interactions_df, new_interaction_df], ignore_index=True)
            
            customer_db.save_data('customer_interactions', interactions_df)

            return jsonify({
                'success': True,
                'data': new_customer,
                'message': 'Customer created successfully'
            })

        except Exception as e:
            return jsonify({'success': False, 'error': str(e)}), 500

    @app.route('/api/customers/<customer_id>', methods=['GET'])
    @token_required
    @role_required(['admin', 'hr', 'customer'])
    def get_customer(current_user, customer_id):
        """Get a specific customer by ID"""
        try:
            df = customer_db.load_data('customers')
            
            if df.empty:
                return jsonify({'success': False, 'error': 'Customer not found'}), 404

            customer_data = df[df['customer_id'] == customer_id]
            
            if customer_data.empty:
                return jsonify({'success': False, 'error': 'Customer not found'}), 404

            # Replace NaN values with empty strings to avoid JSON parsing errors
            customer_data = customer_data.fillna('')
            customer = customer_data.iloc[0].to_dict()

            # Get onboarding data
            onboarding_df = customer_db.load_data('customer_onboarding')
            onboarding_data = []
            if not onboarding_df.empty:
                onboarding_records = onboarding_df[onboarding_df['customer_id'] == customer_id]
                # Replace NaN values with empty strings to avoid JSON parsing errors
                onboarding_records = onboarding_records.fillna('')
                onboarding_data = onboarding_records.to_dict('records')

            # Get recent interactions
            interactions_df = customer_db.load_data('customer_interactions')
            recent_interactions = []
            if not interactions_df.empty:
                customer_interactions = interactions_df[interactions_df['customer_id'] == customer_id]
                # Replace NaN values with empty strings to avoid JSON parsing errors
                customer_interactions = customer_interactions.fillna('')
                recent_interactions = customer_interactions.tail(5).to_dict('records')

            return jsonify({
                'success': True,
                'data': {
                    'customer': customer,
                    'onboarding': onboarding_data,
                    'recent_interactions': recent_interactions
                }
            })

        except Exception as e:
            return jsonify({'success': False, 'error': str(e)}), 500

    @app.route('/api/customers/<customer_id>', methods=['PUT'])
    @token_required
    @role_required(['admin', 'hr', 'customer'])
    def update_customer(current_user, customer_id):
        """Update a customer"""
        try:
            data = request.get_json()
            df = customer_db.load_data('customers')
            
            if df.empty or customer_id not in df['customer_id'].values:
                return jsonify({'success': False, 'error': 'Customer not found'}), 404

            # Update customer data
            mask = df['customer_id'] == customer_id
            for key, value in data.items():
                if key in df.columns and key != 'customer_id':
                    df.loc[mask, key] = value
            
            df.loc[mask, 'last_updated'] = datetime.now().isoformat()

            # Save updated data
            customer_db.save_data('customers', df)

            # Log interaction
            interaction = {
                'interaction_id': customer_db.generate_interaction_id(),
                'customer_id': customer_id,
                'interaction_type': 'customer_updated',
                'subject': 'Customer Updated',
                'description': f'Customer updated by {current_user.get("name")}',
                'interaction_date': datetime.now().isoformat(),
                'staff_member': current_user.get('email'),
                'outcome': 'success',
                'follow_up_required': False,
                'follow_up_date': '',
                'created_date': datetime.now().isoformat()
            }

            interactions_df = customer_db.load_data('customer_interactions')
            new_interaction_df = pd.DataFrame([interaction])
            if interactions_df.empty:
                interactions_df = new_interaction_df
            else:
                interactions_df = pd.concat([interactions_df, new_interaction_df], ignore_index=True)
            
            customer_db.save_data('customer_interactions', interactions_df)

            # Replace NaN values with empty strings to avoid JSON parsing errors
            updated_customer_data = df[df['customer_id'] == customer_id].fillna('')
            updated_customer = updated_customer_data.iloc[0].to_dict()

            return jsonify({
                'success': True,
                'data': updated_customer,
                'message': 'Customer updated successfully'
            })

        except Exception as e:
            return jsonify({'success': False, 'error': str(e)}), 500

    # ==================== ONBOARDING APIs ====================

    @app.route('/api/customers/<customer_id>/onboarding', methods=['POST'])
    @token_required
    @role_required(['admin', 'hr'])
    def start_onboarding(current_user, customer_id):
        """Start onboarding process for a customer"""
        try:
            # Verify customer exists
            customers_df = customer_db.load_data('customers')
            if customers_df.empty or customer_id not in customers_df['customer_id'].values:
                return jsonify({'success': False, 'error': 'Customer not found'}), 404

            # Check if onboarding already exists
            onboarding_df = customer_db.load_data('customer_onboarding')
            if not onboarding_df.empty:
                existing = onboarding_df[onboarding_df['customer_id'] == customer_id]
                if not existing.empty:
                    return jsonify({'success': False, 'error': 'Onboarding already exists for this customer'}), 400

            # Create onboarding record
            onboarding_record = {
                'onboarding_id': customer_db.generate_onboarding_id(),
                'customer_id': customer_id,
                'stage': OnboardingStage.WELCOME.value,
                'assigned_onboarding_manager': current_user.get('email'),
                'start_date': datetime.now().isoformat(),
                'expected_completion_date': (datetime.now() + timedelta(days=17)).isoformat(),  # Total estimated days
                'actual_completion_date': '',
                'progress_percentage': 0,
                'current_task': 'Send welcome email',
                'blockers': '',
                'notes': 'Onboarding started',
                'created_date': datetime.now().isoformat(),
                'last_updated': datetime.now().isoformat()
            }

            # Add to dataframe
            new_df = pd.DataFrame([onboarding_record])
            if onboarding_df.empty:
                onboarding_df = new_df
            else:
                onboarding_df = pd.concat([onboarding_df, new_df], ignore_index=True)

            customer_db.save_data('customer_onboarding', onboarding_df)

            # Update customer status
            customers_df.loc[customers_df['customer_id'] == customer_id, 'status'] = CustomerStatus.ONBOARDING.value
            customers_df.loc[customers_df['customer_id'] == customer_id, 'last_updated'] = datetime.now().isoformat()
            customer_db.save_data('customers', customers_df)

            return jsonify({
                'success': True,
                'data': onboarding_record,
                'message': 'Onboarding started successfully'
            })

        except Exception as e:
            return jsonify({'success': False, 'error': str(e)}), 500

    @app.route('/api/customers/<customer_id>/onboarding', methods=['PUT'])
    @token_required
    @role_required(['admin', 'hr'])
    def update_onboarding(current_user, customer_id):
        """Update onboarding progress"""
        try:
            data = request.get_json()
            onboarding_df = customer_db.load_data('customer_onboarding')
            
            if onboarding_df.empty:
                return jsonify({'success': False, 'error': 'Onboarding not found'}), 404

            mask = onboarding_df['customer_id'] == customer_id
            if not onboarding_df[mask].any().any():
                return jsonify({'success': False, 'error': 'Onboarding not found'}), 404

            # Update onboarding data
            for key, value in data.items():
                if key in onboarding_df.columns and key not in ['onboarding_id', 'customer_id']:
                    onboarding_df.loc[mask, key] = value
            
            onboarding_df.loc[mask, 'last_updated'] = datetime.now().isoformat()

            # If stage is completed, update customer status
            if data.get('stage') == OnboardingStage.COMPLETED.value:
                onboarding_df.loc[mask, 'actual_completion_date'] = datetime.now().isoformat()
                onboarding_df.loc[mask, 'progress_percentage'] = 100
                
                # Update customer status to active
                customers_df = customer_db.load_data('customers')
                customers_df.loc[customers_df['customer_id'] == customer_id, 'status'] = CustomerStatus.ACTIVE.value
                customers_df.loc[customers_df['customer_id'] == customer_id, 'last_updated'] = datetime.now().isoformat()
                customer_db.save_data('customers', customers_df)

            customer_db.save_data('customer_onboarding', onboarding_df)

            # Replace NaN values with empty strings to avoid JSON parsing errors
            updated_onboarding_data = onboarding_df[onboarding_df['customer_id'] == customer_id].fillna('')
            updated_onboarding = updated_onboarding_data.iloc[0].to_dict()

            return jsonify({
                'success': True,
                'data': updated_onboarding,
                'message': 'Onboarding updated successfully'
            })

        except Exception as e:
            return jsonify({'success': False, 'error': str(e)}), 500

    @app.route('/api/onboarding/workflow', methods=['GET'])
    @token_required
    @role_required(['admin', 'hr', 'customer'])
    def get_onboarding_workflow(current_user):
        """Get onboarding workflow configuration"""
        return jsonify({
            'success': True,
            'data': ONBOARDING_WORKFLOW
        })

    # ==================== DASHBOARD APIs ====================

    @app.route('/api/customers/dashboard', methods=['GET'])
    @token_required
    @role_required(['admin', 'hr'])
    def get_customer_dashboard(current_user):
        """Get customer dashboard metrics"""
        try:
            # Load all customer data
            customers_df = customer_db.load_data('customers')
            onboarding_df = customer_db.load_data('customer_onboarding')
            subscriptions_df = customer_db.load_data('customer_subscriptions')
            support_df = customer_db.load_data('customer_support')

            # Calculate overview metrics
            total_customers = len(customers_df) if not customers_df.empty else 0
            active_customers = len(customers_df[customers_df['status'] == CustomerStatus.ACTIVE.value]) if not customers_df.empty else 0
            customers_in_onboarding = len(customers_df[customers_df['status'] == CustomerStatus.ONBOARDING.value]) if not customers_df.empty else 0

            # Calculate onboarding metrics
            onboarding_metrics = {}
            if not onboarding_df.empty:
                # Customers by stage
                stage_counts = onboarding_df['stage'].value_counts().to_dict()
                onboarding_metrics['customers_by_stage'] = stage_counts
                
                # Average onboarding time (for completed onboardings)
                completed = onboarding_df[onboarding_df['stage'] == OnboardingStage.COMPLETED.value]
                if not completed.empty:
                    completed_with_dates = completed.dropna(subset=['start_date', 'actual_completion_date'])
                    if not completed_with_dates.empty:
                        start_dates = pd.to_datetime(completed_with_dates['start_date'])
                        end_dates = pd.to_datetime(completed_with_dates['actual_completion_date'])
                        avg_days = (end_dates - start_dates).dt.days.mean()
                        onboarding_metrics['average_onboarding_time'] = round(avg_days, 1)
                    else:
                        onboarding_metrics['average_onboarding_time'] = 0
                else:
                    onboarding_metrics['average_onboarding_time'] = 0

                # Overdue onboardings
                current_date = datetime.now()
                overdue = onboarding_df[
                    (onboarding_df['stage'] != OnboardingStage.COMPLETED.value) &
                    (pd.to_datetime(onboarding_df['expected_completion_date']) < current_date)
                ]
                onboarding_metrics['overdue_onboardings'] = len(overdue)
            else:
                onboarding_metrics = {
                    'customers_by_stage': {},
                    'average_onboarding_time': 0,
                    'overdue_onboardings': 0
                }

            # Calculate revenue metrics
            monthly_revenue = 0
            if not subscriptions_df.empty:
                active_subscriptions = subscriptions_df[subscriptions_df['payment_status'] == 'active']
                monthly_revenue = active_subscriptions['monthly_value'].sum() if not active_subscriptions.empty else 0

            # Support metrics
            open_tickets = 0
            if not support_df.empty:
                open_tickets = len(support_df[support_df['status'].isin(['open', 'in_progress'])])

            # Recent activity
            recent_customers = []
            if not customers_df.empty:
                # Convert created_date to datetime for sorting
                customers_df['created_date'] = pd.to_datetime(customers_df['created_date'])
                recent = customers_df.nlargest(5, 'created_date')
                # Replace NaN values with empty strings to avoid JSON parsing errors
                recent = recent.fillna('')
                recent_customers = recent[['customer_id', 'company_name', 'status', 'created_date']].to_dict('records')

            dashboard_data = {
                'overview': {
                    'total_customers': total_customers,
                    'active_customers': active_customers,
                    'customers_in_onboarding': customers_in_onboarding,
                    'monthly_recurring_revenue': monthly_revenue,
                    'open_support_tickets': open_tickets
                },
                'onboarding': onboarding_metrics,
                'recent_customers': recent_customers,
                'status_distribution': customers_df['status'].value_counts().to_dict() if not customers_df.empty else {},
                'customer_type_distribution': customers_df['customer_type'].value_counts().to_dict() if not customers_df.empty else {}
            }

            return jsonify({
                'success': True,
                'data': dashboard_data
            })

        except Exception as e:
            return jsonify({'success': False, 'error': str(e)}), 500

    @app.route('/api/customers/charts/growth-trends', methods=['GET'])
    @token_required
    @role_required(['admin', 'hr'])
    def get_customer_growth_trends(current_user):
        """Get customer growth trends over the last 12 months"""
        try:
            customers_df = customer_db.load_data('customers')
            
            if customers_df.empty:
                return jsonify({
                    'success': True,
                    'data': {
                        'labels': [],
                        'datasets': []
                    }
                })

            # Convert created_date to datetime
            customers_df['created_date'] = pd.to_datetime(customers_df['created_date'])
            
            # Get last 12 months
            end_date = datetime.now()
            start_date = end_date - timedelta(days=365)
            
            # Filter customers within date range
            filtered_df = customers_df[customers_df['created_date'] >= start_date]
            
            # Group by month and count
            monthly_counts = filtered_df.groupby(filtered_df['created_date'].dt.to_period('M')).size()
            
            # Create labels and data
            labels = [str(period) for period in monthly_counts.index]
            new_customers = monthly_counts.values.tolist()
            
            # Calculate cumulative customers
            cumulative_customers = monthly_counts.cumsum().values.tolist()
            
            return jsonify({
                'success': True,
                'data': {
                    'labels': labels,
                    'datasets': [
                        {
                            'label': 'New Customers',
                            'data': new_customers,
                            'borderColor': 'rgb(59, 130, 246)',
                            'backgroundColor': 'rgba(59, 130, 246, 0.1)',
                            'tension': 0.4
                        },
                        {
                            'label': 'Total Customers',
                            'data': cumulative_customers,
                            'borderColor': 'rgb(16, 185, 129)',
                            'backgroundColor': 'rgba(16, 185, 129, 0.1)',
                            'tension': 0.4
                        }
                    ]
                }
            })

        except Exception as e:
            return jsonify({'success': False, 'error': str(e)}), 500

    @app.route('/api/customers/charts/revenue-analytics', methods=['GET'])
    @token_required
    @role_required(['admin', 'hr'])
    def get_revenue_analytics(current_user):
        """Get revenue analytics including MRR trends and customer value distribution"""
        try:
            subscriptions_df = customer_db.load_data('customer_subscriptions')
            customers_df = customer_db.load_data('customers')
            
            if subscriptions_df.empty:
                return jsonify({
                    'success': True,
                    'data': {
                        'mrr_trend': {'labels': [], 'data': []},
                        'customer_value_distribution': {'labels': [], 'data': []},
                        'revenue_by_plan': {'labels': [], 'data': []}
                    }
                })

            # MRR Trend over last 6 months
            subscriptions_df['created_date'] = pd.to_datetime(subscriptions_df['created_date'])
            end_date = datetime.now()
            start_date = end_date - timedelta(days=180)
            
            filtered_subs = subscriptions_df[subscriptions_df['created_date'] >= start_date]
            monthly_mrr = filtered_subs.groupby(filtered_subs['created_date'].dt.to_period('M'))['monthly_value'].sum()
            
            mrr_labels = [str(period) for period in monthly_mrr.index]
            mrr_data = monthly_mrr.values.tolist()
            
            # Customer Value Distribution
            value_ranges = [
                ('$0-$100', 0, 100),
                ('$100-$500', 100, 500),
                ('$500-$1000', 500, 1000),
                ('$1000-$5000', 1000, 5000),
                ('$5000+', 5000, float('inf'))
            ]
            
            value_distribution = []
            for label, min_val, max_val in value_ranges:
                if max_val == float('inf'):
                    count = len(subscriptions_df[subscriptions_df['monthly_value'] >= min_val])
                else:
                    count = len(subscriptions_df[
                        (subscriptions_df['monthly_value'] >= min_val) & 
                        (subscriptions_df['monthly_value'] < max_val)
                    ])
                value_distribution.append(count)
            
            # Revenue by Plan Type
            plan_revenue = subscriptions_df.groupby('plan_type')['monthly_value'].sum()
            
            return jsonify({
                'success': True,
                'data': {
                    'mrr_trend': {
                        'labels': mrr_labels,
                        'data': mrr_data
                    },
                    'customer_value_distribution': {
                        'labels': [label for label, _, _ in value_ranges],
                        'data': value_distribution
                    },
                    'revenue_by_plan': {
                        'labels': plan_revenue.index.tolist(),
                        'data': plan_revenue.values.tolist()
                    }
                }
            })

        except Exception as e:
            return jsonify({'success': False, 'error': str(e)}), 500

    @app.route('/api/customers/charts/industry-insights', methods=['GET'])
    @token_required
    @role_required(['admin', 'hr'])
    def get_industry_insights(current_user):
        """Get industry distribution and performance insights"""
        try:
            customers_df = customer_db.load_data('customers')
            subscriptions_df = customer_db.load_data('customer_subscriptions')
            
            if customers_df.empty:
                return jsonify({
                    'success': True,
                    'data': {
                        'industry_distribution': {'labels': [], 'data': []},
                        'industry_revenue': {'labels': [], 'data': []},
                        'company_size_distribution': {'labels': [], 'data': []}
                    }
                })

            # Industry Distribution
            industry_counts = customers_df['industry'].value_counts().head(10)
            
            # Industry Revenue (merge with subscriptions)
            if not subscriptions_df.empty:
                merged_df = customers_df.merge(subscriptions_df, on='customer_id', how='left')
                industry_revenue = merged_df.groupby('industry')['monthly_value'].sum().sort_values(ascending=False).head(10)
            else:
                industry_revenue = pd.Series(dtype=float)
            
            # Company Size Distribution
            size_counts = customers_df['company_size'].value_counts()
            
            return jsonify({
                'success': True,
                'data': {
                    'industry_distribution': {
                        'labels': industry_counts.index.tolist(),
                        'data': industry_counts.values.tolist()
                    },
                    'industry_revenue': {
                        'labels': industry_revenue.index.tolist() if not industry_revenue.empty else [],
                        'data': industry_revenue.values.tolist() if not industry_revenue.empty else []
                    },
                    'company_size_distribution': {
                        'labels': size_counts.index.tolist(),
                        'data': size_counts.values.tolist()
                    }
                }
            })

        except Exception as e:
            return jsonify({'success': False, 'error': str(e)}), 500

    @app.route('/api/customers/charts/health-metrics', methods=['GET'])
    @token_required
    @role_required(['admin', 'hr'])
    def get_customer_health_metrics(current_user):
        """Get customer health and engagement metrics"""
        try:
            customers_df = customer_db.load_data('customers')
            support_df = customer_db.load_data('customer_support')
            interactions_df = customer_db.load_data('customer_interactions')
            
            if customers_df.empty:
                return jsonify({
                    'success': True,
                    'data': {
                        'health_score_distribution': {'labels': [], 'data': []},
                        'support_ticket_trends': {'labels': [], 'data': []},
                        'engagement_levels': {'labels': [], 'data': []}
                    }
                })

            # Health Score Distribution (based on various factors)
            health_scores = []
            for _, customer in customers_df.iterrows():
                score = 100  # Start with perfect score
                
                # Deduct points based on support tickets
                if not support_df.empty:
                    customer_tickets = support_df[support_df['customer_id'] == customer['customer_id']]
                    open_tickets = len(customer_tickets[customer_tickets['status'].isin(['open', 'in_progress'])])
                    score -= min(open_tickets * 10, 30)  # Max 30 points deduction
                
                # Deduct points for overdue onboarding
                if customer['status'] == 'onboarding':
                    created_date = pd.to_datetime(customer['created_date'])
                    days_since_creation = (datetime.now() - created_date).days
                    if days_since_creation > 30:  # Overdue if more than 30 days
                        score -= 20
                
                # Add points for recent interactions
                if not interactions_df.empty:
                    customer_interactions = interactions_df[interactions_df['customer_id'] == customer['customer_id']]
                    recent_interactions = customer_interactions[
                        pd.to_datetime(customer_interactions['interaction_date']) >= 
                        (datetime.now() - timedelta(days=30))
                    ]
                    if len(recent_interactions) > 0:
                        score += min(len(recent_interactions) * 5, 20)  # Max 20 points addition
                
                health_scores.append(max(0, min(100, score)))  # Keep between 0-100
            
            # Categorize health scores
            health_categories = {
                'Excellent (90-100)': len([s for s in health_scores if s >= 90]),
                'Good (70-89)': len([s for s in health_scores if 70 <= s < 90]),
                'Fair (50-69)': len([s for s in health_scores if 50 <= s < 70]),
                'Poor (0-49)': len([s for s in health_scores if s < 50])
            }
            
            # Support Ticket Trends (last 6 months)
            ticket_trends = {'labels': [], 'data': []}
            if not support_df.empty:
                support_df['created_date'] = pd.to_datetime(support_df['created_date'])
                end_date = datetime.now()
                start_date = end_date - timedelta(days=180)
                
                filtered_tickets = support_df[support_df['created_date'] >= start_date]
                monthly_tickets = filtered_tickets.groupby(filtered_tickets['created_date'].dt.to_period('M')).size()
                
                ticket_trends = {
                    'labels': [str(period) for period in monthly_tickets.index],
                    'data': monthly_tickets.values.tolist()
                }
            
            # Engagement Levels (based on interaction frequency)
            engagement_levels = {'High': 0, 'Medium': 0, 'Low': 0}
            if not interactions_df.empty:
                for customer_id in customers_df['customer_id']:
                    customer_interactions = interactions_df[interactions_df['customer_id'] == customer_id]
                    recent_interactions = customer_interactions[
                        pd.to_datetime(customer_interactions['interaction_date']) >= 
                        (datetime.now() - timedelta(days=90))
                    ]
                    
                    interaction_count = len(recent_interactions)
                    if interaction_count >= 5:
                        engagement_levels['High'] += 1
                    elif interaction_count >= 2:
                        engagement_levels['Medium'] += 1
                    else:
                        engagement_levels['Low'] += 1
            else:
                engagement_levels['Low'] = len(customers_df)
            
            return jsonify({
                'success': True,
                'data': {
                    'health_score_distribution': {
                        'labels': list(health_categories.keys()),
                        'data': list(health_categories.values())
                    },
                    'support_ticket_trends': ticket_trends,
                    'engagement_levels': {
                        'labels': list(engagement_levels.keys()),
                        'data': list(engagement_levels.values())
                    }
                }
            })

        except Exception as e:
            return jsonify({'success': False, 'error': str(e)}), 500

    # ==================== INTERACTION APIs ====================

    @app.route('/api/customers/<customer_id>/interactions', methods=['POST'])
    @token_required
    @role_required(['admin', 'hr'])
    def add_customer_interaction(current_user, customer_id):
        """Add a new customer interaction"""
        try:
            data = request.get_json()
            
            # Validate required fields
            required_fields = ['interaction_type', 'subject', 'description']
            for field in required_fields:
                if not data.get(field):
                    return jsonify({'success': False, 'error': f'{field} is required'}), 400

            # Create interaction record
            interaction = {
                'interaction_id': customer_db.generate_interaction_id(),
                'customer_id': customer_id,
                'interaction_type': data['interaction_type'],
                'subject': data['subject'],
                'description': data['description'],
                'interaction_date': data.get('interaction_date', datetime.now().isoformat()),
                'staff_member': current_user.get('email'),
                'outcome': data.get('outcome', ''),
                'follow_up_required': data.get('follow_up_required', False),
                'follow_up_date': data.get('follow_up_date', ''),
                'created_date': datetime.now().isoformat()
            }

            # Add to dataframe
            interactions_df = customer_db.load_data('customer_interactions')
            new_df = pd.DataFrame([interaction])
            if interactions_df.empty:
                interactions_df = new_df
            else:
                interactions_df = pd.concat([interactions_df, new_df], ignore_index=True)

            customer_db.save_data('customer_interactions', interactions_df)

            return jsonify({
                'success': True,
                'data': interaction,
                'message': 'Interaction added successfully'
            })

        except Exception as e:
            return jsonify({'success': False, 'error': str(e)}), 500

    @app.route('/api/customers/<customer_id>/interactions', methods=['GET'])
    @token_required
    @role_required(['admin', 'hr', 'customer'])
    def get_customer_interactions(current_user, customer_id):
        """Get all interactions for a customer"""
        try:
            interactions_df = customer_db.load_data('customer_interactions')
            
            if interactions_df.empty:
                return jsonify({
                    'success': True,
                    'data': []
                })

            customer_interactions = interactions_df[interactions_df['customer_id'] == customer_id]
            # Replace NaN values with empty strings to avoid JSON parsing errors
            customer_interactions = customer_interactions.fillna('')
            interactions = customer_interactions.sort_values('interaction_date', ascending=False).to_dict('records')

            return jsonify({
                'success': True,
                'data': interactions
            })

        except Exception as e:
            return jsonify({'success': False, 'error': str(e)}), 500