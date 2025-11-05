from functools import wraps
from flask import request, jsonify, current_app
import jwt
import os

def token_required(f):
    """JWT token authentication decorator"""
    @wraps(f)
    def decorated(*args, **kwargs):
        token = None
        
        # Check for token in Authorization header
        if 'Authorization' in request.headers:
            auth_header = request.headers['Authorization']
            try:
                token = auth_header.split(" ")[1]  # Bearer <token>
            except IndexError:
                return jsonify({'success': False, 'error': 'Invalid token format'}), 401
        
        if not token:
            return jsonify({'success': False, 'error': 'Token is missing'}), 401
        
        try:
            # Get the secret key from app config (same as login endpoint)
            secret_key = current_app.config['JWT_SECRET_KEY']
            
            # Decode the token
            data = jwt.decode(token, secret_key, algorithms=['HS256'])
            current_user = {
                'user_id': data['user_id'],
                'email': data['email'],
                'role': data['role'],
                'name': data['name']
            }
        except jwt.ExpiredSignatureError:
            return jsonify({'success': False, 'error': 'Token has expired'}), 401
        except jwt.InvalidTokenError:
            return jsonify({'success': False, 'error': 'Token is invalid'}), 401
        except Exception as e:
            return jsonify({'success': False, 'error': 'Token validation failed'}), 401
        
        return f(current_user, *args, **kwargs)
    return decorated

def role_required(allowed_roles):
    """Role-based access control decorator"""
    def decorator(f):
        @wraps(f)
        def decorated(current_user, *args, **kwargs):
            user_role = current_user.get('role', '')
            if user_role not in allowed_roles:
                return jsonify({'success': False, 'error': 'Insufficient permissions'}), 403
            return f(current_user, *args, **kwargs)
        return decorated
    return decorator