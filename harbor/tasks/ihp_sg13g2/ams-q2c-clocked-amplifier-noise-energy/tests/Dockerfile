FROM ghcr.io/arcadia-1/circuit-bench-ihp-sg13g2-ngspice@sha256:9bce514e0772a72ac5db6c59b6de7de5fad40623bcc1b3571f35838018377463
ENV AMS_PDK=ihp_sg13g2 AMS_WORK=/tmp/ams-runs AMS_WORKERS=4
RUN mkdir -p /logs/verifier /app
WORKDIR /app
COPY . /tests/
