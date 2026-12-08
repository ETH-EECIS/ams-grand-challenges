FROM ghcr.io/arcadia-1/circuit-bench-gf180-ngspice@sha256:97eaed51395fdbcf7db592fa6ca65dbbc8b04217fb75806c80f5eff4aee3c242
ENV AMS_PDK=gf180 AMS_WORK=/tmp/ams-runs AMS_WORKERS=4
RUN mkdir -p /logs/verifier /app
WORKDIR /app
COPY . /tests/
