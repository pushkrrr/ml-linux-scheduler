# Makefile for eBPF Event Collector

# Compiler and flags
CC := gcc
CFLAGS := -Wall -Wextra -O2 -g
LDFLAGS := -lbpf -lelf -lz

# Directories
SRC_DIR := src
BUILD_DIR := build

# Source files
SOURCES := $(SRC_DIR)/collector.c $(SRC_DIR)/event_parser.c
HEADERS := $(SRC_DIR)/event_parser.h
TARGET := $(BUILD_DIR)/collector

# Default target
.PHONY: all
all: $(BUILD_DIR) $(TARGET)
	@echo "✓ Collector built successfully"

# Create build directory
$(BUILD_DIR):
	mkdir -p $(BUILD_DIR)

# Build collector
$(TARGET): $(SOURCES) $(HEADERS)
	@echo "Building collector..."
	$(CC) $(CFLAGS) $(SOURCES) -o $(TARGET) $(LDFLAGS)

# Clean build artifacts
.PHONY: clean
clean:
	rm -rf $(BUILD_DIR)
	@echo "✓ Cleaned build directory"

# Install dependencies (Ubuntu/Debian)
.PHONY: deps
deps:
	@echo "Installing dependencies..."
	sudo apt-get update
	sudo apt-get install -y \
		libbpf-dev \
		libelf-dev \
		zlib1g-dev \
		clang \
		llvm \
		linux-headers-$(shell uname -r)
	@echo "✓ Dependencies installed"

# Run collector (requires root)
.PHONY: run
run: all
	@echo "Running collector (requires root)..."
	sudo $(TARGET)

# Run collector with custom output
.PHONY: run-test
run-test: all
	@echo "Running collector for 30 seconds..."
	sudo $(TARGET) -o /tmp/test_events.csv -d 30

# Show help
.PHONY: help
help:
	@echo "Collector Makefile targets:"
	@echo "  all       - Build collector (default)"
	@echo "  clean     - Remove build artifacts"
	@echo "  deps      - Install build dependencies"
	@echo "  run       - Build and run collector"
	@echo "  run-test  - Run collector for 30 seconds"
	@echo "  help      - Show this help message"
