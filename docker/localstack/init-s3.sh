#!/bin/bash
awslocal s3 mb s3://college-portal-uploads 2>/dev/null || true
awslocal s3api put-bucket-cors --bucket college-portal-uploads --cors-configuration '{
  "CORSRules": [{
    "AllowedHeaders": ["*"],
    "AllowedMethods": ["GET", "PUT", "POST", "DELETE", "HEAD"],
    "AllowedOrigins": ["*"],
    "ExposeHeaders": ["ETag"]
  }]
}'
echo "S3 bucket college-portal-uploads ready"
