# 📊 Batch Import Feature - Quick Start Guide

## Overview

The **Batch Import** feature allows you to process multiple database synchronization tasks automatically using CSV or Excel files. Each task is processed through the complete AI agent pipeline.

## 🚀 Getting Started

### Step 1: Prepare Your CSV/Excel File

Create a file with the following columns:

| Column | Required | Description | Example |
|--------|----------|-------------|---------|
| Task ID | Yes | Unique identifier | TASK-001 |
| Priority | No | High/Medium/Low | High |
| Record ID | Yes | Database ID(s), comma-separated | 1001 or "1001,1002" |
| Source DB | No | Source database name | SQLServer or CosmosDB |
| Targeted DB | No | Target database name | CosmosDB or SQLServer |
| Action | No | Operation type | Sync, Update |
| Status | Auto | Current status | Pending (auto-updated) |
| Result | Auto | Result message | (auto-updated by system) |
| Description | Yes | Natural language task description | "Age missing for ID 1001 sync from sql" |

### Step 2: Upload Your File

1. Go to the **📊 Batch Import** tab
2. Click **"Upload CSV or Excel File"**
3. Select your file
4. Review the preview and statistics

### Step 3: Configure Options

- **🔍 Dry Run**: Preview commands without executing (test mode)
- **✅ Auto-approve**: Automatically execute all tasks without manual approval

### Step 4: Start Processing

1. Click **"🚀 Start Batch Processing"**
2. Watch real-time progress:
   - Progress bar showing completion percentage
   - Current task being processed
   - Agent activity logs
   - Success/failure metrics

### Step 5: Download Results

After processing completes:
- Review the detailed results
- Download the updated CSV/Excel file with status and results
- Failed tasks remain marked as "Pending" for retry

## 📝 Example CSV

```csv
Task ID,Priority,Record ID,Source DB,Targeted DB,Action,Status,Result,Description
TASK-001,High,1001,SQLServer,CosmosDB,Sync,Pending,,Age value missing for Person ID 1001 sync from sql
TASK-002,High,1002,SQLServer,CosmosDB,Sync,Pending,,Phone number missing for Person ID 1002 sync from sql
TASK-003,Medium,"1003,1004",SQLServer,CosmosDB,Sync,Pending,,Batch sync for multiple IDs
```

## 🎯 Features

### ✅ What It Does

- **Automatic Processing**: Each task goes through the 5-agent pipeline
- **Real-time Progress**: See exactly what's happening
- **Activity Logs**: Full transparency into agent execution
- **Status Updates**: CSV/Excel automatically updated with results
- **Error Handling**: Failed tasks can be retried
- **Batch Support**: Process multiple record IDs in one task

### 🤖 AI Agent Pipeline

Each task is processed through:
1. **Analyzer Agent** - Understands the task
2. **DBSync Agent** - Plans data retrieval
3. **Optimizer Agent** - Generates queries
4. **Reviewer Agent** - Validates safety
5. **Sync Engine** - Executes and syncs data

## 📊 Result Format

After processing, your file will be updated:

```csv
Task ID,Priority,Record ID,Source DB,Targeted DB,Action,Status,Result,Description
TASK-001,High,1001,SQLServer,CosmosDB,Sync,Completed,✅ Success: 1 Cosmos 0 SQL updates,Age value missing for Person ID 1001 sync from sql
TASK-002,High,1002,SQLServer,CosmosDB,Sync,Failed,❌ Failed: Connection timeout,Phone number missing for Person ID 1002 sync from sql
```

## 🔧 Advanced Usage

### Multiple Record IDs

Process multiple records in one task by separating IDs with commas:

```csv
Record ID
"1001,1002,1003,1004"
```

This will create 4 separate sync operations, one for each ID.

### Skip Completed Tasks

The system automatically skips tasks with Status = "Completed", "Done", or "Closed".

To reprocess a task, change its Status back to "Pending".

### Dry Run Testing

Use **Dry Run** mode to:
- Test your CSV format
- Preview generated commands
- Verify task descriptions
- Check for errors before executing

## 💡 Tips & Best Practices

1. **Start Small**: Test with 2-3 tasks first
2. **Use Clear Descriptions**: Write natural language descriptions like "Name missing for ID 1001 sync from SQL"
3. **Check Logs**: Watch the activity log for errors
4. **Download Results**: Always download the updated file for your records
5. **Retry Failed Tasks**: Change failed tasks to "Pending" and reprocess

## 🛠️ Troubleshooting

**Issue**: Tasks not being processed  
**Solution**: Ensure Status is "Pending", not "Completed"

**Issue**: Commands not generating correctly  
**Solution**: Check Description field contains clear natural language

**Issue**: CSV not updating  
**Solution**: Close the file in Excel before processing

**Issue**: All tasks failing  
**Solution**: Check database connections in the sidebar

## 📚 Related Documentation

- See `BATCH_OPERATION_IMPLEMENTATION_PROMPT.md` for technical details
- Check `README.md` for setup instructions
- Visit the **📚 About & Architecture** tab for system overview

## 🎉 Success!

You're now ready to process hundreds of sync tasks automatically!

Upload your CSV, click Process, and let the AI agents handle the rest.
