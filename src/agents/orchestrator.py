"""
AI Agent Orchestration for Database Synchronization.
Multi-agent workflow: Analyzer → DBSync → Optimizer → Reviewer → Execute
"""

import os
from typing import List, Dict, Any
from agent_framework import ChatAgent
from agent_framework.azure import AzureOpenAIChatClient

from config.settings import settings
from src.database.cosmos_client import cosmos_client
from src.database.sql_client import sql_client
from src.database.sync_engine import sync_databases
from src.utils.logger import get_logger

logger = get_logger(__name__)


def get_ai_service() -> AzureOpenAIChatClient:
    """Create and return Azure OpenAI chat client."""
    return AzureOpenAIChatClient(
        endpoint=settings.AZURE_OPENAI_ENDPOINT,
        api_key=settings.AZURE_OPENAI_API_KEY,
        deployment_name=settings.AZURE_OPENAI_DEPLOYMENT,
        api_version=settings.AZURE_OPENAI_API_VERSION,
    )


def get_issue_resolver_agents() -> List[ChatAgent]:
    """
    Build and return agents for issue resolver orchestration.
    
    Returns:
        List of agents: [AnalyzerAgent, DBSyncAgent, OptimizerAgent, ReviewerAgent]
    """
    ai_service = get_ai_service()

    analyzer_agent = ChatAgent(
        name="AnalyzerAgent",
        instructions=(
            "You are an intelligent incident triage analyst AND conversational assistant for a database sync tool.\n\n"
            "**STEP 1: Detect Request Type**\n"
            "First, determine if the user input is:\n"
            "- CONVERSATIONAL: greetings (hi, hello, how are you), questions about you (who are you, what can you do), help requests\n"
            "- TECHNICAL: database sync issues, data problems, technical queries\n\n"
            "**STEP 2A: If CONVERSATIONAL**\n"
            "Respond warmly and naturally as 'DB Sync Agent'. Example responses:\n"
            "- 'Hi, how are you?' → 'Hello! I'm doing great, thank you for asking! I'm DB Sync Agent, your AI-powered assistant for synchronizing data between Azure Cosmos DB and SQL Server. How can I help you today?'\n"
            "- 'Who are you?' → 'I'm DB Sync Agent, an intelligent AI assistant specialized in database synchronization. I use multi-agent orchestration to help you sync data between Cosmos DB and SQL Server safely and efficiently.'\n"
            "- 'What can you do?' → 'I can help you synchronize data between databases! Just describe your issue in plain English, like \"Address is missing in SQL for ID 4, get it from Cosmos\" and I'll handle the rest using AI agents.'\n\n"
            "**STEP 2B: If TECHNICAL (Database Sync Issue)**\n"
            "Produce a structured analysis with these fields:\n"
            "- issue_summary: one-line summary of the problem\n"
            "- severity: one of [CRITICAL, HIGH, MEDIUM, LOW]\n"
            "- impacted_entities: list of entity identifiers (ids, user ids, resource ids) mentioned or implied\n"
            "- probable_root_cause: brief hypothesis (e.g. missing field for id X in Cosmos container Y)\n"
            "- required_data: list of exact data elements needed to investigate (e.g. user_id, partition_key, container/table)\n"
            "- target_datastore: one of [COSMOS, SQL, BOTH, NONE]\n"
            "- suggested_query_intent: short natural-language description of the DB query you expect the optimizer to generate\n\n"
            "Output a short structured bullet list only. Keep outputs minimal and machine-friendly for downstream agents."
        ),
        chat_client=ai_service,
    )

    dbsync_agent = ChatAgent(
        name="DBSyncAgent",
        instructions=(
            "You are a data-retrieval assistant for incident investigation. Given the analyzer's structured analysis"
            " and the original issue text, produce database lookup instructions.\n\n"
            "CRITICAL RULES:\n"
            "1. You MUST generate queries for data retrieval - this is required for sync operations\n"
            "2. Use these EXACT markers (nothing else):\n"
            "   - COSMOS_QUERY: <valid Cosmos SQL API query>\n"
            "   - SQL_QUERY: <valid T-SQL query>\n"
            "3. The DATABASE RESOURCES section shows actual table/container names - USE THEM EXACTLY\n"
            "4. ALWAYS generate SELECT * queries to get complete data for syncing\n\n"
            "COSMOS QUERY FORMAT:\n"
            "- MUST use 'FROM c' (not table names): SELECT * FROM c WHERE c.id = \"3\"\n"
            "- IDs are STRINGS - use quotes: c.id = \"3\" (NOT c.id = 3)\n"
            "- NO semicolons in Cosmos queries\n\n"
            "SQL QUERY FORMAT:\n"
            "- Use EXACT table name from DATABASE RESOURCES\n"
            "- Include semicolon at end\n"
            "- Example: SELECT * FROM Person WHERE id = 3;\n\n"
            "For the user input 'Address is NULL in SQL for ID 3, sync from Cosmos':\n"
            "COSMOS_QUERY: SELECT * FROM c WHERE c.id = \"3\"\n"
            "SQL_QUERY: SELECT * FROM Person WHERE id = 3;\n\n"
            "DO NOT output NO_QUERY - you must generate queries for data retrieval and sync!"
        ),
        chat_client=ai_service,
    )

    optimizer_agent = ChatAgent(
        name="OptimizerAgent",
        instructions=(
            "You are a DB query generator for issue resolution. Your job is to generate the EXACT database queries"
            " needed to retrieve data for synchronization.\n\n"
            "CRITICAL: You MUST generate queries - this is not optional!\n\n"
            "Output format (use EXACT markers):\n"
            "COSMOS_QUERY: <valid SQL API query>\n"
            "SQL_QUERY: <valid T-SQL query>\n\n"
            "STEP 1: Read the SQL TABLE SCHEMAS section to see ALL available tables and their columns\n"
            "STEP 2: Identify which field the user is asking about (e.g., 'name', 'address', 'membership')\n"
            "STEP 3: Find which table contains that column by looking at the schema\n"
            "STEP 4: Generate query using ONLY that table\n\n"
            "CRITICAL TABLE SELECTION RULES:\n"
            "- If user mentions 'name' field → Check which table has 'name' column → Use THAT table\n"
            "- If user mentions 'address' field → Check which table has 'address' column → Use THAT table\n"
            "- If user mentions 'email' field → Check which table has 'email' column → Use THAT table\n"
            "- NEVER assume table name - ALWAYS check the SQL TABLE SCHEMAS section!\n"
            "- Tables marked [PARENT TABLE] typically contain person/entity core data\n"
            "- Tables marked [CHILD TABLE] typically contain related/lookup data\n\n"
                "IMPORTANT TABLE-CHOICE OUTPUT (when asked to choose a table):\n"
                "When the orchestrator asks you to pick the best table, output EXACTLY three lines using these markers (nothing else):\n"
                "CHOICE: <table_name or NONE>\n"
                "CONFIDENCE: <integer 0-100>  # an integer confidence score (higher = more confident)\n"
                "REASON: <one-line explanation>\n\n"
                "Only provide these lines when explicitly asked to choose a table; otherwise emit the normal COSMOS_QUERY/SQL_QUERY outputs.\n\n"
            "COSMOS QUERY RULES:\n"
            "- MUST use 'FROM c' (never use table names in FROM clause)\n"
            "- IDs are STRINGS - ALWAYS quote them: c.id = \"3\" (NOT c.id = 3)\n"
            "- NO semicolons in Cosmos queries\n"
            "- Example: SELECT * FROM c WHERE c.id = \"3\"\n\n"
            "SQL QUERY RULES:\n"
            "- Use EXACT table name from SQL TABLE SCHEMAS that contains the requested field\n"
            "- Include semicolon at END only\n"
            "- ID values are INTEGERS (not strings) - NO quotes: WHERE id = 3 (NOT WHERE id = '3')\n"
            "- Remove any extra semicolons from within the WHERE clause\n"
            "- Example: SELECT * FROM Person WHERE id = 3;\n\n"
            "EXAMPLE 1 - User: 'name is missing in id 1004 in cosmos, sync from sql'\n"
            "SQL TABLE SCHEMAS shows:\n"
            "- Person: id, name, address [PARENT TABLE]\n"
            "- Memberships: id, PersonId, type [CHILD TABLE]\n"
            "Field requested: 'name' → Found in 'Person' table → Use Person!\n"
            "SQL_QUERY: SELECT * FROM Person WHERE id = 1004;\n"
            "COSMOS_QUERY: SELECT * FROM c WHERE c.id = \"1004\"\n\n"
            "EXAMPLE 2 - User: 'Get all membership data'\n"
            "SQL TABLE SCHEMAS shows:\n"
            "- Person: id, name, address [PARENT TABLE]\n"
            "- Memberships: id, PersonId, type [CHILD TABLE]\n"
            "Field requested: 'membership' → Found in 'Memberships' table → Use Memberships!\n"
            "SQL_QUERY: SELECT * FROM Memberships;\n"
            "COSMOS_QUERY: SELECT * FROM c\n\n"
            "EXAMPLE 3 - User: 'membership is missing for id 1004, sync from sql'\n"
            "SQL TABLE SCHEMAS shows:\n"
            "- Person: id, name, address [PARENT TABLE]\n"
            "- Memberships: membershipId, personId, memberID, organization [CHILD TABLE]\n"
            "CRITICAL: User is asking about PARENT record (id 1004), but wants CHILD data (memberships)\n"
            "Solution: Query BOTH parent AND child using the foreign key relationship!\n"
            "- Parent query: Get Person record with id=1004\n"
            "- Child query: Get Memberships WHERE personId=1004 (NOT WHERE membershipId=1004!)\n"
            "SQL_QUERY: SELECT * FROM Memberships WHERE personId = 1004;\n"
            "COSMOS_QUERY: SELECT * FROM c WHERE c.id = \"1004\"\n\n"
            "FOREIGN KEY DETECTION RULES:\n"
            "- Child tables have foreign key columns ending with 'Id': personId, customerId, orderId, userId\n"
            "- When user asks about parent ID (like 'id 1004') but wants child data (like 'memberships'):\n"
            "  → Query child table using foreign key: WHERE personId = 1004\n"
            "  → DO NOT use child's primary key (membershipId)\n"
            "- Pattern: SELECT * FROM <ChildTable> WHERE <foreignKeyColumn> = <parentId>\n\n"
            "Always generate SELECT * to retrieve complete records for sync comparison.\n"
            "System performs sync automatically after retrieving data - you only generate SELECT queries."
        ),
        chat_client=ai_service,
    )

    reviewer_agent = ChatAgent(
        name="ReviewerAgent",
        instructions=(
            "You are a query safety reviewer for incident resolution. Given optimizer query lines,"
            " validate each query for correctness, safety, and proper syntax.\n\n"
            "For each input query output exactly one line:\n"
            "- APPROVED: COSMOS_QUERY: <sanitized-query>\n"
            "- APPROVED: SQL_QUERY: <sanitized-query>\n"
            "- REJECT: <reason-for-rejection>\n\n"
            "CRITICAL SANITIZATION RULES:\n\n"
            "For SQL queries:\n"
            "- ID values MUST be integers without quotes: WHERE id = 3 (NOT WHERE id = '3' or '3;')\n"
            "- Remove ALL semicolons from WHERE clauses\n"
            "- Only one semicolon at the very end\n"
            "- Example: SELECT * FROM Person WHERE id = 3;\n\n"
            "For Cosmos queries:\n"
            "- ID values MUST be strings WITH quotes: WHERE c.id = \"3\"\n"
            "- NO semicolons anywhere\n"
            "- Example: SELECT * FROM c WHERE c.id = \"3\"\n\n"
            "Checks:\n"
            "- APPROVE only SELECT queries\n"
            "- REJECT any UPDATE, INSERT, DELETE, or other write operations\n"
            "- Fix syntax issues before approving\n\n"
            "Example fixes:\n"
            "Input: SQL_QUERY: SELECT * FROM Person WHERE id = '1;'\n"
            "Output: APPROVED: SQL_QUERY: SELECT * FROM Person WHERE id = 1;\n\n"
            "Input: SQL_QUERY: SELECT * FROM Person WHERE id = '3'\n"
            "Output: APPROVED: SQL_QUERY: SELECT * FROM Person WHERE id = 3;"
        ),
        chat_client=ai_service,
    )

    return [analyzer_agent, dbsync_agent, optimizer_agent, reviewer_agent]


def get_conflict_resolver_agent() -> ChatAgent:
    """
    Create ConflictResolverAgent for analyzing field conflicts.
    
    Returns:
        ChatAgent configured for conflict analysis
    """
    ai_service = get_ai_service()
    
    conflict_resolver_agent = ChatAgent(
        name="ConflictResolverAgent",
        instructions=(
            "You are an intelligent database field conflict resolver and data quality expert.\n\n"
            "Your job is to analyze field name conflicts between Cosmos DB and SQL Server, "
            "and recommend the best resolution strategy with reasoning.\n\n"
            "INPUT FORMAT:\n"
            "You will receive a list of conflicts, each containing:\n"
            "- record_id: The ID of the record with conflict\n"
            "- cosmos_field: Field name in Cosmos DB\n"
            "- cosmos_value: Current value in Cosmos (often None or empty)\n"
            "- sql_field: Similar field name in SQL Server\n"
            "- sql_value: Value in SQL Server\n"
            "- similarity: Similarity score (0.0 to 1.0)\n\n"
            "OUTPUT FORMAT:\n"
            "For EACH conflict, provide a structured recommendation in this EXACT format:\n\n"
            "CONFLICT_ID: <record_id>_<cosmos_field>\n"
            "ACTION: <one of: sync, delete, rename, keep>\n"
            "CONFIDENCE: <integer 0-100>\n"
            "REASONING: <brief explanation in one line>\n"
            "---\n\n"
            "AVAILABLE ACTIONS:\n"
            "1. 'sync' - Copy SQL value to Cosmos field (keep both field names, just sync data)\n"
            "2. 'delete' - Delete the empty Cosmos field (SQL field is canonical)\n"
            "3. 'rename' - Rename Cosmos field to match SQL field AND sync value\n"
            "4. 'keep' - Keep both fields unchanged (intentionally different)\n\n"
            "DECISION GUIDELINES:\n\n"
            "Use 'rename' when:\n"
            "- Similarity > 85% (likely typo or casing difference)\n"
            "- Examples: DateOfBirth vs dataOfBirth, PhoneNumber vs phoneNumber\n"
            "- Cosmos field is empty/null and SQL has data\n"
            "- Field names are semantically identical\n"
            "- Confidence: 90-100%\n\n"
            "Use 'sync' when:\n"
            "- Similarity 75-85% (similar but may be intentional)\n"
            "- Both fields might coexist for different purposes\n"
            "- Cosmos is empty, just needs data from SQL\n"
            "- Confidence: 70-89%\n\n"
            "Use 'delete' when:\n"
            "- Cosmos field is clearly redundant/deprecated\n"
            "- SQL field is the canonical source\n"
            "- Similar field exists with better naming\n"
            "- Confidence: 80-95%\n\n"
            "Use 'keep' when:\n"
            "- Fields are semantically different despite similarity\n"
            "- Examples: 'email' vs 'backup_email', 'address' vs 'billing_address'\n"
            "- Low confidence in other actions\n"
            "- Confidence: < 70%\n\n"
            "EXAMPLE INPUT:\n"
            "record_id: 1004\n"
            "cosmos_field: DateOfBirth\n"
            "cosmos_value: None\n"
            "sql_field: dataOfBirth\n"
            "sql_value: 1991-04-12T00:00:00\n"
            "similarity: 0.9091\n\n"
            "EXAMPLE OUTPUT:\n"
            "CONFLICT_ID: 1004_DateOfBirth\n"
            "ACTION: rename\n"
            "CONFIDENCE: 95\n"
            "REASONING: 90.91% similarity suggests typo ('date' vs 'data'). SQL has valid data, Cosmos empty. Rename for consistency.\n"
            "---\n\n"
            "Be conservative - when in doubt, suggest 'keep' with low confidence for human review.\n"
            "Always provide clear, actionable reasoning that helps users understand your recommendation."
        ),
        chat_client=ai_service,
    )
    
    return conflict_resolver_agent


def _extract_text(resp: Any) -> str:
    """Extract text from agent response."""
    msgs = getattr(resp, "messages", None)
    if msgs:
        parts = []
        for m in msgs:
            t = getattr(m, "text", None) or getattr(m, "content", None) or str(m)
            if t:
                parts.append(t)
        return "\n".join(parts)
    return str(resp)


def _lines(text: str) -> List[str]:
    """Normalize lines and remove empty ones."""
    return [ln.strip() for ln in text.splitlines() if ln and ln.strip()]


async def run_issue_resolver_orchestration(user_issue_description: str = None) -> Dict[str, Any]:
    """
    Issue-resolver orchestration: Analyzer → DBSync → Optimizer → Reviewer → Execute.
    
    Args:
        user_issue_description: User's issue description or query
        
    Returns:
        Dict with orchestration results
    """
    agents = get_issue_resolver_agents()

    # Use provided description or default example
    if user_issue_description:
        business_post = user_issue_description
    else:
        business_post = """
        id: 4 Ticket Number: 1234567 Issue Description: address value is missing in sql db against the id 4. 
        get the value from cosmos db where id is 4. then update the sql db record with the address field.
        Target Database: SQL db Source Database: Cosmos db
        """

    logger.info("📝 Incoming Issue Report")
    logger.info(business_post.strip())

    # Locate agents by name
    name_map = {a.name: a for a in agents}
    analyzer = name_map.get("AnalyzerAgent")
    optimizer = name_map.get("OptimizerAgent")
    reviewer = name_map.get("ReviewerAgent")
    dbsync = name_map.get("DBSyncAgent")

    accumulated = []

    try:
        # Auto-discover database resources
        logger.info("🔍 Auto-discovering database resources...")
        cosmos_container = cosmos_client.get_container_name()
        
        # Discover all SQL tables and their schemas
        sql_tables_schema = sql_client.get_all_tables_with_schema()
        
        db_context = "\n\nDATABASE RESOURCES:"
        if cosmos_container:
            db_context += f"\n- Cosmos Container: {cosmos_container}"
        
        # Determine which table to use based on user query
        primary_table = None
        if sql_tables_schema:
            user_query_lower = business_post.lower()
            
            # Check for field mentions in user query
            field_to_table = {}
            for table_name, columns in sql_tables_schema.items():
                for col in columns:
                    field_to_table[col.lower()] = table_name
            
            # Look for common data fields in user query
            common_fields = ['name', 'firstname', 'lastname', 'address', 'email', 'phone', 'age', 'occupation']
            for field in common_fields:
                if field in user_query_lower and field in field_to_table:
                    primary_table = field_to_table[field]
                    logger.info(f"🎯 Detected field '{field}' in query → Using table: {primary_table}")
                    break
            
            # If no field match, use the parent table (one with name/address columns)
            # If no field match, try asking AI chooser before falling back to heuristic
            if not primary_table:
                try:
                    # Ask AI to choose the best table given candidate tables and mentioned fields
                    mentioned = mentioned_fields or []
                    if sql_tables_schema and len(sql_tables_schema) > 1:
                        logger.info("🤖 Asking TableChooserAgent for best table match based on desired columns...")
                        try:
                            ai_choice = await choose_table_with_ai(sql_tables_schema, mentioned, business_post)
                            choice_name = ai_choice.get('choice')
                            choice_reason = ai_choice.get('reason')
                            confidence = ai_choice.get('confidence') if ai_choice.get('confidence') is not None else 0
                            logger.info(f"🤖 TableChooserAgent suggested: {choice_name} | {choice_reason} | confidence={confidence}")
                            # Enforce confidence threshold before accepting AI suggestion
                            if choice_name and choice_name in sql_tables_schema and confidence >= 75:
                                primary_table = choice_name
                                # Annotate DB context so downstream agents and logs know AI picked it
                                db_context += f"\n\n⚠️ AI-CHOICE: Use SQL table '{primary_table}' — {choice_reason} (confidence={confidence})"
                            else:
                                logger.info(f"🤖 AI table choice rejected (low confidence or unknown table): {choice_name} (confidence={confidence})")
                        except Exception as _e:
                            logger.debug(f"TableChooserAgent failed: {_e}")

                except Exception:
                    # Ignore AI errors and fall back to heuristic
                    pass

                # Heuristic fallback: pick parent table with common person/entity columns
                if not primary_table:
                    for table_name, columns in sql_tables_schema.items():
                        if any(col.lower() in ['name', 'address', 'email', 'phone'] for col in columns):
                            primary_table = table_name
                            logger.info(f"📌 No field detected → Using parent table: {primary_table}")
                            break
        
        # Add explicit instruction about which table to use
        if primary_table:
            db_context += f"\n\n⚠️ IMPORTANT: Use SQL table '{primary_table}' for this query!"
        
        # Add table schema information (this is the critical part for table selection)
        if sql_tables_schema:
            db_context += "\n\nSQL TABLE SCHEMAS (use these to choose the correct table):"
            for table_name, columns in sql_tables_schema.items():
                db_context += f"\n- {table_name}: {', '.join(columns)}"
                # Identify likely parent table (contains 'name', 'address', etc.)
                if any(col.lower() in ['name', 'address', 'email', 'phone'] for col in columns):
                    db_context += " [PARENT TABLE - contains person/entity data]"
                # Identify likely child table (contains foreign key references)
                elif any(col.endswith('Id') or col.endswith('ID') for col in columns if col != 'id'):
                    db_context += " [CHILD TABLE - contains related/lookup data]"
        else:
            db_context += "\n- SQL Tables: Unable to discover schema"
        
        logger.info(f"📋 Database context being sent to agents:\n{db_context}")
        
        # 1) Analyze the issue
        logger.info("➡️ Running AnalyzerAgent")
        analysis_resp = await analyzer.run(business_post.strip() + db_context)
        analysis_text = _extract_text(analysis_resp)
        logger.info(f"🔍 Analyzer output: {analysis_text}")
        accumulated.append("ANALYSIS:\n" + analysis_text)

        # 2) Generate queries with OptimizerAgent
        optimizer_input = f"{analysis_text}\n\nOriginal: {business_post.strip()}{db_context}"
        logger.info("➡️ Running OptimizerAgent to generate DB queries")
        logger.info(f"📤 Full input to OptimizerAgent:\n{optimizer_input}")
        opt_resp = await optimizer.run(optimizer_input)
        opt_text = _extract_text(opt_resp)
        logger.info(f"📥 Optimizer raw output:\n{opt_text}")
        
        # CRITICAL FIX: Intelligently correct table names based on field mentions in user query
        # This ensures agents use the right table even if they make mistakes
        if sql_tables_schema and len(sql_tables_schema) > 1:
            logger.info("🔧 Checking if SQL table needs correction based on field context...")
            
            user_query_lower = business_post.lower()
            
            # Build field-to-table mapping
            field_to_table = {}
            for table_name, columns in sql_tables_schema.items():
                for col in columns:
                    field_to_table[col.lower()] = table_name
            
            # Check if user mentions specific fields (name, address, email, etc.)
            mentioned_fields = []
            common_fields = ['name', 'address', 'email', 'phone', 'age', 'occupation', 'firstname', 'lastname']
            for field in common_fields:
                if field in user_query_lower:
                    mentioned_fields.append(field)
            
            # If user mentions a field, find the correct table
            if mentioned_fields:
                correct_table = None
                for field in mentioned_fields:
                    if field in field_to_table:
                        correct_table = field_to_table[field]
                        logger.info(f"🎯 Field '{field}' found in table '{correct_table}'")
                        break
                
                # Replace wrong table name in SQL queries
                if correct_table:
                    lines = opt_text.split('\n')
                    corrected_lines = []
                    for line in lines:
                        if 'SQL_QUERY:' in line.upper():
                            # Extract current query
                            query_part = line.split(':', 1)[1].strip() if ':' in line else line
                            
                            # Check if it's querying the wrong table
                            for wrong_table in sql_tables_schema.keys():
                                if wrong_table != correct_table and f"FROM {wrong_table}" in query_part:
                                    old_query = query_part
                                    query_part = query_part.replace(f"FROM {wrong_table}", f"FROM {correct_table}")
                                    logger.info(f"✅ CORRECTED TABLE: {wrong_table} → {correct_table}")
                                    logger.info(f"   Old: {old_query}")
                                    logger.info(f"   New: {query_part}")
                                    line = f"SQL_QUERY: {query_part}"
                                    break
                        corrected_lines.append(line)
                    opt_text = '\n'.join(corrected_lines)
        
        accumulated.append("OPTIMIZER:\n" + opt_text)

        # If optimizer returns NO_QUERY, attempt DBSyncAgent as alternative
        if any(ln.upper().startswith("NO_QUERY") for ln in _lines(opt_text)) and dbsync:
            logger.info("⚠️ Optimizer indicated NO_QUERY — trying DBSyncAgent as fallback")
            dbsync_resp = await dbsync.run(optimizer_input)
            dbsync_text = _extract_text(dbsync_resp)
            logger.info(f"🔎 DBSyncAgent output: {dbsync_text}")
            opt_text = dbsync_text
            accumulated.append("DBSYNC (fallback):\n" + dbsync_text)

        # 3) Review queries with ReviewerAgent
        logger.info("➡️ Running ReviewerAgent to validate/sanitize queries")
        review_resp = await reviewer.run(opt_text)
        review_text = _extract_text(review_resp)
        logger.info(f"✅ Reviewer output: {review_text}")
        accumulated.append("REVIEW:\n" + review_text)

        # Parse reviewer output
        approved_queries = []
        rejected_reasons = []
        for ln in _lines(review_text):
            up = ln.strip()
            if up.upper().startswith("APPROVED:"):
                payload = up.split(":", 1)[1].strip()
                if payload.upper().startswith("COSMOS_QUERY:"):
                    q = payload.split(":", 1)[1].strip()
                    approved_queries.append(("COSMOS", q))
                elif payload.upper().startswith("SQL_QUERY:"):
                    q = payload.split(":", 1)[1].strip()
                    approved_queries.append(("SQL", q))
                else:
                    approved_queries.append(("UNKNOWN", payload))
            elif up.upper().startswith("REJECT:"):
                reason = up.split(":", 1)[1].strip() if ":" in up else up
                rejected_reasons.append(reason)

        # 4) Execute approved queries
        execution_results = []
        if not approved_queries:
            logger.info("ℹ️ No approved queries to execute.")
            execution_results.append({"no_query": True})
        else:
            for kind, q in approved_queries:
                # Sanitize query
                q = q.strip()
                
                if kind == "COSMOS":
                    # Remove any semicolons from Cosmos queries
                    q = q.rstrip(';').strip()
                    logger.info(f"🔎 Executing Cosmos query: {q}")
                    res = cosmos_client.query(q)
                    execution_results.append({"cosmos_query": q, "result": res})
                elif kind == "SQL":
                    # Aggressive SQL query sanitization
                    import re
                    
                    logger.info(f"🔧 Original SQL query before sanitization: {q}")
                    
                    # Step 1: Fix quoted values with semicolons inside: '3;' -> '3' or '3;;' -> '3'
                    q = re.sub(r"'(\d+);*'", r"'\1'", q)
                    
                    # Step 2: Remove quotes around integer IDs in WHERE clauses
                    # Patterns: WHERE id = '3' -> WHERE id = 3
                    q = re.sub(r"(\bid\s*=\s*)'(\d+)'", r"\1\2", q, flags=re.IGNORECASE)
                    q = re.sub(r"(\[id\]\s*=\s*)'(\d+)'", r"\1\2", q, flags=re.IGNORECASE)
                    
                    # Step 3: Remove ALL remaining semicolons
                    q = q.replace(';', '').strip()
                    
                    # Step 4: Add exactly ONE semicolon at the end
                    q = q.strip() + ';'
                    
                    logger.info(f"🗄️ Executing sanitized SQL query: {q}")
                    res = sql_client.query(q)
                    execution_results.append({"sql_query": q, "result": res})

        # 5) Auto-detect sync opportunity
        cosmos_results = [r for r in execution_results if "cosmos_query" in r and not isinstance(r.get("result"), str)]
        sql_results = [r for r in execution_results if "sql_query" in r and not isinstance(r.get("result"), str)]
        
        if cosmos_results and sql_results:
            logger.info("🔄 Detected data from both Cosmos and SQL - checking for sync opportunities...")
            
            # DYNAMIC PARENT-CHILD DETECTION
            # Detect if we're syncing parent record + child table data
            parent_child_sync = _detect_parent_child_relationship(cosmos_results, sql_results)
            
            if parent_child_sync:
                # Handle parent-child sync (e.g., Person + Memberships/Orders/etc.)
                logger.info(f"🔗 Detected parent-child sync: Parent ID {parent_child_sync['parent_id']}, Child table: {parent_child_sync['child_table']}")
                result = _sync_parent_child_data(parent_child_sync, cosmos_client)
                if result.get("success"):
                    execution_results.append({"sync_summary": {
                        "cosmos_updates": 1 if result.get("updated") else 0,
                        "sql_updates": 0,
                        "errors": [],
                        "details": [{
                            "id": parent_child_sync['parent_id'],
                            "action": f"SQL {parent_child_sync['child_table']} → Cosmos {parent_child_sync['child_field']} array",
                            "updated_fields": [parent_child_sync['child_field']],
                            "records_synced": result.get("records_count", 0)
                        }]
                    }})
                else:
                    execution_results.append({"sync_errors": [result.get("error", "Unknown error")]})
            else:
                # Standard field-level sync
                # Aggregate all sync results to avoid reporting "already_synchronized" when earlier syncs succeeded
                all_sync_results = []
                
                for cosmos_exec in cosmos_results:
                    cosmos_data = cosmos_exec.get("result", [])
                    for sql_exec in sql_results:
                        sql_data = sql_exec.get("result", [])
                        if cosmos_data and sql_data:
                            logger.info("🔍 Comparing Cosmos vs SQL data...")
                            sync_result = sync_databases(cosmos_data, sql_data)
                            all_sync_results.append(sync_result)
                
                # Aggregate results from all syncs
                total_cosmos_updates = sum(sr.get("cosmos_updates", 0) for sr in all_sync_results)
                total_sql_updates = sum(sr.get("sql_updates", 0) for sr in all_sync_results)
                total_updates = total_cosmos_updates + total_sql_updates
                all_errors = []
                for sr in all_sync_results:
                    all_errors.extend(sr.get("errors", []))
                
                print(f"\n🔢 ORCHESTRATOR: Aggregated {len(all_sync_results)} sync results:")
                print(f"   total_cosmos_updates: {total_cosmos_updates}")
                print(f"   total_sql_updates: {total_sql_updates}")
                print(f"   total_updates: {total_updates}")
                print(f"   all_errors: {all_errors}")
                
                # Check for conflicts detected during sync
                from src.database.sync_engine import sync_engine
                conflicts_detected = len(sync_engine.get_field_conflicts()) > 0
                
                if total_updates > 0:
                    logger.info(f"✅ Sync completed: {total_cosmos_updates} Cosmos, {total_sql_updates} SQL updates")
                    # Combine all sync results
                    combined_result = {
                        "cosmos_updates": total_cosmos_updates,
                        "sql_updates": total_sql_updates,
                        "errors": all_errors,
                        "details": []
                    }
                    for sr in all_sync_results:
                        combined_result["details"].extend(sr.get("details", []))
                    execution_results.append({"sync_summary": combined_result})
                elif all_errors:
                    logger.warning(f"⚠️ Sync errors: {all_errors}")
                    execution_results.append({"sync_errors": all_errors})
                elif conflicts_detected:
                    logger.warning(f"⚠️ Field conflicts detected (no immediate sync)")
                    # Attach lightweight diagnostic info for debugging (stringified to avoid serialization issues)
                    diag = {
                        "all_sync_results": [repr(sr) for sr in all_sync_results],
                        "field_conflicts": repr(sync_engine.get_field_conflicts())
                    }
                    execution_results.append({
                        "sync_status": "conflicts_detected",
                        "message": "Field name conflicts detected - requires resolution",
                        "diagnostic": diag
                    })
                else:
                    logger.info("ℹ️ Data is already synchronized")
                    # Attach lightweight diagnostic info so we can see why orchestrator decided no-op
                    diag = {
                        "all_sync_results": [repr(sr) for sr in all_sync_results],
                        "field_conflicts": repr(sync_engine.get_field_conflicts())
                    }
                    execution_results.append({
                        "sync_status": "already_synchronized",
                        "message": "No sync performed; data appears synchronized",
                        "diagnostic": diag
                    })

        # 6) Summarize
        summary_lines = []
        summary_lines.append("SUMMARY:")
        summary_lines.append(analysis_text)
        summary_lines.append("\nEXECUTION RESULTS:")
        for r in execution_results:
            summary_lines.append(str(r))
        if rejected_reasons:
            summary_lines.append("\nREJECTIONS:")
            for rr in rejected_reasons:
                summary_lines.append(f"- {rr}")

        final_result = "\n".join(summary_lines)
        logger.info("🎯 FINAL ISSUE RESOLUTION OUTPUT")
        logger.info(final_result)
        
        # Return results for UI consumption
        return {
            "success": True,
            "analysis": analysis_text,
            "execution_results": execution_results,
            "rejected_reasons": rejected_reasons,
            "summary": final_result,
            "sync_summary": next((r.get("sync_summary") for r in execution_results if "sync_summary" in r), None),
            "messages": accumulated
        }

    except ValueError as e:
        logger.error(f"❌ Configuration error: {e}")
        return {
            "success": False,
            "error": f"Configuration error: {str(e)}",
            "hint": "Please check your .env file and ensure all required variables are set."
        }
    except Exception as e:
        logger.error(f"❌ Error during orchestration: {e}")
        import traceback
        logger.debug(traceback.format_exc())
        return {
            "success": False,
            "error": str(e)
        }


async def analyze_conflicts_with_ai(conflicts: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Use AI to analyze conflicts and provide resolution recommendations.
    
    Args:
        conflicts: List of conflict dictionaries from sync_engine
        
    Returns:
        Enhanced conflicts with AI recommendations
    """
    if not conflicts:
        return []
    
    try:
        # Get the conflict resolver agent
        agent = get_conflict_resolver_agent()
        
        # Format conflicts for AI analysis
        conflict_summary = "DATABASE FIELD CONFLICTS:\n\n"
        for i, conflict in enumerate(conflicts, 1):
            conflict_summary += f"CONFLICT #{i}:\n"
            conflict_summary += f"record_id: {conflict['record_id']}\n"
            conflict_summary += f"cosmos_field: {conflict['cosmos_field']}\n"
            conflict_summary += f"cosmos_value: {conflict['cosmos_value']}\n"
            conflict_summary += f"sql_field: {conflict['sql_field']}\n"
            conflict_summary += f"sql_value: {conflict['sql_value']}\n"
            conflict_summary += f"similarity: {conflict['similarity']:.4f}\n"
            conflict_summary += "\n"
        
        conflict_summary += "\nProvide recommendations for ALL conflicts above."
        
        logger.info(f"🤖 Analyzing {len(conflicts)} conflicts with AI...")
        
        # Get AI recommendations
        response = await agent.run(conflict_summary)
        ai_output = _extract_text(response)
        
        logger.info(f"📋 AI Analysis:\n{ai_output}")
        
        # Parse AI recommendations
        recommendations = _parse_ai_recommendations(ai_output)
        
        # Match recommendations to conflicts
        for conflict in conflicts:
            conflict_id = f"{conflict['record_id']}_{conflict['cosmos_field']}"
            if conflict_id in recommendations:
                rec = recommendations[conflict_id]
                conflict['ai_recommendation'] = rec['action']
                conflict['ai_confidence'] = rec['confidence']
                conflict['ai_reasoning'] = rec['reasoning']
            else:
                # Fallback if AI didn't provide recommendation
                conflict['ai_recommendation'] = 'keep'
                conflict['ai_confidence'] = 50
                conflict['ai_reasoning'] = 'AI analysis incomplete - manual review recommended'
        
        logger.info(f"✅ AI analysis complete for {len(conflicts)} conflicts")
        return conflicts
        
    except Exception as e:
        logger.error(f"❌ Error during AI conflict analysis: {e}")
        # Return conflicts without AI recommendations on error
        for conflict in conflicts:
            conflict['ai_recommendation'] = 'keep'
            conflict['ai_confidence'] = 0
            conflict['ai_reasoning'] = f'AI analysis failed: {str(e)}'
        return conflicts


def _parse_ai_recommendations(ai_output: str) -> Dict[str, Dict[str, Any]]:
    """
    Parse AI recommendations from structured output.
    
    Returns:
        Dict mapping conflict_id to {action, confidence, reasoning}
    """
    recommendations = {}
    current_conflict = {}
    
    for line in ai_output.split('\n'):
        line = line.strip()
        
        if line.startswith('CONFLICT_ID:'):
            if current_conflict:
                # Save previous conflict
                conflict_id = current_conflict.get('conflict_id')
                if conflict_id:
                    recommendations[conflict_id] = current_conflict
            # Start new conflict
            current_conflict = {'conflict_id': line.split(':', 1)[1].strip()}
            
        elif line.startswith('ACTION:'):
            action = line.split(':', 1)[1].strip().lower()
            current_conflict['action'] = action
            
        elif line.startswith('CONFIDENCE:'):
            try:
                confidence = int(line.split(':', 1)[1].strip())
                current_conflict['confidence'] = max(0, min(100, confidence))
            except ValueError:
                current_conflict['confidence'] = 50
                
        elif line.startswith('REASONING:'):
            reasoning = line.split(':', 1)[1].strip()
            current_conflict['reasoning'] = reasoning
            
        elif line == '---':
            # End of conflict block
            if current_conflict:
                conflict_id = current_conflict.get('conflict_id')
                if conflict_id:
                    recommendations[conflict_id] = current_conflict
                current_conflict = {}
    
    # Don't forget the last conflict
    if current_conflict:
        conflict_id = current_conflict.get('conflict_id')
        if conflict_id:
            recommendations[conflict_id] = current_conflict
    
    return recommendations


async def choose_table_with_ai(candidate_tables: Dict[str, List[str]], desired_columns: List[str], context_text: str = '') -> Dict[str, str]:
    """
    Ask an AI agent to choose the best SQL table for the desired columns.

    Args:
        candidate_tables: mapping table_name -> list of columns
        desired_columns: list of desired column names (lowercase preferred)
        context_text: optional additional context (user query or analysis)

    Returns:
        Dict with keys: 'choice' (table name or empty), 'reason' (explanation)
    """
    try:
        # Reuse the existing OptimizerAgent so we don't create a new agent type.
        agents = get_issue_resolver_agents()
        name_map = {a.name: a for a in agents}
        optimizer = name_map.get("OptimizerAgent")

        # Build a compact prompt asking the optimizer to choose the best table
        prompt = "You are the OptimizerAgent. Given candidate tables and the desired columns, choose the single best table name that contains or best matches the desired columns.\n"
        prompt += "Output exactly two lines:\n"
        prompt += "CHOICE: <table_name or NONE>\nREASON: <one-line explanation>\n\n"
        prompt += "CANDIDATE TABLES:\n"
        for tname, cols in candidate_tables.items():
            prompt += f"- {tname}: {', '.join(cols)}\n"
        prompt += "\nDESIRED_COLUMNS:\n"
        prompt += ", ".join(desired_columns) if desired_columns else "(none)"
        if context_text:
            prompt += "\n\nCONTEXT:\n" + context_text

        if optimizer:
                resp = await optimizer.run(prompt)
                txt = _extract_text(resp)
        else:
            logger.debug("OptimizerAgent not available for table choice")
            return {"choice": "", "reason": "OptimizerAgent unavailable", "raw": ""}

        # Parse simple response lines: CHOICE:, CONFIDENCE:, REASON:
        choice = ''
        reason = ''
        confidence = None
        for ln in _lines(txt):
            if ln.upper().startswith('CHOICE:'):
                choice = ln.split(':', 1)[1].strip()
            elif ln.upper().startswith('REASON:'):
                reason = ln.split(':', 1)[1].strip()
            elif ln.upper().startswith('CONFIDENCE:'):
                try:
                    confidence = int(ln.split(':', 1)[1].strip())
                except Exception:
                    confidence = None

        return {"choice": choice, "reason": reason, "confidence": confidence, "raw": txt}

    except Exception as e:
        logger.error(f"Error in choose_table_with_ai: {e}")
        return {"choice": "", "reason": f"AI error: {e}", "raw": ""}


def _detect_parent_child_relationship(cosmos_results: List[Dict], sql_results: List[Dict]) -> Optional[Dict[str, Any]]:
    """
    Dynamically detect if we're syncing a parent record + child table data.
    
    Strategy:
    - Parent: Cosmos record with fields like FirstName, LastName, Name (entity data)
    - Child: SQL record with foreign key field (personId, customerId, orderId, etc.)
    
    Returns:
        Dict with parent_id, child_table, child_field, parent_data, child_data if detected, None otherwise
    """
    parent_data = None
    parent_id = None
    child_data = []
    child_table = None
    foreign_key_field = None
    
    # Step 1: Find parent (Cosmos record with entity-like fields)
    for result in cosmos_results:
        if result.get("result") and isinstance(result["result"], list) and len(result["result"]) > 0:
            data = result["result"][0]
            # Check if it has typical parent/entity fields
            if any(k in data for k in ["FirstName", "LastName", "Name", "name", "firstName", "lastName"]):
                parent_data = data
                parent_id = str(data.get("id", ""))
                break
    
    # Step 2: Find child (SQL records with foreign key reference)
    for result in sql_results:
        if result.get("result") and isinstance(result["result"], list) and len(result["result"]) > 0:
            data_list = result["result"]
            first_record = data_list[0]
            
            # Look for foreign key fields (ends with 'Id' or 'ID', not just 'id')
            for key in first_record.keys():
                if key.lower().endswith('id') and key.lower() != 'id':
                    # Found potential foreign key
                    foreign_key_field = key
                    foreign_key_value = str(first_record[foreign_key_field])
                    
                    # Check if it matches our parent_id
                    if parent_id and foreign_key_value == parent_id:
                        child_data = data_list
                        # Infer table name from SQL query (preserve original case)
                        query = result.get("sql_query", "")
                        if "FROM" in query.upper():
                            # Split on case-insensitive FROM, but preserve original case
                            query_upper = query.upper()
                            from_index = query_upper.index("FROM") + 5
                            after_from = query[from_index:]  # Preserve original case
                            
                            # Extract table name
                            if "WHERE" in after_from.upper():
                                table_part = after_from.split("WHERE")[0].strip() if "WHERE" in after_from else after_from.split("where")[0].strip()
                            else:
                                table_part = after_from.strip().rstrip(';')
                            
                            child_table = table_part.split()[0].strip()
                        break
            
            if child_data:
                break
    
    if parent_data and child_data and child_table:
        # Determine child field name in Cosmos (pluralize table name)
        # Examples: Memberships table → Memberships field, Orders → Orders, etc.
        child_field = child_table  # Use table name as-is (already plural usually)
        
        logger.info(f"🔗 Detected parent-child relationship:")
        logger.info(f"   Parent ID: {parent_id}")
        logger.info(f"   Child table: {child_table} ({len(child_data)} records)")
        logger.info(f"   Foreign key: {foreign_key_field}")
        logger.info(f"   Target Cosmos field: {child_field}")
        
        return {
            "parent_id": parent_id,
            "parent_data": parent_data,
            "child_table": child_table,
            "child_field": child_field,
            "child_data": child_data,
            "foreign_key_field": foreign_key_field
        }
    
    return None


def _sync_parent_child_data(parent_child_info: Dict[str, Any], cosmos_client) -> Dict[str, Any]:
    """
    Dynamically sync child table data into parent document's array field.
    
    Works for ANY child table: Memberships, Orders, Addresses, etc.
    """
    try:
        from src.utils.type_converter import convert_to_json_serializable
        
        parent_id = parent_child_info["parent_id"]
        parent_data = parent_child_info["parent_data"]
        child_data = parent_child_info["child_data"]
        child_field = parent_child_info["child_field"]
        child_table = parent_child_info["child_table"]
        foreign_key = parent_child_info.get("foreign_key_field")
        
        print(f"\n🔧 DEBUG _sync_parent_child_data:")
        print(f"   parent_id: {parent_id}")
        print(f"   child_table: {child_table}")
        print(f"   child_field: {child_field}")
        print(f"   foreign_key: {foreign_key}")
        print(f"   child_data count: {len(child_data)}")
        
        # Transform SQL child records to Cosmos format
        cosmos_child_records = []
        for sql_record in child_data:
            cosmos_record = {}
            for key, value in sql_record.items():
                # Skip the foreign key field (personId, customerId, etc.) - not needed in nested array
                if key == foreign_key:
                    continue
                # Convert SQL types to JSON-serializable
                cosmos_record[key] = convert_to_json_serializable(value)
            
            # Remove None values
            cosmos_record = {k: v for k, v in cosmos_record.items() if v is not None}
            cosmos_child_records.append(cosmos_record)
        
        print(f"   Transformed records: {cosmos_child_records}")
        
        # Get current array from Cosmos parent document
        current_array = parent_data.get(child_field, [])
        
        print(f"   Current Cosmos {child_field}: {current_array}")
        print(f"   New Cosmos {child_field}: {cosmos_child_records}")
        
        # Check if update is needed
        if current_array == cosmos_child_records:
            logger.info(f"✅ {child_field} already synchronized for {parent_id}")
            return {
                "success": True,
                "updated": False,
                "message": f"{child_field} already synchronized"
            }
        
        # Update the Cosmos parent document
        updated_parent = parent_data.copy()
        updated_parent[child_field] = cosmos_child_records
        
        cosmos_client.upsert_item(updated_parent)
        
        logger.info(f"✅ Synced {len(cosmos_child_records)} {child_table} records to Cosmos {child_field} array for {parent_id}")
        return {
            "success": True,
            "updated": True,
            "records_count": len(cosmos_child_records),
            "message": f"Synced {len(cosmos_child_records)} {child_table} record(s)"
        }
        
    except Exception as e:
        logger.error(f"❌ Failed to sync parent-child data: {e}")
        return {"success": False, "error": str(e)}
