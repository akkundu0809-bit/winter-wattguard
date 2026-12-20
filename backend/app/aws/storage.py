import json
import logging
import uuid
from datetime import datetime, timezone
from typing import Dict, List
import boto3
from botocore.exceptions import BotoCoreError, ClientError

from app.config import settings
from app.models.schemas import RiskAlert

logger = logging.getLogger("wattguard.aws")


class CloudStorageAdapter:
    def __init__(self):
        self.local_reports: List[Dict] = []

    def get_status(self) -> Dict:
        return {
            "mode": settings.app_mode,
            "region": settings.aws_region,
            "dynamodb_table": settings.dynamodb_table_name if settings.app_mode == "AWS" else "Local In-Memory",
            "s3_bucket": settings.s3_bucket_name if settings.app_mode == "AWS" else "Local Archive",
            "bedrock_model": settings.bedrock_model_id if settings.app_mode == "AWS" else "Rule-Based Fallback",
        }

    def save_alert(self, alert: RiskAlert) -> bool:
        if settings.app_mode != "AWS":
            return True
        try:
            dynamodb = boto3.resource("dynamodb", region_name=settings.aws_region)
            table = dynamodb.Table(settings.dynamodb_table_name)
            table.put_item(
                Item={
                    "PK": f"CIRCUIT#{alert.circuit_id}",
                    "SK": f"ALERT#{alert.timestamp.isoformat()}#{alert.alert_id}",
                    "severity": alert.severity.value,
                    "triggering_rule": alert.triggering_rule,
                    "evidence": alert.evidence,
                    "status": alert.status,
                }
            )
            return True
        except (ClientError, BotoCoreError) as exc:
            logger.error("DynamoDB put_item failed: %s", exc)
            return False

    def save_what_if_report(self, report: Dict) -> Dict:
        record = {
            "report_id": f"RPT-{uuid.uuid4().hex[:8].upper()}",
            "saved_at": datetime.now(timezone.utc).isoformat(),
            "storage": "LOCAL_ARCHIVE",
            **report,
        }

        if settings.app_mode == "AWS":
            key = f"what-if/{report['circuit_id']}/{record['report_id']}.json"
            try:
                s3 = boto3.client("s3", region_name=settings.aws_region)
                s3.put_object(
                    Bucket=settings.s3_bucket_name,
                    Key=key,
                    Body=json.dumps(record, default=str),
                    ContentType="application/json",
                )
                record["storage"] = f"s3://{settings.s3_bucket_name}/{key}"
            except (ClientError, BotoCoreError) as exc:
                logger.error("S3 put_object failed: %s", exc)
                record["storage"] = "LOCAL_FALLBACK (S3 Error)"

        self.local_reports.insert(0, record)
        return record

    def list_reports(self, limit: int = 15) -> List[Dict]:
        return self.local_reports[:limit]


storage = CloudStorageAdapter()
