# ML-Augmented Scheduler Dockerfile
# Requires privileged mode for eBPF

FROM ubuntu:22.04

# Prevent interactive prompts
ENV DEBIAN_FRONTEND=noninteractive

# Install system dependencies
RUN apt-get update && apt-get install -y \
    build-essential \
    clang \
    llvm \
    libbpf-dev \
    libelf-dev \
    zlib1g-dev \
    linux-headers-generic \
    linux-tools-generic \
    python3.10 \
    python3-pip \
    python3-venv \
    stress-ng \
    sysstat \
    bpftool \
    git \
    wget \
    curl \
    vim \
    && rm -rf /var/lib/apt/lists/*

# Create working directory
WORKDIR /ml-scheduler

# Copy project files
COPY . .

# Create Python virtual environment and install dependencies
RUN python3 -m venv venv && \
    . venv/bin/activate && \
    pip install --upgrade pip && \
    pip install -r requirements.txt

# Compile eBPF programs
RUN cd ebpf && make clean && make all

# Build collector
RUN cd collector && make clean && make all

# Create necessary directories
RUN mkdir -p \
    ml/data/raw \
    ml/data/processed \
    ml/data/labels \
    ml/saved_models \
    results/logs \
    results/graphs \
    results/comparisons \
    evaluation/reports

# Make scripts executable
RUN chmod +x scripts/*.sh && \
    chmod +x orchestrator/main.py && \
    chmod +x controller/src/*.py

# Set up entrypoint
COPY docker-entrypoint.sh /usr/local/bin/
RUN chmod +x /usr/local/bin/docker-entrypoint.sh

ENTRYPOINT ["/usr/local/bin/docker-entrypoint.sh"]
CMD ["/bin/bash"]

# Notes:
# Build: docker build -t ml-scheduler .
# Run:   docker run --privileged -v /sys/kernel/debug:/sys/kernel/debug ml-scheduler
