# CHANGELOG

## 2025-09-05 - Port Remapping Feature Added

### ✨ New Features
- **Arbitrary Port Remapping**: Any port on hijacked domains now forwards to mock server
  - Uses iptables rules inside mock server container
  - No need to predefine ports in Docker configuration
  - Examples: `test.invalid:1234`, `app.test:3000`, `fake.domain:7777` all work

### 🐛 Bug Fixes & Important Notes
- **Fixed `.local` domain issues**: 
  - `.local` domains are reserved for mDNS/Bonjour and may not resolve correctly
  - **Solution**: Use `.invalid`, `.test`, or `.example` domains instead
  - Updated all test scripts to use reliable domain names
- **Comprehensive test updates**:
  - `test_system_integration.py`: Changed `abc.local` → `app.test`
  - `run_e2e_tests.sh`: Updated domain lists and converted limitation test to success
  - `test_mock_responses.sh`: Updated all `.local` references to reliable domains
  - `realistic_e2e_tests.sh`: Updated architecture tests to reflect new capabilities
  - All E2E tests now consistently use domains that reliably trigger DNS hijacking

### 📚 Documentation Updates
- Added comprehensive "Port Remapping Feature" section to README
- Updated FAQ with domain name considerations
- Added troubleshooting notes for DNS resolution issues

### 🧪 Testing
- Updated E2E tests to avoid problematic `.local` domains
- Created new `test_port_remapping.sh` test suite
- All existing functionality preserved and working

### ⚙️ Technical Changes
- Modified `mock-server/Dockerfile` to include iptables
- Added `start-with-port-forwarding.sh` script for automatic port forwarding
- Simplified `docker-compose.yml` ports configuration
- Added required capabilities (`NET_ADMIN`, `NET_RAW`) for iptables

### 📝 Key Learnings
- Docker's internal DNS resolver can interfere with custom DNS configurations
- mDNS-reserved domains (`.local`) require special handling
- iptables-based port forwarding is more flexible than Docker port mapping for arbitrary ports

## Previous Versions
- See git history for earlier development milestones
