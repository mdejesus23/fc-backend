"""
Unit tests for models.py functions using mocks for Datastore.
"""
import pytest
from unittest.mock import Mock, MagicMock, patch
from datetime import datetime
import pytz

# Mock the datastore client before importing models
with patch('google.cloud.datastore.Client'):
    import models


class TestTimezone:
    """Test timezone CRUD functions."""
    
    @patch('models.client')
    def test_set_timezone(self, mock_client):
        """Test storing a timezone under a key."""
        mock_entity = MagicMock()
        mock_client.key.return_value = 'mock_key'
        
        with patch('models.datastore.Entity', return_value=mock_entity):
            result = models.set_timezone('America/Los_Angeles', 'team1')
        
        assert result == 'America/Los_Angeles'
        mock_client.put.assert_called_once_with(mock_entity)
        mock_entity.update.assert_called_once_with({'value': 'America/Los_Angeles'})
    
    @patch('models.client')
    def test_get_timezone_exists(self, mock_client):
        """Test retrieving a timezone that exists."""
        mock_entity = {'value': 'Europe/London'}
        mock_client.get.return_value = mock_entity
        
        result = models.get_timezone('team1')
        assert result == 'Europe/London'
    
    @patch('models.client')
    def test_get_timezone_not_exists(self, mock_client):
        """Test retrieving a timezone that doesn't exist (returns UTC)."""
        mock_client.get.return_value = None
        
        result = models.get_timezone('nonexistent')
        assert result == 'UTC'
    
    @patch('models.client')
    def test_get_all_timezones(self, mock_client):
        """Test listing all stored timezones."""
        mock_e1 = MagicMock()
        mock_e1.key.name = 'team1'
        mock_e1.key.id = None
        mock_e1.__getitem__.side_effect = lambda k: 'America/Los_Angeles' if k == 'value' else None
        mock_e1.get.side_effect = lambda k: 'America/Los_Angeles' if k == 'value' else None
        
        mock_e2 = MagicMock()
        mock_e2.key.name = None
        mock_e2.key.id = 'team2'
        mock_e2.__getitem__.side_effect = lambda k: 'Europe/London' if k == 'value' else None
        mock_e2.get.side_effect = lambda k: 'Europe/London' if k == 'value' else None
        
        mock_query = MagicMock()
        mock_query.fetch.return_value = [mock_e1, mock_e2]
        mock_client.query.return_value = mock_query
        
        result = models.get_all_timezones()
        
        assert len(result) == 2
        assert result[0]['key'] == 'team1'
        assert result[0]['timezone'] == 'America/Los_Angeles'
        assert result[1]['key'] == 'team2'
        assert result[1]['timezone'] == 'Europe/London'


class TestWorker:
    """Test worker CRUD functions."""
    
    @patch('models.client')
    def test_create_worker(self, mock_client):
        """Test creating a worker."""
        mock_entity = MagicMock()
        mock_entity.key.id = 123
        mock_client.key.return_value = 'mock_key'
        
        with patch('models.datastore.Entity', return_value=mock_entity):
            with patch('builtins.dict', return_value={'name': 'Alice', 'id': 123}):
                result = models.create_worker('Alice')
        
        assert result['name'] == 'Alice'
        assert result['id'] == 123
        mock_client.put.assert_called_once()
    
    @patch('models.client')
    def test_get_workers(self, mock_client):
        """Test retrieving all workers."""
        mock_w1 = MagicMock()
        mock_w1.__getitem__.side_effect = lambda k: {'name': 'Alice'}.get(k)
        mock_w1.key.id = 1
        
        mock_w2 = MagicMock()
        mock_w2.__getitem__.side_effect = lambda k: {'name': 'Bob'}.get(k)
        mock_w2.key.id = 2
        
        mock_query = MagicMock()
        mock_query.fetch.return_value = [mock_w1, mock_w2]
        mock_client.query.return_value = mock_query
        
        result = models.get_workers()
        
        assert len(result) == 2
        assert result[0]['id'] == 1
        assert result[1]['id'] == 2
    
    @patch('models.client')
    def test_get_worker(self, mock_client):
        """Test retrieving a specific worker."""
        mock_entity = MagicMock()
        mock_entity.key.id = 123
        mock_entity.__iter__.return_value = iter([('name', 'Alice')])
        mock_client.get.return_value = mock_entity
        
        with patch('builtins.dict', return_value={'name': 'Alice', 'id': 123}):
            result = models.get_worker(123)
        
        assert result is not None
    
    @patch('models.client')
    def test_update_worker(self, mock_client):
        """Test updating a worker."""
        mock_entity = MagicMock()
        mock_entity.key.id = 123
        mock_client.get.return_value = mock_entity
        
        with patch('builtins.dict', return_value={'name': 'Alice Updated', 'id': 123}):
            result = models.update_worker(123, 'Alice Updated')
        
        assert result is not None
        mock_entity.__setitem__.assert_called()
        mock_client.put.assert_called()
    
    @patch('models.client')
    def test_delete_worker(self, mock_client):
        """Test deleting a worker."""
        models.delete_worker(123)
        mock_client.delete.assert_called_once()


class TestShift:
    """Test shift CRUD functions."""
    
    @patch('models.client')
    def test_create_shift_success(self, mock_client):
        """Test creating a valid shift."""
        mock_entity = MagicMock()
        mock_entity.key.id = 456
        mock_entity.__iter__.return_value = iter([('worker_id', 123), ('duration_hours', 8.0)])
        
        mock_client.key.return_value = 'mock_key'
        mock_query = MagicMock()
        mock_query.fetch.return_value = []  # No overlapping shifts
        mock_client.query.return_value = mock_query
        
        with patch('models.datastore.Entity', return_value=mock_entity):
            result = models.create_shift(
                worker_id=123,
                start_dt='2025-12-02T09:00:00',
                end_dt='2025-12-02T17:00:00',
                tz_str='America/Los_Angeles'
            )
        
        # Check that result contains expected data
        assert result['id'] == 456
        mock_client.put.assert_called_once()
        mock_entity.update.assert_called_once()
    
    @patch('models.client')
    def test_create_shift_exceeds_12_hours(self, mock_client):
        """Test creating a shift that exceeds 12 hours raises error."""
        mock_query = MagicMock()
        mock_query.fetch.return_value = []
        mock_client.query.return_value = mock_query
        
        with pytest.raises(ValueError, match="Shift cannot exceed 12 hours"):
            models.create_shift(
                worker_id=123,
                start_dt='2025-12-02T09:00:00',
                end_dt='2025-12-03T00:00:00',  # 15 hours
                tz_str='America/Los_Angeles'
            )
    
    @patch('models.client')
    def test_create_shift_overlap(self, mock_client):
        """Test creating a shift that overlaps with an existing one."""
        # Mock existing shift with timezone-aware datetimes
        tz = pytz.timezone('America/Los_Angeles')
        existing_start = tz.localize(datetime.fromisoformat('2025-12-02T09:00:00'))
        existing_end = tz.localize(datetime.fromisoformat('2025-12-02T17:00:00'))
        
        mock_existing = MagicMock()
        mock_existing.__getitem__.side_effect = lambda k: {
            'start': existing_start.isoformat(),
            'end': existing_end.isoformat()
        }.get(k)
        
        mock_query = MagicMock()
        mock_query.fetch.return_value = [mock_existing]
        mock_client.query.return_value = mock_query
        
        with pytest.raises(ValueError, match="Shift overlaps with existing shift"):
            models.create_shift(
                worker_id=123,
                start_dt='2025-12-02T15:00:00',
                end_dt='2025-12-02T19:00:00',
                tz_str='America/Los_Angeles'
            )
    
    @patch('models.client')
    def test_get_shifts(self, mock_client):
        """Test retrieving all shifts."""
        mock_s1 = MagicMock()
        mock_s1.key.id = 1
        mock_s1.__getitem__.side_effect = lambda k: {'worker_id': 10}.get(k)
        
        mock_query = MagicMock()
        mock_query.fetch.return_value = [mock_s1]
        mock_client.query.return_value = mock_query
        
        result = models.get_shifts()
        assert len(result) == 1
    
    @patch('models.client')
    def test_get_shift(self, mock_client):
        """Test retrieving a specific shift."""
        mock_entity = MagicMock()
        mock_entity.key.id = 456
        mock_entity.__getitem__.side_effect = lambda k: {'worker_id': 10}.get(k)
        mock_client.get.return_value = mock_entity
        
        with patch('builtins.dict', return_value={'worker_id': 10, 'id': 456}):
            result = models.get_shift(456)
        
        assert result is not None
    
    @patch('models.client')
    def test_delete_shift(self, mock_client):
        """Test deleting a shift."""
        models.delete_shift(456)
        mock_client.delete.assert_called_once()


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
