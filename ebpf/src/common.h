#ifndef __COMMON_H
#define __COMMON_H

#include <linux/types.h>

/* Maximum length for task command name */
#define TASK_COMM_LEN 16

/* Ring buffer size (must be power of 2) */
#define RINGBUF_SIZE (256 * 1024)

/* Event types */
enum event_type {
    EVENT_SCHED_SWITCH = 1,
    EVENT_SCHED_WAKEUP = 2,
};

/* Scheduling event data structure */
struct sched_event {
    __u64 timestamp;        /* Event timestamp in nanoseconds */
    __u32 event_type;       /* Type of scheduling event */
    __u32 cpu;              /* CPU where event occurred */
    
    /* Previous task information (for context switch) */
    __u32 prev_pid;
    __u32 prev_prio;
    __u64 prev_runtime;     /* Total runtime in ns */
    char prev_comm[TASK_COMM_LEN];
    
    /* Next/waking task information */
    __u32 next_pid;
    __u32 next_prio;
    char next_comm[TASK_COMM_LEN];
    
    /* Additional context */
    __u32 prev_state;       /* Task state (running, sleeping, etc) */
    __u32 flags;            /* Additional flags */
};

/* Statistics structure for aggregation */
struct task_stats {
    __u64 total_runtime;    /* Accumulated runtime */
    __u64 num_switches;     /* Number of context switches */
    __u64 num_wakeups;      /* Number of wakeups */
    __u64 last_seen;        /* Last timestamp */
    __u32 avg_priority;     /* Average priority */
};

#endif /* __COMMON_H */
