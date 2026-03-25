Models

Device Table
Stores and monitors device

Energy Reading Table
- stores sensor values:
.voltage
.current
.power

Alert Table
- stores abnormal energy warnings

Serializers:

This converts Python data into JSON
Sensor device sends JSON data to backend

Views:

receives sensor data 
saves to database
checks power threshold
creates alert automatically