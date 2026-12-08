FROM ghcr.io/arcadia-1/circuit-bench-sky130-ngspice@sha256:ab4433f6ff4c26dd1730eddb663e5efe8fbb2a7832a637164d079655fa91fddc
ENV AMS_PDK=sky130 AMS_WORK=/tmp/ams-runs AMS_WORKERS=4
RUN id -u agent >/dev/null 2>&1 || useradd -m -u 1000 -s /bin/bash agent
WORKDIR /app
COPY . /tmp/ams-src/
RUN mkdir -p /opt/analog-arena && cp /tmp/ams-src/analog-arena/* /opt/analog-arena/ && chmod +x /opt/analog-arena/check_circuit.py && mkdir -p /app/bench/out/sky130 \
    && cp /tmp/ams-src/bench/*.py /app/bench/ \
    && cp /tmp/ams-src/task-*/dut.sp /app/dut.sp \
    && cp /tmp/ams-src/task-*/dut.sp /app/baseline.sp \
    && python3 -c "import json,glob; d=json.load(open(glob.glob('/tmp/ams-src/task-*/task.json')[0])); json.dump({d['question']: d['baseline']}, open('/app/bench/out/sky130/baseline.json', 'w'), indent=1)" \
    && rm -rf /tmp/ams-src \
    && chown -R agent:agent /app
USER agent
CMD ["bash"]
