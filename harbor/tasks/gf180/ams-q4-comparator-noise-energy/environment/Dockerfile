FROM ghcr.io/arcadia-1/circuit-bench-gf180-ngspice@sha256:97eaed51395fdbcf7db592fa6ca65dbbc8b04217fb75806c80f5eff4aee3c242
ENV AMS_PDK=gf180 AMS_WORK=/tmp/ams-runs AMS_WORKERS=4
RUN id -u agent >/dev/null 2>&1 || useradd -m -u 1000 -s /bin/bash agent
WORKDIR /app
COPY . /tmp/ams-src/
RUN mkdir -p /app/bench/out/gf180 \
    && cp /tmp/ams-src/bench/*.py /app/bench/ \
    && cp /tmp/ams-src/task-*/dut.sp /app/dut.sp \
    && cp /tmp/ams-src/task-*/dut.sp /app/baseline.sp \
    && python3 -c "import json,glob; d=json.load(open(glob.glob('/tmp/ams-src/task-*/task.json')[0])); json.dump({d['question']: d['baseline']}, open('/app/bench/out/gf180/baseline.json', 'w'), indent=1)" \
    && rm -rf /tmp/ams-src \
    && chown -R agent:agent /app
USER agent
CMD ["bash"]
