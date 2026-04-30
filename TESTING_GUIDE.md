# Testing Guide - PsicoSecretary

## Overview

This guide shows you how to test PsicoSecretary using the pytest infrastructure.

---

## 1. Running Tests

### Basic Commands

```bash
# Navigate to backend
cd backend

# Run all tests
pytest

# Run with verbose output
pytest -v

# Run with coverage
pytest --cov=app --cov-report=html

# Run specific test file
pytest tests/unit/models/test_models.py -v

# Run specific test function
pytest tests/unit/models/test_models.py::TestBaseIDModel::test_auto_id_generation -v

# Run by marker
pytest -m unit    # Unit tests only
pytest -m integration  # Integration tests only
```

### Coverage Report

```bash
# Generate HTML coverage report
pytest --cov=app --cov-report=html

# Open in browser
open htmlcov/index.html  # macOS
xdg-open htmlcov/index.html  # Linux
```

---

## 2. Test Structure

```
backend/tests/
├── conftest.py              # Global fixtures
├── unit/                    # Unit tests
│   ├── models/             # Model tests
│   ├── services/           # Service tests
│   └── agents/             # Agent tests
├── integration/             # Integration tests
│   └── api/                # API endpoint tests
├── e2e/                     # End-to-end tests
└── fixtures/                # Test data
```

---

## 3. Available Fixtures

### Authentication Fixtures

```python
def test_authenticated_endpoint(authenticated_client, mock_auth_token):
    # authenticated_client has valid auth header
    response = authenticated_client.get("/chat/")
    assert response.status_code == 200

def test_token_fixture(mock_auth_token):
    assert mock_auth_token == "test-token-12345"

def test_user_id_fixture(mock_user_id):
    assert mock_user_id == "test-user-123"
```

### Firebase Fixtures

```python
def test_firebase_mock(mock_firebase_service):
    # mock_firebase_service has mocked Firestore
    mock_firebase_service.create.assert_called_once()

def test_firestore_mock(mock_firestore_client):
    # Direct access to mocked Firestore client
    mock_firestore_client.collection.return_value.get.return_value = []
```

### AI/Agent Fixtures

```python
def test_agent_mock(mock_secretary):
    # mock_secretary has mocked RorschSecretary
    response = mock_secretary.get_response("Hello")
    assert "response" in response

def test_clinical_ai_mock(mock_clinical_ai):
    # mock_clinical_ai has mocked ClinicalAI
    mock_clinical_ai.generate_pre_report.assert_called_once()
```

### Data Builder Fixtures

```python
def test_patient_builder(patient_data_builder):
    patient = patient_data_builder(name="Test Patient")
    assert patient["name"] == "Test Patient"
    assert patient["psychologist_id"] == "test-tenant-456"

def test_appointment_builder(appointment_data_builder):
    appointment = appointment_data_builder(
        date="2024-01-15",
        hour="14:00"
    )
    assert appointment["date"] == "2024-01-15"
```

---

## 4. Writing Unit Tests

### Model Tests

```python
# tests/unit/models/test_patient.py
import pytest
from app.models.patient import Patient, PatientCreate


class TestPatientModel:
    """Test Patient model."""
    
    def test_patient_creation(self, mock_tenant_id):
        """Test creating a patient."""
        patient = Patient(
            psychologist_id=mock_tenant_id,
            name="Test Patient",
            phone="+5511999999999",
        )
        
        assert patient.id is not None
        assert patient.name == "Test Patient"
        assert patient.psychologist_id == mock_tenant_id
        assert patient.active is True
    
    def test_patient_cpf_validation(self, mock_tenant_id):
        """Test CPF validation."""
        # Valid CPF
        patient = Patient(
            psychologist_id=mock_tenant_id,
            name="Test",
            phone="+5511999999999",
            cpf="12345678909",
        )
        assert patient.cpf == "12345678909"
        
        # Invalid CPF should raise error
        with pytest.raises(ValueError, match="CPF inválido"):
            Patient(
                psychologist_id=mock_tenant_id,
                name="Test",
                phone="+5511999999999",
                cpf="12345678900",  # Invalid
            )
    
    def test_patient_payment_modality_default(self, mock_tenant_id):
        """Test default payment modality."""
        patient = Patient(
            psychologist_id=mock_tenant_id,
            name="Test",
            phone="+5511999999999",
        )
        
        assert patient.payment_modality == "por_sessao"
        assert patient.payment_timing == "depois"
```

### Service Tests

```python
# tests/unit/services/test_agno_knowledge.py
import pytest
from unittest.mock import MagicMock, patch
from app.services.agno_knowledge import AgnoKnowledgeService


class TestAgnoKnowledgeService:
    """Test Agno Knowledge Service."""
    
    @pytest.fixture
    def knowledge_service(self, mock_tenant_id):
        """Create knowledge service with mocked dependencies."""
        with patch('app.services.agno_knowledge.ChromaDb'):
            with patch('app.services.agno_knowledge.OpenAIEmbedder'):
                service = AgnoKnowledgeService(mock_tenant_id)
                yield service
    
    def test_search(self, knowledge_service):
        """Test knowledge search."""
        # Mock the search result
        knowledge_service.knowledge.search = MagicMock(return_value=[
            {"content": "Result 1", "score": 0.95},
            {"content": "Result 2", "score": 0.85},
        ])
        
        results = knowledge_service.search("depression", top_k=2)
        
        assert len(results) == 2
        assert results[0]["content"] == "Result 1"
        knowledge_service.knowledge.search.assert_called_once()
    
    def test_get_stats(self, knowledge_service):
        """Test getting knowledge base stats."""
        # Mock collection
        mock_collection = MagicMock()
        mock_collection.count.return_value = 100
        knowledge_service.vectordb.get_collection = MagicMock(return_value=mock_collection)
        
        stats = knowledge_service.get_stats()
        
        assert stats["document_count"] == 100
        assert stats["knowledge_base"] == "clinical_knowledge"
```

### Agent Tests

```python
# tests/unit/agents/test_scheduling_agent.py
import pytest
from unittest.mock import AsyncMock, MagicMock
from app.agents.specialized.scheduling import SchedulingAgent


class TestSchedulingAgent:
    """Test Scheduling Agent."""
    
    @pytest.fixture
    def scheduling_agent(self, mock_tenant_id):
        """Create scheduling agent with mocked tools."""
        with patch('app.agents.specialized.scheduling.SchedulerTools') as mock_tools:
            with patch('app.agents.specialized.scheduling.create_ai_model'):
                agent = SchedulingAgent(mock_tenant_id)
                yield agent
    
    @pytest.mark.asyncio
    async def test_run(self, scheduling_agent):
        """Test running the scheduling agent."""
        # Mock the agent run
        scheduling_agent.agent.run = AsyncMock(return_value=MagicMock(
            content="I found 3 appointments for tomorrow."
        ))
        
        response = await scheduling_agent.run("List appointments for tomorrow")
        
        assert "appointments" in response
        scheduling_agent.agent.run.assert_called_once()
    
    def test_get_tools(self, scheduling_agent):
        """Test getting agent tools."""
        tools = scheduling_agent.get_tools()
        assert len(tools) > 0
```

---

## 5. Writing Integration Tests

### API Endpoint Tests

```python
# tests/integration/api/test_chat.py
import pytest
from fastapi import status


class TestChatEndpoint:
    """Test chat API endpoints."""
    
    def test_chat_simple_message(self, authenticated_client, mock_firebase_service):
        """Test simple chat message."""
        response = authenticated_client.post(
            "/chat/",
            json={
                "message": "Hello",
                "tenant_id": "test-tenant"
            }
        )
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "response" in data
        assert "actions" in data
    
    def test_chat_crisis_detection(self, authenticated_client, mock_firebase_service):
        """Test crisis detection in chat."""
        response = authenticated_client.post(
            "/chat/",
            json={
                "message": "quero morrer",  # Crisis keyword
                "tenant_id": "test-tenant"
            }
        )
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["crisis_detected"] is True
        assert data["crisis_severity"] in ["high", "medium"]
        assert "CVV" in data["response"] or "188" in data["response"]
    
    def test_chat_unauthenticated(self, client):
        """Test unauthenticated access to chat."""
        response = client.post(
            "/chat/",
            json={"message": "Hello"}
        )
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
    
    def test_chat_empty_message(self, authenticated_client, mock_firebase_service):
        """Test empty message handling."""
        response = authenticated_client.post(
            "/chat/",
            json={"message": ""}
        )
        
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
```

### Financial API Tests

```python
# tests/integration/api/test_finance.py
import pytest
from fastapi import status
from datetime import datetime, timedelta


class TestFinanceEndpoints:
    """Test finance API endpoints."""
    
    def test_list_financial_records(self, authenticated_client, mock_firebase_service):
        """Test listing financial records."""
        response = authenticated_client.get("/finance/records/")
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "records" in data
    
    def test_create_financial_record(self, authenticated_client, mock_firebase_service):
        """Test creating financial record."""
        response = authenticated_client.post(
            "/finance/records/",
            json={
                "type": "receita",
                "amount": 200.00,
                "description": "Session payment",
                "patient_id": "patient-123",
            }
        )
        
        assert response.status_code == status.HTTP_201_CREATED
        data = response.json()
        assert data["amount"] == 200.00
        assert data["type"] == "receita"
    
    def test_get_financial_summary(self, authenticated_client, mock_firebase_service):
        """Test financial summary."""
        response = authenticated_client.get("/finance/records/summary/total")
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "total_revenue" in data
        assert "total_expense" in data
        assert "profit" in data
```

---

## 6. Writing E2E Tests

### Patient Journey Test

```python
# tests/e2e/test_patient_journey.py
import pytest
from fastapi import status


@pytest.mark.e2e
class TestPatientJourney:
    """Test complete patient management journey."""
    
    def test_complete_patient_flow(self, authenticated_client, mock_firebase_service):
        """Test creating patient, scheduling appointment, and adding note."""
        
        # Step 1: Create patient
        create_response = authenticated_client.post(
            "/patients/",
            json={
                "name": "John Doe",
                "phone": "+5511999999999",
                "email": "john@example.com",
            }
        )
        assert create_response.status_code == status.HTTP_201_CREATED
        patient_id = create_response.json()["id"]
        
        # Step 2: Schedule appointment
        appointment_response = authenticated_client.post(
            "/appointments/",
            json={
                "patient_id": patient_id,
                "date": "2024-01-15",
                "hour": "14:00",
            }
        )
        assert appointment_response.status_code == status.HTTP_201_CREATED
        
        # Step 3: Add evolution note
        note_response = authenticated_client.post(
            f"/patients/{patient_id}/evolution-notes/",
            json={
                "content": "Session notes...",
                "date": "2024-01-15",
            }
        )
        assert note_response.status_code == status.HTTP_201_CREATED
        
        # Step 4: Verify patient has note
        patient_response = authenticated_client.get(f"/patients/{patient_id}")
        assert patient_response.status_code == status.HTTP_200_OK
```

---

## 7. Test Best Practices

### Naming Conventions

```python
# Test classes
class TestPatientModel:  # Test + Subject
class TestChatEndpoint:  # Test + Subject

# Test functions
def test_patient_creation():  # test_action_subject
def test_chat_crisis_detection():  # test_action_subject
def test_financial_record_validation():  # test_action_subject
```

### Arrange-Act-Assert Pattern

```python
def test_patient_cpf_validation(self, mock_tenant_id):
    # Arrange
    valid_cpf = "12345678909"
    invalid_cpf = "12345678900"
    
    # Act
    patient = Patient(
        psychologist_id=mock_tenant_id,
        name="Test",
        phone="+5511999999999",
        cpf=valid_cpf,
    )
    
    # Assert
    assert patient.cpf == valid_cpf
    
    # Act & Assert for exception
    with pytest.raises(ValueError):
        Patient(
            psychologist_id=mock_tenant_id,
            name="Test",
            phone="+5511999999999",
            cpf=invalid_cpf,
        )
```

### Test Isolation

```python
# Good: Each test is independent
def test_create_patient(self):
    # Creates its own data
    patient = create_patient()
    assert patient.id is not None

def test_delete_patient(self):
    # Creates and deletes its own data
    patient = create_patient()
    delete_patient(patient.id)
    assert patient_is_deleted(patient.id)

# Bad: Tests depend on each other
def test_create_patient(self):
    global patient_id
    patient_id = create_patient().id

def test_delete_patient(self):
    # Depends on previous test
    delete_patient(patient_id)
```

---

## 8. Running Tests in CI/CD

### GitHub Actions Example

```yaml
# .github/workflows/tests.yml
name: Tests

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    
    steps:
      - uses: actions/checkout@v2
      
      - name: Set up Python
        uses: actions/setup-python@v2
        with:
          python-version: 3.10
      
      - name: Install dependencies
        run: |
          cd backend
          pip install poetry
          poetry install
      
      - name: Run tests
        run: |
          cd backend
          pytest --cov=app --cov-report=xml
      
      - name: Upload coverage
        uses: codecov/codecov-action@v2
        with:
          file: ./backend/coverage.xml
```

---

## 9. Test Coverage Goals

### Target Coverage

| Component | Target | Current |
|-----------|--------|---------|
| **Models** | 90% | Ready |
| **Services** | 80% | Ready |
| **Agents** | 75% | Ready |
| **API** | 70% | Ready |
| **Overall** | 70%+ | Ready |

### Check Coverage

```bash
# Run tests with coverage
pytest --cov=app --cov-report=term-missing

# See missing lines
pytest --cov=app --cov-report=term-missing:skip-covered
```

---

## 10. Quick Reference

### Common Test Patterns

**Test with fixture:**
```python
def test_with_fixture(mock_firebase_service):
    assert mock_firebase_service.create.called
```

**Test async function:**
```python
@pytest.mark.asyncio
async def test_async_function():
    result = await async_function()
    assert result is not None
```

**Test exception:**
```python
def test_exception():
    with pytest.raises(ValueError):
        function_that_raises()
```

**Test with mock:**
```python
@patch('module.function')
def test_with_mock(mock_function):
    mock_function.return_value = "mocked"
    result = function()
    assert result == "mocked"
```

---

## 11. Debugging Tests

### Verbose Output

```bash
# Show all test output
pytest -v -s

# Show local variables on failure
pytest -l

# Print statements in tests
pytest -s  # Disable output capturing
```

### Debug Specific Test

```bash
# Run single test with debug output
pytest tests/unit/models/test_models.py::TestBaseIDModel::test_auto_id_generation -v -s

# Stop on first failure
pytest -x

# Show traceback
pytest --tb=long
```

---

**Happy Testing! 🧪**
