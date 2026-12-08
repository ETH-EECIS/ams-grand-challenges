FROM ghcr.io/arcadia-1/circuit-bench-sky130-ngspice@sha256:ab4433f6ff4c26dd1730eddb663e5efe8fbb2a7832a637164d079655fa91fddc
ENV AMS_PDK=sky130 AMS_WORK=/tmp/ams-runs AMS_WORKERS=4
RUN mkdir -p /logs/verifier /app
WORKDIR /app
COPY . /tests/
RUN mkdir -p /opt/analog-arena && cp /tests/analog-arena/* /opt/analog-arena/ && chmod +x /opt/analog-arena/check_circuit.py
