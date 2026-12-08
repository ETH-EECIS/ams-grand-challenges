FROM ghcr.io/arcadia-1/circuit-bench-ihp-sg13g2-ngspice@sha256:9bce514e0772a72ac5db6c59b6de7de5fad40623bcc1b3571f35838018377463
ENV AMS_PDK=ihp_sg13g2 AMS_WORK=/tmp/ams-runs AMS_WORKERS=4
RUN id -u agent >/dev/null 2>&1 || useradd -m -u 1000 -s /bin/bash agent
WORKDIR /app
COPY . /tmp/ams-src/
RUN mkdir -p /app/bench/out/ihp_sg13g2 \
    && cp /tmp/ams-src/bench/*.py /app/bench/ \
    && cp /tmp/ams-src/task-*/dut.sp /app/dut.sp \
    && cp /tmp/ams-src/task-*/dut.sp /app/baseline.sp \
    && python3 -c "import json,glob; d=json.load(open(glob.glob('/tmp/ams-src/task-*/task.json')[0])); json.dump({d['question']: d['baseline']}, open('/app/bench/out/ihp_sg13g2/baseline.json', 'w'), indent=1)" \
    && rm -rf /tmp/ams-src \
    && chown -R agent:agent /app
USER agent
CMD ["bash"]
