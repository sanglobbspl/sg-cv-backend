#!/usr/bin/env python3
"""
Script to create initial subscription Excel files with proper structure
"""

import pandas as pd
import os
from datetime import datetime

def create_subscription_files():
    """Create subscription-related Excel files with proper structure"""
    
    # Ensure assets directory exists
    assets_dir = 'assets'
    os.makedirs(assets_dir, exist_ok=True)
    
    # Create user_subscriptions.xlsx
    subscription_columns = [
        'subscription_id',
        'user_id', 
        'plan_id',
        'plan_name',
        'amount',
        'currency',
        'status',
        'start_date',
        'end_date',
        'created_at',
        'cancelled_at',
        'payment_id'
    ]
    
    subscription_df = pd.DataFrame(columns=subscription_columns)
    subscription_file = os.path.join(assets_dir, 'user_subscriptions.xlsx')
    subscription_df.to_excel(subscription_file, index=False)
    print(f"Created {subscription_file}")
    
    # Create payment_transactions.xlsx
    payment_columns = [
        'transaction_id',
        'user_id',
        'subscription_id',
        'amount',
        'currency',
        'status',
        'payment_method',
        'created_at',
        'order_id',
        'plan_name',
        'date'
    ]
    
    payment_df = pd.DataFrame(columns=payment_columns)
    payment_file = os.path.join(assets_dir, 'payment_transactions.xlsx')
    payment_df.to_excel(payment_file, index=False)
    print(f"Created {payment_file}")
    
    # Create pending_orders.xlsx
    order_columns = [
        'order_id',
        'session_id',
        'user_id',
        'plan_id',
        'plan_name',
        'amount',
        'currency',
        'plan_duration',
        'status',
        'created_at'
    ]
    
    order_df = pd.DataFrame(columns=order_columns)
    order_file = os.path.join(assets_dir, 'pending_orders.xlsx')
    order_df.to_excel(order_file, index=False)
    print(f"Created {order_file}")
    
    print("All subscription Excel files created successfully!")

if __name__ == '__main__':
    create_subscription_files()