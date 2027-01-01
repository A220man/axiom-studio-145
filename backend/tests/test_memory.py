import pytest
from httpx import AsyncClient, ASGITransport
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app.main import app


@pytest.mark.asyncio
async def test_create_memory():
    async with AsyncClient(base_url="http://test", transport=ASGITransport(app=app)) as client:
        response = await client.post(
            "/api/memory",
            json={
                "key": "user1",
                "value": {"name": "Alice", "age": 30},
                "tags": ["user", "profile"],
                "metadata": {"source": "signup"}
            }
        )
        assert response.status_code == 201
        data = response.json()
        assert data["key"] == "user1"
        assert data["value"] == {"name": "Alice", "age": 30}
        assert data["tags"] == ["user", "profile"]
        assert "id" in data
        assert "created_at" in data
        assert "updated_at" in data
        assert data["metadata"] == {"source": "signup"}


@pytest.mark.asyncio
async def test_list_memories():
    async with AsyncClient(base_url="http://test", transport=ASGITransport(app=app)) as client:
        # Create a skill first
        await client.post("/api/memory", json={
            "key": "test_key",
            "value": "test_value"
        })
        response = await client.get("/api/memory")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data["memories"], list)


@pytest.mark.asyncio
async def test_get_memory():
    async with AsyncClient(base_url="http://test", transport=ASGITransport(app=app)) as client:
        response = await client.post("/api/memory", json={
            "key": "get_test",
            "value": "test_value"
        })
        memory_id = response.json()["id"]
        
        response = await client.get(f"/api/memory/{memory_id}")
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == memory_id
        assert data["key"] == "get_test"


@pytest.mark.asyncio
async def test_get_memory_not_found():
    async with AsyncClient(base_url="http://test", transport=ASGITransport(app=app)) as client:
        response = await client.get("/api/memory/00000000-0000-0000-0000-000000000000")
        assert response.status_code == 404


@pytest.mark.asyncio
async def test_update_memory():
    async with AsyncClient(base_url="http://test", transport=ASGITransport(app=app)) as client:
        response = await client.post("/api/memory", json={
            "key": "update_test",
            "value": "original"
        })
        memory_id = response.json()["id"]
        
        response = await client.put(f"/api/memory/{memory_id}", json={
            "value": "updated"
        })
        assert response.status_code == 200
        data = response.json()
        assert data["value"] == "updated"
        assert data["key"] == "update_test"  # unchanged


@pytest.mark.asyncio
async def test_update_memory_not_found():
    async with AsyncClient(base_url="http://test", transport=ASGITransport(app=app)) as client:
        response = await client.put("/api/memory/00000000-0000-0000-0000-000000000000", json={
            "value": "Updated"
        })
        assert response.status_code == 404


@pytest.mark.asyncio
async def test_delete_memory():
    async with AsyncClient(base_url="http://test", transport=ASGITransport(app=app)) as client:
        response = await client.post("/api/memory", json={
            "key": "to_delete",
            "value": "will be deleted"
        })
        memory_id = response.json()["id"]
        
        response = await client.delete(f"/api/memory/{memory_id}")
        assert response.status_code == 204
        
        get_resp = await client.get(f"/api/memory/{memory_id}")
        assert get_resp.status_code == 404


@pytest.mark.asyncio
async def test_delete_memory_not_found():
    async with AsyncClient(base_url="http://test", transport=ASGITransport(app=app)) as client:
        response = await client.delete("/api/memory/00000000-0000-0000-0000-000000000000")
        assert response.status_code == 404


@pytest.mark.asyncio
async def test_cleanup_expired_memories():
    """Test that cleanup_memories removes expired memories based on TTL."""
    from app.api.memory import _memories, cleanup_memories
    from app.models.memory import Memory
    from datetime import datetime, timedelta, timezone
    import uuid
    
    # Clear existing memories
    _memories.clear()
    
    now = datetime.now(timezone.utc)
    
    # Memory with TTL that has expired (expiration time is 5 seconds ago)
    memory1_model = Memory(
        id=uuid.uuid4(),
        key="temp1",
        value="should expire",
        ttl=now - timedelta(seconds=5),  # expired 5 seconds ago
    )
    _memories[memory1_model.id] = memory1_model
    
    # Memory with no TTL - should always persist
    memory2_model = Memory(
        id=uuid.uuid4(),
        key="permanent",
        value="should persist",
    )
    _memories[memory2_model.id] = memory2_model
    
    # Memory with TTL that has also expired
    memory3_model = Memory(
        id=uuid.uuid4(),
        key="temp2",
        value="should also expire",
        ttl=now - timedelta(seconds=5),  # expired 5 seconds ago
    )
    _memories[memory3_model.id] = memory3_model
    
    # Before cleanup, we should have 3 memories
    assert len(_memories) == 3, f"Expected 3 before cleanup, got {len(_memories)}"
    
    # Run cleanup
    removed = cleanup_memories()
    
    # Should have removed 2 memories (memory1 and memory3 with expired TTL)
    # and kept 1 (memory2 with no TTL)
    assert removed == 2, f"Expected 2 removed, got {removed}"
    assert len(_memories) == 1, f"Expected 1 remaining, got {len(_memories)}"
    # The remaining one should be memory2 (no TTL)
    remaining_id = list(_memories.keys())[0]
    assert remaining_id == memory2_model.id



@pytest.mark.asyncio
async def test_get_memory_by_key():
    """Test getting a memory by its key field."""
    async with AsyncClient(base_url="http://test", transport=ASGITransport(app=app)) as client:
        # Create a memory with a specific key
        from app.models.memory import MemoryCreate
        memory = MemoryCreate(key="test_key_123", value="test_value_456")
        create_resp = await client.post("/api/memory", json=memory.model_dump())
        assert create_resp.status_code == 201
        created = create_resp.json()
        assert created["key"] == "test_key_123"

        # Retrieve by key
        get_resp = await client.get("/api/memory/by-key/test_key_123")
        assert get_resp.status_code == 200
        data = get_resp.json()
        assert data["key"] == "test_key_123"
        assert data["value"] == "test_value_456"


@pytest.mark.asyncio
async def test_get_memory_by_key_not_found():
    """Test getting a memory by a key that doesn't exist returns 404."""
    async with AsyncClient(base_url="http://test", transport=ASGITransport(app=app)) as client:
        response = await client.get("/api/memory/by-key/nonexistent_key")
        assert response.status_code == 404
