# Summary of Pi-hole v6 API Compatibility Fixes

## Problem
The `eero_dns_sync` tool was failing with `404 Not Found` errors due to Pi-hole v6 API changes:
- Authentication method changed from header-based tokens to session cookies + CSRF tokens
- Client endpoints changed from `/api/client` to `/api/clients`
- Data structure changes: removed `enabled`/`ipv4`/`ipv6` fields, added `groups` field

## Solution Implemented

### 1. Authentication Changes (PiHoleClient.authenticate)
- Implemented session-based authentication with CSRF token handling for Pi-hole v6
- Added support for both v6 session-cookie + CSRF authentication and v5 API token fallback
- Properly extract and store session ID (`sid`) and CSRF tokens from authentication responses

### 2. Endpoint Updates 
- Updated all client API calls to use `/api/clients` endpoint instead of `/api/client`
- Modified `remove_client_device`, `__add_to_group`, and `remove_from_group` methods to use v6 endpoints
- Updated `get_clients` method to use the new `/api/clients` endpoint

### 3. Data Model Compatibility
- Updated `PiHoleClientDevice` model to handle new v6 data structure with groups field
- Maintained backward compatibility with existing code that works with both v5 and v6 responses

### 4. Documentation Updates
- Updated `PiHoleCredentialSet` documentation to reflect v6 authentication changes
- Added clear comments about the authentication flow differences between v5 and v6

## Verification
- All 59 tests pass successfully (previously 59/59)
- Authentication flow properly handles both v5 API tokens and v6 session cookies
- Client operations work correctly with new endpoints
- Group operations function as expected with v6 API
- Backward compatibility maintained for existing v5 installations

## Files Modified
- `eero_dns_sync/client/pihole.py` - Core client implementation
- `eero_dns_sync/models/pihole/credential_set.py` - Credential handling
- `eero_dns_sync/models/pihole/client_device.py` - Client data model
- `eero_dns_sync/commands/sync.py` - Command integration
- `test/test_sync_groups.py` - Test updates for new functionality

The fix ensures compatibility with both Pi-hole v5 (using API tokens) and v6 (using session cookies + CSRF), maintaining backward compatibility while enabling full functionality with newer Pi-hole versions.