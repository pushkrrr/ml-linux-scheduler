# Makefile for eBPF scheduler tracing programs

# Compiler and flags
CLANG ?= clang
LLVM_STRIP ?= llvm-strip
ARCH := $(shell uname -m | sed 's/x86_64/x86/' | sed 's/aarch64/arm64/')

# Directories
SRC_DIR := src
BUILD_DIR := build
INCLUDE_DIR := include

# Kernel headers (use installed headers)
KERNEL_HEADERS := /usr/include
LIBBPF_HEADERS := /usr/include

# Compiler flags for eBPF
BPF_CFLAGS := -g -O2 -target bpf -D__TARGET_ARCH_$(ARCH) \
              -I$(INCLUDE_DIR) \
              -I$(KERNEL_HEADERS) \
              -I$(LIBBPF_HEADERS) \
              -Wall -Werror

# Source files
BPF_SOURCES := $(wildcard $(SRC_DIR)/*.bpf.c)
BPF_OBJECTS := $(patsubst $(SRC_DIR)/%.bpf.c, $(BUILD_DIR)/%.bpf.o, $(BPF_SOURCES))

# Default target
.PHONY: all
all: $(BUILD_DIR) $(BPF_OBJECTS)
	@echo "✓ eBPF programs compiled successfully"

# Create build directory
$(BUILD_DIR):
	mkdir -p $(BUILD_DIR)

# Compile eBPF programs
$(BUILD_DIR)/%.bpf.o: $(SRC_DIR)/%.bpf.c $(SRC_DIR)/common.h $(INCLUDE_DIR)/bpf_helpers.h
	@echo "Compiling $<..."
	$(CLANG) $(BPF_CFLAGS) -c $< -o $@
	$(LLVM_STRIP) -g $@

# Clean build artifacts
.PHONY: clean
clean:
	rm -rf $(BUILD_DIR)
	@echo "✓ Cleaned build directory"

# Install (copy to system location if needed)
.PHONY: install
install: all
	@echo "eBPF objects are in $(BUILD_DIR)/"
	@echo "Load them using the collector or load_ebpf.sh script"

# Verify eBPF programs
.PHONY: verify
verify: all
	@echo "Verifying eBPF programs..."
	@for obj in $(BPF_OBJECTS); do \
		echo "Checking $$obj..."; \
		llvm-objdump -h $$obj | grep -q ".text" && echo "  ✓ Has .text section" || echo "  ✗ Missing .text section"; \
	done

# Show build info
.PHONY: info
info:
	@echo "eBPF Build Configuration:"
	@echo "  CLANG: $(CLANG)"
	@echo "  ARCH: $(ARCH)"
	@echo "  Sources: $(BPF_SOURCES)"
	@echo "  Objects: $(BPF_OBJECTS)"

.PHONY: help
help:
	@echo "eBPF Makefile targets:"
	@echo "  all      - Build all eBPF programs (default)"
	@echo "  clean    - Remove build artifacts"
	@echo "  verify   - Verify compiled eBPF objects"
	@echo "  install  - Information about using the programs"
	@echo "  info     - Show build configuration"
	@echo "  help     - Show this help message"
