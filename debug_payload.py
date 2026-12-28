#!/usr/bin/env python3

import sys
sys.path.insert(0, '.')

from eero_dns_sync.models.adguard.client_device import AdGuardClientDevice

# Create a test device to see what the payload looks like
device = AdGuardClientDevice(
    ids=['00:11:22:33:44:55'],
    name='Test Device',
    tags=['tag1', 'tag2'],
    groups=[1, 2],
    use_global_settings=True,
    use_global_blocked_services=False
)

print("Device fields:")
print(f"ids: {device.ids}")
print(f"name: {device.name}") 
print(f"tags: {device.tags}")
print(f"groups: {device.groups}")
print(f"use_global_settings: {device.use_global_settings}")
print(f"use_global_blocked_services: {device.use_global_blocked_services}")

print("\nRequest payload:")
payload = device.request_payload
print(payload)

print("\nPayload type check:")
for key, value in payload.items():
    print(f"{key}: {type(value)} = {value}")