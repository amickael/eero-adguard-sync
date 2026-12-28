"""
Tests for AdGuard client functionality.
"""

import pytest
from unittest.mock import patch, ANY

from eero_dns_sync.client.adguard import AdGuardClient
from eero_dns_sync.models import AdGuardClientDevice


def test_adguard_update_client_device_fixes_400_errors():
    """
    Test that update_client_device no longer causes 400 errors by 
    using request_payload instead of merging params with device fields.
    """
    
    # Create a mock client
    client = AdGuardClient(server_ip="http://127.0.0.1:80")
    
    # Create a device with params that would cause 400 errors if included
    device = AdGuardClientDevice(
        ids=["00:11:22:33:44:55"],
        name="MyPhone",
        tags=["device_phone"],
        groups=[10],
        use_global_settings=True,
        use_global_blocked_services=True,
        params={
            "profile": "Iot",  # This field causes 400 errors - it's in the raw params
            "enabled": True,   # This field causes 400 errors  
            "ids": ["00:11:22:33:44:55"],
            "name": {"name": "MyPhone", "override": False},  # Nested name object - causes 400 errors
            "tags": ["device_phone"],
            "groups": [10],
            "use_global_settings": True,
            "use_global_blocked_services": True,
        }
    )
    
    # Mock the session to capture what gets sent
    with patch.object(client, 'session') as mock_session:
        mock_response = {"ok": True}
        mock_session.post.return_value.json.return_value = mock_response
        mock_session.post.return_value.raise_for_status.return_value = None
        
        # Call update_client_device (this is the method that was fixed)
        result = client.update_client_device("MyPhone", device)
        
        # Verify that post was called with correct endpoint
        mock_session.post.assert_called_once_with("control/clients/update", json=ANY)
        
        # Get the actual payload sent to AdGuard
        call_args = mock_session.post.call_args
        payload = call_args[1]['json']
        
        # The payload should be wrapped in "data" as expected by the update endpoint
        assert "data" in payload
        data = payload["data"]
        
        # Verify clean fields are present (these are the ones that should be sent)
        assert data["name"] == "MyPhone"
        assert data["tags"] == ["device_phone"]
        assert data["groups"] == [10]
        assert data["use_global_settings"] is True
        assert data["use_global_blocked_services"] is True
        
        # Verify that the raw params fields are NOT in the data (they were causing 400 errors)
        # Note: "profile" and "enabled" should not be in the request payload because 
        # they are in the device.params, not in the request payload
        assert "profile" not in data  # This was in params, not in the request payload
        assert "enabled" not in data  # This was in params, not in the request payload
        assert "name" not in data["name"]  # The nested name object should not be here


def test_adguard_add_client_device_payload():
    """Test that add_client_device sends clean payload without raw params."""
    
    client = AdGuardClient(server_ip="http://127.0.0.1:80")
    
    device = AdGuardClientDevice(
        ids=["00:11:22:33:44:55"],
        name="MyPhone",
        tags=["device_phone"],
        groups=[10],
        use_global_settings=True,
        use_global_blocked_services=True,
        params={
            "profile": "Iot",
            "enabled": True,
            "ids": ["00:11:22:33:44:55"],
            "name": {"name": "MyPhone", "override": False},
            "tags": ["device_phone"],
            "groups": [10],
        }
    )
    
    with patch.object(client, 'session') as mock_session:
        mock_response = {"ok": True}
        mock_session.post.return_value.json.return_value = mock_response
        mock_session.post.return_value.raise_for_status.return_value = None
        
        # Call add_client_device
        result = client.add_client_device(device)
        
        # Verify that post was called with correct endpoint
        mock_session.post.assert_called_once_with("control/clients/add", json=ANY)
        
        # Get the actual payload sent to AdGuard
        call_args = mock_session.post.call_args
        payload = call_args[1]['json']
        
        # Verify clean fields are present (params should be stripped out for add)
        assert payload["name"] == "MyPhone"
        assert payload["tags"] == ["device_phone"]
        assert payload["groups"] == [10]
        assert payload["use_global_settings"] is True
        assert payload["use_global_blocked_services"] is True
        
        # Verify that raw params fields like 'profile' and 'enabled' are NOT included
        assert "profile" not in payload  # This was in params, not in the request payload
        assert "enabled" not in payload  # This was in params, not in the request payload


if __name__ == "__main__":
    pytest.main([__file__, "-v"])