"""
Security utilities for input validation and sanitization
"""
import re
import os
from typing import Tuple


class InputValidator:
    """Validates and sanitizes user inputs to prevent security vulnerabilities"""
    
    # AWS ARN pattern for IAM roles
    ARN_PATTERN = re.compile(r'^arn:aws:iam::\d{12}:role/.+$')
    
    # S3 bucket name rules (AWS specification)
    # - 3-63 characters
    # - lowercase letters, numbers, dots, hyphens
    # - must start/end with letter or number
    # - no consecutive dots
    # - not IP address format
    BUCKET_NAME_PATTERN = re.compile(r'^[a-z0-9][a-z0-9\.\-]{1,61}[a-z0-9]$')
    BUCKET_CONSECUTIVE_DOTS = re.compile(r'\.\.')
    BUCKET_IP_FORMAT = re.compile(r'^\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}$')
    
    @staticmethod
    def validate_role_arn(role_arn: str) -> Tuple[bool, str]:
        """
        Validate AWS IAM Role ARN format
        
        Args:
            role_arn: The IAM role ARN to validate
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        if not role_arn:
            return False, "Role ARN cannot be empty"
        
        if not isinstance(role_arn, str):
            return False, "Role ARN must be a string"
        
        # Trim whitespace
        role_arn = role_arn.strip()
        
        if not InputValidator.ARN_PATTERN.match(role_arn):
            return False, (
                "Invalid Role ARN format. Must follow pattern: "
                "arn:aws:iam::[account-id]:role/[role-name]"
            )
        
        return True, ""
    
    @staticmethod
    def validate_s3_bucket_name(bucket_name: str) -> Tuple[bool, str]:
        """
        Validate S3 bucket name according to AWS naming rules
        
        Args:
            bucket_name: The S3 bucket name to validate
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        if not bucket_name:
            return False, "Bucket name cannot be empty"
        
        if not isinstance(bucket_name, str):
            return False, "Bucket name must be a string"
        
        # Trim whitespace
        bucket_name = bucket_name.strip()
        
        # Check length
        if len(bucket_name) < 3 or len(bucket_name) > 63:
            return False, "Bucket name must be between 3 and 63 characters"
        
        # Check for consecutive dots
        if InputValidator.BUCKET_CONSECUTIVE_DOTS.search(bucket_name):
            return False, "Bucket name cannot contain consecutive dots"
        
        # Check if it looks like an IP address
        if InputValidator.BUCKET_IP_FORMAT.match(bucket_name):
            return False, "Bucket name cannot be formatted as an IP address"
        
        # Check overall pattern
        if not InputValidator.BUCKET_NAME_PATTERN.match(bucket_name):
            return False, (
                "Bucket name must contain only lowercase letters, numbers, "
                "dots, and hyphens, and must start and end with a letter or number"
            )
        
        return True, ""
    
    @staticmethod
    def sanitize_s3_prefix(prefix: str) -> Tuple[str, str]:
        """
        Sanitize S3 prefix to prevent path traversal attacks
        
        Args:
            prefix: The S3 prefix to sanitize
            
        Returns:
            Tuple of (sanitized_prefix, warning_message)
        """
        if not prefix:
            return "", ""
        
        if not isinstance(prefix, str):
            return "", "Invalid prefix type, using empty prefix"
        
        original_prefix = prefix
        warning = ""
        
        # Remove any absolute path attempts
        if prefix.startswith('/'):
            prefix = prefix.lstrip('/')
            warning = "Removed leading slashes from prefix"
        
        # Detect and remove path traversal attempts
        dangerous_patterns = ['../', '..\\', '..' + os.sep, '..']
        for pattern in dangerous_patterns:
            if pattern in prefix:
                # Remove all occurrences of path traversal patterns
                while pattern in prefix:
                    prefix = prefix.replace(pattern, '')
                warning = "Removed path traversal patterns from prefix"
        
        # Remove any null bytes
        if '\x00' in prefix:
            prefix = prefix.replace('\x00', '')
            warning = "Removed null bytes from prefix"
        
        # Ensure the prefix only contains safe characters
        # Allow: alphanumeric, dash, underscore, dot, forward slash
        safe_prefix = re.sub(r'[^a-zA-Z0-9\-_./]', '', prefix)
        if safe_prefix != prefix and not warning:
            warning = "Removed unsafe characters from prefix"
        
        prefix = safe_prefix
        
        # Log if modifications were made
        if prefix != original_prefix and not warning:
            warning = "Prefix was sanitized for security"
        
        return prefix, warning
    
    @staticmethod
    def validate_s3_uri(s3_uri: str) -> Tuple[bool, str]:
        """
        Validate S3 URI format
        
        Args:
            s3_uri: The S3 URI to validate (e.g., s3://bucket-name/key)
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        if not s3_uri:
            return False, "S3 URI cannot be empty"
        
        if not isinstance(s3_uri, str):
            return False, "S3 URI must be a string"
        
        # Trim whitespace
        s3_uri = s3_uri.strip()
        
        # Check if it starts with s3://
        if not s3_uri.startswith('s3://'):
            return False, "S3 URI must start with 's3://'"
        
        # Extract bucket and key
        uri_parts = s3_uri[5:].split('/', 1)
        if len(uri_parts) < 1:
            return False, "Invalid S3 URI format"
        
        bucket_name = uri_parts[0]
        
        # Validate bucket name
        is_valid, error_msg = InputValidator.validate_s3_bucket_name(bucket_name)
        if not is_valid:
            return False, f"Invalid bucket name in S3 URI: {error_msg}"
        
        return True, ""


class SecurityConfig:
    """Security configuration for the application"""
    
    # Server binding configuration
    # Default to localhost for security, can be overridden via environment variable
    SERVER_HOST = os.environ.get('GRADIO_SERVER_HOST', '127.0.0.1')
    SERVER_PORT = int(os.environ.get('GRADIO_SERVER_PORT', '7860'))
    
    # Validate server host is not exposing to all interfaces unless explicitly set
    @staticmethod
    def get_server_config() -> Tuple[str, int, str]:
        """
        Get secure server configuration with warning if exposed
        
        Returns:
            Tuple of (host, port, warning_message)
        """
        host = SecurityConfig.SERVER_HOST
        port = SecurityConfig.SERVER_PORT
        warning = ""
        
        # Check if server is exposed to all interfaces
        if host in ['0.0.0.0', '*']:
            warning = (
                "⚠️ WARNING: Server is configured to bind to 0.0.0.0 (all network interfaces). "
                "This exposes the service to your entire network. "
                "For local development, consider using 127.0.0.1. "
                "For external access, ensure proper network security controls are in place."
            )
        
        return host, port, warning
