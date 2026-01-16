"""Data source adapters for batch import."""

from abc import ABC, abstractmethod
from typing import List, Dict, Optional
import csv
import pandas as pd
from src.utils.logger import get_logger

logger = get_logger(__name__)


class DataSourceAdapter(ABC):
    """Base class for data source adapters."""
    
    @abstractmethod
    def fetch_issues(self) -> List[Dict]:
        """Fetch list of sync issues/tasks from source."""
        pass
    
    @abstractmethod
    def update_issue_status(self, issue_id: str, status: str, message: str = None):
        """Update issue status in the source."""
        pass


class CSVAdapter(DataSourceAdapter):
    """CSV file adapter for batch operations."""
    
    def __init__(self, file_path: str):
        self.file_path = file_path
        self.issues_cache = []
    
    def fetch_issues(self) -> List[Dict]:
        """
        Read CSV file and return list of sync tasks.
        
        Expected CSV format:
        Task ID,Priority,Record ID,Source DB,Targeted DB,Action,Status,Result,Description
        
        Returns:
            List of issue dictionaries
        """
        issues = []
        
        try:
            with open(self.file_path, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                
                for row in reader:
                    # Skip completed tasks
                    status = row.get('Status', '').strip().lower()
                    if status in ['completed', 'done', 'closed']:
                        continue
                    
                    # Handle multiple IDs (comma-separated like "1001,1002,1003")
                    record_ids = row.get('Record ID', '').strip()
                    if ',' in record_ids:
                        id_list = [rid.strip() for rid in record_ids.split(',')]
                    else:
                        id_list = [record_ids]
                    
                    # Create separate issue for each record ID
                    for record_id in id_list:
                        if not record_id:
                            continue
                        
                        issues.append({
                            "issue_id": row.get('Task ID', '').strip(),
                            "priority": row.get('Priority', 'Medium').strip(),
                            "record_id": record_id,
                            "source_db": row.get('Source DB', '').strip(),
                            "targeted_db": row.get('Targeted DB', '').strip(),
                            "action": row.get('Action', '').strip(),
                            "status": row.get('Status', 'Pending').strip(),
                            "description": row.get('Description', '').strip()
                        })
            
            self.issues_cache = issues
            logger.info(f"✅ Loaded {len(issues)} tasks from CSV: {self.file_path}")
            return issues
            
        except Exception as e:
            logger.error(f"❌ Failed to read CSV file: {e}")
            raise
    
    def update_issue_status(self, issue_id: str, status: str, message: str = None):
        """Update issue status in CSV file."""
        try:
            # Read all rows
            rows = []
            with open(self.file_path, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                fieldnames = reader.fieldnames
                
                for row in reader:
                    if row.get('Task ID', '').strip() == issue_id:
                        row['Status'] = status
                        row['Result'] = message if message else status
                    rows.append(row)
            
            # Write back
            with open(self.file_path, 'w', encoding='utf-8', newline='') as f:
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerows(rows)
            
            logger.info(f"✅ Updated status for {issue_id}: {status}")
            
        except Exception as e:
            logger.error(f"❌ Failed to update CSV status: {e}")


class ExcelAdapter(DataSourceAdapter):
    """Excel file adapter for batch operations."""
    
    def __init__(self, file_path: str):
        self.file_path = file_path
        self.issues_cache = []
    
    def fetch_issues(self) -> List[Dict]:
        """
        Read Excel file and return list of sync tasks.
        
        Expected Excel format (same as CSV):
        Task ID | Priority | Record ID | Source DB | Targeted DB | Action | Status | Result | Description
        
        Returns:
            List of issue dictionaries
        """
        issues = []
        
        try:
            df = pd.read_excel(self.file_path)
            
            for _, row in df.iterrows():
                # Skip completed tasks
                status = str(row.get('Status', '')).strip().lower()
                if status in ['completed', 'done', 'closed']:
                    continue
                
                # Handle multiple IDs
                record_ids = str(row.get('Record ID', '')).strip()
                if ',' in record_ids:
                    id_list = [rid.strip() for rid in record_ids.split(',')]
                else:
                    id_list = [record_ids]
                
                # Create separate issue for each record ID
                for record_id in id_list:
                    if not record_id or record_id == 'nan':
                        continue
                    
                    issues.append({
                        "issue_id": str(row.get('Task ID', '')).strip(),
                        "priority": str(row.get('Priority', 'Medium')).strip(),
                        "record_id": record_id,
                        "source_db": str(row.get('Source DB', '')).strip(),
                        "targeted_db": str(row.get('Targeted DB', '')).strip(),
                        "action": str(row.get('Action', '')).strip(),
                        "status": str(row.get('Status', 'Pending')).strip(),
                        "description": str(row.get('Description', '')).strip()
                    })
            
            self.issues_cache = issues
            logger.info(f"✅ Loaded {len(issues)} tasks from Excel: {self.file_path}")
            return issues
            
        except Exception as e:
            logger.error(f"❌ Failed to read Excel file: {e}")
            raise
    
    def update_issue_status(self, issue_id: str, status: str, message: str = None):
        """Update issue status in Excel file."""
        try:
            df = pd.read_excel(self.file_path)
            
            # Update matching rows
            mask = df['Task ID'].astype(str).str.strip() == issue_id
            df.loc[mask, 'Status'] = status
            df.loc[mask, 'Result'] = message if message else status
            
            # Write back
            df.to_excel(self.file_path, index=False)
            
            logger.info(f"✅ Updated status for {issue_id}: {status}")
            
        except Exception as e:
            logger.error(f"❌ Failed to update Excel status: {e}")
