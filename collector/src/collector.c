#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <signal.h>
#include <unistd.h>
#include <errno.h>
#include <sys/resource.h>
#include <bpf/libbpf.h>
#include <bpf/bpf.h>
#include "event_parser.h"

/* Global flag for signal handling */
static volatile sig_atomic_t keep_running = 1;

/* Configuration */
struct collector_config {
    const char *ebpf_obj_path;
    const char *output_path;
    int verbose;
    int duration;  /* Collection duration in seconds (0 = infinite) */
};

/**
 * Signal handler for graceful shutdown
 */
static void signal_handler(int sig) {
    keep_running = 0;
}

/**
 * libbpf print callback
 */
static int libbpf_print_fn(enum libbpf_print_level level, const char *format, va_list args) {
    if (level == LIBBPF_DEBUG) {
        return 0;  /* Skip debug messages unless verbose */
    }
    return vfprintf(stderr, format, args);
}

/**
 * Ring buffer callback for processing events
 */
static int handle_event(void *ctx, void *data, size_t data_sz) {
    struct event_parser_ctx *parser_ctx = ctx;
    const struct sched_event *event = data;
    
    /* Validate event size */
    if (data_sz < sizeof(*event)) {
        fprintf(stderr, "Warning: Received truncated event\n");
        return 0;
    }
    
    /* Process event */
    event_parser_process(parser_ctx, event);
    
    return 0;
}

/**
 * Bump RLIMIT_MEMLOCK to allow BPF program loading
 */
static int bump_memlock_rlimit(void) {
    struct rlimit rlim_new = {
        .rlim_cur = RLIM_INFINITY,
        .rlim_max = RLIM_INFINITY,
    };
    
    if (setrlimit(RLIMIT_MEMLOCK, &rlim_new)) {
        fprintf(stderr, "Failed to increase RLIMIT_MEMLOCK: %s\n", strerror(errno));
        return -1;
    }
    
    return 0;
}

/**
 * Load and attach eBPF programs
 */
static struct bpf_object *load_bpf_programs(const char *obj_path, int *events_fd) {
    struct bpf_object *obj;
    struct bpf_program *prog;
    struct bpf_map *events_map;
    int err;
    
    /* Open BPF object file */
    obj = bpf_object__open_file(obj_path, NULL);
    if (!obj) {
        fprintf(stderr, "Failed to open BPF object file: %s\n", obj_path);
        return NULL;
    }
    
    /* Load BPF programs into kernel */
    err = bpf_object__load(obj);
    if (err) {
        fprintf(stderr, "Failed to load BPF object: %d\n", err);
        bpf_object__close(obj);
        return NULL;
    }
    
    printf("✓ BPF programs loaded successfully\n");
    
    /* Attach all tracepoint programs */
    bpf_object__for_each_program(prog, obj) {
        struct bpf_link *link;
        
        link = bpf_program__attach(prog);
        if (!link) {
            fprintf(stderr, "Failed to attach program %s\n", 
                    bpf_program__name(prog));
            continue;
        }
        
        printf("✓ Attached program: %s\n", bpf_program__name(prog));
    }
    
    /* Get ring buffer map FD */
    events_map = bpf_object__find_map_by_name(obj, "events");
    if (!events_map) {
        fprintf(stderr, "Failed to find events map\n");
        bpf_object__close(obj);
        return NULL;
    }
    
    *events_fd = bpf_map__fd(events_map);
    printf("✓ Ring buffer map FD: %d\n", *events_fd);
    
    return obj;
}

/**
 * Main collection loop
 */
static int collect_events(struct collector_config *config) {
    struct bpf_object *obj = NULL;
    struct ring_buffer *rb = NULL;
    struct event_parser_ctx *parser_ctx = NULL;
    int events_fd = -1;
    int err = 0;
    time_t start_time, last_stats_time;
    
    /* Setup signal handlers */
    signal(SIGINT, signal_handler);
    signal(SIGTERM, signal_handler);
    
    /* Bump memory lock limit */
    if (bump_memlock_rlimit()) {
        return -1;
    }
    
    /* Initialize event parser */
    parser_ctx = event_parser_init(config->output_path);
    if (!parser_ctx) {
        return -1;
    }
    
    printf("✓ Event parser initialized: %s\n", config->output_path);
    
    /* Load and attach BPF programs */
    obj = load_bpf_programs(config->ebpf_obj_path, &events_fd);
    if (!obj) {
        err = -1;
        goto cleanup;
    }
    
    /* Setup ring buffer */
    rb = ring_buffer__new(events_fd, handle_event, parser_ctx, NULL);
    if (!rb) {
        fprintf(stderr, "Failed to create ring buffer\n");
        err = -1;
        goto cleanup;
    }
    
    printf("✓ Ring buffer created\n\n");
    printf("Collecting scheduler events... (Press Ctrl-C to stop)\n\n");
    
    start_time = time(NULL);
    last_stats_time = start_time;
    
    /* Main event loop */
    while (keep_running) {
        /* Poll ring buffer for events */
        err = ring_buffer__poll(rb, 100 /* timeout_ms */);
        if (err == -EINTR) {
            /* Interrupted by signal */
            break;
        }
        if (err < 0) {
            fprintf(stderr, "Error polling ring buffer: %d\n", err);
            break;
        }
        
        /* Print periodic statistics */
        time_t now = time(NULL);
        if (now - last_stats_time >= 10) {
            event_parser_print_stats(parser_ctx);
            last_stats_time = now;
        }
        
        /* Check duration limit */
        if (config->duration > 0 && (now - start_time) >= config->duration) {
            printf("\nDuration limit reached (%d seconds)\n", config->duration);
            break;
        }
    }
    
    printf("\nShutting down...\n");
    
    /* Print final statistics */
    event_parser_print_stats(parser_ctx);

cleanup:
    if (rb) {
        ring_buffer__free(rb);
    }
    
    if (obj) {
        bpf_object__close(obj);
    }
    
    if (parser_ctx) {
        event_parser_cleanup(parser_ctx);
    }
    
    printf("✓ Collector shutdown complete\n");
    
    return err;
}

/**
 * Print usage information
 */
static void print_usage(const char *prog_name) {
    printf("Usage: %s [OPTIONS]\n", prog_name);
    printf("\nOptions:\n");
    printf("  -o PATH    Output CSV file path (default: ../ml/data/raw/events.csv)\n");
    printf("  -b PATH    BPF object file path (default: ../ebpf/build/sched_switch.bpf.o)\n");
    printf("  -d SEC     Collection duration in seconds (0 = infinite, default: 0)\n");
    printf("  -v         Verbose output\n");
    printf("  -h         Show this help message\n");
    printf("\nExample:\n");
    printf("  sudo %s -o events.csv -d 60\n", prog_name);
}

/**
 * Main function
 */
int main(int argc, char **argv) {
    struct collector_config config = {
        .ebpf_obj_path = "../ebpf/build/sched_switch.bpf.o",
        .output_path = "../ml/data/raw/events.csv",
        .verbose = 0,
        .duration = 0,
    };
    int opt;
    
    /* Parse command line arguments */
    while ((opt = getopt(argc, argv, "o:b:d:vh")) != -1) {
        switch (opt) {
            case 'o':
                config.output_path = optarg;
                break;
            case 'b':
                config.ebpf_obj_path = optarg;
                break;
            case 'd':
                config.duration = atoi(optarg);
                break;
            case 'v':
                config.verbose = 1;
                break;
            case 'h':
                print_usage(argv[0]);
                return 0;
            default:
                print_usage(argv[0]);
                return 1;
        }
    }
    
    /* Check if running as root */
    if (geteuid() != 0) {
        fprintf(stderr, "Error: This program must be run as root\n");
        return 1;
    }
    
    /* Setup libbpf logging */
    libbpf_set_print(libbpf_print_fn);
    
    printf("=== eBPF Scheduler Event Collector ===\n");
    printf("Output file: %s\n", config.output_path);
    printf("BPF object:  %s\n", config.ebpf_obj_path);
    printf("Duration:    %s\n", config.duration > 0 ? 
           (char[]){config.duration, '\0'} : "infinite");
    printf("=====================================\n\n");
    
    /* Start collection */
    return collect_events(&config);
}
