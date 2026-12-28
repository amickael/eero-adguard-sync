#!/usr/bin/env python3

import sys
sys.path.insert(0, '.')

from eero_dns_sync.models.adguard.client_device import AdGuardClientDevice
from eero_dns_sync.client.adguard import AdGuardClient

# Create a test device to see what the payload looks like
device = AdGuardClientDevice(
    ids=['00:11:22:33:44:55'],
    name='Test Device', 
    tags=['tag1', 'tag2'],
    groups=[1, 2],
    use_global_settings=True,
    use_global_blocked_services=False
)

print("Device request_payload:")
payload = device.request_payload
print(payload)

print("\nFinal payload for update_client_device:")
final_payload = {"name": "Test Device", "data": payload}
print(final_payload)

# Let's also see what the original payload structure was
print("\nWhat we would have sent originally:")
print("{'name': 'Test Device', 'data': {'ids': ['00:11:22:33:44:55'], 'name': 'Test Device', 'tags': ['tag1', 'tag2'], 'groups': [1, 2], 'use_global_settings': True, 'use_global_blocked_services': False}}")