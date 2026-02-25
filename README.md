🚂 Railway Crossing Control System
Real-time railway crossing simulation with Verilog core and web interface.

Features
Verilog state machine (8 states)

Web UI with train/car animations

Traffic lights, barrier, countdown

Emergency & maintenance modes

Quick Start
1. Install Requirements
Python:

bash
pip install flask flask-cors flask-socketio eventlet
Verilog (Icarus):

Ubuntu: sudo apt-get install iverilog

macOS: brew install icarus-verilog

Windows: Download from http://bleyer.org/icarus/

2. Run Server
bash
cd server
python final_server.py
3. Open Browser
text
http://localhost:5000
Project Structure
text
├── verilog/     # Hardware core
├── server/      # Python backend
└── web/         # Frontend UI
API
GET /api/state - Get status

POST /api/control - Send commands

License
MIT
