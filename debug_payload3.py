#!/usr/bin/env python3

import sys
sys.path.insert(0, '.')

from eero_dns_sync.models.adguard.client_device import AdGuardClientDevice

# Create a test device with different configurations to see if there's an issue
test_cases = [
    {
        'name': 'Basic case',
        'ids': ['00:11:22:33:44:55'],
        'name': 'Test Device', 
        'tags': ['tag1', 'tag2'],
        'groups': [1, 2],
        'use_global_settings': True,
        'use_global_blocked_services': False
    },
    {
        'name': 'Empty groups',
        'ids': ['00:11:22:33:44:55'],
        'name': 'Test Device Empty Groups', 
        'tags': [],
        'groups': [],
        'use_global_settings': True,
        'use_global_blocked_services': False
    },
    {
        'name': 'Single tag',
        'ids': ['00:11:22:33:44:55'],
        'name': 'Test Device Single Tag', 
        'tags': ['single_tag'],
        'groups': [1],
        'use_global_settings': True,
        'use_global_blocked_services': False
    },
    {
        'name': 'Boolean values as strings',
        'ids': ['00:11:22:33:44:55'],
        'name': 'Test Device Booleans', 
        'tags': [],
        'groups': [],
        'use_global_settings': "true",  # This might be the issue
        'use_global_blocked_services': "false"
    }
]

for i, case in enumerate(test_cases):
    print(f"\n=== Test Case {i+1}: {case['name']} ===")
    try:
        device = AdGuardClientDevice(**case)
        payload = device.request_payload
        print("Request payload:")
        for key, value in payload.items():
            print(f"  {key}: {type(value)} = {value}")
        
        final_payload = {"name": case['name'], "data": payload}
        print("Final payload for API call:")
        print(final_payload)
        
    except Exception as e:
        print(f"ERROR: {e}")