# AUTHLINEAGE — ENVIRONMENT SPECIFICATION

**System Architecture & Verified Baseline**:
- **Operating System**: Windows 11 Enterprise / Ubuntu 22.04 LTS / macOS Sonoma
- **Python Version**: Python 3.12+ (Tested on Python 3.14.6 and 3.12.3)
- **Node.js**: v20.18.0+
- **Vite**: v6.4.6
- **Database Engine**: SQLite 3.45.1+ (Built into standard Python runtime)
- **Git**: Git 2.40+
- **Docker**: Docker CLI 29.8.1 (Optional for container sandboxes; offline recipes provided)

### Resource Requirements:
- **Processor**: 4+ CPU cores (x86_64 or Apple Silicon ARM64)
- **Memory**: 8 GB RAM minimum (16 GB recommended)
- **Disk Space**: 2 GB free disk space
- **Network**: Completely offline execution supported; zero external network access required during test/benchmark execution.

