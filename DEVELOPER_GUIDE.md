# Extending PsicoSecretary - Developer Guide

## Overview

This guide shows you how to extend PsicoSecretary using the new modular architecture.

---

## 1. Adding New API Endpoints

### Example: Add a Reports Module

**Step 1: Create the module**

```python
# backend/app/api/reports.py
from fastapi import APIRouter, Depends, Query
from typing import List, Optional
from datetime import datetime

from app.services.auth import get_current_user, resolve_tenant_id
from app.services.firebase import firebase_service
from app.models.finance import FinancialRecord

router = APIRouter(prefix="/reports", tags=["reports"])


@router.get("/financial")
async def generate_financial_report(
    start_date: str,
    end_date: str,
    user=Depends(get_current_user),
):
    """Generate financial report for date range."""
    db = firebase_service.db
    tenant_id = resolve_tenant_id(user)
    
    # Query financial records
    records = db.collection("financial_records")\
        .where("psychologist_id", "==", tenant_id)\
        .where("date", ">=", start_date)\
        .where("date", "<=", end_date)\
        .get()
    
    # Calculate totals
    revenue = 0.0
    expenses = 0.0
    
    for doc in records:
        data = doc.to_dict()
        amount = data.get("amount", 0.0)
        if data.get("type") == "receita":
            revenue += amount
        else:
            expenses += amount
    
    return {
        "period": {"start": start_date, "end": end_date},
        "revenue": revenue,
        "expenses": expenses,
        "profit": revenue - expenses,
        "generated_at": datetime.now().isoformat(),
    }


@router.get("/appointments")
async def generate_appointments_report(
    month: int,
    year: int,
    user=Depends(get_current_user),
):
    """Generate appointments report for month."""
    # Implementation...
    pass
```

**Step 2: Register the router**

Edit `backend/app/api/__init__.py`:

```python
# Add import
from .reports import router as reports_router

# Add to __all__
__all__ = [
    # ... existing exports ...
    "reports_router",
]
```

Edit `backend/app/main.py`:

```python
# Add router include
from app.api.reports import router as reports_router

app.include_router(reports_router)
```

---

## 2. Creating New Specialized Agents

### Example: Add a Marketing Agent

**Step 1: Create the agent**

```python
# backend/app/agents/specialized/marketing.py
from typing import Optional, Dict, Any
from agno.agent import Agent
from app.services.ai_model_factory import create_ai_model


class MarketingAgent:
    """Agent specialized in marketing and patient engagement."""
    
    def __init__(self, tenant_id: str, model_id: Optional[str] = None):
        self.tenant_id = tenant_id
        self.model_id = model_id or "gpt-4o-mini"
        
        self.model = create_ai_model(
            model_id=self.model_id,
            provider="openai",
            raise_on_missing_key=True,
        )
        
        self.agent = Agent(
            name="MarketingSpecialist",
            model=self.model,
            instructions=[
                "You are a marketing specialist for a psychology practice.",
                "Help create patient engagement campaigns and content.",
                "",
                "CAPABILITIES:",
                "- Create social media content",
                "- Draft email campaigns",
                "- Suggest patient retention strategies",
                "- Generate educational content",
                "",
                "GUIDELINES:",
                "- Maintain professional, empathetic tone",
                "- Follow healthcare marketing regulations",
                "- Respect patient privacy (LGPD)",
                "- Focus on educational, value-driven content",
            ],
            description="Specialist in psychology practice marketing",
            markdown=True,
        )
    
    async def run(self, message: str) -> str:
        response = await self.agent.run(message)
        return response.content if hasattr(response, 'content') else str(response)
```

**Step 2: Register the agent**

Edit `backend/app/agents/specialized/__init__.py`:

```python
from .marketing import MarketingAgent

__all__ = [
    "SchedulingAgent",
    "PatientCareAgent",
    "FinanceAgent",
    "ClinicalAgent",
    "MarketingAgent",  # Add this
]
```

**Step 3: Add to orchestrator**

Edit `backend/app/agents/orchestrator.py`:

```python
from .specialized.marketing import MarketingAgent

class SecretaryOrchestrator:
    def __init__(self, tenant_id: str, model_id: Optional[str] = None):
        # ... existing agents ...
        self.marketing_agent = MarketingAgent(tenant_id, self.model_id)
        
        # Update team
        self.team = Team(
            name="SecretaryTeam",
            agents=[
                self.scheduling_agent.agent,
                self.patient_care_agent.agent,
                self.finance_agent.agent,
                self.clinical_agent.agent,
                self.marketing_agent.agent,  # Add this
            ],
            mode="routing",
        )
```

---

## 3. Adding New Pydantic Models

### Example: Add a Task Model

**Step 1: Create the model**

```python
# backend/app/models/tasks.py
from pydantic import BaseModel, Field, field_validator
from typing import Optional, List, Dict
from datetime import datetime, timezone
from .base import BaseIDModel


class TaskPriority:
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"


class TaskStatus:
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class Task(BaseIDModel):
    """Task model for practice management."""
    psychologist_id: str
    title: str
    description: str
    priority: str = TaskPriority.MEDIUM
    status: str = TaskStatus.PENDING
    due_date: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    assigned_to: Optional[str] = None
    related_patient_id: Optional[str] = None
    tags: List[str] = Field(default_factory=list)
    metadata: Dict = Field(default_factory=dict)
    
    @field_validator("priority")
    @classmethod
    def validate_priority(cls, v: str) -> str:
        valid = [TaskPriority.LOW, TaskPriority.MEDIUM, TaskPriority.HIGH, TaskPriority.URGENT]
        if v not in valid:
            raise ValueError(f"Priority must be one of: {valid}")
        return v
    
    @field_validator("status")
    @classmethod
    def validate_status(cls, v: str) -> str:
        valid = [TaskStatus.PENDING, TaskStatus.IN_PROGRESS, TaskStatus.COMPLETED, TaskStatus.CANCELLED]
        if v not in valid:
            raise ValueError(f"Status must be one of: {valid}")
        return v


class TaskCreate(BaseModel):
    """Create task DTO."""
    title: str
    description: str
    priority: str = TaskPriority.MEDIUM
    due_date: Optional[datetime] = None
    assigned_to: Optional[str] = None
    related_patient_id: Optional[str] = None
    tags: List[str] = Field(default_factory=list)
```

**Step 2: Export the model**

Edit `backend/app/models/__init__.py`:

```python
from .tasks import Task, TaskCreate, TaskPriority, TaskStatus

__all__ = [
    # ... existing exports ...
    "Task",
    "TaskCreate",
    "TaskPriority",
    "TaskStatus",
]
```

---

## 4. Creating New Agno Tools

### Example: Add Task Management Tools

```python
# backend/app/agents/task_tools.py
from typing import List
from datetime import datetime, timezone
from agno.tools import tool
from app.services.firebase import firebase_service


class TaskToolsFactory:
    def __init__(self, tenant_id: str):
        self.tenant_id = tenant_id
        self.db = firebase_service.db
    
    def get_task_tools(self) -> List:
        return [
            self._create_task_tool(),
            self._list_tasks_tool(),
            self._complete_task_tool(),
        ]
    
    def _create_task_tool(self):
        @tool
        def create_task(
            title: str,
            description: str,
            priority: str = "medium",
            due_date: Optional[str] = None,
        ) -> str:
            """
            Create a new task.
            
            Args:
                title: Task title
                description: Task description
                priority: low, medium, high, or urgent
                due_date: Due date in ISO format
            
            Returns:
                Task ID and confirmation
            """
            try:
                task_data = {
                    "psychologist_id": self.tenant_id,
                    "title": title,
                    "description": description,
                    "priority": priority,
                    "status": "pending",
                    "due_date": due_date,
                    "created_at": datetime.now(timezone.utc),
                }
                
                doc_ref = self.db.collection("tasks").document()
                doc_ref.set(task_data)
                
                return f"Task created successfully! ID: {doc_ref.id}"
            
            except Exception as e:
                return f"Error creating task: {str(e)}"
        
        return create_task
    
    def _list_tasks_tool(self):
        @tool
        def list_tasks(status: str = "pending") -> str:
            """
            List tasks by status.
            
            Args:
                status: pending, in_progress, completed, or cancelled
            
            Returns:
                JSON list of tasks
            """
            try:
                query = (
                    self.db.collection("tasks")
                    .where("psychologist_id", "==", self.tenant_id)
                    .where("status", "==", status)
                    .get()
                )
                
                tasks = []
                for doc in query:
                    data = doc.to_dict()
                    tasks.append({
                        "id": doc.id,
                        "title": data.get("title"),
                        "priority": data.get("priority"),
                        "due_date": data.get("due_date"),
                    })
                
                import json
                return json.dumps({
                    "status": status,
                    "count": len(tasks),
                    "tasks": tasks,
                })
            
            except Exception as e:
                return f"Error listing tasks: {str(e)}"
        
        return list_tasks
    
    def _complete_task_tool(self):
        @tool
        def complete_task(task_id: str) -> str:
            """
            Mark a task as completed.
            
            Args:
                task_id: Task ID to complete
            
            Returns:
                Confirmation message
            """
            try:
                doc_ref = self.db.collection("tasks").document(task_id)
                doc = doc_ref.get()
                
                if not doc.exists:
                    return "Error: Task not found"
                
                doc_ref.update({
                    "status": "completed",
                    "completed_at": datetime.now(timezone.utc),
                })
                
                return f"Task '{task_id}' marked as completed!"
            
            except Exception as e:
                return f"Error completing task: {str(e)}"
        
        return complete_task


# Convenience function
def get_task_tools(tenant_id: str) -> List:
    factory = TaskToolsFactory(tenant_id)
    return factory.get_task_tools()
```

---

## 5. Extending Agno Knowledge

### Example: Add Custom Document Collections

```python
# backend/app/services/knowledge_extensions.py
from app.services.agno_knowledge import AgnoKnowledgeService


class ClinicalKnowledgeExtensions:
    """Extended clinical knowledge operations."""
    
    def __init__(self, tenant_id: str):
        self.knowledge = AgnoKnowledgeService(tenant_id)
    
    def load_treatment_protocols(self, directory: str):
        """Load treatment protocol documents."""
        return self.knowledge.load_documents(
            directory=directory,
            file_types=['.pdf', '.md'],
        )
    
    def search_treatments(self, condition: str, top_k: int = 5):
        """Search for treatment protocols by condition."""
        return self.knowledge.search(
            query=f"treatment protocol for {condition}",
            top_k=top_k,
        )
    
    def load_crisis_intervention_guides(self, directory: str):
        """Load crisis intervention guides."""
        return self.knowledge.load_documents(
            directory=directory,
            file_types=['.pdf', '.txt'],
        )
    
    def search_crisis_protocols(self, crisis_type: str):
        """Search crisis intervention protocols."""
        return self.knowledge.search(
            query=f"crisis intervention {crisis_type}",
            top_k=3,
            filters={"type": "crisis_protocol"},
        )
```

---

## 6. Best Practices

### Code Organization

1. **Follow domain boundaries**
   - Keep related code together
   - Use clear module names
   - Document module purpose

2. **Use type hints**
   ```python
   def create_task(title: str, priority: str = "medium") -> Dict[str, Any]:
   ```

3. **Add docstrings**
   ```python
   def search_patients(name: str) -> str:
       """
       Search patients by name.
       
       Args:
           name: Patient name or partial name
       
       Returns:
           JSON string with matching patients
       """
   ```

### Error Handling

1. **Use the error framework**
   ```python
   from app.errors import DataNotFoundError, DataValidationError
   
   def get_patient(patient_id: str):
       doc = db.collection("patients").document(patient_id).get()
       if not doc.exists:
           raise DataNotFoundError("Patient", patient_id)
   ```

2. **Log errors appropriately**
   ```python
   import logging
   logger = logging.getLogger(__name__)
   
   try:
       # Operation
   except Exception as e:
       logger.error(f"Operation failed: {e}")
       raise
   ```

### Testing

1. **Write tests for new features**
   ```python
   def test_create_task():
       from app.agents.task_tools import get_task_tools
       tools = get_task_tools("test-tenant")
       assert len(tools) > 0
   ```

2. **Use fixtures**
   ```python
   def test_patient_search(mock_firebase_service):
       # Test implementation
   ```

---

## 7. Quick Reference

### Common Patterns

**Add new endpoint:**
1. Create module in `api/`
2. Define router with `@router.get/post/put/delete`
3. Register in `api/__init__.py`
4. Include in `main.py`

**Add new agent:**
1. Create in `agents/specialized/`
2. Follow existing agent pattern
3. Export in `specialized/__init__.py`
4. Add to orchestrator

**Add new model:**
1. Create in `models/` domain file
2. Inherit from `BaseIDModel` if needed
3. Export in `models/__init__.py`

**Add new tool:**
1. Use `@tool` decorator
2. Add clear docstring
3. Type hint all parameters
4. Return string or dict

---

## 8. Examples Repository

For more examples, check:
- `backend/app/api/admin/` - Admin endpoints
- `backend/app/agents/specialized/` - Specialized agents
- `backend/app/agents/agno_tools.py` - Tool examples
- `backend/app/models/` - Domain models

---

**Happy Coding! 🚀**
