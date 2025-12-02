"""
Integration tests for Flask API endpoints.
Uses Flask test client and mocks Datastore operations.
"""
import pytest
from unittest.mock import Mock, MagicMock, patch
import json
import sys
import os

# Mock datastore before importing app
with patch('google.cloud.datastore.Client'):
    from app import app


@pytest.fixture
def client():
    """Create Flask test client."""
    app.config['TESTING'] = True
    with app.test_client() as c:
        yield c


class TestTimezoneEndpoints:
    """Test timezone API endpoints."""
    
    @patch('app.get_timezone')
    def test_get_timezone(self, mock_get, client):
        """Test GET /timezone/<key>."""
        mock_get.return_value = 'America/Los_Angeles'
        response = client.get('/timezone/team1')
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['timezone'] == 'America/Los_Angeles'
    
    @patch('app.set_timezone')
    @patch('app.pytz.all_timezones', ['America/Los_Angeles', 'Europe/London'])
    def test_post_timezone_valid(self, mock_set, client):
        """Test POST /timezone/<key> with valid timezone."""
        mock_set.return_value = 'Europe/London'
        
        response = client.post(
            '/timezone/team1',
            data=json.dumps({'timezone': 'Europe/London'}),
            content_type='application/json'
        )
        
        assert response.status_code == 201
        data = json.loads(response.data)
        assert data['timezone'] == 'Europe/London'
        assert data['key'] == 'team1'
    
    @patch('app.pytz.all_timezones', ['America/Los_Angeles', 'Europe/London'])
    def test_post_timezone_invalid(self, client):
        """Test POST /timezone/<key> with invalid timezone."""
        response = client.post(
            '/timezone/team1',
            data=json.dumps({'timezone': 'Invalid/Zone'}),
            content_type='application/json'
        )
        
        assert response.status_code == 400
        data = json.loads(response.data)
        assert 'error' in data
    
    @patch('app.get_all_timezones')
    def test_get_all_timezones(self, mock_get_all, client):
        """Test GET /timezones."""
        mock_get_all.return_value = [
            {'key': 'team1', 'timezone': 'America/Los_Angeles'},
            {'key': 'team2', 'timezone': 'Europe/London'}
        ]
        
        response = client.get('/timezones')
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert len(data['timezones']) == 2
        assert data['timezones'][0]['key'] == 'team1'


class TestWorkerEndpoints:
    """Test worker API endpoints."""
    
    @patch('app.get_workers')
    def test_get_workers(self, mock_get, client):
        """Test GET /workers."""
        mock_get.return_value = [
            {'id': 1, 'name': 'Alice'},
            {'id': 2, 'name': 'Bob'}
        ]
        
        response = client.get('/workers')
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert len(data) == 2
        assert data[0]['name'] == 'Alice'
    
    @patch('app.create_worker')
    def test_post_worker_valid(self, mock_create, client):
        """Test POST /workers with valid name."""
        mock_create.return_value = {'id': 1, 'name': 'Alice'}
        
        response = client.post(
            '/workers',
            data=json.dumps({'name': 'Alice'}),
            content_type='application/json'
        )
        
        assert response.status_code == 201
        data = json.loads(response.data)
        assert data['name'] == 'Alice'
        assert data['id'] == 1
    
    def test_post_worker_missing_name(self, client):
        """Test POST /workers without name."""
        response = client.post(
            '/workers',
            data=json.dumps({}),
            content_type='application/json'
        )
        
        assert response.status_code == 400
        data = json.loads(response.data)
        assert 'error' in data
    
    @patch('app.get_worker')
    def test_get_worker_detail(self, mock_get, client):
        """Test GET /workers/<id>."""
        mock_get.return_value = {'id': 1, 'name': 'Alice'}
        
        response = client.get('/workers/1')
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['name'] == 'Alice'
    
    @patch('app.get_worker')
    def test_get_worker_not_found(self, mock_get, client):
        """Test GET /workers/<id> when worker doesn't exist."""
        mock_get.return_value = None
        
        response = client.get('/workers/999')
        
        assert response.status_code == 404
        data = json.loads(response.data)
        assert 'error' in data
    
    @patch('app.update_worker')
    def test_put_worker_valid(self, mock_update, client):
        """Test PUT /workers/<id>."""
        mock_update.return_value = {'id': 1, 'name': 'Alice Updated'}
        
        response = client.put(
            '/workers/1',
            data=json.dumps({'name': 'Alice Updated'}),
            content_type='application/json'
        )
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['name'] == 'Alice Updated'
    
    @patch('app.delete_worker')
    def test_delete_worker(self, mock_delete, client):
        """Test DELETE /workers/<id>."""
        response = client.delete('/workers/1')
        
        assert response.status_code == 204
        mock_delete.assert_called_once_with(1)


class TestShiftEndpoints:
    """Test shift API endpoints."""
    
    @patch('app.get_shifts')
    def test_get_shifts(self, mock_get, client):
        """Test GET /shifts."""
        mock_get.return_value = [
            {'id': 1, 'worker_id': 10, 'start': '2025-12-02T09:00:00', 'end': '2025-12-02T17:00:00', 'duration_hours': 8.0}
        ]
        
        response = client.get('/shifts')
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert len(data) == 1
        assert data[0]['duration_hours'] == 8.0
    
    @patch('app.create_shift')
    @patch('app.pytz.all_timezones', ['America/Los_Angeles'])
    def test_post_shift_valid(self, mock_create, client):
        """Test POST /shifts with valid data."""
        mock_create.return_value = {
            'id': 1,
            'worker_id': 10,
            'start': '2025-12-02T09:00:00',
            'end': '2025-12-02T17:00:00',
            'duration_hours': 8.0
        }
        
        response = client.post(
            '/shifts',
            data=json.dumps({
                'worker_id': 10,
                'start': '2025-12-02T09:00:00',
                'end': '2025-12-02T17:00:00',
                'tz_str': 'America/Los_Angeles'
            }),
            content_type='application/json'
        )
        
        assert response.status_code == 201
        data = json.loads(response.data)
        assert data['worker_id'] == 10
        assert data['duration_hours'] == 8.0
    
    @patch('app.pytz.all_timezones', ['America/Los_Angeles'])
    def test_post_shift_missing_tz_str(self, client):
        """Test POST /shifts without tz_str."""
        response = client.post(
            '/shifts',
            data=json.dumps({
                'worker_id': 10,
                'start': '2025-12-02T09:00:00',
                'end': '2025-12-02T17:00:00'
            }),
            content_type='application/json'
        )
        
        assert response.status_code == 400
        data = json.loads(response.data)
        assert 'error' in data
    
    @patch('app.create_shift', side_effect=ValueError("Shift overlaps with existing shift."))
    @patch('app.pytz.all_timezones', ['America/Los_Angeles'])
    def test_post_shift_overlap(self, mock_create, client):
        """Test POST /shifts with overlapping shift."""
        response = client.post(
            '/shifts',
            data=json.dumps({
                'worker_id': 10,
                'start': '2025-12-02T15:00:00',
                'end': '2025-12-02T19:00:00',
                'tz_str': 'America/Los_Angeles'
            }),
            content_type='application/json'
        )
        
        assert response.status_code == 400
        data = json.loads(response.data)
        assert 'error' in data
    
    @patch('app.get_shift')
    def test_get_shift_detail(self, mock_get, client):
        """Test GET /shifts/<id>."""
        mock_get.return_value = {
            'id': 1,
            'worker_id': 10,
            'start': '2025-12-02T09:00:00',
            'end': '2025-12-02T17:00:00',
            'duration_hours': 8.0
        }
        
        response = client.get('/shifts/1')
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['duration_hours'] == 8.0
    
    @patch('app.get_shift')
    def test_get_shift_not_found(self, mock_get, client):
        """Test GET /shifts/<id> when shift doesn't exist."""
        mock_get.return_value = None
        
        response = client.get('/shifts/999')
        
        assert response.status_code == 404
        data = json.loads(response.data)
        assert 'error' in data
    
    @patch('app.update_shift')
    @patch('app.pytz.all_timezones', ['America/Los_Angeles'])
    def test_put_shift_valid(self, mock_update, client):
        """Test PUT /shifts/<id>."""
        mock_update.return_value = {
            'id': 1,
            'worker_id': 10,
            'start': '2025-12-02T10:00:00',
            'end': '2025-12-02T18:00:00',
            'duration_hours': 8.0
        }
        
        response = client.put(
            '/shifts/1',
            data=json.dumps({
                'start': '2025-12-02T10:00:00',
                'end': '2025-12-02T18:00:00',
                'tz_str': 'America/Los_Angeles'
            }),
            content_type='application/json'
        )
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['start'] == '2025-12-02T10:00:00'
    
    @patch('app.delete_shift')
    def test_delete_shift(self, mock_delete, client):
        """Test DELETE /shifts/<id>."""
        response = client.delete('/shifts/1')
        
        assert response.status_code == 204
        mock_delete.assert_called_once_with(1)


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
