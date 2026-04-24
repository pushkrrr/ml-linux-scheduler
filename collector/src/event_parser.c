#include "event_parser.h"
#include <stdlib.h>
#include <string.h>
#include <errno.h>

/**
 * Initialize event parser
 */
struct event_parser_ctx *event_parser_init(const char *output_path) {
    struct event_parser_ctx *ctx;
    
    ctx = calloc(1, sizeof(*ctx));
    if (!ctx) {
        fprintf(stderr, "Failed to allocate parser context\n");
        return NULL;
    }
    
    /* Open output file */
    ctx->output_file = fopen(output_path, "w");
    if (!ctx->output_file) {
        fprintf(stderr, "Failed to open output file %s: %s\n", 
                output_path, strerror(errno));
        free(ctx);
        return NULL;
    }
    
    /* Write CSV header */
    fprintf(ctx->output_file, 
            "timestamp,event_type,cpu,"
            "prev_pid,prev_prio,prev_comm,prev_state,"
            "next_pid,next_prio,next_comm,"
            "flags\n");
    fflush(ctx->output_file);
    
    ctx->event_count = 0;
    ctx->switch_count = 0;
    ctx->wakeup_count = 0;
    ctx->start_time = time(NULL);
    
    return ctx;
}

/**
 * Format timestamp to human-readable string
 */
char *format_timestamp(uint64_t timestamp, char *buf, size_t buf_size) {
    uint64_t seconds = timestamp / 1000000000ULL;
    uint64_t nanoseconds = timestamp % 1000000000ULL;
    snprintf(buf, buf_size, "%lu.%09lu", seconds, nanoseconds);
    return buf;
}

/**
 * Get event type name
 */
const char *event_type_name(uint32_t type) {
    switch (type) {
        case EVENT_SCHED_SWITCH:
            return "SWITCH";
        case EVENT_SCHED_WAKEUP:
            return "WAKEUP";
        default:
            return "UNKNOWN";
    }
}

/**
 * Parse and process a scheduling event
 */
int event_parser_process(struct event_parser_ctx *ctx, const struct sched_event *event) {
    if (!ctx || !event) {
        return -1;
    }
    
    char ts_buf[64];
    format_timestamp(event->timestamp, ts_buf, sizeof(ts_buf));
    
    /* Write event to CSV */
    fprintf(ctx->output_file,
            "%s,%s,%u,"
            "%u,%u,%s,%u,"
            "%u,%u,%s,"
            "%u\n",
            ts_buf,
            event_type_name(event->event_type),
            event->cpu,
            event->prev_pid,
            event->prev_prio,
            event->prev_comm,
            event->prev_state,
            event->next_pid,
            event->next_prio,
            event->next_comm,
            event->flags);
    
    /* Update statistics */
    ctx->event_count++;
    if (event->event_type == EVENT_SCHED_SWITCH) {
        ctx->switch_count++;
    } else if (event->event_type == EVENT_SCHED_WAKEUP) {
        ctx->wakeup_count++;
    }
    
    /* Flush every 100 events to ensure data is written */
    if (ctx->event_count % 100 == 0) {
        fflush(ctx->output_file);
    }
    
    return 0;
}

/**
 * Print event statistics
 */
void event_parser_print_stats(struct event_parser_ctx *ctx) {
    if (!ctx) {
        return;
    }
    
    time_t now = time(NULL);
    time_t elapsed = now - ctx->start_time;
    
    printf("\n=== Event Statistics ===\n");
    printf("Total events:    %lu\n", ctx->event_count);
    printf("Context switches: %lu\n", ctx->switch_count);
    printf("Wakeup events:   %lu\n", ctx->wakeup_count);
    printf("Elapsed time:    %ld seconds\n", elapsed);
    
    if (elapsed > 0) {
        printf("Events/second:   %.2f\n", (double)ctx->event_count / elapsed);
    }
    
    printf("=======================\n\n");
}

/**
 * Cleanup and close event parser
 */
void event_parser_cleanup(struct event_parser_ctx *ctx) {
    if (!ctx) {
        return;
    }
    
    if (ctx->output_file) {
        fflush(ctx->output_file);
        fclose(ctx->output_file);
    }
    
    free(ctx);
}
