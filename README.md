# Enterprise Freight & Express Courier Dispatch System

A standalone logistics software system for volumetric package pricing, delivery vehicle payload distribution, milestone tracking, and fail-safe return protocols.

## Architecture
* `models.py`: Courier fleet, dimensional packages, tracking milestones, and vehicle types.
* `exceptions.py`: Payload limits, transit state machines, and delivery attempt errors.
* `services.py`: Volumetric shipping rate calculator and courier dispatch coordinator.
* `tests/`: Automated unit and logistics dispatch test suite.

## Quick Start
```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
pytest

