#ifndef __EVENT_PARSER_H
#define __EVENT_PARSER_H

#include <stdint.h>
#include <stdio.h>
#include <time.h>

/* Maximum length for task command name */
#define TASK_COMM_LEN 16

/* Event types */
enum event_type {
    EVENT_SCHED_SWITCH = 1,
    EVENT_SCHED_WAKEUP = 2,
};

/* Scheduling event data structure (matches eBPF) */
struct sched_event {
    uint64_t timestamp;
    uint32_t event_type;
    uint32_t cpu;
    
    uint32_t prev_pid;
    uint32_t prev_prio;
    uint64_t prev_runtime;
    char prev_comm[TASK_COMM_LEN];
    
    uint32_t next_pid;
    uint32_t next_prio;
    char next_comm[TASK_COMM_LEN];
    
    uint32_t prev_state;
    uint32_t flags;
};

/* Statistics structure */
struct task_stats {
    uint64_t total_runtime;
    uint64_t num_switches;
    uint64_t num_wakeups;
    uint64_t last_seen;
    uint32_t avg_priority;
};

/* Event parser context */
struct event_parser_ctx {
    FILE *output_file;
    uint64_t event_count;
    uint64_t switch_count;
    uint64_t wakeup_count;
    time_t start_time;
};

/**
 * Initialize event parser
 * @param output_path Path to output CSV file
 * @return Parser context or NULL on error
 */
struct event_parser_ctx *event_parser_init(const char *output_path);

/**
 * Parse and process a scheduling event
 * @param ctx Parser context
 * @param event Event to parse
 * @return 0 on success, -1 on error
 */
int event_parser_process(struct event_parser_ctx *ctx, const struct sched_event *event);

/**
 * Print event statistics
 * @param ctx Parser context
 */
void event_parser_print_stats(struct event_parser_ctx *ctx);

/**
 * Cleanup and close event parser
 * @param ctx Parser context
 */
void event_parser_cleanup(struct event_parser_ctx *ctx);

/**
 * Format timestamp to human-readable string
 * @param timestamp Timestamp in nanoseconds
 * @param buf Output buffer
 * @param buf_size Size of output buffer
 * @return Formatted string
 */
char *format_timestamp(uint64_t timestamp, char *buf, size_t buf_size);

/**
 * Get event type name
 * @param type Event type
 * @return Event type string
 */
const char *event_type_name(uint32_t type);

#endif /* __EVENT_PARSER_H */
