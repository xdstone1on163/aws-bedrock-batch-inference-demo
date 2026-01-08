# Security Policy

## Overview

This document outlines security best practices and guidelines for deploying and using the AWS Bedrock Batch Inference Demo application.

## Reporting Security Issues

If you discover a security vulnerability, please report it by creating a GitHub issue or contacting the repository maintainers directly. Do not disclose security vulnerabilities publicly until they have been addressed.

## Security Features

### 1. Network Security

#### Server Binding Configuration

By default, the application binds to `127.0.0.1` (localhost) for security:

```bash
# Default: Secure local-only access
python app.py
```

To expose the service to your network, set the environment variable:

```bash
# For network access (use with caution)
export GRADIO_SERVER_HOST="0.0.0.0"
python app.py
```

**⚠️ Security Warning**: Binding to `0.0.0.0` exposes the service to all network interfaces. Only use this configuration when:
- Running behind a properly configured reverse proxy (nginx, Apache)
- Network access is restricted by firewall rules
- Authentication and authorization are implemented at the network level

**Recommended Production Setup**:
- Use a reverse proxy (nginx, Apache, Caddy) with TLS/SSL
- Implement authentication (OAuth2, SAML, etc.)
- Use firewall rules to restrict access
- Consider VPN or AWS VPC for internal access

### 2. Input Validation

The application implements strict input validation to prevent security vulnerabilities:

#### AWS IAM Role ARN Validation
- **Format**: `arn:aws:iam::[account-id]:role/[role-name]`
- **Pattern**: `^arn:aws:iam::\d{12}:role/.+$`
- Prevents injection of invalid or malicious role references

#### S3 Bucket Name Validation
Enforces AWS S3 bucket naming rules:
- 3-63 characters long
- Lowercase letters, numbers, dots, and hyphens only
- Must start and end with a letter or number
- No consecutive dots
- Cannot be formatted as an IP address

#### S3 Prefix Sanitization
Protects against path traversal attacks:
- Removes leading slashes
- Blocks `../`, `..\`, and similar patterns
- Removes null bytes
- Allows only safe characters: alphanumeric, dash, underscore, dot, forward slash

### 3. JSON State File Security

The application implements multiple layers of protection for job state persistence:

#### File Permission Management
- State files are created with owner-only read/write permissions (mode 0600)
- Automatic permission checks warn about insecure configurations
- Prevents unauthorized access to job information

#### Data Integrity Validation
- JSON structure validation before loading
- Graceful handling of malformed JSON
- Automatic backup of corrupted files
- Required field verification

### 4. Dependency Security

All dependencies are pinned to specific versions to prevent supply chain attacks:

```
gradio==4.44.0
boto3==1.35.36
pyyaml==6.0.2
python-dotenv==1.0.1
pandas==2.2.3
```

**Best Practice**: Regularly review and update dependencies for security patches:

```bash
# Check for security vulnerabilities
pip install safety
safety check -r requirements.txt

# Or use pip-audit
pip install pip-audit
pip-audit -r requirements.txt
```

## AWS IAM Security Best Practices

### Principle of Least Privilege

The IAM role used for batch inference should have minimal required permissions:

#### Minimum Required Permissions

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "BedrockBatchInference",
      "Effect": "Allow",
      "Action": [
        "bedrock:InvokeModel",
        "bedrock:InvokeModelWithResponseStream"
      ],
      "Resource": [
        "arn:aws:bedrock:*::foundation-model/*"
      ]
    },
    {
      "Sid": "S3InputBucketRead",
      "Effect": "Allow",
      "Action": [
        "s3:GetObject",
        "s3:ListBucket"
      ],
      "Resource": [
        "arn:aws:s3:::your-input-bucket",
        "arn:aws:s3:::your-input-bucket/*"
      ]
    },
    {
      "Sid": "S3OutputBucketWrite",
      "Effect": "Allow",
      "Action": [
        "s3:PutObject",
        "s3:PutObjectAcl"
      ],
      "Resource": [
        "arn:aws:s3:::your-output-bucket",
        "arn:aws:s3:::your-output-bucket/*"
      ]
    }
  ]
}
```

#### Trust Relationship

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": {
        "Service": "bedrock.amazonaws.com"
      },
      "Action": "sts:AssumeRole"
    }
  ]
}
```

### Additional IAM Security Recommendations

1. **Use Separate Buckets**: Use different S3 buckets for input and output to enforce read/write separation
2. **Enable S3 Bucket Versioning**: Protect against accidental deletion or modification
3. **Enable S3 Server-Side Encryption**: Encrypt data at rest
4. **Use VPC Endpoints**: Access S3 and Bedrock without traversing the public internet
5. **Enable CloudTrail**: Audit all API calls for security monitoring
6. **Rotate Credentials**: Regularly rotate AWS access keys if using programmatic access
7. **Use IAM Conditions**: Add condition keys to further restrict permissions based on time, IP, or MFA

## Secure Configuration Guidelines

### Environment Variables

Never commit sensitive information to version control. Use environment variables or AWS Secrets Manager:

```bash
# Example .env file (DO NOT COMMIT)
AWS_ACCESS_KEY_ID=your_access_key
AWS_SECRET_ACCESS_KEY=your_secret_key
AWS_DEFAULT_REGION=us-east-1
GRADIO_SERVER_HOST=127.0.0.1
GRADIO_SERVER_PORT=7860
```

Add `.env` to `.gitignore`:
```
.env
*.env.local
```

### Production Deployment Checklist

- [ ] Use HTTPS/TLS for all connections
- [ ] Implement authentication and authorization
- [ ] Run with least-privilege IAM roles
- [ ] Use private subnets and VPC endpoints where possible
- [ ] Enable logging and monitoring (CloudWatch, CloudTrail)
- [ ] Regular security audits and dependency updates
- [ ] Implement rate limiting and request throttling
- [ ] Use AWS WAF for additional protection
- [ ] Enable AWS GuardDuty for threat detection
- [ ] Implement backup and disaster recovery procedures

## Data Security

### Sensitive Data Handling

1. **Input Data**: Ensure input data does not contain sensitive personally identifiable information (PII) unless properly authorized and encrypted
2. **Output Data**: Store output in encrypted S3 buckets with appropriate access controls
3. **Logs**: Avoid logging sensitive data; implement log sanitization
4. **State Files**: The `job_states.json` file may contain job ARNs and bucket names; protect accordingly

### AWS Bedrock Data Privacy

Review AWS Bedrock's data privacy and compliance documentation:
- Data is not used to train Amazon's models
- Data processing occurs in the specified AWS region
- Comply with your organization's data governance policies

## Monitoring and Incident Response

### Security Monitoring

Enable and monitor the following AWS services:

1. **AWS CloudTrail**: Track all API calls
2. **AWS CloudWatch**: Monitor application logs and metrics
3. **AWS GuardDuty**: Detect threats and anomalous behavior
4. **AWS Config**: Track configuration changes
5. **VPC Flow Logs**: Monitor network traffic

### Incident Response

If you suspect a security incident:

1. **Isolate**: Immediately restrict network access if needed
2. **Preserve**: Collect logs and evidence
3. **Analyze**: Determine the scope and impact
4. **Remediate**: Apply fixes and security patches
5. **Review**: Conduct post-incident review and update procedures

## Compliance Considerations

Depending on your use case, you may need to comply with:

- **GDPR**: European data protection requirements
- **HIPAA**: Healthcare data privacy (US)
- **SOC 2**: Service organization controls
- **ISO 27001**: Information security management
- **PCI DSS**: Payment card data security

Consult with your legal and compliance teams to ensure proper controls are in place.

## Security Updates

This application's security features are periodically reviewed and updated. Check the repository for:

- Security patches in releases
- Updated dependency versions
- New security features and recommendations

## Additional Resources

- [AWS Security Best Practices](https://aws.amazon.com/security/security-resources/)
- [AWS Bedrock Security Documentation](https://docs.aws.amazon.com/bedrock/latest/userguide/security.html)
- [OWASP Top 10](https://owasp.org/www-project-top-ten/)
- [AWS IAM Best Practices](https://docs.aws.amazon.com/IAM/latest/UserGuide/best-practices.html)
- [S3 Security Best Practices](https://docs.aws.amazon.com/AmazonS3/latest/userguide/security-best-practices.html)

## Contact

For security questions or concerns, please contact the repository maintainers or create a GitHub issue.

---

**Last Updated**: 2024
**Review Frequency**: Quarterly or after significant security updates
