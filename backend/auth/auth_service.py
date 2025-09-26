"""
Enhanced authentication service with JWT tokens, refresh tokens, and user management
"""
import jwt
import bcrypt
import secrets
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from sqlalchemy.orm import Session
from backend.database.models import User, UserPreferences, UserSettings
from backend.config.settings import get_settings
import logging

logger = logging.getLogger(__name__)

class AuthService:
    def __init__(self):
        self.settings = get_settings()
        self.algorithm = "HS256"
        self.access_token_expire_minutes = 30
        self.refresh_token_expire_days = 30
    
    def hash_password(self, password: str) -> str:
        """Hash password using bcrypt"""
        salt = bcrypt.gensalt()
        hashed = bcrypt.hashpw(password.encode('utf-8'), salt)
        return hashed.decode('utf-8')
    
    def verify_password(self, password: str, hashed_password: str) -> bool:
        """Verify password against hash"""
        return bcrypt.checkpw(password.encode('utf-8'), hashed_password.encode('utf-8'))
    
    def generate_access_token(self, user_id: str, email: str, role: str) -> str:
        """Generate JWT access token"""
        payload = {
            "sub": user_id,
            "email": email,
            "role": role,
            "type": "access",
            "exp": datetime.utcnow() + timedelta(minutes=self.access_token_expire_minutes),
            "iat": datetime.utcnow()
        }
        return jwt.encode(payload, self.settings.secret_key, algorithm=self.algorithm)
    
    def generate_refresh_token(self, user_id: str) -> str:
        """Generate JWT refresh token"""
        payload = {
            "sub": user_id,
            "type": "refresh",
            "exp": datetime.utcnow() + timedelta(days=self.refresh_token_expire_days),
            "iat": datetime.utcnow(),
            "jti": secrets.token_urlsafe(32)  # JWT ID for token revocation
        }
        return jwt.encode(payload, self.settings.secret_key, algorithm=self.algorithm)
    
    def verify_token(self, token: str, token_type: str = "access") -> Optional[Dict[str, Any]]:
        """Verify JWT token and return payload"""
        try:
            payload = jwt.decode(token, self.settings.secret_key, algorithms=[self.algorithm])
            
            # Check token type
            if payload.get("type") != token_type:
                return None
            
            # Check expiration
            if datetime.utcnow() > datetime.fromtimestamp(payload.get("exp", 0)):
                return None
            
            return payload
        except jwt.ExpiredSignatureError:
            logger.warning("Token has expired")
            return None
        except jwt.InvalidTokenError:
            logger.warning("Invalid token")
            return None
    
    def register_user(self, db: Session, email: str, username: str, password: str, 
                     first_name: str = None, last_name: str = None, 
                     team_affiliation: str = None) -> Dict[str, Any]:
        """Register a new user"""
        try:
            # Check if user already exists
            existing_user = db.query(User).filter(
                (User.email == email) | (User.username == username)
            ).first()
            
            if existing_user:
                if existing_user.email == email:
                    raise ValueError("Email already registered")
                else:
                    raise ValueError("Username already taken")
            
            # Hash password
            hashed_password = self.hash_password(password)
            
            # Create user
            user = User(
                email=email,
                username=username,
                password_hash=hashed_password,
                first_name=first_name,
                last_name=last_name,
                team_affiliation=team_affiliation
            )
            
            db.add(user)
            db.flush()  # Get the user ID
            
            # Create default preferences
            preferences = UserPreferences(
                user_id=user.id,
                theme='dark',
                language='en',
                notifications={
                    'email': True,
                    'push': True,
                    'analysis_complete': True,
                    'collaboration_invite': True,
                    'system_updates': False
                },
                accessibility_settings={
                    'high_contrast': False,
                    'large_text': False,
                    'screen_reader': False
                }
            )
            
            # Create default settings
            settings = UserSettings(
                user_id=user.id,
                privacy_settings={
                    'profile_visibility': 'private',
                    'analysis_visibility': 'private',
                    'show_email': False
                },
                data_sharing_settings={
                    'share_analytics': False,
                    'share_improvements': True
                },
                api_settings={
                    'rate_limit': 1000,
                    'api_key_enabled': False
                }
            )
            
            db.add(preferences)
            db.add(settings)
            db.commit()
            
            # Generate tokens
            access_token = self.generate_access_token(str(user.id), user.email, user.role)
            refresh_token = self.generate_refresh_token(str(user.id))
            
            return {
                "user": {
                    "id": str(user.id),
                    "email": user.email,
                    "username": user.username,
                    "first_name": user.first_name,
                    "last_name": user.last_name,
                    "team_affiliation": user.team_affiliation,
                    "role": user.role,
                    "created_at": user.created_at.isoformat()
                },
                "access_token": access_token,
                "refresh_token": refresh_token,
                "token_type": "bearer"
            }
            
        except Exception as e:
            db.rollback()
            logger.error(f"Registration failed: {e}")
            raise
    
    def authenticate_user(self, db: Session, email: str, password: str) -> Optional[Dict[str, Any]]:
        """Authenticate user and return tokens"""
        try:
            user = db.query(User).filter(User.email == email).first()
            
            if not user or not self.verify_password(password, user.password_hash):
                return None
            
            if not user.is_active:
                raise ValueError("Account is deactivated")
            
            # Generate tokens
            access_token = self.generate_access_token(str(user.id), user.email, user.role)
            refresh_token = self.generate_refresh_token(str(user.id))
            
            # Update last login
            user.updated_at = datetime.utcnow()
            db.commit()
            
            return {
                "user": {
                    "id": str(user.id),
                    "email": user.email,
                    "username": user.username,
                    "first_name": user.first_name,
                    "last_name": user.last_name,
                    "team_affiliation": user.team_affiliation,
                    "role": user.role,
                    "avatar_url": user.avatar_url,
                    "created_at": user.created_at.isoformat()
                },
                "access_token": access_token,
                "refresh_token": refresh_token,
                "token_type": "bearer"
            }
            
        except Exception as e:
            logger.error(f"Authentication failed: {e}")
            raise
    
    def refresh_access_token(self, db: Session, refresh_token: str) -> Optional[Dict[str, Any]]:
        """Refresh access token using refresh token"""
        try:
            payload = self.verify_token(refresh_token, "refresh")
            if not payload:
                return None
            
            user_id = payload.get("sub")
            user = db.query(User).filter(User.id == user_id).first()
            
            if not user or not user.is_active:
                return None
            
            # Generate new access token
            access_token = self.generate_access_token(str(user.id), user.email, user.role)
            
            return {
                "access_token": access_token,
                "token_type": "bearer"
            }
            
        except Exception as e:
            logger.error(f"Token refresh failed: {e}")
            return None
    
    def get_user_by_id(self, db: Session, user_id: str) -> Optional[User]:
        """Get user by ID"""
        try:
            return db.query(User).filter(User.id == user_id).first()
        except Exception as e:
            logger.error(f"Failed to get user: {e}")
            return None
    
    def get_user_by_email(self, db: Session, email: str) -> Optional[User]:
        """Get user by email"""
        try:
            return db.query(User).filter(User.email == email).first()
        except Exception as e:
            logger.error(f"Failed to get user: {e}")
            return None
    
    def update_user_profile(self, db: Session, user_id: str, 
                           first_name: str = None, last_name: str = None,
                           team_affiliation: str = None, avatar_url: str = None) -> Optional[User]:
        """Update user profile"""
        try:
            user = db.query(User).filter(User.id == user_id).first()
            if not user:
                return None
            
            if first_name is not None:
                user.first_name = first_name
            if last_name is not None:
                user.last_name = last_name
            if team_affiliation is not None:
                user.team_affiliation = team_affiliation
            if avatar_url is not None:
                user.avatar_url = avatar_url
            
            user.updated_at = datetime.utcnow()
            db.commit()
            
            return user
            
        except Exception as e:
            db.rollback()
            logger.error(f"Profile update failed: {e}")
            return None
    
    def change_password(self, db: Session, user_id: str, old_password: str, new_password: str) -> bool:
        """Change user password"""
        try:
            user = db.query(User).filter(User.id == user_id).first()
            if not user:
                return False
            
            if not self.verify_password(old_password, user.password_hash):
                return False
            
            user.password_hash = self.hash_password(new_password)
            user.updated_at = datetime.utcnow()
            db.commit()
            
            return True
            
        except Exception as e:
            db.rollback()
            logger.error(f"Password change failed: {e}")
            return False
    
    def logout_user(self, db: Session, user_id: str) -> bool:
        """Logout user (invalidate refresh tokens)"""
        try:
            # In a production system, you would maintain a blacklist of tokens
            # For now, we'll just log the logout
            logger.info(f"User {user_id} logged out")
            return True
            
        except Exception as e:
            logger.error(f"Logout failed: {e}")
            return False

# Global auth service instance
auth_service = AuthService()
